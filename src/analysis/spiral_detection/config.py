"""config.py — All constants for the spiral detection pipeline."""

R_RANGE = (4.0, 13.0)  # kpc — paper coverage: 4 < R < 13 kpc
VR_RANGE = (-15.0, 15.0)  # km/s
DM11_THRESHOLD = 2.0
THETA_STEP_DEG = 1.0
MIN_POINTS_PER_SLICE = 100
SAVGOL_WINDOW = 17
SAVGOL_ORDER = 3
PROMINENCE_FACTOR = 0.3  # × std
MIN_PEAK_DISTANCE = 3
MAX_EXTREMA_PER_SLICE = 5
MIN_R_SEP = 0.3  # kpc — minimum separation between extrema
R_TOLERANCE = 0.3  # kpc — proximity for physical points selection

# Paper first-approximation seeds (Denyshchenko et al. 2023, §3).
# These are the stated starting values, not the final results.
# Used as initial centres for automatic seed estimation (seeds.estimate_seeds).
ARM_INIT_SEEDS = {  # name: (a0_kpc_approx, i_deg_approx)
    "I": (5.5, -13.0),
    "II": (6.8, -13.0),
    "Local": (8.76, -13.0),
    "III": (10.4, -13.0),
    "IV": (12.3, -13.0),
}

# Paper reference final values — kept for unit-test baselines and comparison only.
ARM_SEEDS_REFERENCE = {  # name: (a0_kpc, i_deg)
    "I": (5.493, -12.04),
    "II": (6.878, -12.07),
    "Local": (8.719, -12.43),
    "III": (10.470, -12.07),
    "IV": (12.289, -12.43),
}

# Seed estimation (seeds.estimate_seeds) parameters
SEED_K_SCAN_DEG = (-14.0, -10.0)   # pitch scan range (degrees)
SEED_K_SCAN_STEPS = 300             # scan resolution
SEED_DR_Q = 0.08                    # selection half-width in ln(R) space
SEED_MIN_ARM_TRACERS = 50           # min tracers per arm window

ARM_PROXIMITY_KPC = 0.5  # clustering threshold
FIT_N_SIGMA = 2.0
FIT_MAX_ITER = 20
FIT_DR_THRESHOLD = 0.30  # kpc — proximity filter in log-space (paper: |Ri - Rc| < 300 pc)
FIT_N_REFINE = 0  # no refinement — iterations degrade accuracy by shifting the tracer window
