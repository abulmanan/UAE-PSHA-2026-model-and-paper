# CURRENT MODEL: 3 December 2026 (corrected after the audit)

**The result tables in `results/`, `model/results_design_values/` and
`model/postprocess_results/` are from the run of 3 December 2026 with this model
(OpenQuake 3.26.2, calculations 86-110, listed in `results/calculations_used.csv`).**
The folders `results_cities/`, `results_design_values/` and
`results_design_values_grid/` next to this file, and every run described in the
lower part of this file, are from the defective model of 30 November and are
superseded; do not quote them.

Mean hazard on rock (Vs30 = 760 m/s) from this run:

| City | PGA 475 yr (g) | PGA 2475 yr (g) | S_S (g) | S_1 (g) |
|---|---|---|---|---|
| Abu Dhabi | 0.029 | 0.045 | 0.132 | 0.064 |
| Al Ain | 0.107 | 0.230 | 0.538 | 0.176 |
| Dubai | 0.067 | 0.113 | 0.295 | 0.111 |
| Sharjah | 0.086 | 0.153 | 0.384 | 0.125 |
| Ajman | 0.099 | 0.182 | 0.449 | 0.134 |
| Umm Al Quwain | 0.125 | 0.235 | 0.566 | 0.151 |
| Ras Al Khaimah | 0.148 | 0.296 | 0.709 | 0.211 |
| Fujairah | 0.122 | 0.240 | 0.564 | 0.171 |

## Why the model was rebuilt

An audit on 3 December found that the engine had not computed the logic tree
described in the paper:

1. **Shared sources were dropped (the main defect).** In OpenQuake 3.26.2 a
   source that is identical (same id, same content) in several `sourceModel`
   files is attached to the first file only when the logic tree also has an
   `extendModel` level (`hazardlib/source_reader.py`, `reduce_sources`). The
   intraslab zones, the Dibba and Oman Range Frontal faults and zones Sh-01,
   Sh-06 to Sh-10 were therefore counted in model A only, the 40 GEM/EMME
   faults in model B only, and model D ran with zones Sh-02 to Sh-05 alone.
   The 2475-year PGA of model D alone was 0.031 g at Al Ain against 0.179 g
   for model A. Minimal reproduction: `engine_issue_shared_sources/`.
   **Fix:** every source id now carries the letter of its crustal model
   (`Sh-01_A`, `IN-01_B`, `F_ME_IR122_D`, `F_BAR_Dibba_C`) or its Makran case
   (`MKRN_W_c005`), so nothing is shared.
2. **Recurrence of the characteristic sources.** The XML carried
   `YoungsCoppersmithMFD` nodes with `totalMomentRate`, which the engine
   expands differently from the rates tabulated by the build script: the Oman
   Range Frontal fault ran with 74.5 % of its moment rate (225 yr instead of
   168 yr for Mw ≥ 6.5) and the M2 line fault with 117 %. **Fix:** the
   moment-balanced rates are written as `incrementalMFD`.
3. **Makran weights.** The western length of the M2 line fault was 461 km
   instead of 340 km (split point appended at the wrong end), and the footprint
   polygon used to count interface earthquakes was self-intersecting. Both are
   fixed. The 24 September 2013 Mw 7.8 Balochistan earthquake now falls inside
   the footprint; it is a strike-slip rupture of the Hoshab fault in the
   overriding wedge (Avouac et al. 2014), not an interface event, and is
   excluded explicitly (`NOT_INTERFACE` in step 3). New weights: line fault
   0.504, area zone 0.242, 3-D interface 0.253 (before 0.447 / 0.270 / 0.283).
   `scripts/makran_weights.csv` also gives the weights with that event counted
   (area zone 0.60).
4. **Catalogue.** `scripts/data/catalogue_*.csv` are now the published
   mainshock catalogue of Sawires et al. (2019) exactly (1,381 events with
   Mw ≥ 4.0; `scripts/make_catalogue_sawires.py`). The earlier files had lost
   17 published mainshocks in a second declustering pass (1,364). The test
   period now holds 59 earthquakes of Mw ≥ 5.0 (before 57).
