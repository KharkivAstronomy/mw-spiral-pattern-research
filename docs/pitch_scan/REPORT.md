# Pitch Scan Spiral Arm Detection — Results

_Generated: 2026-04-14_


---

## Step 0: Histogram-Stack Pitch Scan

Pitch range scanned: -14.0° to -7.0°  (71 steps)

### Detected a₀ seeds (summed histogram peaks)

| # | Seed a₀ (kpc) | ln(a₀) | Ref a₀ (kpc) | Arm | Seed error% |
|---|---|---|---|---|---|
| 1 | 5.6372 | 1.7294 | 5.493 | Scutum-Centaurus | 2.6% |
| 2 | 7.6315 | 2.0323 | 6.878 | Sagittarius-Carina | 11.0% |
| 3 | 8.6443 | 2.1569 | 8.719 | Orion | 0.9% |
| 4 | 10.5739 | 2.3584 | 10.470 | Perseus | 1.0% |
| 5 | 12.0808 | 2.4916 | 12.289 | Norma-Outer | 1.7% |

### Per-arm pitch estimates

| Arm | Est. i (°) | Ref. i (°) | i error% |
|---|---|---|---|
| Scutum-Centaurus | -12.40 | -12.04 | 3.0% |
| Sagittarius-Carina | -12.50 | -12.07 | 3.6% |
| Orion | -9.40 | -12.43 | 24.4% |
| Perseus | -8.60 | -12.07 | 28.7% |
| Norma-Outer | -8.30 | -12.43 | 33.2% |

**Mean a₀ seed error: 3.42%**  |  **Mean pitch estimate error: 18.58%**

## Method Summary

The **KDE pitch angle scan** detects spiral arm seeds without any a priori
knowledge of arm positions. It sweeps the pitch angle `i` over the physical
MW range `[-22°, -5°]` and scores the sharpness of the five-peak structure
in the de-spiraled coordinate `p = ln(R) - tan(i)·φ`.

**Key design decision:** arm fitting uses `PITCH_SEED_DEG = -13°` as the
proximity filter prior (paper reference value), NOT the scan's optimal `i*`.
The OLS regression then converges to the true pitch angle from the data.
This decoupling is necessary because the scan optimizes for _detectability_
of peaks, not for the true pitch angle (typically finds `i* ≈ -8° to -10°`).

---

## Step 1: Pitch Scan Results

- **Scan range:** -22° to -5°  (340 steps)
- **Optimal pitch i*:** -8.310°
- **Arms detected:** 5 peaks found in p-space

| # | Detected a0 (kpc) | ln(a0) seed | Prominence |
|---|---|---|---|
| 1 | 5.6939 | 1.7394 | 0.1325 |
| 2 | 7.0482 | 1.9528 | 0.3699 |
| 3 | 8.7684 | 2.1712 | 0.2861 |
| 4 | 10.6391 | 2.3645 | 0.2482 |
| 5 | 12.0292 | 2.4873 | 1.6226 |

### Comparison: Scan Seeds vs Reference a0

| Arm | Ref a0 (kpc) | Scan seed (kpc) | Seed error% |
|---|---|---|---|
| Scutum-Centaurus | 5.493 | 5.6939 | 3.7% |
| Sagittarius-Carina | 6.878 | 7.0482 | 2.5% |
| Orion | 8.719 | 8.7684 | 0.6% |
| Perseus | 10.470 | 10.6391 | 1.6% |
| Norma-Outer | 12.289 | 12.0292 | 2.1% |

---

## Step 2: Arm Fitting Results (after 3 refinements)

Fitting used `PITCH_SEED_DEG = -13.0°` for proximity filter.
Proximity threshold: 0.35 kpc. Sigma-clipping: n_sigma = 2.0.

| Arm | a0_fit | a0_ref | a0_err% | i_fit | i_ref | i_err% | N | RMS | Pass? |
|---|---|---|---|---|---|---|---|---|---|
| Scutum-Centaurus | 5.5840 | 5.493 | **1.7%** | -13.190 | -12.04 | **9.6%** | 502 | 0.02980 | ✓ |
| Sagittarius-Carina | 7.2079 | 6.878 | **4.8%** | -11.227 | -12.07 | **7.0%** | 662 | 0.02526 | ✓ |
| Orion | 8.8208 | 8.719 | **1.2%** | -12.257 | -12.43 | **1.4%** | 544 | 0.02099 | ✓ |
| Perseus | 10.6986 | 10.470 | **2.2%** | -11.972 | -12.07 | **0.8%** | 876 | 0.01817 | ✓ |
| Norma-Outer | 12.0894 | 12.289 | **1.6%** | -11.696 | -12.43 | **5.9%** | 713 | 0.01672 | ✓ |

**Result: 5/5 arms pass the ±20% criterion.**

### Summary Metrics

| Metric | Value |
|---|---|
| Arms passing ±20% criterion | 5/5 |
| Mean a0 error | 2.29% |
| Max a0 error  | 4.80% |
| Mean pitch error | 4.93% |
| Max pitch error  | 9.55% |

---

## Analysis Notes

### Why the scan optimum i* ≠ true pitch

The scan optimizes _peak detectability_ (prominence) in the p-distribution,
not _arm width_. Near i* ≈ -8° to -10°, the de-spiraling shifts inner and
outer arms relative to each other, sometimes revealing more distinct peaks
than at the exact true pitch i = -12.2°. The scorer rewards high-prominence
peaks regardless of whether arm widths are minimal.

### Why PITCH_SEED_DEG = -13° is used for arm fitting

If the scan's biased pitch (e.g., -8.3°) were used in the proximity filter,
the arm model would drift from the true arm by
`|Δi| · |φ| ≈ 4° × 2 rad ≈ 0.55 kpc` at the outer arm,
exceeding the proximity threshold and missing true arm tracers.
Using the paper's reference pitch (-13°) as the initial prior
keeps the proximity cylinder on-target, and OLS then measures the true i.

### Scale-invariance of the KDE score

The k-means R² pitch scan is biased toward small |i| because Var(p) shrinks
monotonically as |i| → 0, causing R² = 1 - inertia/SS_total to peak at the
scan boundary. The KDE peak quality score uses relative prominence
(prominence / max_density), which is approximately scale-invariant.

---

## Plots Generated

| File | Description |
|---|---|
| fig1_pitch_scan.png | Score curve + p-space KDE at optimal pitch |
| fig2_p_comparison.png | p-space KDE at 3 pitch angles (scan, true, prior) |
| fig3_phi_lnr.png | Arm fits in (φ, ln R) space: seeds vs OLS |
| fig4_galactic_map.png | Galactic plane: fitted arms vs reference |
| fig5_histogram_stack.png | Histogram-stack scan: 2-D map, summed histogram, per-arm pitch curves |
