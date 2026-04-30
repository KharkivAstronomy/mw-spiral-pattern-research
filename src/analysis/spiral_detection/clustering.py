"""clustering.py — Arm assignment and per-cluster OLS fitting.

Merged from research/dev/Spiral/main.py:claster() and claster5.py.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from config import ARM_INIT_SEEDS, ARM_PROXIMITY_KPC


def distance_to_line(
    phi: float,
    ln_r: float,
    k: float,
    b: float,
) -> float:
    """Perpendicular distance from a point to a log-spiral line in (phi, ln_R) space.

    Line equation: k*x - y + b = 0

    Args:
        phi: Position angle (radians).
        ln_r: log galactocentric radius.
        k: Slope (tan of pitch angle).
        b: Intercept (ln of scale radius a0).

    Returns:
        Perpendicular distance (non-negative).
    """
    return abs(k * phi - ln_r + b) / np.sqrt(k * k + 1.0)


def assign_arms(
    df: pd.DataFrame,
    arm_seeds: dict = ARM_INIT_SEEDS,
    proximity_kpc: float = ARM_PROXIMITY_KPC,
) -> pd.DataFrame:
    """Assign each point to its nearest reference arm within proximity_kpc.

    Adds 'arm' column to returned DataFrame; unassigned points get 'noise'.

    Args:
        df: DataFrame with columns [phi, R, ln_R] (phi in radians).
        arm_seeds: Dict mapping arm name to (a0_kpc, i_deg).
        proximity_kpc: Maximum allowed physical distance from arm line (kpc).

    Returns:
        Copy of df with added 'arm' column.
    """
    df = df.copy()

    if "phi" not in df.columns:
        df["phi"] = np.deg2rad(180.0 - df["Theta"])
    if "ln_R" not in df.columns:
        df["ln_R"] = np.log(df["R"])

    # precompute line parameters for each arm
    arm_lines = {
        name: (np.tan(np.radians(i_deg)), np.log(a0))
        for name, (a0, i_deg) in arm_seeds.items()
    }

    assignments = []
    for _, row in df.iterrows():
        phi_val = row["phi"]
        ln_r_val = row["ln_R"]
        r_val = row["R"]

        best_arm = "noise"
        best_dist = np.inf

        for name, (k, b) in arm_lines.items():
            d = distance_to_line(phi_val, ln_r_val, k, b)
            # convert proximity_kpc to ln_R units at this R
            threshold = (proximity_kpc / r_val) / np.sqrt(k * k + 1.0)
            if d <= threshold and d < best_dist:
                best_dist = d
                best_arm = name

        assignments.append(best_arm)

    df["arm"] = assignments
    return df


def fit_clustered_arms(df: pd.DataFrame) -> dict[str, tuple[float, float]]:
    """OLS fit of ln(R) = k*phi + b per arm cluster.

    Args:
        df: DataFrame with columns [phi, ln_R, arm] (phi in radians).

    Returns:
        ``{arm: (a0_kpc, i_deg)}`` — same layout as ``ARM_INIT_SEEDS`` / ``ARM_SEEDS_REFERENCE``.
    """
    out: dict[str, tuple[float, float]] = {}

    for arm_name in df["arm"].unique():
        if arm_name == "noise":
            continue

        sub = df[df["arm"] == arm_name]
        if len(sub) < 5:
            continue

        X = sub["phi"].values.reshape(-1, 1)
        y = sub["ln_R"].values

        reg = LinearRegression().fit(X, y)
        k_fit = float(reg.coef_[0])
        b_fit = float(reg.intercept_)

        out[str(arm_name)] = (
            float(np.exp(b_fit)),
            float(np.degrees(np.arctan(k_fit))),
        )

    return out