5. **Smoothed seismicity.** The cell rates are normalised with the truncation
   term of the Gutenberg-Richter relation, so that models B and C carry the
   observed rate of Mw ≥ 5.0 (before 3-11 % low, depending on the zone).

6. **One ground-motion model gave no crustal hazard (found on 3 December from
   the first run of the rebuilt model).** With `sites_csv` the engine does not
   use the vs30, z1pt0 and z2pt5 columns of the sites file: it replaces them
   by the reference values of the job file (`calculators/base.py`,
   `prefer_global_site_params`). The job files gave `reference_vs30_value`
   but no reference depths, so z1pt0 and z2pt5 became NaN, the mean of
   Abrahamson et al. (2014) became NaN, and that branch (weight 0.33 of the
   crustal ground-motion models; 0.49 in the long-period tree) contributed
   **no hazard from crustal sources**, without any message. All earlier runs
   were affected, including the run of 30 November: at Al Ain the 2475-year
   PGA of that branch was 0.026 g against about 0.2 g for the other two
   models. **Fix:** `reference_depth_to_1pt0km_per_sec = -999` and
   `reference_depth_to_2pt5km_per_sec = -999` in every job file (basin depth
   not known: each model uses its own reference depth for Vs30 760 m/s, no
   basin term). `verify_model.py` now checks that every ground-motion model
   returns finite values at the sites as the engine prepares them.

New crustal weights from the test: A 0.248, B 0.243, C 0.260, D 0.249
(`scripts/model_test_results.csv`). Fault coupling unchanged (0.659, 8 events).

Unchanged on purpose: Mw 5.0-5.5 is taken as complete from 1960 (Sawires et al.
2019 give 1945; reason in Online Resource 1); the zones keep the published
rates, b and Mmax; ground-motion logic tree; job settings.

Known and not changed: the UAE faults start at Mw 6.0 while zone Sh-09 runs to
Mw 6.2 (small overlap, 2.5e-4 and 7.1e-4 events/yr); with `ps_grid_spacing = 25`
the engine sets `pointsource_distance = 40 km`.

## How to run (any PC with the OpenQuake engine 3.26.2)

    git pull
    cd model_v2\model
    run_all.bat              (everything: cities, 10 grid blocks, long periods, 11 sensitivity models, deaggregation)
    run_all.bat cities       (the 8-city run only)

