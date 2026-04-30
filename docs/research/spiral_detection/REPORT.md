# Spiral Detection Pipeline — Research Report

## Task

The goal of this research is to create a pipeline that can detect spiral arms in a given dataset without any strong prior knowledge about the arms. Results should be close to the reference paper results (Denyshchenko et al. 2023).

## Status

Pipeline bugs fixed and results match the reference paper within 0.12° **when using paper-final values as `ARM_SEEDS`**. That seeding is a known hack (see open problem below).

---

## Bugs Fixed

Four systematic bugs were found and corrected:

### Bug 1 — Geometry filters discarded 85% of kinematic tracers (`pipeline.py`)
`mask_kin` included two filters not in the paper:
- `sqrt(X²+Y²) < 5 kpc` — restricted to stars near the Sun
- `|Theta - 180| < 30°` — restricted to a 60° window

The paper uses all 9,642 kinematic tracers over 140–220° Theta. These filters reduced the set to ~1,731 tracers — too few and too geographically localised to recover pitch angle reliably.

**Fix:** removed both geometry filters; keep only `|M11/eM11| < 2`.

### Bug 2 — Wrong proximity filter formula (`fitting.py`)
`_proximity_mask` used a constant linear band `|R - R_model| < dR`.

The reference implementation uses a **log-space band**:

```
arm_slope·φ + ln(a₀ - dR)  <  ln(R)  <  arm_slope·φ + ln(a₀ + dR)
```

At φ = 0 this is symmetric in physical R, and it scales proportionally with the arm position at other angles. The linear band selects a differently-shaped tracer set, biasing the fit.

**Fix:** replaced `_proximity_mask` with the log-space formula; set `FIT_DR_THRESHOLD = 0.30` kpc (paper spec).

### Bug 3 — Refinement iterations diverged (`config.py`)
`FIT_N_REFINE = 3` caused each iteration to use slightly-shifted seeds, progressively moving away from the correct solution. Single-pass with good seeds gives 0.01–0.12° errors; after 4 refinement iterations from the same seeds, errors grow to 0.3–0.7°.

**Fix:** `FIT_N_REFINE = 0`.

**Comment:** This "bug" could be observed when using paper-final `ARM_SEEDS` values; the importance of this finding is under question.

### Bug 4 — Cluster OLS results overrode good seeds (`pipeline.py`)
The cluster OLS on physical extrema produced poor intermediate parameters (e.g. Local arm: −14.35°), which were then written into `arm_seeds_updated` and used for the proximity filter. Cluster results are now diagnostic-only; `ARM_SEEDS` is passed directly to `fit_all_arms`.

**Comment:** This is not a good approach to seed estimation with paper results - the main goal is to repeat these results, not to improve them.

---

## Current Results (with paper-final ARM_SEEDS)

| Arm | a₀ fit | a₀ ref | Δa₀ | i fit | i ref | Δi |
|-----|--------|--------|-----|-------|-------|----|
| Scutum-Centaurus | 5.509 | 5.493 | 0.016 | −11.958° | −12.04° | **0.08°** |
| Sagittarius-Carina | 6.898 | 6.878 | 0.020 | −11.959° | −12.07° | **0.11°** |
| Orion Local | 8.707 | 8.719 | 0.012 | −12.370° | −12.43° | **0.06°** |
| Perseus | 10.483 | 10.470 | 0.013 | −12.061° | −12.07° | **0.01°** |
| Norma-Outer | 12.274 | 12.289 | 0.015 | −12.354° | −12.43° | **0.08°** |

All 4 tests pass. Paper comparison tolerance tightened to ±1% a₀, ±0.5° pitch.

---

## Open Problem: Automatic Seed Estimation

The current `ARM_SEEDS` contains the paper's **final published a₀ values** as initial seeds for the proximity filter. This is circular — the answer is used to compute the answer.

The paper's stated first-approximation seeds (`a₀ = 5.5, 6.8, 8.76, 10.4, 12.3 kpc`; `i = −13°`) are available from the spec and do not require prior knowledge of the result. However, experiments show these seeds alone are not sufficient to converge to <1° accuracy.

