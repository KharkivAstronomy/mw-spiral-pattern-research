## Reference Method And Specification

- **Primary data source:** Base the reference workflow on Gaia DR3 stars with full astrometric and radial-velocity information.
- **Base stellar sample:** Use high-luminosity stars with absolute magnitude `MG < 4`.
- **Quality cuts:** Exclude stars with `RUWE > 1.4` or `pi / sigma_pi < 5`.
- **Parallax correction:** Apply Gaia DR3 parallax zero-point corrections as described in the paper: `-30 uas` for `6 <= G <= 13` and `-40 uas` for `G > 13`.
- **Proper-motion correction:** For bright stars in `6 <= G <= 13`, apply the additional reference-frame correction discussed by Cantat-Gaudin and Brandt (2021), as done in the paper.
- **Solar Galactocentric radius:** Use `R0 = 8.15 kpc` unless a task explicitly states a different convention.
- **Spherical region radius:** Build local stellar systems with `Rs = 0.5 kpc`.
- **Grid spacing:** Place centroid candidates on a Galactic-plane rectangular grid with `100 pc` spacing in `x` and `y`.
- **Coverage used in the paper:** The grid coverage is `140 deg < theta < 220 deg` and `1.5 kpc < R < 13.5 kpc`, with the final tracer analysis focused on `4 kpc < R < 13 kpc`.
- **Minimum local sample size:** Solve the O-M equations only for spherical regions containing at least `1000` stars.
- **Selection criterion for spiral tracers:** A centroid is retained as a kinematic tracer only when `|M11+ / sigma(M11+)| < 2`.
- **Interpretation of stability:** In this project, stable arm-like structures are associated with regions where `dVR/dR = M11+` is approximately zero.
- **Tracer count from the paper:** The reference paper reports `25,110` selected centroids in the final tracer set.
- **Spiral model:** Use a logarithmic spiral:
  `R = a0 * exp((phi - phi0) * tan(i))`
- **Paper fitting convention:** Use `phi0 = 0`, which gives the fitted linear form:
  `ln(R) = k * phi + b`
  with `k = tan(i)` and `a0 = exp(b)`.
- **Coordinate equations:** Use
  `R^2 = (R0 - x)^2 + y^2`
  and
  `tan(phi) = y / (R0 - x)`.
- **Initial arm seeds from the paper:** Use first-approximation `a0` values of `5.5`, `6.8`, `8.76`, `10.4`, and `12.3 kpc` for Scutum-Centaurus, Sagittarius-Carina, Orion, Perseus, and Norma-Outer respectively.
- **Initial pitch seed:** Use `i = -13 deg` as the first-approximation pitch angle for all arms in the selection stage.
- **Centroid proximity filter:** For a candidate arm, keep centroids satisfying `|Ri - Rc| < 300 pc`, where `Ri` is the model radius from the initial arm seed and `Rc` is the centroid Galactocentric radius.
- **Outlier rejection:** During line fitting, iteratively exclude points whose deviation from the solution exceeds `2 sigma`.
- **Reference arm parameters:** Preserve these paper results as the baseline target values:
  `Scutum-Centaurus: i = -12.04 +/- 0.34 deg, a0 = 5.493 +/- 0.014 kpc`
  `Sagittarius-Carina: i = -12.07 +/- 0.17 deg, a0 = 6.878 +/- 0.010 kpc`
  `Orion Local Arm: i = -12.43 +/- 0.32 deg, a0 = 8.719 +/- 0.022 kpc`
  `Perseus: i = -12.07 +/- 0.18 deg, a0 = 10.470 +/- 0.012 kpc`
  `Norma-Outer: i = -12.43 +/- 0.18 deg, a0 = 12.289 +/- 0.009 kpc`
- **Bar context:** When reproducing the paper’s schematic Galaxy view, use a bar with major axis `5 kpc`, minor axis `1.5 kpc`, and major-axis inclination of about `30 deg`.
- **Width caution:** Do not claim the paper directly measures arm width. It only notes that the tracer separation implies a lower width estimate of about `600 pc`.
- **Scope caution:** Do not present the method as a generic spiral-arm detector without qualification. It is a paper-specific workflow tied to Gaia DR3, O-M kinematics, planar assumptions, and the `M11+` stability criterion.
