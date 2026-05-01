"""plots.py — Debug visualisations for the spiral detection pipeline.

Five figures:
  1. Centroid scatter: all kinematic tracers in (phi, ln_R).
  2. Clustering results: physical extrema points coloured by arm assignment.
  3. Parameter comparison: fitted a0 / pitch vs Denyshchenko et al. 2023.
  4. Galactic plane map (limited): fitted arm spirals vs reference, with tracer overlay.
  5. Galactic plane map (full Galaxy): arms + bar + Sun, no tracers.

Usage (from pipeline.py):
    from plots import save_all_debug_plots
    save_all_debug_plots(df_tracers, df_physical_assigned, results_df, output_dir)
"""

import os

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import ARM_INIT_SEEDS, ARM_SEEDS_REFERENCE

# ─── Constants ────────────────────────────────────────────────────────────────

R0_KPC = 8.15  # Solar galactocentric radius (kpc)

# Map short ARM_INIT_SEEDS keys → full paper arm names (order matches ARM_INIT_SEEDS)
_SHORT_TO_FULL = {
    "I": "Scutum-Centaurus",
    "II": "Sagittarius-Carina",
    "Local": "Orion",
    "III": "Perseus",
    "IV": "Norma-Outer",
}

# Reference: Denyshchenko et al. 2023, Table 1
REFERENCE = {
    "Scutum-Centaurus": {"a0": 5.493, "i_deg": -12.04},
    "Sagittarius-Carina": {"a0": 6.878, "i_deg": -12.07},
    "Orion": {"a0": 8.719, "i_deg": -12.43},
    "Perseus": {"a0": 10.470, "i_deg": -12.07},
    "Norma-Outer": {"a0": 12.289, "i_deg": -12.43},
}

ARM_COLORS = {
    "I": "tab:red",
    "II": "tab:orange",
    "Local": "tab:green",
    "III": "tab:blue",
    "IV": "tab:purple",
    "noise": "lightgray",
}

# Map short key → color for consistent styling
_FULL_COLORS = {full: ARM_COLORS[short] for short, full in _SHORT_TO_FULL.items()}


# ─── Helper ───────────────────────────────────────────────────────────────────


def _full_name(arm_key: str) -> str:
    """Return full arm name for a short ARM_INIT_SEEDS key."""
    return _SHORT_TO_FULL.get(arm_key, arm_key)


# ─── Figure 1: Centroid scatter ───────────────────────────────────────────────


def plot_centroid_scatter(
    df_tracers: pd.DataFrame,
    output_dir: str,
) -> str:
    """Scatter all kinematic tracers in (phi, ln_R) space.

    Draws seed arm lines (initial a0 and i=-13°) for reference.

    Args:
        df_tracers: DataFrame with columns [phi, R] (phi in radians).
            Expected to be the full kinematically-filtered tracer set.
        output_dir: Directory where the PNG is saved.

    Returns:
        Path to the saved PNG.
    """
    phi = df_tracers["phi"].values
    ln_r = np.log(df_tracers["R"].values)
    phi_range = np.linspace(phi.min(), phi.max(), 500)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(phi, ln_r, s=0.6, alpha=0.85, color="steelblue", rasterized=True)

    for short_name, (a0_seed, i_seed) in ARM_SEEDS_REFERENCE.items():
        tan_i = np.tan(np.radians(i_seed))
        ln_r_line = tan_i * phi_range + np.log(a0_seed)
        ax.plot(
            phi_range,
            ln_r_line,
            lw=1.8,
            color=ARM_COLORS[short_name],
            label=f"{_full_name(short_name)}  a0={a0_seed:.2f} kpc pitch={i_seed:.2f}°",
        )

    ax.set_xlabel("φ (radians)")
    ax.set_ylabel("ln(R)")
    ax.set_title(
        f"Kinematic tracers in (φ, ln R) — {len(df_tracers):,} points\n"
        "Reference arm lines"
    )
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, alpha=0.2)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig1_centroids.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


# ─── Figure 2: Clustering results ────────────────────────────────────────────


