# Spiral Legacy Codebase Overview

## 1) What this directory is

This directory is a compact, legacy analysis toolkit for extracting and fitting Milky Way spiral-arm structure from Gaia-based kinematic tracers.

The scientific intent matches the manuscript in `2308.14021v1.md`:
- Build kinematic tracers (centroids of stellar regions) using Ogorodnikov-Milne (O-M) velocity-field parameters.
- Select centroids where deformation along radial direction is insignificant (`M11` near zero).
- Fit logarithmic spiral arms via linear regression in `ln(R)` vs `theta/phi`.

In short: this is not a general software package; it is a research workflow snapshot with a few reusable binaries/scripts and many assumptions embedded in shell pipelines.

## 2) Repository snapshot

All files are currently in one flat directory (no source/data/scripts separation).

### Core code and model definitions
- `main.cpp`: C++ entry point for polynomial least-squares fitting with iterative clipping/significance filtering.
- `mnk.h`: C++ implementation of the least-squares engine (`mnk` class + `calc_mnk` routine).
- `liniar.model`: linear model definition for external solver (`y = a0 + a1*x` form).
- `ogm_2D.model`: O-M 2D model (no known distances).
- `ogm_3D_Botlinger.model`: 3D model with known distances / Botlinger terms.
- `ogm_3D_r.model`: 3D model variant with distance dependence and 12 parameters.

### Analysis scripts
- `calc_arms_parameters`: basic arm fit from `(theta, lnR)` input using `mnk_solver`.
- `calc_arms_parameters (1)`: same as above + writes derived arm parameters (`R0`, pitch angle and errors).
- `calc_arms_parameters (3)`: advanced arm-selection + sigma-clipped fitting workflow using precomputed kinematic table.
- `bash`, `bash_2`: radial/angle sweep pipelines over Gaia-derived data using `awk` transforms and `ogm_solve`.
- `plot-png`: gnuplot + PS/PDF/ImageMagick plotting wrapper.
- `plot_rotor`: launcher script with hardcoded plotting calls (mostly commented legacy paths).
- `tsv2csv`: whitespace-to-CSV conversion helper.
- `sort_dat`: legacy wrapper around old `sort` column syntax.

### Binaries (source missing here, except one)
- `mnk_sigmacliping`: compiled C++ binary tied to `main.cpp`/`mnk.h` logic.
- `mnk_solver`: compiled streamed linear least-squares solver using `.model` DSL.
- `ogm_solve`: same hash as `mnk_solver` (identical binary copy under different name).
- `eclip2eqv`, `eq2ecl`, `eq2gal(1)`, `gal2eq`: coordinate/proper-motion conversion utilities (source not present).

### Other assets
- `2308.14021v1.md`: manuscript text describing method/assumptions/results.
- `bar.txt`: generated numeric sample line (likely test/debug output).
- `find_arms.zip`: archive containing `mnk.h`, `main.cpp`, and one `calc_arms_parameters` version.

## 3) Scientific and algorithmic context (from manuscript)

`2308.14021v1.md` describes the intended method:
- Gaia DR3 sample with quality filters and astrometric corrections.
- Spherical stellar regions of radius `0.5 kpc` on a grid (`100 pc` spacing).
- O-M model solved per centroid region (12 unknowns).
- Select centroids where `|M11 / sigma(M11)| < 2` (kinematically stable tracers).
- Work mainly in `140 deg < theta < 220 deg`, `4 < R < 13 kpc`.
- Fit each arm with logarithmic spiral:
  - `R = a0 * exp(phi * tan(i))`
  - linearized as `ln(R) = k*phi + b`, where `k = tan(i)` and `a0 = exp(b)`.
- Iterative outlier rejection (`>2 sigma`) for final arm parameters.

Published reference values in the manuscript (Table 1) are around:
- pitch angles near `-12 deg` for major arms,
- arm `a0` values near `5.5, 6.9, 8.7, 10.5, 12.3 kpc`.

## 4) Reconstructed execution flow in this codebase

This is the practical flow implied by scripts and binaries:

1. Prepare kinematic input table (Gaia-derived; not produced in this folder).
2. (Optional) convert coordinate systems using `eq2gal(1)`, `gal2eq`, `eq2ecl`, `eclip2eqv`.
3. Use `bash`/`bash_2` to:
   - transform star records into Cartesian positions/velocities (`awk` math),
   - rotate/translate to trial arm-centered frames over `R` and `theta`,
   - derive local `(l,b,r,vl,vb,vr)` values,
   - filter by distance and solve O-M parameters with `ogm_solve --model ogm_3D_r.model`,
   - accumulate one-row summaries into `res_*.txt`.
