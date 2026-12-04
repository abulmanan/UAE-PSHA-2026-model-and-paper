# REVISED MODEL (model_v3): 4 December 2026

This folder is a copy of `model_v2` (the model of the submitted manuscript) with two changes:

1. **Western end of the 3-D Makran interface (M1).** In the EMME14/GEM geometry the edges of the interface
   continue west of the Zendan-Minab fault system to 55.95 E, 26.40 N (Musandam), 39 km from Ras Al Khaimah.
   The interface now ends at the Zendan-Minab fault system (57.3-57.6 E), where the line fault M2 also ends.
   The footprint used for the Makran weights and for the calibration of the fault coupling is changed in the
   same way (`step3_makran_and_uae_faults_v2.py`, `step2_sources_v2.py`, `review2_tests.py`, `review2_analyses.py`).
2. **Trace of the Dibba fault as a logic-tree level.** The digitised trace is 293 km long (Strait of Hormuz to
   55.30 E, 24.05 N). A second branch uses its central part only (64 km), with the same slip rate and Mmax;
   weights 0.5 / 0.5 (judgement). The Dibba fault is taken out of the four crustal files and added through a
   second `extendModel` level (`ssm/dibba_long.xml`, `ssm/dibba_short.xml`). The Oman Range Frontal fault
   stays in every crustal file.

Logic tree: 4 crustal models x 9 Makran branches x 2 Dibba traces x 60 ground-motion combinations = 4,320
branches (19 source groups). Crustal weights are unchanged (0.248 / 0.243 / 0.260 / 0.249); Makran weights:
3-D interface 0.284, line fault 0.484, area zone 0.232.

**The result tables in `results/`, `model/results_design_values/` and `model/postprocess_results/` are from
the run of 4 December 2026 with this model (OpenQuake 3.26.2, calculations 181-205, listed in
`results/calculations_used.csv`).**

Mean hazard on rock (Vs30 = 760 m/s), with the values of `model_v2` in brackets:

| City | PGA 475 yr (g) | PGA 2475 yr (g) | S_S (g) | S_1 (g) |
|---|---|---|---|---|
| Abu Dhabi | 0.029 (0.029) | 0.044 (0.045) | 0.129 (0.132) | 0.061 (0.064) |
| Al Ain | 0.104 (0.107) | 0.227 (0.230) | 0.529 (0.538) | 0.169 (0.176) |
| Dubai | 0.066 (0.067) | 0.110 (0.113) | 0.288 (0.295) | 0.105 (0.111) |
| Sharjah | 0.084 (0.086) | 0.149 (0.153) | 0.377 (0.384) | 0.118 (0.125) |
| Ajman | 0.097 (0.099) | 0.179 (0.182) | 0.441 (0.449) | 0.128 (0.134) |
| Umm Al Quwain | 0.123 (0.125) | 0.231 (0.235) | 0.559 (0.566) | 0.144 (0.151) |
| Ras Al Khaimah | 0.145 (0.148) | 0.286 (0.296) | 0.687 (0.709) | 0.200 (0.211) |
| Fujairah | 0.118 (0.122) | 0.228 (0.240) | 0.537 (0.564) | 0.158 (0.171) |

Other changes to the scripts: `postprocess_all.py` reads engine logs whose lines carry a host tag
(`#181 HAW WARNING]`) and also runs `review2_tests_fixedN.py` (conditional L- and S-test with the number of
events fixed, used in Table 8 of the paper); `postprocess.py` adds the Dibba level to the sensitivity table.

The sections below are those of `model_v2` and describe the rebuild of 3 December 2026, on which this model
is based. Where they say `model_v2`, read `model_v3` for this folder; the engine now reports 72 source-model
paths and 4,320 end branches.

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

Earlier versions of the model and their results were removed from the repository
on 3 December 2026; they remain in the git history.
