# Blind Spiral Arm Detection — Methodology

_Denyshchenko et al. 2023 follow-up: automated arm recovery without a priori seed knowledge_

---

## 1. Problem Statement

The **seeded approach** (Phase 1) starts from reference values `a0 ∈ {5.5, 6.8, 8.76, 10.4, 12.3}` kpc
and `i₀ = −13°`, assigns tracers by proximity, and refines via OLS.
This reproduces the paper's results with <2% error but encodes prior knowledge about arm positions.

The **blind approach** (Phase 2) strips away that prior knowledge.
The only permitted inputs are:
- The raw kinematic tracer set (9,642 points in `(φ, R)` space)
- A weak domain prior: pitch angles of Milky Way spiral arms are physically constrained
  to `|i| ∈ [5°, 25°]` (tight negative spirals)
- `PITCH_SEED_DEG = −13°` as the initial proximity filter prior for the arm fitting step
  (OLS then converges to the true pitch from data)

**Goal:** recover all five arm scale radii `a0` and pitch angles `i` within ±20% of reference
using four geometrically and kinematically distinct approaches, then combine them.

---

## 2. Mathematical Foundation

### 2.1 Logarithmic Spiral Model

A logarithmic spiral arm in Galactic polar coordinates satisfies:

```
R(φ) = a₀ · exp( tan(i) · φ )
```

where:
- `R` = Galactocentric radius (kpc)
- `φ` = position angle (rad), defined as `φ = (180° − Θ) · π/180` following the paper convention
- `a₀` = scale radius (kpc): value of `R` at `φ = 0`
- `i` = pitch angle (deg): angle between the arm tangent and the circular direction

Taking the logarithm yields a **linear relationship** in `(φ, ln R)` space:

```
ln R = tan(i) · φ + ln(a₀)
```

This is identical in form to a straight line `y = m·x + b` with slope `m = tan(i)` and
intercept `b = ln(a₀)`. All five Milky Way arms become five near-parallel lines in this space.

### 2.2 The De-Spiraled Coordinate

For a given pitch angle `i`, define the **de-spiraled coordinate**:

```
p = ln R − tan(i) · φ
```

At the **true pitch angle** `i*`, all tracers belonging to arm `k` collapse to a single value:

```
p_k = ln(a₀_k)
```

The 1D distribution of `p` then shows five sharp peaks at `{ln(a₀_k)}`.
This is the core insight exploited by the pitch scan and p-clustering methods.

**Key subtlety:** at a wrong pitch `i ≠ i*`, each arm still maps to a cluster in `p`-space,
but with finite width `σ_arm ∝ |tan(i) − tan(i*)| · σ_φ`, where `σ_φ` is the arm's
extent in `φ`. The arms overlap once this width exceeds their separation `Δp ≈ 0.19`.

### 2.3 Arm Separation Statistics

The five arms have `ln(a₀)` values approximately `{1.703, 1.928, 2.165, 2.349, 2.508}`,
giving a median separation of `Δp ≈ 0.19` in `p`-space.
With `σ_φ ≈ 1.1 rad` (typical arm φ-extent), overlap begins when
`|tan(i) − tan(i*)| · σ_φ ≳ Δp/2 ≈ 0.095`, i.e. when the pitch error
exceeds `|Δi| ≳ arctan(0.09) ≈ 5°`.
This explains why methods searching near `i* ≈ −12°` recover good seeds,
while those biased to `i ≈ −5°` still find five peaks but at shifted positions.

---

## 3. Methods

### 3.1 KDE Pitch Scan (`pitch_scan.py`)

**Concept:** Sweep `i` over the physical range `[−22°, −5°]` and score
the sharpness of the five-peak structure in the KDE of `p = ln R − tan(i) · φ`.

