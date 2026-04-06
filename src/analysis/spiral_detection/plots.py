"""plots.py — Debug visualisations for the spiral detection pipeline.

Four figures:
  1. Centroid scatter: all kinematic tracers in (phi, ln_R).
  2. Clustering results: physical extrema points coloured by arm assignment.
  3. Parameter comparison: fitted a0 / pitch vs Denyshchenko et al. 2023.
  4. Galactic plane map: fitted arm spirals vs reference, with tracer overlay.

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

from config import ARM_SEEDS

# ─── Constants ────────────────────────────────────────────────────────────────

R0_KPC = 8.15  # Solar galactocentric radius (kpc)

# Map short ARM_SEEDS keys → full paper arm names (order matches ARM_SEEDS)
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
_FULL_COLORS = {
    full: ARM_COLORS[short] for short, full in _SHORT_TO_FULL.items()
}


# ─── Helper ───────────────────────────────────────────────────────────────────


def _full_name(arm_key: str) -> str:
    """Return full arm name for a short ARM_SEEDS key."""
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
    ax.scatter(phi, ln_r, s=0.6, alpha=0.25, color="steelblue", rasterized=True)

    for short_name, (a0_seed, i_seed) in ARM_SEEDS.items():
        tan_i = np.tan(np.radians(i_seed))
        ln_r_line = tan_i * phi_range + np.log(a0_seed)
        ax.plot(
            phi_range,
            ln_r_line,
            lw=1.8,
            color=ARM_COLORS[short_name],
            label=f"{_full_name(short_name)}  a0={a0_seed} kpc",
        )

    ax.set_xlabel("φ (radians)")
    ax.set_ylabel("ln(R)")
    ax.set_title(
        f"Kinematic tracers in (φ, ln R) — {len(df_tracers):,} points\n"
        "Seed arm lines: i = −13° (initial proximity prior)"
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
        noise["phi"], noise["ln_R"],
        s=3, alpha=0.3, color="lightgray", rasterized=True, label="noise",
    )
    for short_name in ARM_SEEDS:
        sub = df_physical_assigned[df_physical_assigned["arm"] == short_name]
        if len(sub) == 0:
            continue
        ax1.scatter(
            sub["phi"], sub["ln_R"],
            s=5, alpha=0.6, color=ARM_COLORS[short_name], rasterized=True,
            label=f"{_full_name(short_name)} ({len(sub)})",
        )

    # Overlay seed lines
    for short_name, (a0_seed, i_seed) in ARM_SEEDS.items():
        tan_i = np.tan(np.radians(i_seed))
        ax1.plot(
            phi_range,
            tan_i * phi_range + np.log(a0_seed),
            lw=1.5, ls="--", color=ARM_COLORS[short_name], alpha=0.5,
        )

    ax1.set_xlabel("φ (radians)")
    ax1.set_ylabel("ln(R)")
    ax1.set_title("Extrema points — clustering by seed proximity")
    ax1.legend(fontsize=7, loc="upper right")
    ax1.grid(True, alpha=0.2)

    # Right: per-arm point counts bar chart
    arm_counts = (
        df_physical_assigned[df_physical_assigned["arm"] != "noise"]
        .groupby("arm")
        .size()
        .reindex(list(ARM_SEEDS.keys()), fill_value=0)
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
            'arm' values are short ARM_SEEDS keys (I, II, Local, III, IV).
        output_dir: Directory where the PNG is saved.

    Returns:
        Path to the saved PNG.
    """
    arm_order = list(ARM_SEEDS.keys())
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
    ax1.bar(x - width / 2, a0_fit, width, yerr=a0_err, color=colors, alpha=0.7,
            label="Fitted", capsize=4)
    ax1.bar(x + width / 2, a0_ref, width, color=colors, alpha=0.35,
            label="Reference", hatch="//")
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
            ax1.text(xi - width / 2, vf + 0.05, f"{pct:.1f}%", ha="center",
                     fontsize=7, color="black")

    # ── pitch angle comparison ──
    ax2.bar(x - width / 2, i_fit, width, yerr=i_err, color=colors, alpha=0.7,
            label="Fitted", capsize=4)
    ax2.bar(x + width / 2, i_ref, width, color=colors, alpha=0.35,
            label="Reference", hatch="//")
    ax2.set_xticks(x)
    ax2.set_xticklabels([n.split("-")[0] for n in full_names], rotation=20, ha="right")
    ax2.set_ylabel("Pitch angle i (degrees)")
    ax2.set_title("Pitch angle i: fitted vs reference")
    ax2.legend(fontsize=9)
    ax2.grid(True, axis="y", alpha=0.3)

    for xi, (vf, vr) in enumerate(zip(i_fit, i_ref)):
        if not np.isnan(vf):
            pct = 100.0 * abs(vf - vr) / abs(vr)
            ax2.text(xi - width / 2, min(vf, vr) - 0.3, f"{pct:.1f}%", ha="center",
                     fontsize=7, color="black")

    fig.suptitle("Fitted vs Reference — Denyshchenko et al. 2023", fontsize=13)
    fig.tight_layout()

    path = os.path.join(output_dir, "fig3_comparison.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return path


# ─── Figure 4: Galactic plane map ────────────────────────────────────────────


def _proximity_mask_r(
    r: np.ndarray,
    phi: np.ndarray,
    a0: float,
    pitch_deg: float,
    dr_kpc: float = 0.35,
) -> np.ndarray:
    r_model = a0 * np.exp(np.tan(np.radians(pitch_deg)) * phi)
    return np.abs(r - r_model) < dr_kpc


def plot_galactic_map(
    df_tracers: pd.DataFrame,
    results_df: pd.DataFrame,
    output_dir: str,
) -> str:
    """Galactic plane: fitted arm spirals (solid) vs reference (dashed).

    Coordinate convention (GC at origin):
      X = R * cos(phi)  — toward GC from Sun; Sun at (0, R0)
      Y = R * sin(phi)  — direction of Galactic rotation

    Axes follow the pitch_scan/run.py convention: Y on x-axis, X on y-axis.

    Args:
        df_tracers: DataFrame with columns [R, phi]. Kinematic tracers.
        results_df: DataFrame with [arm, a0, pitch_deg]. Fitted arm parameters.
        output_dir: Directory where the PNG is saved.

    Returns:
        Path to the saved PNG.
    """
    r = df_tracers["R"].values
    phi = df_tracers["phi"].values
    x_t = r * np.cos(phi)
    y_t = r * np.sin(phi)

    phi_range = np.linspace(-1.5, 1.5, 600)

    fig, ax = plt.subplots(figsize=(10, 10))

    # Assign each tracer to its nearest fitted arm
    assigned = np.full(len(df_tracers), -1, dtype=int)
    fit_list = []
    for _, row in results_df.iterrows():
        fit_list.append(row)

    for idx, row in enumerate(fit_list):
        mask = _proximity_mask_r(r, phi, float(row["a0"]), float(row["pitch_deg"]))
        unassigned = assigned == -1
        assigned[mask & unassigned] = idx

    # Unassigned tracers
    unassigned_mask = assigned == -1
    ax.scatter(
        y_t[unassigned_mask], x_t[unassigned_mask],
        s=0.5, alpha=0.08, color="lightgray", rasterized=True, label="Unassigned",
    )

    # Arm-assigned tracers
    for idx, row in enumerate(fit_list):
        short_name = row["arm"]
        arm_mask = assigned == idx
        ax.scatter(
            y_t[arm_mask], x_t[arm_mask],
            s=1.5, alpha=0.35, color=ARM_COLORS.get(short_name, "k"), rasterized=True,
        )

    # Fitted arm spirals (solid)
    for _, row in results_df.iterrows():
        short_name = row["arm"]
        full_name = _full_name(short_name)
        tan_i = np.tan(np.radians(float(row["pitch_deg"])))
        r_arm = float(row["a0"]) * np.exp(tan_i * phi_range)
        x_arm = r_arm * np.cos(phi_range)
        y_arm = r_arm * np.sin(phi_range)
        mask = (r_arm >= 4.0) & (r_arm <= 13.5)
        label = f"{full_name.split('-')[0]}  i={row['pitch_deg']:.2f}°"
        ax.plot(
            y_arm[mask], x_arm[mask],
            lw=2.5, color=ARM_COLORS.get(short_name, "k"), label=label,
        )

    # Reference arm spirals (dashed)
    for short_name, full_name in _SHORT_TO_FULL.items():
        ref = REFERENCE[full_name]
        tan_i = np.tan(np.radians(ref["i_deg"]))
        r_arm = ref["a0"] * np.exp(tan_i * phi_range)
        x_arm = r_arm * np.cos(phi_range)
        y_arm = r_arm * np.sin(phi_range)
        mask = (r_arm >= 4.0) & (r_arm <= 13.5)
        ax.plot(
            y_arm[mask], x_arm[mask],
            lw=1.2, ls="--", color=ARM_COLORS[short_name], alpha=0.45,
        )

    # Sun and GC markers
    ax.scatter([0], [R0_KPC], color="gold", s=200, zorder=6, marker="*", label="Sun")
    ax.scatter([0], [0], color="k", s=80, zorder=6, marker="+", label="GC")
    ax.axhline(np.nan, ls="--", color="gray", lw=1.2, label="Reference (dashed)")

    ax.set_xlim(-13, 13)
    ax.set_ylim(0, 15)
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
    ax.scatter(phi, ln_r, s=0.6, alpha=0.2, color="gray", rasterized=True)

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
        ax.plot(phi_range, ln_r_line, lw=2.2, color=ARM_COLORS.get(short_name, "k"),
                label=label)

    # Reference lines (dashed)
    for short_name, full_name in _SHORT_TO_FULL.items():
        ref = REFERENCE[full_name]
        tan_i = np.tan(np.radians(ref["i_deg"]))
        ln_r_ref = tan_i * phi_range + np.log(ref["a0"])
        ax.plot(phi_range, ln_r_ref, lw=1.2, ls="--",
                color=ARM_COLORS[short_name], alpha=0.5)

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
    """Generate and save all 5 debug figures.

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
    plot_fits_phi_lnr(df_tracers, results_df, output_dir)
    print(f"  All plots saved to: {output_dir}")
