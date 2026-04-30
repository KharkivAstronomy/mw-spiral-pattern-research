# TASK: ML-Based Spiral Arm Detection from Gaia DR3 Kinematic Tracers

## Objective

Implement a Python machine-learning system in `src/analysis/spiral_claude_try/` that automatically identifies the five Milky Way spiral arms from the pre-computed kinematic centroid dataset, recovering arm parameters within ±20% of the reference values from Denyshchenko et al. 2023 (2308.14021v1).

## Input Dataset

**File:** `data/legacy/res_ind_R0.5_2order_gaiadr3_Mabs_4_R8.15.txt`

- 25,110 rows × 129 columns (tab-separated)
- Each row is a centroid of a 0.5 kpc spherical stellar region on a Galactic-plane grid
- Columns include: spatial coordinates (R, Theta, X, Y, Z), O-M kinematic parameters (M11, eM11, M22, eM22, ...), velocity components and their derivatives, stellar counts
- **Key filter column:** `M11` / `eM11` — the radial deformation significance; tracers with `|M11/eM11| < 2` are kinematically stable (~15,715 rows pass this cut)

## Reference Arm Parameters (target)

| Arm | a0 (kpc) | i (deg) |
|---|---|---|
| Scutum-Centaurus | 5.493 ± 0.014 | -12.04 ± 0.34 |
| Sagittarius-Carina | 6.878 ± 0.010 | -12.07 ± 0.17 |
| Orion Local Arm | 8.719 ± 0.022 | -12.43 ± 0.32 |
| Perseus | 10.470 ± 0.012 | -12.07 ± 0.18 |
| Norma-Outer | 12.289 ± 0.009 | -12.43 ± 0.18 |

## Acceptance Criterion

All five arms recovered with ≤20% error on both `a0` and pitch angle `i`.

## Coordinate System

Following the reference paper and legacy script conventions:
- `phi = (180° - Theta) * π/180` — galactocentric position angle (radians)
- Arms follow: `ln(R) = tan(i) * phi + ln(a0)` (linear in phi vs ln(R) space)
- Paper's initial seeds: `a0 ∈ {5.5, 6.8, 8.76, 10.4, 12.3}` kpc, `i = -13°`

## Scope of Work

### Phase 1 — Seeded ML Detection (COMPLETE)
1. **EDA** — column survey, distribution analysis, spatial visualization
2. **Feature engineering** — primary (phi, ln_R), secondary kinematic features
3. **Unsupervised ML** — K-Means, GMM in (phi, ln_R) space with physics initialization
4. **Physics-informed fitting** — arm seeding + σ-clipping linear regression
5. **Evaluation** — compare fitted parameters to reference, compute accuracy metrics

### Phase 2 — Blind Detection (COMPLETE)
1. **KDE pitch scan** — sweep pitch angle, score 1D p-space KDE peak quality
2. **Hough transform** — line detection in (φ, ln R) via 2D accumulator + 1D marginal extraction
3. **P-space clustering** — de-spiral then run GMM / k-means / KDE in 1D; ensemble consensus
4. **Kinematic density profiling** — Count/OM_count/σ_Vr-weighted radial density peaks
5. **Ensemble** — combine ≈30 seed candidates, k-means consensus (k=5)
6. **Visualisation** — 11 figures covering all methods and algorithmic steps

## Key Files

| Path | Purpose |
|---|---|
| `src/analysis/spiral_claude_try/data_loader.py` | Load, validate, filter dataset |
| `src/analysis/spiral_claude_try/eda.py` | Exploratory analysis and plots |
| `src/analysis/spiral_claude_try/features.py` | Feature engineering |
| `src/analysis/spiral_claude_try/clustering.py` | ML clustering algorithms (seeded) |
| `src/analysis/spiral_claude_try/arm_fitting.py` | Logarithmic spiral fitting, sigma-clipping OLS |
| `src/analysis/spiral_claude_try/evaluation.py` | Parameter accuracy metrics |
| `src/analysis/spiral_claude_try/pipeline.py` | End-to-end seeded pipeline |
| `src/analysis/spiral_claude_try/pitch_scan.py` | KDE and k-means pitch angle scan |
| `src/analysis/spiral_claude_try/hough.py` | 2D Hough transform with marginal-based extraction |
| `src/analysis/spiral_claude_try/p_clustering.py` | 1D p-space clustering |
| `src/analysis/spiral_claude_try/kinematic_seeds.py` | Kinematic density profiling |
| `src/analysis/spiral_claude_try/blind_pipeline.py` | End-to-end blind pipeline + ensemble |
| `src/analysis/spiral_claude_try/blind_visualization.py` | 6 comprehensive post-run figures |
| `docs/spiral_claude_try/REPORT.md` | Findings, charts, tables |
| `docs/spiral_claude_try/BLIND_METHODOLOGY.md` | Full blind method derivations |
| `docs/spiral_claude_try/STATUS.md` | Progress tracking |

## Definition of Done

- [x] All five arms detected and named correctly by all methods
- [x] Fitted (a0, i) within ±20% of reference for all 5 arms × all 5 blind methods
- [x] 11 plots generated: spatial maps, (φ, ln R) scatter, Hough accumulator, p-distributions,
      kinematic profiles, method comparison charts, Galactic plane overlays
- [x] REPORT.md contains clean final results for seeded and blind approaches
- [x] BLIND_METHODOLOGY.md documents mathematical foundation, algorithms, design decisions