### Why the proximity filter is sensitive to seeds

The log-space band `arm_slope·φ + ln(a₀ ± dR)` tilts in (φ, ln R) space according to the seed pitch. A 1° pitch error shifts the band centre by ~0.2 kpc at |φ| = 1.4 rad. With dR = 0.3 kpc, this asymmetrically includes background tracers and excludes true arm tracers at the outer phi edges. Sigma-clipping OLS is not a contractive mapping from this initial condition: the biased initial fit retains background tracers aligned with the band's tilt and rejects arm tracers that deviate from it. Result: the fit converges to ~−12.9° instead of ~−12.07°.

### Approaches investigated and their outcome

| Approach | Best Δi | Notes |
|----------|---------|-------|
| Single pass, rough seeds, dR=0.3 | ~0.9° | Sigma-clip converges to biased fixed point |
| Wide (0.5) → narrow (0.3) two-pass | ~0.8° | Wide pass is also biased; bias propagates |
| Shared-pitch iteration (median over arms) | Pitch ~0.35°, but a₀ drifts 0.3 kpc | Pitch converges; shared pitch distorts per-arm a₀ window |
| Theil-Sen / Huber regression in window | ~0.5–1.2° | 40% background in window still biases slope |
| RANSAC in window | ~0.5–1.8° | Sensitive to threshold; selects wrong inlier set |
| De-rotation histogram scan | No convergence | Peaks in R_derot don't align with paper a₀ at any pitch |
| Sigma-clip OLS on Vr extrema | 5–15° | Only 312 extrema, too sparse and noisy |
| Alternating optimisation (common k + per-arm b) | Diverges | Pitch drifts to −11.7°; a₀ drifts 0.2 kpc |

### Root cause diagnosis

The single-arm OLS with a proximity filter can only recover the correct parameters if the seed pitch is within ~0.3° of the true value. The paper's -13° first-approximation is ~0.9° off. The reference code (`claster()` / `claster5.py`) actually seeds with the **paper final values** — the stated `-13°` approximation is conceptual documentation, not what the code does.

### Implemented solution (seeds.py)

#### Root cause of all EM/scan failures
All 9,642 kinematic tracers satisfy |M11/eM11| < 2. The background tracers (non-arm kinematic tracers) also carry a preferred slope of ~−13.3° (kinematic structure of the velocity field). Any statistic that weights tracers by proximity to an arm centre is dominated by this background slope rather than the true arm slope (~−12.1°).

Specifically:
- **q-variance scan**: background minimises variance at its own slope (−13.3°), not at arm slope
- **Gaussian EM**: converges toward 0° because the background has no slope correlation, but its density at arm centres biases k away from k_true
- **Sigma-clip OLS**: rejects true arm tracers that deviate from the (biased) band tilt, then fits the background

#### What actually works: outer-arm OLS
Simple OLS (no sigma-clip) within the arm window for the **outer arms** (large a₀) gives accurate pitch because:
- At large R, fewer background kinematic tracers exist relative to arm tracers (outer disk is sparser)
- Background kinematic tracers at large R are in quasi-circular orbits with no systematic phi-R slope
- Arm tracers dominate → OLS converges to arm slope

Empirically (from simple OLS at k₁ = −13.33°):

| Arm | a₀ (kpc) | OLS slope | Bias |
|-----|----------|-----------|------|
| I | 5.516 | −13.17° | −1.13° |
| II | 6.863 | −13.28° | −1.21° |
| Local | 8.747 | −13.20° | −1.13° |
| III | 10.499 | −12.85° | −0.78° |
| **IV** | **12.379** | **−12.08°** | **−0.01°** |

The outermost arm gives slope within 0.01° of the true pitch. Common pitch = maximum slope across outer fraction.

#### Remaining limitation
The single-step OLS pitch estimate (−11.947°) is ~0.25° less negative than the true mean. This causes ~0.5° errors on arms with steep pitch (Local, IV). The fundamental barrier: arms span only ±40° in azimuth (phi range ±0.7 rad), giving tiny q-spread (~0.012) per 1° pitch error — too small to distinguish from arm intrinsic scatter (~0.03).
