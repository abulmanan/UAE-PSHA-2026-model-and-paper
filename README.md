# UAE-PSHA-2026: a tested ensemble of the published UAE source models

OpenQuake-engine model (engine 3.26.2) for the United Arab Emirates and the
manuscript that describes it. This repository holds one model only: the
corrected model of 3 December 2026. Earlier versions of the model, their
results and the earlier manuscript files were removed on that day and remain
in the git history.

## Idea of the study

Published UAE hazard studies disagree mainly because they model the sources differently and weight their alternatives by opinion:

| Study | Crustal sources | Makran | Weights |
|---|---|---|---|
| Aldama-Bustos et al. (2009) | Area zones | Interface source, full or segmented | Expert |
| Sawires et al. (2020) | Sawires zones + smoothed seismicity + El-Hussain zones | Area zone Sh-08 | Subjective |
| Barakat et al. (2024) | Area zones + line faults (incl. Dibba, Oman Range Frontal) | Line fault | Subjective |

This model:
1. puts these representations into one logic tree as alternatives;
2. weights the crustal models with a pseudo-prospective test against the earthquake record;
3. quantifies how much each choice matters (re-weighted scenarios, weight ensemble, tornado analysis, sensitivity runs);
4. gives hazard maps and the ASCE 7-16 risk-targeted design parameters.

## Logic tree (4 x 9 x 60 = 2,160 branches)

| Level | Branches and weights |
|---|---|
| Crustal source model | A area zones 0.248; B faults + smoothed seismicity 0.243; C adaptive smoothed seismicity 0.260; D zones + faults 0.249 |
| Makran subduction | M1 3-D interface 0.253 (five branches); M2 line fault 0.504 (three coupling values); M3 area zone 0.242 |
| Ground motion, shallow crust | Zafarani et al. (2018) 0.33; Abrahamson et al. (2014) 0.33; Kotha et al. (2020) 0.34 in three branches |
| Ground motion, interface | Parker et al. (2020) 0.34; Kuehn et al. (2020) 0.33; Abrahamson and Gulerce (2020) 0.33 |
| Ground motion, intraslab | Zhao et al. (2006), Parker et al. (2020), Kuehn et al. (2020), Abrahamson and Gulerce (2020), 0.25 each |

The Dibba and Oman Range Frontal faults (Barakat et al. 2024) and the
intermediate-depth zones IN-01 and IN-02 are part of every branch.

## Mean hazard on rock (Vs30 = 760 m/s), run of 3 December 2026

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

## Files

| Path | Content |
|---|---|
| `model_v2/model/` | The OpenQuake input model: source models (`ssm/`), logic trees, job files for the 8 cities, the 10 grid blocks, long periods and deaggregation, `run_all.bat` |
| `model_v2/scripts/` | Scripts that build the model from the data (`build_model.py`), check it (`verify_model.py`), prepare the sensitivity jobs and post-process a run (`postprocess_all.py`) |
| `model_v2/results/`, `model_v2/model/results_design_values/`, `model_v2/model/postprocess_results/` | Result tables of the run of 3 December 2026 |
| `model_v2/README.md` | Why the model was rebuilt, how to run it and how to post-process a run |
| `model_v2/engine_issue_shared_sources/` | Small example of the engine behaviour that made the rebuild necessary |
| `postprocess.py`, `make_design_values.py`, `make_design_maps.py`, `cities_order.csv` | Post-processing scripts called by `postprocess_all.py` |
| `build_scripts_and_data.zip` | Site grid and job template used by `model_v2/scripts/make_v2_jobs.py` for the grid jobs |
| `openquake_3.26.2_bug_report*.{md,txt}` | Note on the engine: jobs with more sites than `max_sites_disagg` omitted source groups |
| `paper_methodology/submission_AJGS/` | The manuscript (`Manuscript.docx`, `Manuscript.pdf`), figures `Fig1.tif`-`Fig17.tif`, Online Resource 1 (`ESM_1.pdf`), Online Resource 2 (`ESM_2.csv`, gridded values) and the cover letter |

## How to run

    cd model_v2\model
    run_all.bat
    python ..\scripts\postprocess_all.py

Details: [model_v2/README.md](model_v2/README.md).
