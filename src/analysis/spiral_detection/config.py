"""config.py — All constants for the spiral detection pipeline."""

R_RANGE = (4.5, 14.0)  # kpc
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

ARM_SEEDS = {  # name: (a0_kpc, i_deg)
    "I": (5.5, -13.0),
    "II": (6.8, -13.0),
    "Local": (8.76, -13.0),
    "III": (10.4, -13.0),
    "IV": (12.3, -13.0),
}

ARM_PROXIMITY_KPC = 0.5  # clustering threshold
FIT_N_SIGMA = 2.0
FIT_MAX_ITER = 20
FIT_DR_THRESHOLD = 0.40  # kpc — proximity filter for fitting
FIT_N_REFINE = 3
MINIMAL_COUNT_TRACERS = 15000
DISTANCE_TRACERS_MAX = 5.0
THETA_TRACERS_WIDTH = 30.0
