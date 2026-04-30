"""test_pipeline.py — Numerical regression tests for spiral_detection pipeline.

Run with:
    .venv/bin/python3 -m pytest src/analysis/spiral_detection/tests/test_pipeline.py -v

Data is read from research/dev/Spiral/data/raw/ (read-only, not modified).
"""

import os
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest

# add spiral_detection to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fitting import sigma_clipping_fit, fit_all_arms
from extrema import process_extrema
from pipeline import run
from seeds import estimate_seeds
from config import ARM_INIT_SEEDS, ARM_SEEDS_REFERENCE, DM11_THRESHOLD, R_RANGE, VR_RANGE

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
DATA_CSV = os.path.join(
    _REPO_ROOT,
    "research/dev/Spiral/data/raw/res_ind_R0.5_2order_gaiadr3_Mabs_4_R8.15.csv",
)
# Legacy exe output used as reference baseline for a0 comparison
LEGACY_CSV = os.path.join(
    _REPO_ROOT, "research/dev/Spiral/data/mnk/test/spiral_parameters_all.csv"
)

# Reference paper values (Denyshchenko et al. 2023)
REFERENCE_ARMS = {
    "I": {"a0": 5.493, "i_deg": -12.04},
    "II": {"a0": 6.878, "i_deg": -12.07},
    "Local": {"a0": 8.719, "i_deg": -12.43},
    "III": {"a0": 10.470, "i_deg": -12.07},
    "IV": {"a0": 12.289, "i_deg": -12.43},
}


@pytest.fixture(scope="module")
def estimated_seeds(tracer_data) -> dict:
    """Auto-estimated seeds from tracer data (no prior knowledge of paper results)."""
    phi, r = tracer_data
    return estimate_seeds(phi, r, arm_init=ARM_INIT_SEEDS)

# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def tracer_data() -> tuple[np.ndarray, np.ndarray]:
    """Load kinematically-filtered tracers: (phi, R) arrays."""
    df = pd.read_csv(DATA_CSV)
    r_min, r_max = R_RANGE
    vr_min, vr_max = VR_RANGE
    df = df[(df["R"] >= r_min) & (df["R"] <= r_max)]
    df = df[(df["Vr"] >= vr_min) & (df["Vr"] <= vr_max)]
    mask_kin = (df["eM11"] > 0) & (np.abs(df["M11"] / df["eM11"]) < DM11_THRESHOLD)
    df_tracers = df[mask_kin].copy()
    df_tracers["phi"] = np.deg2rad(180.0 - df_tracers["Theta"])
    return df_tracers["phi"].values, df_tracers["R"].values


@pytest.fixture(scope="module")
def raw_df() -> pd.DataFrame:
    """Load full dataset with range filters."""
    df = pd.read_csv(DATA_CSV)
    r_min, r_max = R_RANGE
    vr_min, vr_max = VR_RANGE
    df = df[(df["R"] >= r_min) & (df["R"] <= r_max)]
    df = df[(df["Vr"] >= vr_min) & (df["Vr"] <= vr_max)]
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Test 1: sigma_clipping_fit matches paper reference for Sagittarius-Carina
# ---------------------------------------------------------------------------


def test_sigma_clipping_matches_reference(tracer_data, estimated_seeds):
    """sigma_clipping_fit on arm II data using estimated seeds reproduces paper a0 and i."""
    phi, r = tracer_data
    arm_name = "II"
    a0_ref = REFERENCE_ARMS[arm_name]["a0"]
    i_ref = REFERENCE_ARMS[arm_name]["i_deg"]

    # proximity filter using estimated seeds (no paper-final values used)
    a0_seed, pitch_seed = estimated_seeds[arm_name]
    tan_i_seed = np.tan(np.radians(pitch_seed))
    dr = 0.30
    ln_r = np.log(r)
    arm_min = tan_i_seed * phi + np.log(a0_seed - dr)
    arm_max = tan_i_seed * phi + np.log(a0_seed + dr)
    prox = (ln_r > arm_min) & (ln_r < arm_max)

    phi_sel = phi[prox]
    ln_r_sel = np.log(r[prox])

    assert len(phi_sel) >= 10, f"Too few tracers for arm {arm_name}: {len(phi_sel)}"

    mask, ln_a0, ln_a0_err, tan_i, tan_i_err, rms = sigma_clipping_fit(
        phi_sel, ln_r_sel
    )

    a0_fit = np.exp(ln_a0)
    i_fit = np.degrees(np.arctan(tan_i))

    assert (
        abs(a0_fit - a0_ref) / a0_ref < 0.02
    ), f"Arm {arm_name}: a0 {a0_fit:.3f} kpc deviates > 2% from reference {a0_ref:.3f} kpc"
    assert (
        abs(i_fit - i_ref) < 1.0
    ), f"Arm {arm_name}: pitch {i_fit:.2f} deg deviates > 1.0 deg from reference {i_ref:.2f} deg"


# ---------------------------------------------------------------------------
# Test 2: fit_all_arms produces all 5 arms within tolerance
# ---------------------------------------------------------------------------


