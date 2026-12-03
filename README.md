# UAE-PSHA-2026: a tested ensemble of the published UAE source models

> **Current model and results: [model_v2/](model_v2/README.md), run of 3 December 2026.**
> The text below describes the first version of the model; its weights, numbers and file names are superseded.

OpenQuake-engine model (engine 3.26.2) for the United Arab Emirates.

## Idea of the study

Published UAE hazard studies disagree mainly because they model the sources differently and weight their alternatives by opinion:

| Study | Crustal sources | Makran | Weights |
|---|---|---|---|
| Aldama-Bustos et al. (2009) | Area zones | Interface source, full or segmented, Youngs–Coppersmith (YC) | Expert |
| Sawires et al. (2020, 2024) | Sawires zones + Frankel smoothed seismicity + El-Hussain zones | Area zone Sh-08 | 0.4 / 0.4 / 0.2, subjective |
| Barakat et al. (2024) | Area zones + line faults (incl. Dibba, Oman Range Frontal) | Line fault, 13 mm/yr, Mmax 8.55 | 60 / 40, subjective |

This model:
1. **Puts all these representations into one logic tree as alternatives.**
2. **Weights them with data** (likelihood tests against the catalogue) instead of opinion.
3. **Quantifies how much the choice matters:** re-weighted scenarios, an ensemble range and a tornado plot.
4. **Delivers risk-targeted design motions** for 8 cities (Luco et al. 2007; ASCE 7-16, which the Dubai Building Code adopts).

## Logic tree

**Crustal source models** (one is chosen per path; deep zones IN-01 and IN-02 are in all of them). Weights come from CSEP-style tests (`model_test_results.csv`):

| Branch | Model | Weight |
|---|---|---|
| A | Sawires zones (rates corrected) | 0.199 |
| B | 42 line faults + smoothed background (Frankel kernel) | 0.266 |
| C | Adaptive smoothed seismicity (Helmstetter 2007) | 0.318 |
| D | Sawires zones (≤ Mw 6.5) + 42 line faults | 0.217 |

The 42 faults are 40 GEM/EMME faults (slip-rate moment, coupling 0.58 calibrated to the catalogue) plus **Dibba** and **Oman Range Frontal** from Barakat Table 2 (YC, full slip rate). The traces of these two are digitised from Barakat Fig. 2c and are approximate.

**Makran** (one representation per path). Weight = prior × Poisson likelihood of the observed Makran Mw ≥ 6.5 events, 1900–2026 (`makran_weights.csv`):

| Representation | Branches | Weight |
|---|---|---|
| M1 3-D interface (15–60 km), GPS convergence × coupling | segmented / full × 0.05 / 0.15 / 0.30 | 0.286 |
| M2 line fault as Barakat (13 mm/yr, Mmax 8.55) | × coupling 0.05 / 0.15 / 0.30 | 0.558 |
| M3 area zone Sh-08 as Sawires (Mmax 8.1) | – | 0.156 |

The test rests on a single event (1945 Mw 8.1, eastern Makran). This is weak evidence: state it, and rely on the ensemble range, which covers equal weights too.

**GMPEs:**

| Tectonic type | Models | Weights |
|---|---|---|
| Crust | Zafarani 2018, ASK14, Kotha 2020 (3 c3 branches) | 0.33 / 0.33 / 0.34 |
| Interface | NGA-Sub: Parker, Kuehn, Abrahamson-Gülerce 2020 | – |
| Intraslab | Zhao 2006 + 3 NGA-Sub | 0.25 each |

Total: 4 × 9 × 60 = **2,160 branches**.

## Files