def plot_clustering(
    df_physical_assigned: pd.DataFrame,
    output_dir: str,
) -> str:
    """Scatter of extrema-selected points coloured by arm assignment.

    Args:
        df_physical_assigned: Output of clustering.assign_arms().
            Must have columns [phi, ln_R, arm].
        output_dir: Directory where the PNG is saved.

    Returns:
        Path to the saved PNG.
    """
    if "phi" not in df_physical_assigned.columns:
        df_physical_assigned = df_physical_assigned.copy()
        df_physical_assigned["phi"] = np.deg2rad(180.0 - df_physical_assigned["Theta"])
    if "ln_R" not in df_physical_assigned.columns:
        df_physical_assigned = df_physical_assigned.copy()
        df_physical_assigned["ln_R"] = np.log(df_physical_assigned["R"])

    phi_range = np.linspace(
        df_physical_assigned["phi"].min(),
        df_physical_assigned["phi"].max(),
        500,
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    # Left: all points coloured by assignment
    noise = df_physical_assigned[df_physical_assigned["arm"] == "noise"]
    ax1.scatter(
        noise["phi"],
        noise["ln_R"],
        s=3,
        alpha=0.3,
        color="lightgray",
        rasterized=True,
        label="noise",
    )
    for short_name in ARM_INIT_SEEDS:
        sub = df_physical_assigned[df_physical_assigned["arm"] == short_name]
        if len(sub) == 0:
            continue
        ax1.scatter(
            sub["phi"],
            sub["ln_R"],
            s=5,
            alpha=0.6,
            color=ARM_COLORS[short_name],
            rasterized=True,
            label=f"{_full_name(short_name)} ({len(sub)})",
        )

    # Overlay seed lines
    for short_name, (a0_seed, i_seed) in ARM_INIT_SEEDS.items():
        tan_i = np.tan(np.radians(i_seed))
        ax1.plot(
            phi_range,
            tan_i * phi_range + np.log(a0_seed),
            lw=1.5,
            ls="--",
            color=ARM_COLORS[short_name],
            alpha=0.5,
        )

    ax1.set_xlabel("φ (radians)")
    ax1.set_ylabel("ln(R)")
    ax1.set_title("Extrema points")
    ax1.legend(fontsize=7, loc="upper right")
    ax1.grid(True, alpha=0.2)

    # Right: per-arm point counts bar chart
    arm_counts = (
        df_physical_assigned[df_physical_assigned["arm"] != "noise"]
        .groupby("arm")
        .size()
        .reindex(list(ARM_INIT_SEEDS.keys()), fill_value=0)
    )
    colors = [ARM_COLORS[k] for k in arm_counts.index]
    full_labels = [_full_name(k) for k in arm_counts.index]
    ax2.barh(full_labels, arm_counts.values, color=colors, alpha=0.8)
    ax2.set_xlabel("Number of assigned points")
    ax2.set_title("Points per arm after clustering")
    for i, (count, label) in enumerate(zip(arm_counts.values, full_labels)):
        ax2.text(count + 0.5, i, str(count), va="center", fontsize=9)
    ax2.grid(True, axis="x", alpha=0.3)

    fig.suptitle("Clustering Results — Extrema Points by Arm", fontsize=13)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig2_clustering.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


# ─── Figure 3: Fitted parameters vs reference ────────────────────────────────


def plot_arm_comparison(
    results_df: pd.DataFrame,
    output_dir: str,
) -> str:
    """Bar chart comparison of fitted a0 and pitch vs Denyshchenko 2023.

    Args:
        results_df: DataFrame with columns [arm, a0, a0_err, pitch_deg, pitch_err_deg].
            'arm' values are short ARM_INIT_SEEDS keys (I, II, Local, III, IV).
        output_dir: Directory where the PNG is saved.

    Returns:
        Path to the saved PNG.
    """
    arm_order = list(ARM_INIT_SEEDS.keys())
    full_names = [_full_name(k) for k in arm_order]
    colors = [ARM_COLORS[k] for k in arm_order]

    # Build aligned arrays
    a0_fit = []
    a0_err = []
    a0_ref = []
    i_fit = []
    i_err = []
    i_ref = []

    for short_name, full_name in zip(arm_order, full_names):
        row = results_df[results_df["arm"] == short_name]
        ref = REFERENCE[full_name]
        if len(row) == 0:
            a0_fit.append(np.nan)
            a0_err.append(0.0)
            i_fit.append(np.nan)
            i_err.append(0.0)
        else:
            a0_fit.append(float(row["a0"].iloc[0]))
            a0_err.append(float(row["a0_err"].iloc[0]))
            i_fit.append(float(row["pitch_deg"].iloc[0]))
            i_err.append(float(row["pitch_err_deg"].iloc[0]))
        a0_ref.append(ref["a0"])
        i_ref.append(ref["i_deg"])

    x = np.arange(len(arm_order))
    width = 0.35

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # ── a0 comparison ──
    ax1.bar(
        x - width / 2,
        a0_fit,
        width,
        yerr=a0_err,
        color=colors,
        alpha=0.7,
        label="Fitted",
        capsize=4,
    )
    ax1.bar(
        x + width / 2,
        a0_ref,
        width,
        color=colors,
        alpha=0.35,
        label="Reference",
        hatch="//",
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels([n.split("-")[0] for n in full_names], rotation=20, ha="right")
    ax1.set_ylabel("a₀ (kpc)")
    ax1.set_title("Scale radius a₀: fitted vs reference")
    ax1.legend(fontsize=9)
    ax1.grid(True, axis="y", alpha=0.3)

    # Annotate percentage error
    for xi, (vf, vr) in enumerate(zip(a0_fit, a0_ref)):
        if not np.isnan(vf):
            pct = 100.0 * abs(vf - vr) / abs(vr)
            ax1.text(
                xi - width / 2,
                vf + 0.05,
                f"{pct:.1f}%",
                ha="center",
                fontsize=7,
                color="black",
            )

    # ── pitch angle comparison ──
    ax2.bar(
        x - width / 2,
        i_fit,
        width,
        yerr=i_err,
        color=colors,
        alpha=0.7,
        label="Fitted",
        capsize=4,
    )
    ax2.bar(
        x + width / 2,
        i_ref,
        width,
        color=colors,
        alpha=0.35,
        label="Reference",
        hatch="//",
    )
    ax2.set_xticks(x)
    ax2.set_xticklabels([n.split("-")[0] for n in full_names], rotation=20, ha="right")
    ax2.set_ylabel("Pitch angle i (degrees)")
    ax2.set_title("Pitch angle i: fitted vs reference")
    ax2.legend(fontsize=9)
    ax2.grid(True, axis="y", alpha=0.3)

    for xi, (vf, vr) in enumerate(zip(i_fit, i_ref)):
        if not np.isnan(vf):
            pct = 100.0 * abs(vf - vr) / abs(vr)
            ax2.text(
                xi - width / 2,
                min(vf, vr) - 0.3,
                f"{pct:.1f}%",
                ha="center",
                fontsize=7,
                color="black",
            )

    fig.suptitle("Fitted vs Reference — Denyshchenko et al. 2023", fontsize=13)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig3_comparison.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


# ─── Figure 4: Galactic plane map ────────────────────────────────────────────

# ── Bar parameters (tunable) ──────────────────────────────────────────────────
BAR_SEMI_MAJOR_KPC = 5.0  # kpc — semi-major axis of the bar ellipse
BAR_SEMI_MINOR_KPC = 1.5  # kpc — semi-minor axis of the bar ellipse
BAR_ANGLE_DEG = (
    30.0  # degrees — inclination of bar major axis from Sun-GC (x_GC) direction
)

# ── Arm extent parameters (tunable) ──────────────────────────────────────────
ARM_R_INNER_KPC = 0.0  # kpc — inner arm edge is set by the bar mask
ARM_R_OUTER_LIMITED_KPC = 22.0  # kpc — let reference-style arcs enter the viewport
ARM_R_OUTER_FULL_KPC = 25.0  # kpc — outer R cutoff for full Galaxy view
ARM_PHI_MIN_LIMITED = -1.5  # radians — phi range for limited view
ARM_PHI_MAX_LIMITED = 6.4
ARM_PHI_MIN_FULL = -7.0  # radians — phi range for full Galaxy view
ARM_PHI_MAX_FULL = 6.4

# The paper-style schematic does not wrap the Local/Orion arm around the
# Galaxy; it is shown as a short nearby segment.
ARM_PHI_WINDOWS = {
    "Local": (-1.5, 0.3),
}


def _proximity_mask_r(
    r: np.ndarray,
    phi: np.ndarray,
    a0: float,
    pitch_deg: float,
    dr_kpc: float = 0.35,
) -> np.ndarray:
    r_model = a0 * np.exp(np.tan(np.radians(pitch_deg)) * phi)
    return np.abs(r - r_model) < dr_kpc


def _arm_outside_bar(
    x_gc: np.ndarray,
    y_gc: np.ndarray,
    bar_semi_major: float = BAR_SEMI_MAJOR_KPC,
    bar_semi_minor: float = BAR_SEMI_MINOR_KPC,
    bar_angle_deg: float = BAR_ANGLE_DEG,
) -> np.ndarray:
    """Boolean mask: True where point is outside the bar ellipse.

    The bar ellipse is centered at the GC with the major axis oriented at
    bar_angle_deg from the Sun-GC direction (x_GC axis).

    Args:
        x_gc: Galactocentric x coordinates (kpc).
        y_gc: Galactocentric y coordinates (kpc).
        bar_semi_major: Semi-major axis length (kpc).
        bar_semi_minor: Semi-minor axis length (kpc).
        bar_angle_deg: Major-axis inclination from x_GC axis (degrees).

    Returns:
        Boolean array, True = outside bar (should be drawn).
    """
    theta = np.radians(bar_angle_deg)
    # Rotate to bar principal frame
    x_rot = x_gc * np.cos(theta) + y_gc * np.sin(theta)
    y_rot = -x_gc * np.sin(theta) + y_gc * np.cos(theta)
    inside = (x_rot / bar_semi_major) ** 2 + (y_rot / bar_semi_minor) ** 2 <= 1.0
    return ~inside


def _plot_bar(
    ax: plt.Axes,
    bar_semi_major: float = BAR_SEMI_MAJOR_KPC,
    bar_semi_minor: float = BAR_SEMI_MINOR_KPC,
    bar_angle_deg: float = BAR_ANGLE_DEG,
    color: str = "dimgray",
    alpha: float = 0.45,
) -> None:
    """Draw the Galactic bar as a filled ellipse centered at the GC.

    Coordinates: GC at origin, Y_gc on the x-axis of ax, X_gc on y-axis.

    Args:
        ax: Target Axes.
        bar_semi_major: Semi-major axis (kpc).
        bar_semi_minor: Semi-minor axis (kpc).
        bar_angle_deg: Inclination of major axis from x_GC direction (degrees).
        color: Fill colour.
        alpha: Fill transparency.
    """
    t = np.linspace(0, 2 * np.pi, 500)
    x_e = bar_semi_major * np.cos(t)
    y_e = bar_semi_minor * np.sin(t)
    theta = np.radians(bar_angle_deg)
    # Rotate ellipse from bar frame to Galactocentric frame
    x_gc = x_e * np.cos(theta) - y_e * np.sin(theta)
    y_gc = x_e * np.sin(theta) + y_e * np.cos(theta)
    # Plot: Y_gc on x-axis, X_gc on y-axis
    ax.fill(y_gc, x_gc, color=color, alpha=alpha, zorder=4)
    ax.plot(y_gc, x_gc, color="black", lw=1.0, zorder=4)


def _outer_segment_mask(combined: np.ndarray) -> np.ndarray:
    """Keep only the first contiguous True block, starting from index 0.

    phi_range runs from phi_min (outer, large R) toward phi_max (inner, small R).
    After the bar removes interior points, a small inner stub can appear on the
    far side of the bar. This function drops that stub by retaining only the
    uninterrupted segment from the outer end.

    Args:
        combined: Boolean validity mask aligned with phi_range.

    Returns:
        Modified mask with inner stubs removed.
    """
    if not np.any(combined):
        return combined
    result = np.zeros_like(combined)
    # Walk from the first True value and stop at the first gap
    i = int(np.argmax(combined))
    if not combined[i]:
        return result
    while i < len(combined) and combined[i]:
        result[i] = True
        i += 1
    return result


def _draw_arm_curves(
    ax: plt.Axes,
    results_df: pd.DataFrame,
    phi_range: np.ndarray,
    r_inner: float = ARM_R_INNER_KPC,
    r_outer: float = ARM_R_OUTER_LIMITED_KPC,
    bar_semi_major: float = BAR_SEMI_MAJOR_KPC,
    bar_semi_minor: float = BAR_SEMI_MINOR_KPC,
    bar_angle_deg: float = BAR_ANGLE_DEG,
    draw_reference: bool = True,
    lw_fitted: float = 2.5,
    lw_ref: float = 1.2,
) -> None:
    """Draw fitted (solid) and optionally reference (dashed) arm curves.

    Arms are clipped where they enter the bar ellipse and the inner stub on
    the far side of the bar is removed (only the outer contiguous segment is kept).
    Arms not present in results_df are drawn solid using reference parameters.

    Args:
        ax: Target Axes.
        results_df: DataFrame with [arm, a0, pitch_deg].
        phi_range: Array of phi values over which to evaluate the spiral.
            Should run from phi_min (outermost R) to phi_max (innermost R).
        r_inner: Inner R cutoff (kpc).
        r_outer: Outer R cutoff (kpc).
        bar_semi_major: Bar semi-major axis (kpc) for masking.
        bar_semi_minor: Bar semi-minor axis (kpc) for masking.
        bar_angle_deg: Bar major-axis inclination (degrees) for masking.
        draw_reference: If True, draw dashed reference lines for fitted arms
            and solid lines for arms missing from results_df.
        lw_fitted: Line width for fitted arms.
        lw_ref: Line width for reference (dashed) arms.
    """
    fitted_keys = set(results_df["arm"].tolist()) if len(results_df) > 0 else set()

    def _build_mask(short_name, r_arm, x_arm, y_arm):
        r_mask = (r_arm >= r_inner) & (r_arm <= r_outer)
        bar_mask = _arm_outside_bar(
            x_arm, y_arm, bar_semi_major, bar_semi_minor, bar_angle_deg
        )
        if short_name in ARM_PHI_WINDOWS:
            phi_lo, phi_hi = ARM_PHI_WINDOWS[short_name]
            phi_mask = (phi_range >= phi_lo) & (phi_range <= phi_hi)
        else:
            phi_mask = np.ones_like(phi_range, dtype=bool)
        return _outer_segment_mask(r_mask & bar_mask & phi_mask)

    # ── Fitted arms (solid) ───────────────────────────────────────────────────
    for _, row in results_df.iterrows():
        short_name = row["arm"]
        full_name = _full_name(short_name)
        tan_i = np.tan(np.radians(float(row["pitch_deg"])))
        r_arm = float(row["a0"]) * np.exp(tan_i * phi_range)
        x_arm = r_arm * np.cos(phi_range)
        y_arm = r_arm * np.sin(phi_range)
        combined = _build_mask(short_name, r_arm, x_arm, y_arm)
        y_plot = np.ma.masked_where(~combined, y_arm)
        x_plot = np.ma.masked_where(~combined, x_arm)
        label = f"{full_name.split('-')[0]}  i={row['pitch_deg']:.2f}°"
        ax.plot(
            y_plot,
            x_plot,
            lw=lw_fitted,
            color=ARM_COLORS.get(short_name, "k"),
            label=label,
        )

    if not draw_reference:
        return

    # ── Reference arms ────────────────────────────────────────────────────────
    for short_name, full_name in _SHORT_TO_FULL.items():
        ref = REFERENCE[full_name]
        tan_i = np.tan(np.radians(ref["i_deg"]))
        r_arm = ref["a0"] * np.exp(tan_i * phi_range)
        x_arm = r_arm * np.cos(phi_range)
        y_arm = r_arm * np.sin(phi_range)
        combined = _build_mask(short_name, r_arm, x_arm, y_arm)
        y_plot = np.ma.masked_where(~combined, y_arm)
        x_plot = np.ma.masked_where(~combined, x_arm)

        if short_name not in fitted_keys:
            # Arm was not fitted — draw solid using reference params
            full_label = f"{full_name.split('-')[0]}  i={ref['i_deg']:.2f}° (ref)"
            ax.plot(
                y_plot,
                x_plot,
                lw=lw_fitted,
                color=ARM_COLORS[short_name],
                label=full_label,
            )
        else:
            # Arm was fitted — draw reference as dashed overlay
            ax.plot(
                y_plot,
                x_plot,
                lw=lw_ref,
                ls="--",
                color=ARM_COLORS[short_name],
                alpha=0.45,
            )


def plot_galactic_map(
    df_tracers: pd.DataFrame,
    results_df: pd.DataFrame,
    output_dir: str,
    bar_semi_major: float = BAR_SEMI_MAJOR_KPC,
    bar_semi_minor: float = BAR_SEMI_MINOR_KPC,
    bar_angle_deg: float = BAR_ANGLE_DEG,
    phi_min: float = ARM_PHI_MIN_LIMITED,
    phi_max: float = ARM_PHI_MAX_LIMITED,
    r_outer: float = ARM_R_OUTER_LIMITED_KPC,
) -> str:
    """Galactic plane (limited view): fitted arms + tracers + bar.

    Coordinate convention (GC at origin):
      X_gc = R * cos(phi)  — Sun direction; Sun at (Y=0, X=R0)
      Y_gc = R * sin(phi)  — Galactic rotation direction
    Plot axes: Y_gc on x-axis, X_gc on y-axis.

    Args:
        df_tracers: DataFrame with [R, phi]. Kinematic tracers (mask_kin applied).
        results_df: DataFrame with [arm, a0, pitch_deg]. Fitted arm parameters.
        output_dir: Directory where the PNG is saved.
        bar_semi_major: Bar ellipse semi-major axis (kpc).
        bar_semi_minor: Bar ellipse semi-minor axis (kpc).
        bar_angle_deg: Bar inclination from Sun-GC direction (degrees).
        phi_min: Min phi for arm curves (radians).
        phi_max: Max phi for arm curves (radians).
        r_outer: Outer R cutoff for arm curves (kpc).

    Returns:
        Path to the saved PNG.
    """
    r = df_tracers["R"].values
    phi = df_tracers["phi"].values
    x_t = r * np.cos(phi)
    y_t = r * np.sin(phi)

    phi_range = np.linspace(phi_min, phi_max, 800)

    fig, ax = plt.subplots(figsize=(9, 12))

    # ── Assign and scatter tracers ────────────────────────────────────────────
    assigned = np.full(len(df_tracers), -1, dtype=int)
    fit_list = list(results_df.itertuples(index=False))

    for idx, row in enumerate(fit_list):
        mask = _proximity_mask_r(r, phi, float(row.a0), float(row.pitch_deg))
        assigned[mask & (assigned == -1)] = idx

    unassigned_mask = assigned == -1
    ax.scatter(
        y_t[unassigned_mask],
        x_t[unassigned_mask],
        s=0.5,
        alpha=0.08,
        color="lightgray",
        rasterized=True,
        label="Unassigned",
    )
    for idx, row in enumerate(fit_list):
        arm_mask = assigned == idx
        ax.scatter(
            y_t[arm_mask],
            x_t[arm_mask],
            s=1.5,
            alpha=0.85,
            color=ARM_COLORS.get(row.arm, "k"),
            rasterized=True,
        )

    # ── Bar ───────────────────────────────────────────────────────────────────
    _plot_bar(ax, bar_semi_major, bar_semi_minor, bar_angle_deg)

    # ── Arm curves ────────────────────────────────────────────────────────────
    _draw_arm_curves(
        ax,
        results_df,
        phi_range,
        r_inner=ARM_R_INNER_KPC,
        r_outer=r_outer,
        bar_semi_major=bar_semi_major,
        bar_semi_minor=bar_semi_minor,
        bar_angle_deg=bar_angle_deg,
        draw_reference=True,
    )

    # ── Sun and GC markers ────────────────────────────────────────────────────
    ax.scatter([0], [R0_KPC], color="gold", s=200, zorder=6, marker="*", label="Sun")
    ax.scatter([0], [0], color="k", s=80, zorder=6, marker="+", label="GC")
    ax.axhline(np.nan, ls="--", color="gray", lw=1.2, label="Reference (dashed)")

    ax.set_xlim(-10, 10)
    ax.set_ylim(0, 20)
    ax.set_aspect("equal")
    ax.set_xlabel("Y (kpc)")
    ax.set_ylabel("X (kpc)")
    ax.set_title("Galactic Plane: Fitted arms (solid) vs Reference (dashed)")
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(True, alpha=0.2)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig4_galactic_map.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


def plot_galactic_map_full(
    results_df: pd.DataFrame,
    output_dir: str,
    bar_semi_major: float = BAR_SEMI_MAJOR_KPC,
    bar_semi_minor: float = BAR_SEMI_MINOR_KPC,
    bar_angle_deg: float = BAR_ANGLE_DEG,
    phi_min: float = ARM_PHI_MIN_FULL,
    phi_max: float = ARM_PHI_MAX_FULL,
    r_outer: float = ARM_R_OUTER_FULL_KPC,
) -> str:
    """Full Galaxy view: fitted arm spirals + bar + Sun, no tracers.

    Shows all five arms extending across the full Galaxy extent with the
    central bar and Sun position. Arms are clipped where they intersect the
    bar and truncated at r_outer to avoid runaway wrapping.

    Coordinate convention: Y_gc on x-axis, X_gc on y-axis. Range ±25 kpc.

    Args:
        results_df: DataFrame with [arm, a0, pitch_deg]. Fitted arm parameters.
        output_dir: Directory where the PNG is saved.
        bar_semi_major: Bar ellipse semi-major axis (kpc).
        bar_semi_minor: Bar ellipse semi-minor axis (kpc).
        bar_angle_deg: Bar inclination from Sun-GC direction (degrees).
        phi_min: Min phi for arm curves (radians). Controls outer arm extent.
        phi_max: Max phi for arm curves (radians). Controls inner arm extent.
        r_outer: Outer R cutoff for arm curves (kpc).

    Returns:
        Path to the saved PNG.
    """
    phi_range = np.linspace(phi_min, phi_max, 2000)

    fig, ax = plt.subplots(figsize=(10, 10))

    # ── Bar ───────────────────────────────────────────────────────────────────
    _plot_bar(ax, bar_semi_major, bar_semi_minor, bar_angle_deg)

    # ── Arm curves (fitted solid; reference dashed for missing arms) ──────────
    # draw_reference=True so all 5 arms appear even when some weren't fitted
    _draw_arm_curves(
        ax,
        results_df,
        phi_range,
        r_inner=ARM_R_INNER_KPC,
        r_outer=r_outer,
        bar_semi_major=bar_semi_major,
        bar_semi_minor=bar_semi_minor,
        bar_angle_deg=bar_angle_deg,
        draw_reference=True,
        lw_fitted=2.0,
        lw_ref=1.5,
    )

    # ── Sun and GC markers ────────────────────────────────────────────────────
    ax.scatter([0], [R0_KPC], color="gold", s=300, zorder=6, marker="*", label="Sun")
    ax.scatter([0], [0], color="k", s=80, zorder=6, marker="+")

    # ── Galactic quadrant labels ──────────────────────────────────────────────
    # Convention: Q1 lower-right, Q2 upper-right, Q3 upper-left, Q4 lower-left
    # (plot x-axis = Y_gc, y-axis = X_gc; Sun at Y=0, X=R0)
    offset = 23
    ax.text(offset, -offset, "Q1", fontsize=11, ha="right", va="bottom", color="gray")
    ax.text(offset, offset, "Q2", fontsize=11, ha="right", va="top", color="gray")
    ax.text(-offset, offset, "Q3", fontsize=11, ha="left", va="top", color="gray")
    ax.text(-offset, -offset, "Q4", fontsize=11, ha="left", va="bottom", color="gray")
    ax.axhline(np.nan, ls="--", color="gray", lw=1.2, label="Reference (dashed)")

    ax.set_xlim(-25, 25)
    ax.set_ylim(-25, 25)
    ax.set_aspect("equal")
    ax.set_xlabel("Y, kpc")
    ax.set_ylabel("X, kpc")
    ax.set_title("Milky Way Spiral Structure (full Galaxy view)")
    ax.legend(fontsize=8, loc="lower left")
    ax.grid(True, alpha=0.15)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig4_full_galaxy.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


# ─── Figure 5: Arm fits in (phi, ln_R) with fitted lines ─────────────────────


def plot_fits_phi_lnr(
    df_tracers: pd.DataFrame,
    results_df: pd.DataFrame,
    output_dir: str,
) -> str:
    """Tracer scatter in (phi, ln_R) with fitted arm lines overlaid.

    Args:
        df_tracers: DataFrame with columns [phi, R].
        results_df: DataFrame with [arm, a0, pitch_deg].
        output_dir: Directory where the PNG is saved.

    Returns:
        Path to the saved PNG.
    """
    phi = df_tracers["phi"].values
    ln_r = np.log(df_tracers["R"].values)
    phi_range = np.linspace(phi.min(), phi.max(), 500)

    fig, ax = plt.subplots(figsize=(11, 6))
    ax.scatter(phi, ln_r, s=0.6, alpha=0.85, color="gray", rasterized=True)

    for _, row in results_df.iterrows():
        short_name = row["arm"]
        full_name = _full_name(short_name)
        tan_i = np.tan(np.radians(float(row["pitch_deg"])))
        ln_r_line = tan_i * phi_range + np.log(float(row["a0"]))
        label = (
            f"{full_name.split('-')[0]}"
            f"  a0={row['a0']:.3f} kpc"
            f"  i={row['pitch_deg']:.2f}°"
        )
        ax.plot(
            phi_range,
            ln_r_line,
            lw=2.2,
            color=ARM_COLORS.get(short_name, "k"),
            label=label,
        )

    # Reference lines (dashed)
    for short_name, full_name in _SHORT_TO_FULL.items():
        ref = REFERENCE[full_name]
        tan_i = np.tan(np.radians(ref["i_deg"]))
        ln_r_ref = tan_i * phi_range + np.log(ref["a0"])
        ax.plot(
            phi_range,
            ln_r_ref,
            lw=1.2,
            ls="--",
            color=ARM_COLORS[short_name],
            alpha=0.5,
        )

    ax.axhline(np.nan, ls="--", color="gray", lw=1.2, label="Reference (dashed)")
    ax.set_xlabel("φ (radians)")
    ax.set_ylabel("ln(R)")
    ax.set_title("OLS Fitted Arms vs Reference in (φ, ln R) Space")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, alpha=0.2)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig5_fits_phi_lnr.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


# ─── Convenience wrapper ──────────────────────────────────────────────────────


def save_all_debug_plots(
    df_tracers: pd.DataFrame,
    df_physical_assigned: pd.DataFrame,
    results_df: pd.DataFrame,
    output_dir: str,
) -> None:
    """Generate and save all debug figures.

    Args:
        df_tracers: Full kinematic tracer set with [phi, R] columns.
        df_physical_assigned: Extrema physical points with [phi, ln_R, arm].
        results_df: Fitted spiral parameters with [arm, a0, a0_err, pitch_deg, pitch_err_deg].
        output_dir: Root output directory; plots saved directly here.
    """
    os.makedirs(output_dir, exist_ok=True)
    print("Saving debug plots...")
    plot_centroid_scatter(df_tracers, output_dir)
    plot_clustering(df_physical_assigned, output_dir)
    plot_arm_comparison(results_df, output_dir)
    plot_galactic_map(df_tracers, results_df, output_dir)
    plot_galactic_map_full(results_df, output_dir)
    plot_fits_phi_lnr(df_tracers, results_df, output_dir)
    print(f"  All plots saved to: {output_dir}")