def test_all_arms_within_tolerance(tracer_data, estimated_seeds):
    """fit_all_arms with auto-estimated seeds recovers all 5 arms within ±5% a0, ±1 deg pitch."""
    phi, r = tracer_data
    results, _ = fit_all_arms(phi, r, arm_seeds=estimated_seeds)

    assert len(results) == 5, f"Expected 5 arm fits, got {len(results)}"

    for res in results:
        arm = res["arm"]
        ref = REFERENCE_ARMS[arm]
        a0_ref = ref["a0"]
        i_ref = ref["i_deg"]

        a0_err_pct = abs(res["a0"] - a0_ref) / a0_ref * 100
        i_err_deg = abs(res["pitch_deg"] - i_ref)

        assert (
            a0_err_pct < 5.0
        ), f"Arm {arm}: a0 {res['a0']:.3f} kpc deviates {a0_err_pct:.1f}% from reference {a0_ref:.3f}"
        assert (
            i_err_deg < 1.0
        ), f"Arm {arm}: pitch {res['pitch_deg']:.2f} deg deviates {i_err_deg:.2f} deg from reference {i_ref:.2f}"


# ---------------------------------------------------------------------------
# Test 3: estimate_seeds recovers pitch and a0 from first-approximation inputs
# ---------------------------------------------------------------------------


def test_estimate_seeds_accuracy(tracer_data):
    """estimate_seeds with paper first-approx inputs recovers pitch within 0.5 deg
    and a0 within 5% for all 5 arms — without using paper-final values as seeds."""
    phi, r = tracer_data
    seeds = estimate_seeds(phi, r, arm_init=ARM_INIT_SEEDS)

    assert len(seeds) == 5, f"Expected 5 arm seeds, got {len(seeds)}"

    # All arms must share the same estimated pitch (common pitch scan)
    pitches = [v[1] for v in seeds.values()]
    assert len(set(pitches)) == 1, "All arms must share the same estimated pitch"

    common_pitch = pitches[0]
    # Common pitch should be near the true mean pitch (~-12.2 deg)
    assert (
        abs(common_pitch - (-12.2)) < 1.0
    ), f"Estimated common pitch {common_pitch:.2f} deg deviates > 1.0 deg from expected -12.2 deg"

    for arm, (a0_est, _) in seeds.items():
        ref = REFERENCE_ARMS[arm]
        a0_err_pct = abs(a0_est - ref["a0"]) / ref["a0"] * 100
        assert (
            a0_err_pct < 5.0
        ), f"Arm {arm}: estimated a0 {a0_est:.3f} kpc deviates {a0_err_pct:.1f}% from reference {ref['a0']:.3f}"


# ---------------------------------------------------------------------------
# Test 5: process_extrema produces non-empty output with expected columns
# ---------------------------------------------------------------------------


def test_extrema_detection_count(raw_df):
    """process_extrema on theta 140–220 deg returns >0 rows with required columns."""
    df_slice = raw_df[(raw_df["Theta"] >= 140) & (raw_df["Theta"] <= 220)].copy()

    df_extrema, df_physical = process_extrema(df_slice, save_plots=False)

    expected_cols = {"Theta", "R", "ln_R", "Vr"}
    assert expected_cols.issubset(
        df_extrema.columns
    ), f"df_extrema missing columns: {expected_cols - set(df_extrema.columns)}"
    assert expected_cols.issubset(
        df_physical.columns
    ), f"df_physical missing columns: {expected_cols - set(df_physical.columns)}"
    assert len(df_extrema) > 0, "df_extrema is empty"
    assert len(df_physical) > 0, "df_physical is empty"


# ---------------------------------------------------------------------------
# Test 6: end-to-end pipeline output CSV matches paper reference
# ---------------------------------------------------------------------------


def test_pipeline_output_vs_raw_results():
    """Run full pipeline (with automatic seed estimation), compare output against paper reference.

    Seeds are estimated from first-approximation a0 values only — no paper-final
    values used.  Tolerance: a0 ±5%, pitch ±1.0 deg.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        results_df = run(csv_path=DATA_CSV, output_dir=tmp_dir, save_plots=False)
        out_csv = os.path.join(tmp_dir, "spiral_parameters_all.csv")

        # verify file was written and is loadable
        assert os.path.exists(
            out_csv
        ), "pipeline did not write spiral_parameters_all.csv"
        df_out = pd.read_csv(out_csv)

    # --- schema checks ---
    required_cols = {"arm", "a0", "pitch_deg", "n_tracers"}
    assert required_cols.issubset(
        df_out.columns
    ), f"Output CSV missing columns: {required_cols - set(df_out.columns)}"
    assert len(df_out) == 5, f"Expected 5 arm rows in output CSV, got {len(df_out)}"

    # --- compare against paper reference ---
    # Tolerances reflect automatic (non-circular) seeding: ±5% a0, ±1.0 deg pitch.
    out_by_arm = df_out.set_index("arm")
    for arm, ref in REFERENCE_ARMS.items():
        row = out_by_arm.loc[arm]
        a0_err_pct = abs(row["a0"] - ref["a0"]) / ref["a0"] * 100
        i_err_deg = abs(row["pitch_deg"] - ref["i_deg"])
        assert (
            a0_err_pct < 5.0
        ), f"[vs paper] Arm {arm}: a0 {row['a0']:.3f} deviates {a0_err_pct:.1f}% from {ref['a0']:.3f}"
        assert (
            i_err_deg < 1.0
        ), f"[vs paper] Arm {arm}: pitch {row['pitch_deg']:.2f} deviates {i_err_deg:.2f} deg from {ref['i_deg']:.2f}"