4. Use `calc_arms_parameters (3)` for arm-specific fitting:
   - filter centroids by quality/count/range,
   - apply a first-pass geometric arm corridor,
   - fit `ln(R)` vs `theta` with `mnk_sigmacliping`,
   - rebuild a sigma-consistent subset,
   - output:
     - `mnk_<arm>.txt` (fit coefficients),
     - `parameters_<arm>.txt` (`R0`, `dR0`, `i`, `di`),
     - `<arm>.txt` synthetic spiral points.
5. Plot outputs via `plot-png` (gnuplot + converters).

## 5) File-level technical behavior

### `main.cpp` + `mnk.h`
- Implements iterative least-squares with:
  - matrix assembly from basis vectors,
  - Gauss-Jordan inversion,
  - repeated sigma estimation,
  - coefficient significance pruning via threshold (`sig_k` factor).
- Operates in two modes:
  - synthetic polynomial data generation (many args),
  - fit from table file (`filename`, `column`, sigma params).
- `mnk_sigmacliping` appears compiled from this logic and is directly used by `calc_arms_parameters (3)`.

### `.model` files
- Define linear systems in a DSL consumed by `mnk_solver`/`ogm_solve`.
- Syntax uses declarations like `ogm_model[ne,np] name(args) { .A[i,j]=...; .Y[i]=...; }`.
- This is central to the solver architecture: equations are runtime-configurable via model files.

### `mnk_solver` / `ogm_solve` CLI (inferred from binary strings)
- Supports:
  - `--model <file>`
  - `--fmt={1|2|3}`
  - `--header`
  - `--bn=`, `--bmin=`, `--bmax=`
- Usage pattern:
  - `... [OPTIONS] --model <model file> [FILE]`
- Emits either compact numeric lines or labeled output depending on format/header flags.

## 6) Data contracts (inferred)

These scripts are column-index fragile and assume fixed schemas:

- `bash` / `bash_2` assume `gaiadr3.txt` numeric columns include:
  - angular coordinates,
  - distance,
  - proper motion terms,
  - radial velocity,
  in exact positions used as `$1..$7`.
- `calc_arms_parameters (3)` expects an input table with at least 44 tab-separated columns and specific semantics:
  - comments suggest fields like `R`, `Theta`, `X`, `Y`, `M11`, `eM11`, counts, etc.
  - filters rely on columns `4,5,6,7,37,38,43`.
- `calc_arms_parameters` variants expect simple two-column `(theta, lnR)` data.

No schema validation is implemented; incorrect column order silently corrupts results.

## 7) External dependencies

Required runtime tools (not vendored):
- `bash`, `awk`, `sed`, `cut`, `sort`, `wc`, `bc`.
- `gnuplot`, `ps2pdf` (Ghostscript toolchain), `convert` (ImageMagick) for plotting.
- Standard C/C++ runtime libraries for ELF binaries.

## 8) Current operational state and caveats

1. Binaries are not executable in this checkout (`Permission denied` on direct run).
   - They need executable bits (e.g., `chmod +x ...`) before use.
2. Naming is inconsistent and sometimes problematic:
   - spaces/parentheses in filenames (`calc_arms_parameters (3)`, `eq2gal(1)`),
   - typo naming (`liniar.model`, `mnk_sigmacliping`).
3. Scripts contain hardcoded filenames/paths and magic constants.
4. Minimal error handling; failures are often silent or only partially reported.
5. Reproducibility is weak:
   - no environment spec,
   - no README,
   - no test data bundle,
   - no build instructions for binaries.
6. `sort_dat` uses obsolete `sort +POS -POS` style (non-portable on modern systems).
7. Potential bug risk in `main.cpp` argument checks (mode guard allows `argc==4` but code accesses `argv[4]`).

## 9) Immediate structure cleanup recommendation

Suggested minimal reorganization:
- `src/` for C/C++ source (`main.cpp`, `mnk.h` and future missing sources).
- `models/` for `.model` files.
- `scripts/` for shell workflows.
- `bin/` for compiled binaries.
- `docs/` for paper and technical docs.
- `examples/` for small, versioned sample inputs/outputs.

Also add:
- `README.md` with one canonical workflow.
- `INPUT_SCHEMA.md` documenting exact columns.
- executable permission normalization + filename normalization.

## 10) Practical takeaway

This codebase is a research pipeline artifact centered on O-M model fitting and logarithmic spiral-arm parameter estimation. The mathematical intent is clear and largely documented in the manuscript, but operational reliability currently depends on implicit file formats, hardcoded constants, legacy scripts, and prebuilt binaries with missing source for key tools.
