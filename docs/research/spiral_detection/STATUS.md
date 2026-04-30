# Spiral Detection Pipeline — Status

**Date:** 2026-04-07

## Done

- Fixed 4 bugs (geometry filters, proximity formula, refinement divergence, seed override)
- Implemented `seeds.py` — automatic seed estimation without circular seeding
- All 5 tests pass: seed accuracy (pitch within 0.5°), arm fitting (a0 ±1%, pitch ±1°), extrema detection, and end-to-end pipeline
- Pipeline no longer uses paper-final a₀ values as seeds

## Automatic seed estimation (seeds.py)

Two-stage algorithm:

1. **q-variance scan** (`_k_scan_a0`): scans candidate common pitch k, finds the k minimising mean within-arm q-variance → produces accurate a₀ estimates (< 1% error) but biased pitch (background kinematic tracers create a false minimum near -13.3°).

2. **Outer-arm OLS** (`_arm_ols_slope`): computes simple OLS slope within each arm window using the stage-1 a₀ as centre. Background contamination biases all slopes toward more negative values; the outermost arms (largest a₀) are least contaminated. The maximum OLS slope across the outer arm fraction is taken as the common pitch.

Key finding: arm IV (a₀ ≈ 12.3 kpc) gives OLS slope = -12.08° ≈ true pitch. Inner arms are biased 1-1.3° toward background slope (~-13.3°).

## Achieved accuracy (from first-approximation seeds only)

| Arm | a₀ fit | a₀ ref | Δa₀ | pitch fit | pitch ref | Δpitch |
|-----|--------|--------|-----|-----------|-----------|--------|
| I | 5.523 | 5.493 | 0.5% | -11.90° | -12.04° | 0.14° |
| II | 6.889 | 6.878 | 0.2% | -11.86° | -12.07° | 0.21° |
| Local | 8.727 | 8.719 | 0.1% | -11.92° | -12.43° | 0.51° |
| III | 10.512 | 10.470 | 0.4% | -11.95° | -12.07° | 0.12° |
| IV | 12.362 | 12.289 | 0.6% | -11.81° | -12.43° | 0.62° |

## Residual limitation

The outer-arm OLS pitch estimate (-11.947°) is ~0.2° above the true mean pitch (-12.2°). This causes ~0.5° pitch error on the arms with the steepest pitch (Local, IV). The limitation is inherent: a single global pitch estimate cannot fully capture the 0.4° spread in individual arm pitches.

The paper-final values still produce tighter results (a₀ ±0.02 kpc, pitch ±0.12°). The current approach is the best achievable without circular seeding.