| File | Purpose |
|---|---|
| `1_UAE2026_cities_all_branches.zip` | **Run 1.** 8 cities, rock (Vs30 760), every branch kept. This is the input to `postprocess.py`. A few minutes. |
| `2_UAE2026_UAE_map_10chunks.zip` | **Run 2.** 2,810 sites with site V<sub>S30</sub> (GEM 2026 site model), split into 10 jobs (see the engine note below). Unzip it into its own folder and run `run_map_chunks.bat`. Corrected 2026-11-28: the jobs now use `site_model_file`, see the erratum below. 2-3 h. |
| `postprocess.py`, `cities_order.csv` | Scenarios, ensemble, tornado and risk-targeted spectra from run 1. |
| `results_cities_run71/` | Results of run 1 already computed (calc 71, 2026-11-27). |
| `results_design_values/` | Design values (rock) of the original ComCat-catalogue model: see the list below. **Superseded by `catalogue_rebuild/results_design_values_merged/`** (same files, merged-catalogue model), which the paper now uses. |
| `make_design_values.py`, `make_design_maps.py` | Produce `results_design_values` from the city run and from the rock-grid chunk runs. |
| `paper_methodology/` | The paper. The submission package for the Arabian Journal of Geosciences is in `submission_AJGS/` (`Manuscript.docx` double-spaced, `ESM_1.pdf` = Online Resource 1 with supporting tables and detailed methods, `ESM_2.csv` = gridded values, `Fig1.tif`-`Fig15.tif`, cover letter). Build chain: `make_paper_figures.py`, `make_results_figures.py` -> `make_paper_doc.py ../model_v2` (journal style, `shorten.py` moves detailed derivations to the Online Resource) -> `word_build/prep_html.py` -> `word_build/build_journal_docx.ps1 -double` -> `word_build/make_submission.py`. The article text is generated as `Methodology_UAE_PSHA_2026.html` (and `ESM_1.html`), its figures (PNG 600 dpi + vector PDF), and the scripts that build them: `make_paper_figures.py` (Figs. 1-7) and `make_results_figures.py` (result figures, from the R1-R6 and postprocess tables) in the common style of `paper_style.py`, then `make_paper_doc.py` (text and tables). Rebuilt 2026-11-30 on the merged-catalogue model. |
| `catalogue_rebuild/` | Catalogue rebuilt on the Sawires et al. (2019) multi-agency backbone with a ComCat margin, the source models and weights re-derived from it, and the city and grid hazard on that model. See its README. |

Contents of `results_design_values/`:

| File | Content |
|---|---|
| R1 | Hazard for 10, 5 and 2 % in 50 yr |
| R2 | Uniform hazard spectra |
| R3 | ASCE 7-16 S<sub>S</sub>, S<sub>1</sub>, PGA<sub>M</sub> |
| R4 | Site Classes B–D: S<sub>DS</sub>, S<sub>D1</sub>, SDC |
| R5 | Values at all 2,810 grid sites |
| R6 | Range per emirate |
| FigR* | Maps and figures |
| `faults_shapefile/UAE2026_faults_all.shp` | The 42 crustal faults (B, D). |
| `faults_shapefile/UAE2026_makran_{3d,line,area}.shp` | The three Makran representations. |
| `build_scripts_and_data.zip` | Everything that generates the model: catalogue (step 1), crustal models and tests (step 2), Makran alternatives and UAE faults (step 3). |

## How to run (OpenQuake console)

```
cd /d "D:\ABDUL MANAN CHAWLA PROJECTS\CLASSICAL PSHA\UAE PSHA 2026 MODEL"
oq engine --run 1_UAE2026_cities_all_branches.zip
python postprocess.py <calc_id printed at the end of the run>
python make_design_values.py <same calc_id>
```

Do not add `--exports csv` to run 1. It would export 2,160 separate curves; `postprocess.py` reads the results directly.

For the site-V<sub>S30</sub> map, unzip `2_UAE2026_UAE_map_10chunks.zip` into its own folder and run `run_map_chunks.bat` from the OpenQuake console in that folder.

## IMPORTANT – OpenQuake 3.26.2 issue

When a job has more sites than `max_sites_disagg` (default about 10), the engine switches from the "classical_disagg" path to the "classical" path. For this model, the classical path saves only 11 of the 14 source groups. The hazard then comes out about 3 times too low, with no error message.

This was verified on 2026-11-27 (Dubai PGA, 475 yr):

| Run | Dubai PGA, 475 yr |
|---|---|
| 8 sites | 0.046 g |
| 8 sites + 300 grid sites | 0.015 g |
| Same 308 sites with `max_sites_disagg = 400` | 0.046 g |

What this means for the files here:
- Every job sets `max_sites_disagg` to at least its number of sites.
- The UAE grid is run in chunks of 281 sites.
- `make_design_maps.py` refuses any calculation that ran on the classical path.
- Report this to the OpenQuake developers, and mention the check in the paper.

## Erratum 2026-11-28 – the map jobs did not apply the site V<sub>S30</sub>

The ten map jobs gave the grid with `sites_csv = mapchunks/sites_XX.csv` and kept
`reference_vs30_value = 760.0`. In OpenQuake 3.26.2 a `sites_csv` with site
columns sets the internal flag `prefer_global_site_params`, and because a
reference value is present the engine then overrides the per-site columns
(`openquake/calculators/base.py`, `set_global_params`). The stored site
collection of every chunk has V<sub>S30</sub> 760 at all 2,810 sites and NaN
z1pt0 / z2pt5, although the csv values (V<sub>S30</sub> 180–900) are stored as
`site_model`. **Every "site V<sub>S30</sub> map" computed before this date is a
rock map on the same 2,810 points as the rock grid.** Any statement that the
maps use the GEM 2026 site conditions (paper, `make_paper_doc.py` lines 179 and
353) is not what was computed.

