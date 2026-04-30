# REPORT: ML-Based Spiral Arm Detection
_Updated: 2026-02-28_

---

## Dataset Summary

| Property | Value |
|---|---|
| File | `res_ind_R0.5_2order_gaiadr3_Mabs_4_R8.15.txt` |
| Raw rows | 25,110 |
| Columns | 129 |
| Tracers after M11 filter (`\|M11/eM11\| < 2`) | ~15,715 |
| Tracers after spatial filter (4–13 kpc) | **9,642** |
| R range | 4.00 – 13.00 kpc |
| φ range | −1.400 – 1.260 rad |
| `\|M11/eM11\|` median | 0.823 |

Coordinate convention: `φ = (180° − Θ) · π/180`, arms linear in `(φ, ln R)` space.

---

## Phase 1 — Seeded ML Detection

Uses reference initial seeds `a₀ ∈ {5.5, 6.8, 8.76, 10.4, 12.3}` kpc and `i₀ = −13°`.
Three clustering variants differ only in tracer assignment; arm fitting is identical for all.

**All methods: 5/5 arms pass ±20% criterion, mean a₀ error = 0.8%, mean i error = 1.6%**

### Nearest Seed

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.5584 | 5.493 | 1.2% | -12.300 | -12.04 | 2.2% | 444 | YES |
| Sagittarius-Carina | 6.9503 | 6.878 | 1.1% | -11.867 | -12.07 | 1.7% | 537 | YES |
| Orion | 8.8206 | 8.719 | 1.2% | -12.271 | -12.43 | 1.3% | 476 | YES |
| Perseus | 10.5242 | 10.470 | 0.5% | -12.192 | -12.07 | 1.0% | 716 | YES |
| Norma-Outer | 12.2522 | 12.289 | 0.3% | -12.664 | -12.43 | 1.9% | 635 | YES |

### K-Means

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.5584 | 5.493 | 1.2% | -12.300 | -12.04 | 2.2% | 444 | YES |
| Sagittarius-Carina | 6.9503 | 6.878 | 1.1% | -11.867 | -12.07 | 1.7% | 537 | YES |
| Orion | 8.8206 | 8.719 | 1.2% | -12.271 | -12.43 | 1.3% | 476 | YES |
| Perseus | 10.5242 | 10.470 | 0.5% | -12.192 | -12.07 | 1.0% | 716 | YES |
| Norma-Outer | 12.2522 | 12.289 | 0.3% | -12.664 | -12.43 | 1.9% | 635 | YES |

### GMM

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.5584 | 5.493 | 1.2% | -12.300 | -12.04 | 2.2% | 444 | YES |
| Sagittarius-Carina | 6.9503 | 6.878 | 1.1% | -11.867 | -12.07 | 1.7% | 537 | YES |
| Orion | 8.8206 | 8.719 | 1.2% | -12.271 | -12.43 | 1.3% | 476 | YES |
| Perseus | 10.5242 | 10.470 | 0.5% | -12.192 | -12.07 | 1.0% | 716 | YES |
| Norma-Outer | 12.2522 | 12.289 | 0.3% | -12.664 | -12.43 | 1.9% | 635 | YES |

---

## Phase 2 — Blind Detection

> **Full methodology:** see [`BLIND_METHODOLOGY.md`](BLIND_METHODOLOGY.md) for
> mathematical derivations, algorithm descriptions, design decisions, and failure-mode analysis.

### Principle

At the true pitch angle `i*`, the de-spiraled coordinate `p = ln R − tan(i*) · φ`
collapses each spiral arm to a single value `p_k = ln(a₀_k)`.
Four independent strategies find arm `a₀` seeds without knowing arm positions in advance.

| # | Method | Mechanism | Seed type |
|---|---|---|---|
| 1 | **KDE Pitch Scan** | Sweep `i`, maximise KDE peak-quality score in `p`-space | Geometric |
| 2 | **Hough Transform** | Vote for lines in `(φ, ln R)` → 1D marginal gives 5 `b = ln(a₀)` peaks | Geometric |
| 3 | **P-Space Clustering** | De-spiral at scan pitch → 1D GMM / k-means / KDE ensemble | Geometric |
| 4 | **Kinematic Profiling** | Weighted 1D density in `R` (Count, OM_count, 1/σ_Vr) | Physical |
| 5 | **Ensemble** | Pool ≈30 candidates from methods 1–4 → k-means consensus (k=5) | Hybrid |

**Key design decision:** Blind methods provide `a₀` seeds only.
Arm fitting always uses `PITCH_SEED_DEG = −13°` as the proximity filter prior;
sigma-clipping OLS converges to the true pitch angle independently.

### Figures

| Figure | Description |
|---|---|
| `blind_method_comparison.png` | Grouped bar chart: `a₀` and `i` errors by method × arm |
| `blind_galactic_all_methods.png` | Galactic plane `(X, Y)` per method with detected arm curves |
| `blind_hough_marginal_annotated.png` | Hough 2D accumulator + annotated 1D marginal (3 panels) |
| `blind_seed_comparison.png` | Lollipop chart: detected `a₀` per method vs. reference, ±20% band |
| `blind_phi_lnR_grid.png` | 6-panel `(φ, ln R)` grid: reference + 5 blind methods |
| `blind_pitch_score_comparison.png` | KDE peak quality vs. k-means R² pitch scan curves |
| `blind_pitch_scan_peak_quality.png` | Score curve + p-distribution KDE at optimal pitch |
| `blind_hough_accumulator.png` | Hough accumulator heatmap + marginal (uniform weights) |
| `blind_p_clustering.png` | 1D p-distribution with seeds from all 3 clustering methods |
| `blind_kinematic_profiles.png` | Radial density profiles for all 4 kinematic strategies |
| `blind_kinematic_2d_density.png` | 2D `(φ, R)` density heatmap with reference arm overlays |