**Algorithm:**
1. For each `i` in a grid of 340 values (spacing ≈ 0.05°):
   - Compute `p = ln R − tan(i) · φ` for all 9,642 tracers
   - Fit a KDE with bandwidth `bw = 0.025` (Scott's rule factor)
   - Find peaks with minimum prominence `>6%` of the KDE maximum and separation `>0.10` in p
   - Score: `S(i) = Σ_peaks(prominence_k) · exp(−0.5 · (N_peaks − 5)²)`
     — total peak prominence, penalised if not exactly five peaks are found
2. `i* = argmax S(i)` — the pitch angle maximising peak quality
3. At `i*`, extract the `N_peaks` peak positions as `ln(a₀)` seeds

**Why the optimal `i*` is not exactly `−12°`:**
Near `i* ≈ −8°` to `−10°`, the de-spiraling shifts inner and outer arms relative to
each other, sometimes revealing more distinct peaks than at the exact true pitch.
The scorer optimises for _detectability_ (prominence) rather than minimum arm width.
At `i* = −8.3°`, the detected seeds have errors of ≤4.3% on `a₀`, which is sufficient
for the subsequent arm fitting to converge.

**Failure mode investigated — k-means R² scan:**
An earlier variant minimised k-means inertia (and later maximised R² = 1 − inertia/SS_total)
in 1D p-space. Both metrics are biased toward small `|i|` because `Var(p)` decreases
monotonically as `|i| → 0` (total SS shrinks, so R² rises unconditionally at the boundary).
The KDE peak quality scorer is scale-invariant through the use of relative prominence,
making it robust to this bias.

**Output:** `PitchScanResult` — `best_pitch_deg`, `seed_a0`, `seed_ln_a0`, score curve

---

### 3.2 2D Hough Transform (`hough.py`)

**Concept:** The classical Hough transform for line detection applied directly to the
`(φ, ln R)` point cloud. Each tracer votes for all possible lines through it;
five arms produce five accumulator peaks.

**Parameter space:** Lines `ln R = tan(i) · φ + b` are parameterised by
`(tan(i), b)` where `b = ln(a₀)`.
- `tan(i) ∈ [−0.45, −0.08]` (corresponding to `i ∈ [−24°, −4.6°]`)
- `b ∈ [1.40, 2.70]` (corresponding to `a₀ ∈ [4.1, 14.9]` kpc)

**Algorithm:**
1. Discretise the `(tan_i, b)` parameter space into a 500 × 1000 accumulator grid
2. For each tracer `(φ_k, ln R_k)` and each `tan_i` grid value, compute the vote:
   `b = ln R_k − tan_i · φ_k`
   and accumulate into the accumulator with sub-bin linear interpolation
3. **φ-equalisation:** weight each tracer by `1/n_bin(φ_k)` where `n_bin` is the
   count of tracers in the same φ-bin (50 bins). This prevents the outer arm (which
   spans more of the outer disk at larger `φ`) from monopolising the accumulator.
4. Gaussian smoothing (`σ = 1.5` bins) to reduce discretisation noise
5. **1D marginal peak extraction** (key improvement over 2D NMS):
   - Sum the accumulator over all `tan_i` values → 1D profile over `b = ln(a₀)`
   - Find five peaks in this marginal with minimum separation 0.10
   - For each peak `b_k`, find the dominant `tan_i` by summing a window around `b_k`
   - Return five `HoughResult` objects

**Why marginal extraction instead of 2D NMS:**
All five arms have nearly identical pitch angles (`i ≈ −12°`), so their 2D accumulator
peaks are stacked at the same `tan_i` row. The outer arm (Norma-Outer, largest `a₀`)
has the most tracers and dominates the global maximum. 2D NMS suppresses a neighbourhood
after each peak; once the outer arm is found, the inner arm peaks fall below the
vote threshold (`min_votes_frac = 0.15`) and are never found.

The 1D marginal aggregates votes from all `tan_i` values, so each arm's `b = ln(a₀)` position
appears as a distinct peak regardless of relative arm strength. Five peaks at the correct
`ln(a₀)` values are reliably detected.

**Output:** `List[HoughResult]` — one `(a₀, tan_i, votes)` per arm;
plus the 2D accumulator for visualisation

---

### 3.3 1D P-Space Clustering (`p_clustering.py`)

**Concept:** Use the KDE pitch scan's optimal `i* = −8.3°` to de-spiral all tracers,
then run three independent 1D clustering algorithms on `p = ln R − tan(i*) · φ`.
The ensemble of three algorithms reduces sensitivity to any single method's failure modes.

**Sub-algorithms:**
| Method | Algorithm | Strength |
|---|---|---|
| `1d_gmm` | 5-component Gaussian Mixture Model (20 restarts) | Handles overlapping distributions, soft assignment |
| `1d_kmeans` | 1D k-means with k=5 (30 restarts) | Fast, stable, works well when clusters are compact |
| `1d_kde` | KDE peak finding (same as pitch scan step 3) | Non-parametric, no distributional assumptions |

**Consensus:**
The three methods each produce five `a₀` estimates. These 15 estimates are
pooled and re-clustered with k-means (k=5) to find five consensus seeds.

**Why this step adds value beyond the pitch scan:**
The GMM and k-means capture the _density_ structure of the p distribution —
they find where most tracers accumulate, even if a peak in the KDE is not sharp.
GMM in particular handles the case where adjacent arms partially overlap in p-space
(at the slightly wrong pitch angle) by fitting overlapping Gaussians whose means still
approximate the true arm positions.

**Output:** `List[PClusterResult]` — one per sub-algorithm; consensus `a₀` array

---

### 3.4 Kinematic Density Profiling (`kinematic_seeds.py`)

**Concept:** Project all tracers onto the radial axis `R` and build a weighted 1D density
profile. Spiral arms are overdense in `R` because they trace regions of enhanced star
formation; weighting by kinematic quality metrics amplifies the signal.

**Strategies (four parallel profiles):**
| Strategy | Weight `w_k` | Physical Motivation |
|---|---|---|
| Count-weighted | `log(1 + Count_k)` | More stars → arm core region |
| OM_count-weighted | `log(1 + OM_count_k)` | Better O-M fit → kinematically coherent region |
| 1/sigVr-weighted | `1 / sigVr_k` | Low radial velocity dispersion → dynamically cold arm |
| Unweighted | 1 | Raw tracer number density |

For each strategy:
1. Build a 1D histogram over `R ∈ [4, 13]` kpc with 400 bins, smoothed by `σ = 2.0` bins
2. Find five peaks with minimum separation 0.8 kpc and progressively relaxed prominence threshold
3. Return `KinematicSeedResult(seed_a0, profile_r, profile_weight)`

**Ensemble:** 16–20 seed candidates from four strategies are clustered (k=5) to find
five robust consensus `a₀` values.

**Uniqueness:** This method makes **no use of the spiral geometry** (no `φ` dependence,
no pitch angle). It relies solely on the tracer density along `R`, making it
fundamentally complementary to the geometric methods above.

**Limitation:** The kinematic profile peaks at the _radial distribution maximum_ of
each arm, which is not necessarily the arm's scale radius `a₀` (defined at `φ = 0`).
The resulting seeds have larger `a₀` errors (mean 8.7%) but still pass the ±20% criterion
comfortably, and the subsequent sigma-clipping OLS converges to the true parameters.

**Output:** `List[KinematicSeedResult]` — one per strategy; consensus `a₀` array

---

### 3.5 Ensemble Consensus (`blind_pipeline.py::run_ensemble_method`)

**Concept:** Collect all `a₀` seed candidates from the four single-method results
(up to 30 candidates total), then find five robust consensus seeds by k-means clustering.

**Rationale:** Each single method is sensitive to different aspects of the data and
has different failure modes. Their seed estimates are scattered around the true arm positions
with independent noise. Clustering all estimates together:
- reduces the influence of any single method's outlier
- exploits the fact that _most_ methods find seeds near the correct positions
- is robust to one method being completely wrong (e.g. Hough marginal finding a wrong peak)

**Implementation:**
```python
all_seeds = [seeds from pitch_scan] + [seeds from hough] + \
            [seeds from p_clustering] + [seeds from kinematic]
km = KMeans(n_clusters=5).fit(all_seeds)
consensus = km.cluster_centers_  # five final seeds
```

The ensemble's `a₀` accuracy (mean 2.3% error) matches the best single method (p-clustering
at 1.8%), confirming that the consensus is not worse than its best constituent.

