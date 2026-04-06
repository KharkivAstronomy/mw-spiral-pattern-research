"""pipeline.py — Orchestration: load → extrema → cluster → fit.

Usage:
    .venv/bin/python3 src/analysis/spiral_detection/pipeline.py
"""

import os
import sys

import numpy as np
import pandas as pd

# allow running as script from project root
sys.path.insert(0, os.path.dirname(__file__))

from config import (
    R_RANGE,
    VR_RANGE,
    DM11_THRESHOLD,
    ARM_SEEDS,
    MINIMAL_COUNT_TRACERS,
    DISTANCE_TRACERS_MAX,
    THETA_TRACERS_WIDTH,
)
from extrema import process_extrema
from clustering import assign_arms, fit_clustered_arms
from fitting import fit_all_arms
from plots import save_all_debug_plots

# default data path (relative to project root)
DEFAULT_CSV = (
    "research/dev/Spiral/data/raw/res_ind_R0.5_2order_gaiadr3_Mabs_4_R8.15.csv"
)


def load_data(csv_path: str) -> pd.DataFrame:
    """Load and apply basic range filters.

    Args:
        csv_path: Path to the input CSV file.

    Returns:
        Filtered DataFrame with columns [R, Theta, Vr, M11, eM11, ...].
    """
    df = pd.read_csv(
        csv_path, usecols=["R", "Theta", "Vr", "M11", "eM11", "Count", "X", "Y"]
    )
    r_min, r_max = R_RANGE
    vr_min, vr_max = VR_RANGE
    df = df[(df["R"] >= r_min) & (df["R"] <= r_max)]
    df = df[(df["Vr"] >= vr_min) & (df["Vr"] <= vr_max)]
    return df.reset_index(drop=True)


def run(
    csv_path: str = DEFAULT_CSV,
    output_dir: str = "data/spiral_detection",
    save_plots: bool = True,
) -> pd.DataFrame:
    """Full spiral detection pipeline.

    Steps:
    1. Load and filter input data.
    2. Detect per-theta Vr extrema (extrema.process_extrema).
    3. Assign extrema to arms (clustering.assign_arms).
    4. Fit log-spiral parameters with sigma-clipping OLS (fitting.fit_all_arms).

    Args:
        csv_path: Path to input stellar kinematics CSV.
        output_dir: Directory for output files.
        save_plots: Whether to generate plots.

    Returns:
        DataFrame with fitted spiral parameters per arm.
    """
    print(f"Loading data from: {csv_path}")
    df = load_data(csv_path)
    print(f"  {len(df)} rows after range filters")

    print("Detecting extrema...")
    extrema_out = os.path.join(output_dir, "extrema")
    _, df_physical = process_extrema(df, save_plots=save_plots, output_dir=extrema_out)
    # df_extrema is not used anywhere below

    print("Assigning arms (clustering)...")
    df_physical_assigned = assign_arms(df_physical)
    cluster_params = fit_clustered_arms(df_physical_assigned)
    print("  Cluster OLS results:")
    print(cluster_params.to_string(index=False))

    # update ARM_SEEDS with cluster results for full fitting
    arm_seeds_updated = ARM_SEEDS.copy()
    for _, row in cluster_params.iterrows():
        arm_seeds_updated[row["RESFILE"]] = (row["R1"], row["i_deg"])

    print("Fitting arms with sigma-clipping OLS (full tracer set)...")
    # prepare phi and R from the kinematically-filtered full dataset
    mask_kin = (
        (df["eM11"] > 0)
        & (np.abs(df["M11"] / df["eM11"]) < DM11_THRESHOLD)
        # & (df["Count"] > MINIMAL_COUNT_TRACERS)
        & (df["X"] ** 2 + df["Y"] ** 2 < DISTANCE_TRACERS_MAX**2)
        & ((df["Theta"] - 180).abs() < THETA_TRACERS_WIDTH)
    )
    df_tracers = df[mask_kin].copy()
    df_tracers["phi"] = np.deg2rad(180.0 - df_tracers["Theta"])

    phi = df_tracers["phi"].values
    r = df_tracers["R"].values

    arm_results = fit_all_arms(phi, r, arm_seeds=arm_seeds_updated)

    results_df = pd.DataFrame(arm_results)
    print("\nFitted spiral parameters:")
    print(
        results_df[
            ["arm", "a0", "a0_err", "pitch_deg", "pitch_err_deg", "n_tracers"]
        ].to_string(index=False)
    )

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        out_path = os.path.join(output_dir, "spiral_parameters_all.csv")
        results_df.to_csv(out_path, index=False)
        print(f"\nResults saved to: {out_path}")

    if save_plots and output_dir:
        plots_dir = os.path.join(output_dir, "plots")
        save_all_debug_plots(df_tracers, df_physical_assigned, results_df, plots_dir)

    return results_df


if __name__ == "__main__":
    run()
