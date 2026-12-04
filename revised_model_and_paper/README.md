# Revised model and revised paper (4 December 2026)

This folder holds the revision prepared after the manuscript was submitted to the
Journal of Asian Earth Sciences. The submitted model (`../model_v2`) and the
submitted files are not changed.

| Path | Content |
|---|---|
| `model_v3/` | The revised OpenQuake model, its scripts and the result tables of the run of 4 December 2026 (see `model_v3/README.md`) |
| `postprocess.py`, `make_design_values.py`, `make_design_maps.py`, `cities_order.csv`, `build_scripts_and_data.zip` | Copies of the post-processing scripts and of the grid template, so that this folder runs on its own (`postprocess.py` also reports the Dibba level) |
| `paper/submission/` | The revised files: `Manuscript_revised.docx/.pdf`, `Highlights_revised.docx`, `ESM_1.docx/.pdf` (Online Resource 1), `ESM_2.csv` (gridded values), `Fig1.tif`–`Fig17.tif` |
| `paper/Summary_of_changes.md` | What changed in the model, the results and the text |
| `paper/` | The scripts that build the paper from the result tables (below) |

## What changed in the model

1. The 3-D Makran interface (M1) ends at the Zendan–Minab fault system (57.3–57.6°E) instead of Musandam.
2. The trace of the Dibba fault is a logic-tree level: digitised trace (293 km) or its central part (64 km), 0.5 / 0.5.

The logic tree has 4,320 branches. The test of the crustal models and their weights are unchanged.

## How to run the model

    cd model_v3\model
    run_all.bat                                  (about 1 hour on 32 threads)
    python ..\scripts\postprocess_all.py         (OpenQuake python)

## How to build the paper

    cd paper
    powershell -ExecutionPolicy Bypass -File build_paper.ps1     (figures, manuscript, Online Resource 1; needs Microsoft Word)
    python make_submission.py                                     (collects the files in paper\submission)

| Script | Purpose |
|---|---|
| `paper/figures/make_map_figures.py` | Fig. 1 (needs `etopo60.nc`, downloaded from NOAA if missing, and the world map of QGIS) |
| `paper/figures/make_block_diagram.py` | Fig. 6: panel (a) is redrawn; panel (b) is taken from the submitted figure (`Fig6_submitted.tif`) |
| `paper/figures/make_result_figures.py` | Figs. 7 and 9–17 |
| `paper/manuscript_tables.py` | The tables of the manuscript from the result tables |
| `paper/text_edits.py` | The numbers and result statements of the text (written from `paper_numbers.py`) |
| `paper/build_manuscript.py` | Applies the model description, tables, text and figures to `source/Manuscript_JAES_submitted.docx` |
| `paper/make_esm.py` | Online Resource 1 as HTML (Tables S1–S13 and the detailed methods) |
| `paper/paper_numbers.py` | Lists every number of the text that depends on the run |

Figures 2, 3, 4, 5 and 8 do not depend on the revision and are the submitted files.
`text_edits.py` holds the numbers of this run as text: after another run, compare
`python paper_numbers.py` with it before rebuilding.