`run_all.bat` rebuilds the sensitivity copies (`sens\`, not kept in git), runs
`scripts\verify_model.py` and stops if a check fails. The check confirms, among
other things, that each of the 36 source-model paths carries exactly the sources
of its two files (17 source groups; the defective model had 14) and that every
ground-motion model returns finite values at the sites. Progress:
`run_all_log.txt`; calculation ids: `run_all_calcs.txt` (or `oq engine --lhc`).

To rebuild the model from the data: `python scripts\build_model.py` (OpenQuake
python; about one minute). The catalogue is rebuilt separately with
`python scripts\make_catalogue_sawires.py <Sawires .xls>` (needs xlrd).

## After the run

    python model_v2\scripts\postprocess_all.py

(OpenQuake python, from any folder.) The script reads the calculation ids from
the engine log of the run (`model\run_all_engine.txt`; for every job the newest
calculation that was stored completely), runs every post-processing script
(`postprocess.py`, `make_design_values.py`, `make_design_maps.py` and the
scripts in `scripts/`), writes the ids to `results/calculations_used.csv` and
ends with a check that all crustal ground-motion branches contribute at every
city. Exit code 0 = all tables written and the check passed. On another PC the
calculation ids differ; the result tables must agree with the ones in git to
the printed precision.

The sections below describe the earlier versions and are kept for the record.

---

# Model v2 (2026-11-30): revision after peer review

The model of the paper as revised. Same logic tree as the merged-catalogue
model (`../catalogue_rebuild`), with three changes:

1. **Leakage-free weights of the crustal models.** All four models are learnt
   from the catalogue up to 2010 with the same procedure (zone activity rates
   by maximum likelihood with the published b, Mmax and geometry; smoothed
   seismicity 1975–2010; kernel tuning 1975–2000 → 2001–2010; fault coupling
   1900–2010) and tested once on 2011.0–2026.90 (Mw ≥ 5, joint Poisson
   likelihood over cells × magnitude bins, every event counted once). Weights
   A 0.239, B 0.253, C 0.269, D 0.239. The earlier second test (Mw ≥ 6 since
   1920) overlapped both the first test and the coupling calibration and is
   dropped. The final source models apply the same procedure to the whole
   catalogue.
2. **Uniform fault coupling.** χ = 0.516 (8 events of Mw ≥ 6.5 outside the
   Makran, 1900–2026.9), applied to the 40 GEM/EMME faults *and* to the Dibba
   and Oman Range Frontal faults (before: full slip rate). The 0.645 of the
   2026-11-28 merged model counted two pre-1900 historical events in a
   1900–2026 rate.
3. **Unique fault ids** (the two ME_IR30 segments) and the catalogue end date
   (ComCat extracted 2026-11-25 = 2026.90) stated.

## Runs (OpenQuake 3.26.2, rock Vs30 760)

| calc | job | content |
|---|---|---|
| 130 | `model/job.ini` | 8 cities, all 2,160 branches kept |
| 131–140 | `model/job_grid_XX.ini` | grid, 10 blocks of 281 sites |
| 141 | `model/job_longperiod.ini` | cities, SA 3–8 s, GMPEs defined to 8 s |
| 142, 143 | `model/sens/coupling_low`, `coupling_high` | fault coupling at the 95 % Poisson bounds |
| 149, 150 | `model/sens/fault_mmax_minus`, `fault_mmax_plus` | fault Mmax ± 0.3 at constant moment rate, all faults incl. Dibba and Oman Range Frontal |
| 148 | `model/job_deagg.ini` | cities, M–R–ε and TRT deaggregation, mean of all branches |
| 146, 147 | `model/sens/no_uae_faults`, `no_faults` | source split (faults removed) |

`model/run_v2.bat` runs them in this order. `disagg_by_src` was not usable
(NaN rates for about 20 % of the sources, sums not closing), so the source
contributions come from the deaggregation (tectonic regions) and the two
fault-removal runs.

## Scripts (`scripts/`, OpenQuake python)

| script | does |
|---|---|
| `step2_sources_v2.py` | crustal models, test, weights (`model_test_results.csv`, `weights.json`, `zone_rates_refit.csv`, `faults_used.csv`) |
| `step3_makran_and_uae_faults_v2.py` | Makran alternatives and weights, UAE faults with the crustal coupling |
| `make_v2_jobs.py` | grid, long-period, deaggregation and sensitivity jobs |
| `weight_sensitivity.py 130` | Makran priors and crustal weights, by re-weighting calc 130 |
| `rtgm_check.py 130` | independent RTGM recomputation, Dubai worked example |
| `oq_verification.py 130 131,...,140` | source groups, logic trees, city vs grid curves |
| `v2_summaries.py lp/sens/deagg/src` | long periods, sensitivity runs, deaggregation, source shares |

Post-processing with the repository scripts: `postprocess.py 130` →
`results_cities/`; `make_design_values.py 130` → `results_design_values/`
(R1–R4, now with the SDC for Risk Category IV); `make_design_maps.py
131,...,140` → `results_design_values_grid/` (R5, R6; grid sites outside the
emirates are listed by country, "Outside the UAE (Oman)" etc., or "(sea)").

## Paper

`../paper_methodology`: `make_paper_figures.py model_v2`,
`make_results_figures.py model_v2/model/results_design_values
model_v2/model/postprocess_results model_v2/results`, `make_paper_doc.py
model_v2`; the submission file `UAE_PSHA_2026_Manuscript.docx` is the html
placed in the author's journal template (Word).

Final run (calcs 130–150): intraslab zones IN-01/IN-02 with the published
polygons (`Proposed_Sources_Deep_Sawires_UAE.shp`), Makran area source M3 with
the re-estimated Sh-08 rate (`step3_makran_and_uae_faults_v2.py` reads it from
`model/ssm/sm_A_zones.xml`), deaggregation with `coordinate_bin_width = 40`.
Calc 144 (first Mmax − 0.3 attempt) failed: the Youngs–Coppersmith GR part of
the Oman Range Frontal fault became narrower than one bin; the whole
distribution is now shifted (calcs 149, 150).

Supporting analyses (Appendix B of the manuscript):

| calc | job | content |
|---|---|---|
| 151 | `model/sens/crust_cut200` | crustal sources cut at 200 km, all branches kept |
| 152, 153 | `model/sens/trace_ne`, `trace_sw` | Dibba and Oman Range Frontal traces shifted 5 km |
| 154 | `model/job_longperiod_rlzs.ini` | long-period tree, all branches kept |

| script | output (`results/`) |
|---|---|
| `make_review2_jobs.py` | the jobs above |
| `review2_tests.py` | `test_consistency.csv` (N-, conditional L-, S-, M-tests), `test_weight_variants.csv`, `test_rates_by_period.csv` |
| `review2_analyses.py 130 148` | `rtgm_beta_sensitivity.csv`, `deagg_distance_shares.csv`, `fault_selection.csv`, `coupling_events.csv`, `makran_likelihood.csv`, `gmpe_weights_main_lp.csv`, `recent_rate_sensitivity.csv` |
| `review2_runs.py 130 151 152 153 154` | `gmpe_distance_cut.csv`, `trace_shift.csv`, `makran_longperiod.csv` |

Reconciliation with Sawires et al. (2020) (manuscript Section 4.7, Table 24):
calc 155 = `model/sens/published_rates` (Sawires zones and Makran area zone with
the published activity rates); `reconcile_sawires.py 130 155` →
`results/reconcile_sawires.csv`.

## Final model (calcs 156–180, 30 November 2026)

Data and parameters:
- catalogue: Sawires et al. (2019) only, to 12 May 2019 (`scripts/data/catalogue_*.csv`;
  the earlier merged ComCat versions are kept as `*_merged_comcat.csv`);
- completeness: Mw 4.5 from 2007, 5.0 from 1960, 5.5/6.0/6.5 from 1920
  (Sawires 2019 Table 1, checked against the catalogue rates);
- zones: published geometry, rates, b and Mmax of Sawires et al. (2019); rates
  re-estimated with Eq. (1) only in the test (to 2010) and as a sensitivity case;
- Dibba and Oman Range Frontal faults (Barakat et al. 2024) in all four crustal models;
- fault coupling and Makran likelihood from Mw >= 6.5 since 1920.

| calc | job |
|---|---|
| 156 | `model/job.ini` (cities, all branches) |
| 157–166 | `model/job_grid_00..09.ini` |
| 167, 168 | `model/job_longperiod.ini`, `job_longperiod_rlzs.ini` |
| 169–172 | `sens/coupling_low`, `coupling_high`, `fault_mmax_minus`, `fault_mmax_plus` |
| 173, 174 | `sens/no_uae_faults`, `no_faults` (source split) |
| 175 | `sens/crust_cut200` |
| 176, 177 | `sens/trace_ne`, `trace_sw` |
| 178 | `sens/reestimated_rates` |
| 179 | `sens/elhussain_sh09` (Sh-09 with the El-Hussain et al. 2018 rate) |
| 180 | `model/job_deagg.ini` |

Batch: `model/run_final.bat`. Post-processing: `postprocess.py 156`,
`make_design_values.py 156`, `make_design_maps.py 157,...,166`,
`scripts/weight_sensitivity.py 156`, `rtgm_check.py 156`,
`oq_verification.py 156 157,...,166`, `v2_summaries.py lp 167 156 / sens 156
coupling_low=169 coupling_high=170 fault_mmax_minus=171 fault_mmax_plus=172
reestimated_rates=178 elhussain_sh09=179 / deagg 180 / src 156 173 174`,
`review2_tests.py`, `review2_analyses.py 156 180`, `review2_runs.py 156 175 176 177 168`,
`reconcile_sawires.py 156`. Earlier calc ids in this file refer to superseded runs.