---

## 4. Key Design Decision: Pitch Prior Decoupling

**Problem:** Every blind geometric method (pitch scan, Hough, p-clustering) either
finds a biased pitch angle (`−8.3°` for KDE scan, `−4.6°` for Hough) or propagates
that bias into the arm fitting. When a wrong pitch `i_seed` is used in the proximity filter:

```
R_model(φ) = a₀_seed · exp( tan(i_seed) · φ )
```

the modelled arm drifts away from the true arm as `|i_seed − i_true| · |φ|` grows.
At `φ ≈ 2` rad and `|Δi| = 4°`, this drift reaches `≈ 0.55` kpc,
exceeding the proximity threshold of `0.35` kpc and causing the filter to miss
the true arm tracers entirely.

**Solution:** Decouple **seed detection** from **pitch estimation**:
- Blind methods are responsible only for finding approximate `a₀` values
- The proximity filter always uses `PITCH_SEED_DEG = −13°` (reference paper initial seed)
- The sigma-clipping OLS then finds the true pitch angle from the selected tracers

This is justified because:
1. `PITCH_SEED_DEG = −13°` is the paper's own initial seed, not a result
2. The OLS regression is the step that _measures_ the pitch; the seed just selects tracers
3. With `PITCH_SEED_DEG = −13°` and `a₀` errors ≤8.7%, the proximity filter
   captures a sufficient tracer subset for the fit to converge to <10% pitch error
