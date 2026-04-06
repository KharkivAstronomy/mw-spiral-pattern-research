"""extrema.py — Per-theta Vr extrema detection using Savitzky-Golay smoothing.

Ported from research/dev/Spiral/main.py:40-199.
"""

import os
import glob

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter, find_peaks

from config import (
    DM11_THRESHOLD,
    R_RANGE,
    VR_RANGE,
    THETA_STEP_DEG,
    MIN_POINTS_PER_SLICE,
    SAVGOL_WINDOW,
    SAVGOL_ORDER,
    PROMINENCE_FACTOR,
    MIN_PEAK_DISTANCE,
    MAX_EXTREMA_PER_SLICE,
    MIN_R_SEP,
    R_TOLERANCE,
)


def savgol_extrema(
    R: np.ndarray,
    Vr: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Apply Savitzky-Golay filter and detect Vr extrema.

    Args:
        R: Sorted galactocentric radii (kpc).
        Vr: Radial velocities at each R (km/s).

    Returns:
        Tuple: (Vr_smooth, R_extrema) — smoothed velocities and extrema positions.
    """
    min_prominence = PROMINENCE_FACTOR * np.std(Vr)

    Vr_smooth = savgol_filter(Vr, window_length=SAVGOL_WINDOW, polyorder=SAVGOL_ORDER)

    peaks, _ = find_peaks(Vr_smooth, prominence=min_prominence, distance=MIN_PEAK_DISTANCE)
    troughs, _ = find_peaks(-Vr_smooth, prominence=min_prominence, distance=MIN_PEAK_DISTANCE)

    critical = np.sort(np.concatenate([peaks, troughs]))
    critical_R = R[critical]

    # enforce minimum separation between adjacent extrema
    if len(critical_R) > 1:
        filtered = [critical_R[0]]
        for r in critical_R[1:]:
            if r - filtered[-1] >= MIN_R_SEP:
                filtered.append(r)
        critical_R = np.array(filtered)

    if len(critical_R) > MAX_EXTREMA_PER_SLICE:
        critical_R = critical_R[:MAX_EXTREMA_PER_SLICE]

    return Vr_smooth, critical_R


def _create_gif(folder: str) -> str:
    """Create animation GIF from per-theta PNG files."""
    import imageio
    images = sorted(glob.glob(os.path.join(folder, "Theta_*.png")))
    gif_path = os.path.join(folder, "Theta_animation.gif")
    with imageio.get_writer(gif_path, mode="I", duration=0.2) as writer:
        for img in images:
            writer.append_data(imageio.imread(img))
    return gif_path


def process_extrema(
    df: pd.DataFrame,
    save_plots: bool = False,
    output_dir: str = "data/extrema",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run per-theta Vr extrema detection.

    For each 1-degree theta slice:
    1. Smooth Vr(R) with Savitzky-Golay filter.
    2. Detect peaks and troughs (extrema).
    3. Collect kinematically-filtered (|M11/eM11| < threshold) points near each extremum.

    Args:
        df: Input DataFrame with columns [R, Theta, Vr, M11, eM11].
        save_plots: Whether to save per-theta PNG plots and a GIF.
        output_dir: Directory for output files (used when save_plots=True).

    Returns:
        Tuple: (df_extrema, df_physical)
            df_extrema — all extrema positions (smoothed Vr).
            df_physical — kinematically-selected points near each extremum.
        Both have columns: [Theta, R, ln_R, Vr].
    """
    import shutil

    if save_plots:
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
        os.makedirs(output_dir, exist_ok=True)

    r_min, r_max = R_RANGE
    vr_min, vr_max = VR_RANGE
    half_width = THETA_STEP_DEG / 2.0

    # kinematic filter mask (applied to the full df for physical points)
    mask_kin = (df["eM11"] > 0) & (np.abs(df["M11"] / df["eM11"]) < DM11_THRESHOLD)
    df_kin = df[mask_kin]

    extrema_points = []
    physical_points = []

    for theta0 in np.arange(0, 360, THETA_STEP_DEG):

        mask_theta = (
            (df["Theta"] >= theta0 - half_width) &
            (df["Theta"] <= theta0 + half_width)
        )

        df_slice = df[mask_theta]
        # reindex mask to df_kin's index to avoid alignment warnings
        df_slice_kin = df_kin[mask_theta.reindex(df_kin.index, fill_value=False)]

        if len(df_slice) < MIN_POINTS_PER_SLICE:
            continue

        df_slice = df_slice.sort_values("R")
        R_arr = df_slice["R"].values
        Vr_arr = df_slice["Vr"].values

        Vr_smooth, critical_R = savgol_extrema(R_arr, Vr_arr)

        for r_peak in critical_R:
            Vr_peak = float(np.interp(r_peak, R_arr, Vr_smooth))
            extrema_points.append([theta0, r_peak, np.log(r_peak), Vr_peak])

        for r_peak in critical_R:
            nearby = df_slice_kin[np.abs(df_slice_kin["R"] - r_peak) <= R_TOLERANCE]
            for _, row in nearby.iterrows():
                physical_points.append([theta0, row["R"], np.log(row["R"]), row["Vr"]])

        if save_plots:
            plt.figure(figsize=(10, 5))
            plt.scatter(R_arr, Vr_arr, s=10, alpha=0.4)
            plt.plot(R_arr, Vr_smooth, color="black")
            plt.scatter(df_slice_kin["R"], df_slice_kin["Vr"], color="red", s=20)
            plt.scatter(
                critical_R,
                np.interp(critical_R, R_arr, Vr_smooth),
                color="green",
                s=50,
            )
            plt.xlim(r_min, r_max)
            plt.ylim(vr_min, vr_max)
            plt.grid(True)
            plt.title(f"Theta = {theta0}")
            plt.savefig(os.path.join(output_dir, f"Theta_{theta0:.0f}.png"))
            plt.close()

    if save_plots and extrema_points:
        _create_gif(output_dir)

    col_names = ["Theta", "R", "ln_R", "Vr"]
    df_extrema = pd.DataFrame(extrema_points, columns=col_names)
    df_physical = pd.DataFrame(physical_points, columns=col_names)

    if save_plots:
        df_extrema.to_csv(os.path.join(output_dir, "extrema_points.csv"), index=False)
        df_physical.to_csv(os.path.join(output_dir, "physical_points.csv"), index=False)

    return df_extrema, df_physical
