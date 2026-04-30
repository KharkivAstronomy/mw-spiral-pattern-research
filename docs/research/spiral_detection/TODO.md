## Spiral detection pipeline

Raw version: `research/dev/Spiral/`

New version: `src/analysis/spiral_detection/`

- [x] `arm_results = fit_all_arms(phi, r, arm_seeds=arm_seeds_updated)` -> arm_seeds: R0 from extrema, phi0 -13
- [x] fig4: add bar: ellipse [0, 0, 5, 1.5, 60] (`research/dev/Spiral/test/spiral_test3.py`) + cut spiral from bar (Fig12 and Fig13 from paper)
- [x] a0/R0 from extrema, then final parameters from M11 filtering
- [x] add filter on N, R and theta before final fitting
- [ ] fig4 an fig5: see Figure 12, Figure 13 !!! (local: `phi < 0.3`)