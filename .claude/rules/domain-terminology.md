## Spiral Pattern Domain Terminology

- **Reference paper:** Treat `docs/2308.14021v1.pdf` as the primary domain reference for project terminology and baseline assumptions.
- **Galaxy model:** "Spiral arms" means the Milky Way large-scale spiral pattern traced in the Galactic plane.
- **Tracer:** A tracer is not an individual star by default. In this project, the main tracer is a centroid of a stellar spherical region selected by kinematic criteria.
- **Stellar system / spherical region:** A local stellar sample inside a sphere of radius `Rs = 0.5 kpc` centered on a grid node in the Galactic plane.
- **Centroid:** The center/grid node of a spherical stellar region. Once selected, a centroid is treated as the effective point used in spiral-arm fitting.
- **Kinematic tracer:** A centroid from a spherical region where the radial deformation term `M11+` is statistically insignificant.
- **Ogorodnikov-Milne (O-M) model:** The project’s baseline local velocity-field model for estimating deformation and related kinematic parameters from Gaia astrometry and radial velocities.
- **Flat tensor assumption:** For this paper-specific workflow, treat the deformation tensor as effectively planar in the Galactic plane; `M13+` and `M23+` are assumed close to zero.
- **`M11+`:** The key radial deformation term, interpreted as `dVR/dR`. It is the main selector for stable structures and spiral-arm tracers.
- **Insignificant `M11+`:** Use the paper’s significance rule: `|M11+ / sigma(M11+)| < 2`.
- **`M22+`:** Tangential-plane deformation term. In this workflow it is secondary and not used as the primary arm-selection criterion.
- **Galactocentric coordinates:** Use cylindrical coordinates `(R, theta)` and rectangular Galactic-plane coordinates consistently. Keep angle conventions explicit in every artifact.
- **Heliocentric Galactic rectangular coordinates:** Use `(x, y)` with `x` directed from the Sun toward the Galactic center and `y` in the direction of Galactic rotation.
- **Position angle `phi`:** Use `tan(phi) = y / (R0 - x)` and the paper’s relation `phi + theta = 180 deg`.
- **Pitch angle `i`:** Spiral pitch angle in the logarithmic-spiral model. Preserve the paper’s sign convention exactly as written in the reference.
- **Arm naming:** Use these arm labels consistently: Scutum-Centaurus, Sagittarius-Carina, Orion Local Arm, Perseus, Norma-Outer.

