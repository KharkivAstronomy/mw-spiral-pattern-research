# STATUS: ML-Based Spiral Arm Detection

## Current Phase: COMPLETE (seeded + blind)

**Date:** 2026-02-28

## Completed

### Phase 1: Seeded ML System
- [x] Task definition and documentation (TASK.md)
- [x] Dataset survey: 25,110 rows × 129 columns confirmed
- [x] Coordinate convention established: phi = (180° - Theta) * π/180
- [x] Tracer filtering: M11 + spatial (4–13 kpc) → 9,642 tracers
- [x] Legacy shell script analyzed (`calc_arms_parameters`)
- [x] `data_loader.py` — load, filter, add phi/ln_R/M11_sig columns
- [x] `features.py` — proximity mask, spiral residuals, feature matrix builder
- [x] `eda.py` — EDA plots
- [x] `arm_fitting.py` — sigma-clipping linear fit of ln(R) vs phi
- [x] `clustering.py` — nearest-seed, K-Means, GMM with physics-based initialization
- [x] `evaluation.py` — parameter accuracy vs reference, ±20% criterion
- [x] `visualization.py` — arm overlay plots, parameter comparison, error heatmap
- [x] `pipeline.py` — end-to-end CLI with `--method all/nearest_seed/kmeans/gmm`

### Phase 2: Blind Detection System
- [x] `pitch_scan.py` — KDE peak quality scan in de-spiraled p-space
- [x] `hough.py` — 2D Hough transform with marginal-based peak extraction
- [x] `p_clustering.py` — 1D GMM/k-means/KDE clustering in p-space
- [x] `kinematic_seeds.py` — kinematic density profiling (Count/sigVr-weighted)
- [x] `blind_pipeline.py` — end-to-end blind pipeline with ensemble consensus
- [x] All 5/5 arms pass ±20% criterion across all 5 blind methods

## Results Summary

### Seeded Methods
| Method | Arms Pass | Mean a0 err | Mean i err |
|---|---|---|---|
| nearest_seed | 5/5 | 0.8% | 1.6% |
| K-Means | 5/5 | 0.8% | 1.6% |
| GMM | 5/5 | 0.8% | 1.6% |

### Blind Methods (no a0 seeds, PITCH_SEED_DEG=-13° only)
| Method | Arms Pass | Mean a0 err | Mean i err |
|---|---|---|---|
| pitch_scan (KDE peak quality) | 5/5 | 2.3% | 4.3% |
| hough (marginal-based) | 5/5 | 2.4% | 3.7% |
| p_clustering (1D ensemble) | 5/5 | 1.8% | 5.8% |
| kinematic (density profiling) | 5/5 | 8.7% | 7.8% |
| ensemble (consensus) | 5/5 | 2.3% | 3.8% |

## Key Design Decisions

- **Blind seed finding**: Each method finds a0 seeds independently using geometric or kinematic features
- **Arm fitting**: Always uses PITCH_SEED_DEG=-13° as initial proximity filter prior; OLS then converges to the true pitch angle from data
- **Pitch scan limitation**: Pitch angle from the scan (-8.3° optimal) is not used for fitting; only a0 seeds are extracted
- **Hough transform**: 1D marginal over tan_i axis extracts 5 arm positions in b=ln(a0) space, avoiding outer-arm dominance in 2D NMS

## Output

- 13+ plots in `src/analysis/spiral_claude_try/plots/`
- Results in `docs/spiral_claude_try/REPORT.md`
- Seeded: `cd src/analysis/spiral_claude_try && ../../../.venv/bin/python3 pipeline.py --method all`
- Blind: `cd src/analysis/spiral_claude_try && ../../../.venv/bin/python3 blind_pipeline.py --method all`
