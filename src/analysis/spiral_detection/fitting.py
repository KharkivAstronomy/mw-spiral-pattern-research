"""fitting.py — Sigma-clipping OLS spiral arm fitting.

Pure-Python replacement for the mnk_sigmacliping.exe subprocess call.
Ported from research/analysis/spiral_claude_try/arm_fitting.py with
proximity_mask inlined and column names adapted.
"""

from typing import Tuple

import numpy as np
from scipy import stats

from config import (
    ARM_INIT_SEEDS,
    FIT_N_SIGMA,
    FIT_MAX_ITER,
    FIT_DR_THRESHOLD,
    FIT_N_REFINE,
    ARM_SEEDS_REFERENCE,
)


def linear_fit_lnR_phi(
    phi: np.ndarray,
    ln_r: np.ndarray,
) -> Tuple[float, float, float, float, float]:
    """OLS fit of ln(R) = tan(i)*phi + ln(a0).

    Args:
        phi: Position angles (radians).
        ln_r: log galactocentric radii.

    Returns:
        Tuple: (ln_a0, ln_a0_err, tan_i, tan_i_err, rms)
    """
    n = len(phi)
    if n < 3:
        raise ValueError(f"Too few tracers for fit: {n}")

    slope, intercept, _, _, _ = stats.linregress(phi, ln_r)
    residuals = ln_r - (slope * phi + intercept)
    rms = float(np.sqrt(np.mean(residuals**2)))

    x_mean = phi.mean()
    ss_x = np.sum((phi - x_mean) ** 2)
    se2 = np.sum(residuals**2) / max(n - 2, 1)
    intercept_err = float(np.sqrt(se2 * (1.0 / n + x_mean**2 / ss_x)))
    slope_err = float(np.sqrt(se2 / ss_x)) if ss_x > 0 else float("nan")

    return float(intercept), intercept_err, float(slope), slope_err, rms


def sigma_clipping_fit(
    phi: np.ndarray,
    ln_r: np.ndarray,
    n_sigma: float = FIT_N_SIGMA,
    max_iter: int = FIT_MAX_ITER,
) -> Tuple[np.ndarray, float, float, float, float, float]:
    """Iterative sigma-clipping OLS fit of ln(R) = tan(i)*phi + ln(a0).

    Args:
        phi: Position angles (radians).
        ln_r: log galactocentric radii.
        n_sigma: Rejection threshold in units of residual RMS.
        max_iter: Maximum iteration count.

    Returns:
        Tuple: (mask_used, ln_a0, ln_a0_err, tan_i, tan_i_err, rms)
            mask_used — boolean array of retained points.
    """
    mask = np.ones(len(phi), dtype=bool)

    ln_a0, ln_a0_err, tan_i, tan_i_err, rms = 0.0, 0.0, 0.0, 0.0, 0.0

    for _ in range(max_iter):
        if mask.sum() < 3:
            break
        phi_sub = phi[mask]
        ln_r_sub = ln_r[mask]
        ln_a0, ln_a0_err, tan_i, tan_i_err, rms = linear_fit_lnR_phi(phi_sub, ln_r_sub)
        residuals = ln_r - (tan_i * phi + ln_a0)
        new_mask = (np.abs(residuals) < n_sigma * rms) & mask
        if new_mask.sum() == mask.sum():
            break
        mask = new_mask

    return mask, ln_a0, ln_a0_err, tan_i, tan_i_err, rms


def _proximity_mask(
    r: np.ndarray,
    phi: np.ndarray,
    a0_seed: float,
    pitch_seed_deg: float,
    dr_kpc: float = FIT_DR_THRESHOLD,
) -> np.ndarray:
    """Boolean mask selecting tracers within a log-space band around the model arm.

    Matches the reference implementation: the band is defined in (phi, ln_R) space as
        arm_slope*phi + ln(a0 - dR)  <  ln_R  <  arm_slope*phi + ln(a0 + dR)
    which at phi=0 gives a symmetric ±dR window in physical R, and scales with arm
    position at other angles.  This differs from a constant |R - R_model| < dR band.

    Args:
        r: Galactocentric radii (kpc).
        phi: Position angles (radians).
        a0_seed: Arm scale radius seed (kpc).
        pitch_seed_deg: Pitch angle seed (degrees).
        dr_kpc: Half-width of the band at phi=0 (kpc).

    Returns:
        Boolean array, True where the point lies inside the log-space arm band.
    """
    tan_i = np.tan(np.radians(pitch_seed_deg))
    ln_r = np.log(r)
    arm_min = tan_i * phi + np.log(a0_seed - dr_kpc)
    arm_max = tan_i * phi + np.log(a0_seed + dr_kpc)
    return (ln_r > arm_min) & (ln_r < arm_max)


