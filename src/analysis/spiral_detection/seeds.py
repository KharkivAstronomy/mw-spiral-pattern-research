"""seeds.py — Automatic initial seed estimation for spiral arm fitting.

Algorithm (two-stage):

Stage 1 — q-variance scan for a0 estimates:
  For each candidate common pitch k on a fine grid, de-rotate q = ln(R) - k*phi
  and measure the mean within-arm q-variance.  Arms in de-rotated space collapse
  to a narrow peak when k matches the arm slope.  The best k minimises this score.
  a0 estimates follow from exp(median(q)) per arm at the best k.

  The stage-1 pitch is often biased toward the background kinematic slope
  (which dominates the variance measure) rather than the true arm slope.  The
  stage-1 a0 estimates, however, are accurate to < 1% because the q-centre
  positions are insensitive to the exact pitch within the scan range.

Stage 2 — outer-arm OLS for common pitch:
  For each arm: fit OLS slope (no sigma-clipping) within the arm window using
  the stage-1 a0 as the centre.  Background contamination biases all slopes
  toward more negative values; the outer arms (largest a0, sparsest background)
  are least biased.  The common pitch is the maximum OLS slope across all arms
  (the "least biased" estimate).

  Empirically validated: outer arm (a0 ≈ 12.3 kpc) gives slope within 0.1° of
  the paper reference (-12.07°), while inner arms are off by up to 1.2°.
"""

import numpy as np
from scipy import stats


def _k_scan_a0(
    phi: np.ndarray,
    ln_r: np.ndarray,
    q_centers: np.ndarray,
    k_grid: np.ndarray,
    dr_q: float,
    min_arm_tracers: int,
) -> tuple[float, np.ndarray]:
    """Stage-1 scan: find k minimising mean within-arm q-variance.

    Returns:
        (best_k, q_centers_updated) — best k and updated arm q-centres at best k.
    """
    scores = np.full(len(k_grid), np.inf)

    for idx, k in enumerate(k_grid):
        q = ln_r - k * phi
        total_var = 0.0
        n_scored = 0
        for q_c in q_centers:
            mask = np.abs(q - q_c) < dr_q
            if mask.sum() < min_arm_tracers:
                continue
            total_var += float(np.var(q[mask]))
            n_scored += 1
        if n_scored > 0:
            scores[idx] = total_var / n_scored

    best_k = float(k_grid[np.argmin(scores)])

    # Update q-centres (a0 estimates) at best k
    q_best = ln_r - best_k * phi
    q_centers_out = q_centers.copy()
    for c_idx, q_c in enumerate(q_centers):
        mask = np.abs(q_best - q_c) < dr_q
        if mask.sum() >= min_arm_tracers:
            q_centers_out[c_idx] = float(np.median(q_best[mask]))

    return best_k, q_centers_out


def _arm_ols_slope(
    phi: np.ndarray,
    ln_r: np.ndarray,
    b_c: float,
    k_ref: float,
    dr_q: float,
    min_tracers: int,
) -> float | None:
    """OLS slope of ln(R) vs phi within the arm window (no sigma-clipping).

    Window: |q - b_c| < dr_q where q = ln_r - k_ref * phi.

    Background contamination biases this slope toward more negative values
    (background kinematic slope is more negative than the true arm slope).
    For the outer arms the contamination is lowest, so their OLS slope is
    closest to the true arm pitch.

    Returns slope in natural units (tan of pitch angle), or None if too few
    tracers.
    """
    q = ln_r - k_ref * phi
    mask = np.abs(q - b_c) < dr_q
    if mask.sum() < min_tracers:
        return None
    slope, _, _, _, _ = stats.linregress(phi[mask], ln_r[mask])
    return float(slope)


def estimate_seeds(
    phi: np.ndarray,
    r: np.ndarray,
    arm_init: dict,
    k_scan_deg: tuple[float, float] = (-14.0, -10.0),
    k_scan_steps: int = 300,
    dr_q: float = 0.08,
    min_arm_tracers: int = 50,
    outer_arm_fraction: float = 0.4,
) -> dict:
    """Estimate common pitch and per-arm a0 from tracer data.

    Two-stage algorithm described in module docstring.

    Args:
        phi: Tracer position angles (radians).
        r: Tracer galactocentric radii (kpc).
        arm_init: Initial seed dict {name: (a0_kpc, i_deg)}.  Used only as
            approximate arm centre positions; not as final seeds.
        k_scan_deg: (min_i, max_i) scan range in degrees for stage 1.
        k_scan_steps: Number of k grid points.
        dr_q: Half-width in ln(R) for arm window selection.
        min_arm_tracers: Minimum tracers per window.
        outer_arm_fraction: Fraction of arms (sorted by a0, outermost first)
            used for the common-pitch estimate in stage 2.  Default 0.4
            means the outermost 2 arms for a 5-arm fit.

    Returns:
        Dict {arm_name: (a0_kpc_estimated, pitch_deg_estimated)} for all arms
        in arm_init.  All arms share the common estimated pitch.
    """
    ln_r = np.log(r)
    arm_names = list(arm_init.keys())
    q_init = np.array([np.log(arm_init[n][0]) for n in arm_names])

    k_min = np.tan(np.radians(k_scan_deg[0]))
    k_max = np.tan(np.radians(k_scan_deg[1]))
    k_grid = np.linspace(k_min, k_max, k_scan_steps)

    # Stage 1: q-variance scan → a0 estimates and reference k for windowing
    k1, q_centers1 = _k_scan_a0(phi, ln_r, q_init, k_grid, dr_q, min_arm_tracers)

    # Stage 2: per-arm simple OLS slope within each arm window
    # Background bias makes all slopes more negative than the true slope.
    # The outer arms (largest a0) have the least contamination and give slopes
    # closest to the true pitch.  Common pitch = maximum OLS slope.
    slopes: list[tuple[float, float]] = []  # (a0_est, slope_deg)
    a0_estimates: list[float] = []

    for name, b_c in zip(arm_names, q_centers1):
        a0_est = float(np.exp(b_c))
        slope = _arm_ols_slope(phi, ln_r, b_c, k1, dr_q, min_arm_tracers)
        if slope is not None:
            slopes.append((a0_est, float(np.degrees(np.arctan(slope)))))
        a0_estimates.append(a0_est)

    # Sort by a0 descending (outermost first) and select outer fraction
    slopes_sorted = sorted(slopes, key=lambda x: x[0], reverse=True)
    n_outer = max(1, round(len(slopes_sorted) * outer_arm_fraction))
    outer_slopes = [s for _, s in slopes_sorted[:n_outer]]

    if outer_slopes:
        # Maximum slope = least biased (fewest background tracers)
        common_pitch_deg = float(max(outer_slopes))
    else:
        # Fallback to stage-1 pitch
        common_pitch_deg = float(np.degrees(np.arctan(k1)))

    seeds_out: dict = {}
    for name, a0_est in zip(arm_names, a0_estimates):
        seeds_out[name] = (a0_est, common_pitch_deg)

    return seeds_out