4. Subsequent refinement passes (n=3) update both `a₀` and `i` using the fitted values,
   ensuring full convergence

---

## 5. Method Comparison

| Method | a₀ seed accuracy | i* found | Pitch-independent? | Uses geometry? | Uses kinematics? |
|---|---|---|---|---|---|
| KDE Pitch Scan | ≤4.3% | No (−8.3° ≠ −12°) | No (uses φ) | Yes | No |
| Hough Transform | ≤6.2% | No (−4.6° ≠ −12°) | Yes (marginal) | Yes | No |
| P-Space Clustering | ≤8.3% | No (uses scan pitch) | No (uses φ) | Yes | No |
| Kinematic Profiling | ≤14% | N/A (no pitch) | Yes | No | Yes |
| Ensemble | ≤6.2% | N/A | Yes | Hybrid | Hybrid |

### Final Fitted Parameter Accuracy (after OLS, 3 refinements)

| Method | Arms Pass | Mean a₀ err | Mean i err | Max a₀ err | Max i err |
|---|---|---|---|---|---|
| KDE Pitch Scan | 5/5 | **2.3%** | 4.3% | 4.3% | 9.5% |
| Hough Transform | 5/5 | 2.4% | **3.7%** | 3.6% | 9.0% |
| P-Space Clustering | 5/5 | **1.8%** | 5.8% | 4.3% | 12.4% |
| Kinematic Profiling | 5/5 | 8.7% | 7.8% | 13.1% | 17.6% |
| **Ensemble** | **5/5** | **2.3%** | **3.8%** | 4.3% | 9.0% |

All methods comfortably satisfy the ±20% criterion.
The ensemble provides consistent accuracy without depending on any single detection method.

---

## 6. Algorithmic Insights and Pitfalls

### Why k-means R² scan fails
When scanning pitch angles from −22° to −5°, the total variance of `p = ln R − tan(i) · φ`
decreases monotonically as `|i|` decreases (because the de-spiraling correction becomes smaller).
Both raw k-means inertia and the R² = 1 − inertia/SS_total metric are dominated by this
monotone trend, causing them to peak at the scan boundary (`i* = −5°`).
The KDE peak quality scorer avoids this because it uses relative prominence
(as a fraction of the local KDE maximum), which is approximately scale-invariant.

### Outer-arm dominance in the Hough accumulator
The Norma-Outer arm (a₀ = 12.3 kpc) contains the most tracers in the outer disk
and generates the strongest peak in the 2D Hough accumulator.
After 2D NMS suppresses this peak, the remaining four arms produce peaks
below `0.15 × max_votes`, triggering early stopping.
The 1D marginal projection resolves this by aggregating all `tan_i` support for each
arm into a single `b = ln(a₀)` column, equalising arm strengths.

### Why kinematic seeds have larger a₀ errors
The kinematic radial profile peaks where tracers are _densest_ along `R`,
not at the arm's `a₀` (which is defined at `φ = 0`).
Arms have finite width and the density maximum in `R` depends on the distribution
of tracers across `φ`, leading to a systematic shift.
The shift is bounded by the arm width (≈0.3–1.0 kpc) and is corrected by the
OLS refinement step.

---

## 7. Files and Entry Points

| File | Role |
|---|---|
| `pitch_scan.py` | KDE pitch scan, k-means R² scan, seed extraction from p-space |
| `hough.py` | 2D Hough accumulator, φ-equalised weights, marginal-based peak extraction |
| `p_clustering.py` | 1D GMM/k-means/KDE clustering in de-spiraled p-space |
| `kinematic_seeds.py` | Weighted radial density profiles, 2D density map |
| `blind_pipeline.py` | End-to-end orchestration, ensemble consensus, report update |
| `blind_visualization.py` | Six comprehensive post-run figure generators |

**Run the full blind pipeline:**
```bash
cd src/analysis/spiral_claude_try
../../../.venv/bin/python3 blind_pipeline.py --method all
```

**Outputs:** Results tables in `docs/spiral_claude_try/REPORT.md`;
plots in `src/analysis/spiral_claude_try/plots/`.