def fit_arm(
    arm_name: str,
    phi: np.ndarray,
    r: np.ndarray,
    a0_seed: float,
    pitch_seed_deg: float = -13.0,
    dr_threshold: float = FIT_DR_THRESHOLD,
    n_sigma: float = FIT_N_SIGMA,
    min_tracers: int = 10,
) -> dict | None:
    """Fit one spiral arm: proximity filter → sigma-clipping OLS → convert to (a0, i_deg).

    Args:
        arm_name: Name label for the arm.
        phi: All tracer position angles (rad).
        r: All tracer galactocentric radii (kpc).
        a0_seed: Initial arm scale radius (kpc).
        pitch_seed_deg: Initial pitch angle (degrees).
        dr_threshold: Proximity threshold in kpc (300 pc default).
        n_sigma: Sigma-clipping threshold.
        min_tracers: Minimum required tracers after proximity filter.

    Returns:
        Dict with keys [arm, a0, a0_err, pitch_deg, pitch_err_deg, n_tracers, rms, tan_i, ln_a0],
        or None if too few tracers.
    """
    ln_r = np.log(r)
    prox = _proximity_mask(r, phi, a0_seed, pitch_seed_deg, dr_kpc=dr_threshold)

    if prox.sum() < min_tracers:
        return None

    phi_sel = phi[prox]
    ln_r_sel = ln_r[prox]

    mask_used, ln_a0, ln_a0_err, tan_i, tan_i_err, rms = sigma_clipping_fit(
        phi_sel, ln_r_sel, n_sigma=n_sigma
    )

    if mask_used.sum() < min_tracers:
        return None

    a0 = float(np.exp(ln_a0))
    a0_err = float(a0 * ln_a0_err)
    pitch_rad = float(np.arctan(tan_i))
    pitch_deg = float(np.degrees(pitch_rad))
    pitch_err_deg = float(np.degrees(tan_i_err / (1.0 + tan_i**2)))

    return {
        "arm": arm_name,
        "a0": a0,
        "a0_err": a0_err,
        "pitch_deg": pitch_deg,
        "pitch_err_deg": abs(pitch_err_deg),
        "n_tracers": int(mask_used.sum()),
        "rms": rms,
        "tan_i": float(tan_i),
        "ln_a0": float(ln_a0),
    }


def fit_all_arms(
    phi: np.ndarray,
    r: np.ndarray,
    arm_seeds: dict = ARM_INIT_SEEDS,
    n_refine: int = FIT_N_REFINE,
) -> tuple[list[dict], dict[str, tuple[float, float]]]:
    """Fit all spiral arms with iterative refinement.

    Each arm uses its seed for the first proximity pass, then fitted parameters
    are used as seeds for up to n_refine refinement iterations.

    Args:
        phi: Tracer position angles (radians).
        r: Tracer galactocentric radii (kpc).
        arm_seeds: Dict mapping arm name to (a0_kpc, i_deg).
        n_refine: Number of refinement iterations.

    Returns:
        ``(per_arm_fit_dicts, fitted_seeds)`` where ``fitted_seeds`` is
        ``{arm: (a0_kpc, pitch_deg)}`` matching ``ARM_SEEDS_REFERENCE`` layout.
    """
    # initial fit pass
    results: list[dict] = []
    for arm_name, (a0_seed, pitch_seed) in arm_seeds.items():
        result = fit_arm(arm_name, phi, r, a0_seed, pitch_seed_deg=pitch_seed)
        if result is not None:
            results.append(result)
        else:
            print(f"  WARNING: {arm_name} — too few tracers, skipped.")

    # refinement passes
    for _ in range(n_refine):
        refined = []
        for res in results:
            new_res = fit_arm(
                res["arm"],
                phi,
                r,
                a0_seed=res["a0"],
                pitch_seed_deg=res["pitch_deg"],
            )
            refined.append(new_res if new_res is not None else res)
        results = refined

    fitted_seeds = {r["arm"]: (r["a0"], r["pitch_deg"]) for r in results}
    return results, fitted_seeds


def estimate_params_quality(
    seeds: dict[str, tuple[float, float]],
) -> dict[str, dict[str, float]]:
    """Percent errors vs ``ARM_SEEDS_REFERENCE`` for each ``(a0_kpc, i_deg)`` entry."""
    metrics: dict[str, dict[str, float]] = {}
    for arm_name, (a0, i_deg) in seeds.items():
        if arm_name not in ARM_SEEDS_REFERENCE:
            continue
        ref_a0, ref_i = ARM_SEEDS_REFERENCE[arm_name]
        a0_err_pct = round(100.0 * abs(a0 - ref_a0) / abs(ref_a0), 2)
        denom_i = abs(ref_i) if ref_i != 0 else 1.0
        i_err_pct = round(100.0 * abs(i_deg - ref_i) / denom_i, 2)
        metrics[arm_name] = {
            "a0_err_pct": a0_err_pct,
            "i_err_pct": i_err_pct,
        }
    # sort by arm name
    metrics = dict(sorted(metrics.items(), key=lambda item: item[0]))
    return metrics
