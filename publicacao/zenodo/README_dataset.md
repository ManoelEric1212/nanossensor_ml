# FDTD optical response of gold nanocylinders on silica (n = 1.00–1.10 and 1.36–1.46)

Version 1.0.0 · License CC BY 4.0 · DOI: [10.5281/zenodo.25503437](https://doi.org/10.5281/zenodo.25503437)

Authors: Manoel Eric Nascimento de Oliveira, Glendo de Freitas Guimarães, Carlos Alexandre Rolim Fernandes
(Graduate Program in Electrical and Computer Engineering, PPGEEC, Universidade Federal do Ceará, Brazil).

Related article: in preparation (the reference will be added to the Zenodo record once published).

## Summary

Three-dimensional FDTD simulations (Tidy3D) of a **gold nanocylinder standing on a silica substrate**, surrounded by a
homogeneous upper medium of refractive index `n_top`. Each simulation gives **five spectra between 400 and 1200 nm**:

| Signal (column) | Meaning |
|---|---|
| `sigma_ext_um2` | extinction cross-section (µm²) |
| `sigma_scat_um2` | scattering cross-section (µm²) |
| `sigma_abs_um2` | absorption cross-section (µm²) |
| `delta_tran_um2` | differential transmission (flux difference, µm²) |
| `delta_refl_um2` | differential reflection (flux difference, µm²) |

The raw fluxes of the simulation with the particle and of the reference simulation without it are also given, so every
signal can be recomputed.

The data were produced to train and test machine-learning models for plasmonic refractive-index sensing:
a forward model `(r, h, n_top, λ) → spectra` and an inverse model `spectra → n_top`. The application is the estimation
of the ethanol content of gasoline–ethanol blends (n ≈ 1.36–1.46). Other possible uses include benchmarking surrogate
models, studying LSPR sensitivity and line width against geometry, inverse design, and transfer between numerical
set-ups (v1 → v2).

## The dataset at a glance

**Three units are used in this README:**

* **simulation** = one geometry (radius `r`, height `h`) in one medium `n_top`. It is identified by `sim_id`;
* **row** = one simulation at one wavelength (*long* format). A simulation has 50 or 200 rows;
* **signal** = one of the five spectra above. Signals are **columns**, not rows.

| File | Config. | Simulations | Geometries | `n_top` levels | λ points | Rows |
|---|---|---|---|---|---|---|
| `data/v2_fuel_campaign.csv` | v2 | 297 | 27 | 11 (1.36, 1.37, …, 1.46) | 200 | 59,400 |
| `data/v2_convergence_test.csv` | v2 | 7 | 2 | 1.10, 1.45 | 200 | 1,400 |
| `data/v1_air_campaign.csv` | v1 | 908 | 88 | 11 (1.00, 1.01, …, 1.10) | 50 | 45,400 |
| `data/v1_pilot_fuel_range.csv` | v1 | 36 | 4 | 9 (1.10; 1.36–1.46 incl. 1.41, 1.45) | 200 | 7,200 |
| `data/v1_convergence_test.csv` | v1 | 6 | 1 | 1.00, 1.45 | 200 | 1,200 |
| **Total** | | **1,254** | | | | **114,600** |

114,600 rows × 5 signals = 573,000 signal values, plus 8 raw-flux columns per row.

Each simulation also needed a **background** run (same set-up, no particle). Background runs are not counted above and
have no rows of their own: their fluxes are stored in the `raw_*_bg` columns of every row. When several simulations
share one background (the v2 campaign uses one per index), the same values repeat.

### Other files

| File | Content |
|---|---|
| `data/simulations_index.csv` | **Start here.** One row per simulation (1,254 rows): file, configuration, batch, subset, geometry, `n_top`, number of wavelengths, discrete extinction peak and maximum. |
| `data/column_dictionary.csv` | Every column, its unit and its definition. |
| `examples/quickstart.py` | Runnable example: load, inspect, build spectra matrices, split by geometry, locate the peak, plot. |
| `simulation_definitions/<batch>/*.json` | Tidy3D `Simulation` of every task (v2 batches, pilot and v1 verification), plus `manifest.csv`. |
| `CHECKSUMS.sha256`, `CITATION.cff`, `LICENSE.txt` | Integrity, citation, licence. |

### Geometry coverage

**v2 fuel campaign** (number of simulations per geometry; every geometry has all 11 indices):

| h \ r (nm) | 50 | 60 | 65 | 70 | 80 |
|---|---|---|---|---|---|
| 100 | 11 | 11 | – | 11 | – |
| 105 | – | – | 11 | – | – |
| 110 | – | 11 | – | 11 | – |
| 115 | – | – | 11 | – | – |
| 120 | 11 | – | – | 11 | – |
| 130 | 11 | 11 | – | 11 | 11 |
| 140 | 11 | 11 | – | 11 | 11 |
| 150 | 11 | 11 | – | 11 | 11 |
| 160 | 11 | 11 | – | 11 | – |
| 170 | 11 | 11 | – | 11 | – |

The geometries were selected for an extinction resonance in the visible across n = 1.36–1.46. The particles with
r = 70 nm and h = 100/110/120 nm and with r = 65 nm and h = 105/115 nm densify the low-height region (batch
`adensamento`). The campaign was run in batches: `campanha_p1` (22 geometries) and `adensamento` (5 geometries) at the
even indices 1.36, 1.38, …, 1.46, and `campanha_p2` (all 27 geometries) at the odd indices 1.37, 1.39, …, 1.45, with
the same configuration and its own backgrounds.

**v1 air campaign:** r = 50–150 nm and h = 100–170 nm, both in 10 nm steps (`subset`, see below). The external-test
geometries include heights down to 40 nm.

### What one row looks like

```
config_version,batch,sim_id,task,family,radius_nm,height_nm,n_top,lambda_nm,sigma_ext_um2,sigma_scat_um2,sigma_abs_um2,delta_tran_um2,delta_refl_um2,raw_scat_full,raw_scat_bg,...
v2,campanha_p1,<id>,C0001,cylinder,50,100,1.36,400,<ext>,<scat>,<abs>,<dT>,<dR>,<flux>,<flux>,...
```

The wavelength grid is **uniform in frequency**, so the wavelength step is not constant (5.5 to 47 nm in the 50-point
grid). Rows are sorted by batch, radius, height, `n_top` and wavelength.

## Quick start

```python
import pandas as pd
idx = pd.read_csv("data/simulations_index.csv")           # what is available
df  = pd.read_csv("data/v2_fuel_campaign.csv")           # long format
ext = df.pivot_table(index="sim_id", columns="lambda_nm", values="sigma_ext_um2")  # one spectrum per row
```

`python examples/quickstart.py` runs a complete example (pandas and numpy; scikit-learn and matplotlib optional). It
prints the coverage, trains an illustrative SVR on unseen geometries and plots the extinction of the 60 × 170 nm
cylinder at the eleven indices (sensitivity ≈ 227 nm/RIU).

## Physical system

* Particle: gold cylinder of radius `r` and height `h`, axis normal to the interface, standing on the substrate.
  Gold: Rakić Lorentz–Drude (1998) model; substrate: SiO₂, Palik, lossless (Tidy3D material library; n = 1.470 at
  400 nm, 1.458 at 600 nm, 1.451 at 1000 nm).
* Upper medium: homogeneous and non-dispersive, permittivity `n_top²` at all wavelengths.
* Excitation: broadband total-field/scattered-field (TFSF) source, normal incidence from the upper medium,
  linear polarisation along x, 400–1200 nm.
* Signals are differences between the **full** simulation (with particle) and the **background** simulation:

  * `sigma_scat = raw_scat_full − raw_scat_bg` (scattered-field flux out of a closed box in the scattered-field region);
  * `sigma_abs = −(raw_abs_full − raw_abs_bg)` (net total-field flux into a closed box around the particle);
  * `sigma_ext = sigma_scat + sigma_abs`;
  * `delta_refl = raw_refl_full − raw_refl_bg`, `delta_tran = −(raw_tran_full − raw_tran_bg)`.

  The source is normalised to unit intensity, so the cross-sections are in µm². **ΔR and ΔT are flux differences, not
  absolute reflectance or transmittance.**

## Numerical configurations: v1 and v2 (read before use)

**v2 (verified; fuel campaign).** Boxes are sized by the particle: TFSF |x|,|y| ≤ r + 100 nm, −100 ≤ z ≤ h + 150 nm;
scattering box 50 nm beyond the source; absorption box 30 nm beyond the particle; 200 nm from the scattering box to the
PML. Uniform 2 nm mesh in a region 20 nm beyond the particle, automatic mesh elsewhere (≥ 25 steps per wavelength);
run time 20/Δf, shut-off 10⁻⁷. ΔR and ΔT are taken on the top and bottom faces of the scattering box (fixed area). In
the fuel campaign, every simulation uses the boxes and mesh of the largest particle (80 × 170 nm), so one background per
index serves all geometries of a batch. Tidy3D 2.11.1.

Convergence (60 × 170 nm, n = 1.45, reference 1 nm mesh): peak shift with the 2 nm mesh of 0.8 nm (extinction),
1.2 nm (absorption), 0.4 nm (scattering), 0.5 nm (ΔT) and 3.5 nm (ΔR, the least converged signal). Doubling the
distance to the PML changed the peaks by ≈ 0.1 nm. Residual incident field in the scattered-field region (non-uniform
mesh at the TFSF faces): ratio of background to full scattered flux of 4.5 × 10⁻¹² on average (maximum 1.5 × 10⁻¹¹) over
the 297 campaign simulations.

**v1 (air campaign, pilot).** Fixed domain of 750 nm with 150 nm PML, fixed source and monitor boxes, 5 nm uniform mesh in
x and y, automatic mesh in z. ΔR and ΔT are taken on planes spanning the whole domain. **v1 is not converged in absolute
terms** (60 × 170 nm). With a 2.5 nm mesh, the peaks move by 2.5–8 nm at n = 1.00 (extinction 2.5 nm) and by about 8 nm
at n = 1.45 in all cross-sections. With a 1.5× larger domain, they move by 3–14 nm. The top face of the scattering box
coincides with the domain boundary, and ΔR/ΔT depend on the domain size by construction.
v1 is internally consistent and suitable for machine-learning studies in which training and test data come from v1.
**It should not be used for absolute peak positions, and v1 and v2 should not be mixed in one training set.**
`v1_convergence_test.csv` and `v2_convergence_test.csv` contain the verification runs, including a v1–v2 bridge at
60 × 170 nm and n = 1.10.

## Subsets of the air campaign

`subset` in `v1_air_campaign.csv` and `simulations_index.csv`:
* `modelling` (81 geometries, 891 simulations): all 11 levels of `n_top`. Used for training and testing.
* `external_test` (4 geometries, 12 simulations): fewer levels, including heights below 100 nm. Never used for training.
* `excluded` (3 geometries, 5 simulations): radius or height not recorded.

## Notes for users

* **Crossing of the substrate index (physical effect).** The substrate index (1.449–1.470 in the band) lies inside the
  fuel range. Between `n_top` = 1.44 and 1.45 the upper medium becomes optically denser than the substrate over most of
  the band, and the dielectric environment of the particle changes from "denser below" to "denser above". Below and
  above the crossing, the signal amplitudes change smoothly, by less than 2% per 0.01 step. Across it, they change by a
  step (median over the 27 v2 geometries, 1.45 relative to 1.44): +10% in the extinction maximum, +34% in the mean
  extinction beyond 1000 nm, +12% in scattering and +8% in absorption, which otherwise decreases with `n_top`. From 1.45
  to 1.46 the smooth trend resumes. The resonance position stays nearly linear in `n_top`. The step falls between two
  batches (1.44 in `campanha_p1`/`adensamento`, 1.45 in `campanha_p2`), but it is not a batch effect: the 1.43 → 1.44 and
  1.45 → 1.46 steps also cross batches and are smooth. The pilot (v1) shows the same step at 1.45. Models that interpolate in `n_top` across n ≈ 1.445
  should take it into account.
* For large particles (pilot, r = 140 nm), the extinction resonance moves towards or beyond the 1200 nm window edge in the
  fuel range, and bands can exchange. `ext_peak_nm_discrete` may then mark a different band.

## Recommendations for machine-learning use

* **Split by geometry, never by row.** The rows of one simulation form one spectrum, and one geometry contributes up to
  11 spectra. Random row splits leak information between training and test.
* The raw fluxes (`raw_*`) are provided for recomputation and verification. They are not intended as model inputs.
* For the sensor (inverse) problem, radius and height should not be inputs if the goal is a geometry-independent
  estimate of `n_top`.
* Refine the peak position (e.g. a parabola in frequency, as in the quick-start example) before computing sensitivity or
  linearity. With the 50-point grid, the discrete argmax gives a staircase.
* Tree ensembles (random forest, extra trees, boosting) return values close to the training levels of `n_top` and do not
  interpolate between them. Use continuous regressors (SVR, Gaussian processes, neural networks) to predict unseen
  levels.

## Simulation definitions

`simulation_definitions/<batch>/` holds one Tidy3D `Simulation` JSON per task (load with
`tidy3d.Simulation.from_file`) and a `manifest.csv` linking each task to its geometry, index and background task.
Definitions are given for the v2 batches (campanha_p1, adensamento, campanha_p2, convergencia_v2) and the v1 pilot and verification
batches. The v1 air campaign was generated in an earlier notebook. Its set-up is described above.

## Integrity

`CHECKSUMS.sha256` lists the SHA-256 of every file. In all files, `sigma_ext = sigma_scat + sigma_abs` holds to
< 10⁻⁶ µm², and no signal is missing.

## Citation

Cite this dataset with its DOI (see `CITATION.cff`):

> Nascimento de Oliveira, M. E., Guimarães, G. F., & Fernandes, C. A. R. (2026). *FDTD optical response of gold
> nanocylinders on silica in homogeneous media of refractive index 1.00-1.10 and 1.36-1.46* (Version 1.0.0) [Data set].
> Zenodo. https://doi.org/10.5281/zenodo.25503437

When results depend on the method, please also cite the related
article.

## Funding

This work received no specific funding.