### Cross-Method Summary (Final, 2026-02-28)

| Method | Arms Pass | Mean a₀ err | Mean i err | Max a₀ err | Max i err |
|---|---|---|---|---|---|
| KDE Pitch Scan | **5/5** | 2.3% | 4.3% | 4.3% | 9.5% |
| Hough Transform | **5/5** | 2.4% | 3.7% | 3.6% | 9.0% |
| P-Space Clustering | **5/5** | 1.8% | 5.8% | 4.3% | 12.4% |
| Kinematic Profiling | **5/5** | 8.7% | 7.8% | 13.1% | 17.6% |
| **Ensemble** | **5/5** | **2.3%** | **3.8%** | 4.3% | 9.0% |

### KDE Pitch Scan — Per-Arm Results

Seed detection: KDE peak quality at `i* = −8.3°` → seeds `[5.694, 7.048, 8.768, 10.639, 12.029]` kpc.
Fitting: `PITCH_SEED_DEG = −13°` proximity filter → sigma-clipping OLS.

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.6007 | 5.493 | 2.0% | -13.188 | -12.04 | 9.5% | 436 | YES |
| Sagittarius-Carina | 7.1774 | 6.878 | 4.3% | -11.432 | -12.07 | 5.3% | 563 | YES |
| Orion | 8.8229 | 8.719 | 1.2% | -12.274 | -12.43 | 1.3% | 476 | YES |
| Perseus | 10.6833 | 10.470 | 2.0% | -12.096 | -12.07 | 0.2% | 772 | YES |
| Norma-Outer | 12.0663 | 12.289 | 1.8% | -11.785 | -12.43 | 5.2% | 611 | YES |

### Hough Transform — Per-Arm Results

Seed detection: 1D marginal of 500×1000 accumulator → `[5.152, 7.023, 8.830, 10.846, 12.418]` kpc.
Fitting: `PITCH_SEED_DEG = −13°` → OLS (Hough-detected `i` not used).

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.3489 | 5.493 | 2.6% | -10.962 | -12.04 | 9.0% | 425 | YES |
| Sagittarius-Carina | 7.1313 | 6.878 | 3.7% | -11.611 | -12.07 | 3.8% | 540 | YES |
| Orion | 8.8613 | 8.719 | 1.6% | -12.521 | -12.43 | 0.7% | 468 | YES |
| Perseus | 10.8502 | 10.470 | 3.6% | -12.318 | -12.07 | 2.0% | 722 | YES |
| Norma-Outer | 12.3638 | 12.289 | 0.6% | -12.816 | -12.43 | 3.1% | 630 | YES |

### P-Space Clustering — Per-Arm Results

Sub-method consensus seeds at `i = −8.31°`: GMM, k-means, KDE → `[5.037, 7.010, 8.551, 10.319, 12.270]` kpc.
Fitting: `PITCH_SEED_DEG = −13°` → OLS.

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.2578 | 5.493 | 4.3% | -10.542 | -12.04 | 12.4% | 409 | YES |
| Sagittarius-Carina | 7.1297 | 6.878 | 3.7% | -11.544 | -12.07 | 4.4% | 543 | YES |
| Orion | 8.6781 | 8.719 | 0.5% | -11.241 | -12.43 | 9.6% | 509 | YES |
| Perseus | 10.4763 | 10.470 | 0.1% | -12.249 | -12.07 | 1.5% | 688 | YES |
| Norma-Outer | 12.2275 | 12.289 | 0.5% | -12.564 | -12.43 | 1.1% | 634 | YES |

### Kinematic Profiling — Per-Arm Results

Ensemble of 4 strategies (Count, OM_count, 1/σ_Vr, uniform) → consensus seeds `[4.857, 6.244, 7.496, 9.295, 11.934]` kpc.
Fitting: `PITCH_SEED_DEG = −13°` → OLS.

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.0576 | 5.493 | 7.9% | -9.918 | -12.04 | 17.6% | 368 | YES |
| Sagittarius-Carina | 6.3446 | 6.878 | 7.8% | -12.233 | -12.07 | 1.4% | 450 | YES |
| Orion | 7.5743 | 8.719 | 13.1% | -12.475 | -12.43 | 0.4% | 628 | YES |
| Perseus | 9.1656 | 10.470 | 12.5% | -13.757 | -12.07 | 14.0% | 413 | YES |
| Norma-Outer | 12.0179 | 12.289 | 2.2% | -11.749 | -12.43 | 5.5% | 593 | YES |

### Ensemble — Per-Arm Results

30 seed candidates from all four methods → k-means (k=5) → consensus `[5.152, 7.048, 8.768, 10.639, 12.121]` kpc.
Fitting: `PITCH_SEED_DEG = −13°` → OLS.

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | Pass? |
|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.3489 | 5.493 | 2.6% | -10.962 | -12.04 | 9.0% | 425 | YES |
| Sagittarius-Carina | 7.1774 | 6.878 | 4.3% | -11.432 | -12.07 | 5.3% | 563 | YES |
| Orion | 8.8229 | 8.719 | 1.2% | -12.274 | -12.43 | 1.3% | 476 | YES |
| Perseus | 10.6833 | 10.470 | 2.0% | -12.096 | -12.07 | 0.2% | 772 | YES |
| Norma-Outer | 12.1268 | 12.289 | 1.3% | -12.008 | -12.43 | 3.4% | 636 | YES |
