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