Fix, applied to `2_UAE2026_UAE_map_10chunks.zip` and to
`catalogue_rebuild/merged_model/2_UAE2026_UAE_map_10chunks_merged.zip`:
`site_model_file = mapchunks/sites_XX.csv` instead of `sites_csv`, and no
`reference_vs30_*` lines. A dry load of the corrected jobs returns 220–222
distinct V<sub>S30</sub> values per chunk and no NaN depths. The corrected jobs
have **not** been run yet; `make_design_maps.py` can post-process them, but its
output labels ("rock") then have to be changed.

Check any calculation with:

```
from openquake.commonlib import datastore
sc = datastore.read(<calc_id>)['sitecol']; print(sc.vs30.min(), sc.vs30.max())
```

The city job (`1_UAE2026_cities_all_branches.zip`) has the same construction
but is meant to be rock: V<sub>S30</sub> 760 is applied as intended, while the
z1pt0 / z2pt5 of its csv are ignored and the GMPEs use their own V<sub>S30</sub>-based
defaults. The rock grid (`job_rock_grid.ini` in `build_scripts_and_data.zip`)
likewise. Neither result changes.

## Outputs of postprocess.py

| File | Content |
|---|---|
| `1_scenarios_UHS.csv`, `fig1` | UHS at 475 and 2475 yr under the weights of this study (S1), compared with Sawires-type (S2), Barakat-type (S3), Aldama-Bustos-type (S4), equal (S5) and fault-dominant (S6) weighting of the same branches |
| `2_ensemble_range.csv`, `fig2` | 5 / 50 / 95 % of the mean hazard over 5,000 random weight sets (Dirichlet around the tested weights) |
| `3_tornado_branches.csv`, `fig3_*` | Hazard with each branch alone; the spread for each decision |
| `4_risk_targeted.csv`, `4_design_parameters_rock.csv`, `fig4` | Risk-targeted MCE_R: RTGM (β 0.6, 10 % collapse at RTGM, 1 % in 50 yr) × max-direction factor; Ss, S1, SDS, SD1 for rock (B/C). Site coefficients still have to be applied. The ASCE deterministic cap is not applied. |

## Main results (run 71, rock)

| City | PGA 475 yr | PGA 2475 yr | 2475 yr ensemble 5–95 % | Ss (MCE_R) | S1 (MCE_R) |
|---|---|---|---|---|---|
| Abu Dhabi | 0.025 | 0.039 | 0.036–0.040 | 0.115 | 0.053 |
| Dubai | 0.046 | 0.077 | 0.070–0.083 | 0.221 | 0.091 |
| Sharjah | 0.055 | 0.100 | 0.090–0.107 | 0.273 | 0.101 |
| Ajman | 0.062 | 0.119 | 0.106–0.128 | 0.314 | 0.108 |
| Umm Al Quwain | 0.077 | 0.154 | 0.135–0.168 | 0.393 | 0.121 |
| Ras Al Khaimah | 0.094 | 0.200 | 0.172–0.221 | 0.492 | 0.152 |
| Fujairah | 0.074 | 0.168 | 0.146–0.188 | 0.396 | 0.127 |
| Al Ain | 0.048 | 0.121 | 0.099–0.139 | 0.286 | 0.097 |

For comparison, Barakat (2024) gives a 2475-yr PGA of 0.215 g for Ras Al Khaimah, and Dubai Municipality gives 0.054 g at 475 yr for Dubai.

**Tornado (Dubai, 2475 yr):**
- The crustal GMPE dominates (0.038–0.095 g PGA), followed by the crustal source model (0.049–0.088 g).
- At SA(1.0 s), the Makran branch is second (0.068–0.107 g). Long-period hazard depends on how Makran is modelled.

## Limitations to state

- **Catalogue:** USGS ComCat only, with mb→Mw from Shahvar et al. (2013). Verify the coefficients.
- **Model A** is not fully prospective in the tests.
- **All models under-forecast the 2011–2026 count of Mw ≥ 5** (rising recorded rates).
- **The Makran weights rest on one event**, and the fault coupling (0.58) on 9 events.
- **The Dibba and Oman Range Frontal traces are digitised from a small figure.** The EMME faults carry no dip direction.
- **The risk-targeted values use the generic ASCE fragility (β 0.6).** No deterministic cap and no site coefficients are applied.
