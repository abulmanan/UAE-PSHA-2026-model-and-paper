# Catalogue rebuild: Sawires backbone + ComCat margin

Answers the data-provenance criticism in `UAE_Seismic_Hazard_Studies_Compared.docx`:
the branch weights are likelihood scores against the catalogue, so a ComCat-only
catalogue makes them ComCat-driven. Sawires et al. (2019, 2020) published a
multi-agency catalogue (ISC, ISC-GEM, EHB, IIEES, EMME-SHM14, USGS, published
compilations), homogenised to Mw and adopted unchanged by Barakat et al. (2024).
This rebuild adopts it as the backbone.

Source file: `literature/datasets/Sawires2019_UAE_unified_earthquake_catalogue.xls`
(sheets `EQ catalog_Pre-1900`, `EQ catalog_Post-1900`, `Codes`; the `Mw*` column is
the homogenised magnitude). Point `SAWIRES_XLS` at it, or copy it into `data/`.

## Correction 2026-11-30 – the merged models B and D lacked the two UAE faults

The regenerated `merged_model/ssm/sm_B_faults_smoothed.xml` and
`sm_D_zones_faults.xml` of 2026-11-28 had 40 fault sources instead of 42: step 2
was re-run but step 3 (`add_to_crustal`) was not, so the Dibba and Oman Range
Frontal faults of Barakat et al. (2024) were missing, and the second
`F_ME_IR30` trace had lost its `_2` suffix (two sources with one id). Both files,
and the copies in `2_UAE2026_UAE_map_10chunks_merged.zip`, now carry the two
faults verbatim from the original model (their rates use the full slip rate,
independent of the catalogue) and the `F_ME_IR30_2` id; the source ids are
identical to the original model, and only the 40 GEM fault rates (coupling
0.645) and the smoothed background differ.

The sections "Effect on the hazard (calc 22)" and "The UAE grid (calcs 34, 25-29,
35-38)" below describe runs **without** the two faults. Their headline findings
(Al Ain -20 %, S_1 down everywhere) were artefacts of the missing faults. All
merged results were recomputed on rock (V<sub>S30</sub> 760):

- 8 cities: calc 96 → `results_cities_merged/` (postprocess.py) and R1-R4 in
  `results_design_values_merged/` (make_design_values.py)
- grid: `job_chunk_XX.ini` of `build_scripts_and_data.zip` on the corrected
  model, calcs 97-106 → R5, R6, FigR4 in `results_design_values_merged/`
  (make_design_maps.py). Every chunk has 281 sites and all 14 source groups.

**Corrected merged model against run 71 (ComCat catalogue), 2475 yr, rock**

| City | PGA_M old | new | % | S_S old | new | % | S_1 old | new | % |
|---|---|---|---|---|---|---|---|---|---|
| Abu Dhabi | 0.039 | 0.039 | +1.8 | 0.115 | 0.117 | +1.7 | 0.054 | 0.053 | -0.6 |
| Dubai | 0.077 | 0.081 | +4.3 | 0.221 | 0.229 | +3.9 | 0.091 | 0.091 | -0.1 |
| Sharjah | 0.100 | 0.106 | +6.2 | 0.273 | 0.289 | +5.7 | 0.101 | 0.102 | +0.7 |
| Ajman | 0.119 | 0.128 | +7.3 | 0.314 | 0.335 | +6.9 | 0.108 | 0.109 | +1.2 |
| Umm Al Quwain | 0.154 | 0.165 | +7.0 | 0.393 | 0.420 | +6.9 | 0.121 | 0.123 | +1.8 |
| Ras Al Khaimah | 0.200 | 0.207 | +3.9 | 0.492 | 0.511 | +3.7 | 0.152 | 0.154 | +1.2 |
| Fujairah | 0.168 | 0.179 | +5.9 | 0.396 | 0.419 | +5.7 | 0.128 | 0.130 | +2.0 |
| Al Ain | 0.121 | 0.124 | +2.6 | 0.286 | 0.294 | +2.8 | 0.097 | 0.098 | +1.7 |

The catalogue change raises short-period hazard by 2-7 % (coupling 0.581 ->
0.645) and leaves S_1 within 2 %. Fujairah moves from SDC C to SDC D on Site
Class D (S_D1 0.199 -> 0.203 g, just above the 0.20 g limit of SDC D); all
other SDCs are unchanged.

**Grid, ratio corrected merged / published rock grid at the same 2,810 sites**

| | median | 5 % | 95 % | min | max |
|---|---|---|---|---|---|
| PGA 475 yr | 1.04 | 1.00 | 1.07 | 0.98 | 1.14 |
| PGA 2475 yr | 1.02 | 1.00 | 1.05 | 0.98 | 1.10 |
| S_S | 1.03 | 1.00 | 1.05 | 0.98 | 1.08 |
| S_1 | 1.02 | 0.99 | 1.04 | 0.98 | 1.08 |

Emirate maxima (old -> new): Ras Al Khaimah PGA 2475 0.256 -> 0.257 g, S_S
0.628 -> 0.624 g; Fujairah S_S 0.536 -> 0.556 g; Sharjah S_S 0.504 -> 0.523 g;
Abu Dhabi emirate S_S 0.392 -> 0.406 g. The grid reproduces the city calculation
within 2 % at the nearest grid site (0.1-2.8 km away).

The paper (`paper_methodology/`) is rebuilt on these results. Its work folder is
`build_scripts_and_data.zip` unpacked into `<work>/scripts/` with
`data/catalogue_declustered.csv`, `data/catalogue_shallow.csv`,
`model_test_results.csv` and `weights.json` replaced by the merged versions of
this folder; `<work>/model/ssm/` = the ssm of run 1 with `merged_model/ssm/`
copied over it; `<work>/model/results_design_values/` =
`results_design_values_merged/`; `<work>/model/postprocess_results/` =
`results_cities_merged/`. Then, with the OpenQuake python, in `paper_methodology/`:
`make_paper_figures.py <work>`, `make_results_figures.py <work>/model/results_design_values
<work>/model/postprocess_results`, `make_paper_doc.py <work>`, and open the html in
Word (save as .docx with the pictures embedded).

## Why it is a merge and not a swap

The Sawires catalogue covers **47-66 E, 21-31 N, 658-2019**. The model domain is
46-68 E, 18-34 N, and the Makran sources run east to about 67 E. Adopting it
wholesale would leave the Makran likelihood test blind over the eastern segment -
the weakest evidence in the model - and would drop 2019-2026. So:

| Region and period | Source |
|---|---|
| inside 47-66 E / 21-31 N, up to the last Sawires event | Sawires `Mw*` |
| outside the box, or after it | ComCat, converted with the step 1 relations |

Events are deduplicated across the seam (60 s, 50 km). The published Sawires
catalogue is **already declustered** - "1473 mainshocks ... spanning from 685 to
2019" (Sawires et al. 2019, sec. 3), Gardner & Knopoff 1974, the same algorithm
used here - so Gardner & Knopoff is applied to the union: the Sawires part is
unaffected, the raw ComCat margin is declustered, including across the seam.

## Results

ComCat Mw>=4 splits 3,660 inside the Sawires window (dropped) and 3,184 in the
margin, of which 2,213 outside the box, 971 after 2019, 602 east of 66 E.

**Magnitude calibration**, on the 873 events matched across both catalogues:

    ComCat Mw - Sawires Mw*:  mean +0.018, median +0.030, sd 0.223

The Shahvar et al. (2013) coefficients used in step 1 are therefore unbiased
against an independently homogenised catalogue. This retires the "verify the
coefficients" limitation in the main README.

**Seam consistency**, same box, 1900 on, each side declustered on its own:

| | Sawires | ComCat |
|---|---|---|
| Mw >= 4.0 | 1,338 | 1,647 |
| Mw >= 5.0 | 540 | 489 |
| Mw >= 6.0 | 53 | 53 |

Identical at Mw >= 6, within 10 % at Mw >= 5 (the magnitude that drives the
smoothing and the tests), and ComCat richer at Mw >= 4. The seam is homogeneous
where it matters.

**Merged catalogue** against the ComCat-only one now in use:

| | ComCat only | Merged |
|---|---|---|
| Mainshocks Mw >= 4 | 3,185 | 2,903 |
| shallow / deep | 2,799 / 386 | 2,544 / 359 |
| Mw >= 5 | 816 | **904** |
| Mw >= 6 | 87 | **105** |
| Mw >= 6.5 | 25 | **31** |
| Max Mw | 8.10 | 8.10 |
| Span | 1900-2026 | 658-2026 |

Fewer small events (the Sawires low-magnitude record inside the box is sparser),
but 11 % more Mw >= 5, 21 % more Mw >= 6 and 24 % more Mw >= 6.5 - the events
that actually constrain hazard. Provenance: 1,364 Sawires, 1,539 ComCat.

## What this changes downstream

Both the Mw >= 6.5 count and the completeness windows feed step 2 and step 3, so
this is not a weights-only change:

- `step2_sources.py` hardcodes `COMPLETENESS = [(4.5, 1995), (5.0, 1975),
  (5.5, 1960), (6.0, 1920), (6.5, 1900)]`. Stepp on the merged catalogue gives
  (4.0, 2000), (4.5, 1985), (5.0, 1965), (5.5, 1902), (6.0, 1902), (6.5, 1883).
  Longer complete windows change the a-values of every model.
- The 0.58 fault coupling is calibrated on Mw >= 6.5 outside Makran, and that
  count rises by about a quarter.
- The Makran branch weights are Poisson likelihoods on Mw >= 6.5 in the Makran
  polygon, so they move too.
- Models B and C are *learnt* from the catalogue (Frankel kernel, Helmstetter
  adaptive), and model A's rates are corrected against it.

So steps 1-3 rebuild, the source XMLs are regenerated, and the hazard has to be
re-run (cities plus the ten grid chunks) before any result or figure is updated.

## Effect on the weights (steps 2 and 3 re-run)

Both steps first reproduced the published results exactly on the ComCat
catalogue - weights 0.199/0.266/0.318/0.217, coupling 0.581, kernels 75 km and
n = 3, and the nine Makran weights - so the comparison below is like for like.
`COMPLETENESS` in `step2_sources.py` is declared but never read, so the
catalogue is the only thing that changed; the test windows are untouched.

**Crustal branches**

| Branch | ComCat | Merged | change |
|---|---|---|---|
| A Sawires zones | 0.199 | 0.205 | +0.006 |
| B faults + smoothed | 0.266 | 0.272 | +0.006 |
| C adaptive smoothed | 0.318 | 0.298 | -0.020 |
| D zones + faults | 0.217 | 0.225 | +0.008 |

The ranking is unchanged (C > B > D > A) and the largest move is 0.020. **The
branch weights are insensitive to catalogue provenance.** That is the finding
the comparison document asks for: the weights are data-driven, not ComCat-driven,
and it is now demonstrated rather than asserted. Kernel tuning is unchanged
(Gaussian 75 km, adaptive n = 3).

Test counts move as expected for a differently compiled catalogue: T1 observed
108 -> 105 (Mw >= 5, 2011-2026), T2 observed 41 -> 35 (Mw >= 6 since 1920).

**Fault coupling: 0.581 -> 0.645.** Mw >= 6.5 outside Makran rises from 9 events
to 10, so the observed rate rises from 0.071 to 0.079 /yr against an unchanged
full-coupling fault rate of 0.122 /yr. This is the one change with real
downstream effect: fault rates in models B and D, which together carry about
half the tree, go up by about 11 %.

**Makran branches: unchanged, exactly.** The observed count stays W = 0, E = 1 -
the same 1945 Mw 8.1 event, at Sawires coordinates 63.47/25.02 rather than
ComCat 63.675/24.978. The Poisson likelihood depends only on those two counts,
so all nine weights are identical to four decimals. The merge does **not** repair
the Makran evidence problem; that limitation stands as written, and the
pre-1900 record does not help because it reaches only to 60.5 E, west of Makran.

Regenerated source models are in `merged_model/ssm/` with their test table and
weights. Model A is byte-identical to the current one (its zone rates are
corrected but the correction lands in the same place); B and D change through
the coupling and the re-learnt background, C through the re-learnt kernel.

## Effect on the hazard (8 cities, rock, calc 22)

The merged source models and the new crustal weights were run through the
unchanged city job (`ssmLT_merged_weights.xml`, Makran branches untouched) and
post-processed with `postprocess.py`. Against run 71:

| City | PGA_M 2475 old | new | % | Ss old | new | % | S1 old | new | % |
|---|---|---|---|---|---|---|---|---|---|
| Abu Dhabi | 0.039 | 0.038 | -2.3 | 0.115 | 0.114 | -1.3 | 0.054 | 0.050 | -7.3 |
| Dubai | 0.077 | 0.077 | -0.3 | 0.221 | 0.222 | +0.6 | 0.091 | 0.085 | -6.4 |
| Sharjah | 0.100 | 0.103 | +3.0 | 0.273 | 0.282 | +3.1 | 0.101 | 0.096 | -5.4 |
| Ajman | 0.119 | 0.125 | +5.0 | 0.314 | 0.328 | +4.5 | 0.108 | 0.102 | -4.8 |
| Umm Al Quwain | 0.154 | 0.164 | +6.0 | 0.393 | 0.414 | +5.6 | 0.121 | 0.117 | -2.9 |
| Ras Al Khaimah | 0.200 | 0.194 | -2.6 | 0.492 | 0.480 | -2.5 | 0.152 | 0.138 | -9.5 |
| Fujairah | 0.168 | 0.173 | +2.5 | 0.396 | 0.401 | +1.3 | 0.128 | 0.116 | -9.0 |
| Al Ain | 0.121 | 0.096 | **-20.4** | 0.286 | 0.228 | **-20.3** | 0.096 | 0.064 | **-33.2** |

Seven of eight cities move by less than 6 % in PGA and S_S, which is well inside
the 5-95 % ensemble range already published for them. Two systematic effects and
one outlier:

- **S_1 falls everywhere** (-3 to -9.5 %). The smoothing learns from Mw >= 5
  events in 1975-2010, and that window holds 296 events in ComCat against 262 in
  the merged catalogue, so the smoothed background is lighter. Makran is
  untouched, so the long-period reduction is a background effect, not a
  subduction one.
- **Short periods rise in the northern emirates** (Sharjah, Ajman, Umm Al
  Quwain, Fujairah, +1 to +6 %), which is the 0.581 -> 0.645 coupling lifting
  fault rates in B and D.
- **Al Ain falls by a fifth, and by a third at 1 s.** Within 150 km of Al Ain the
  ComCat catalogue carries 6 shallow mainshocks Mw >= 4 and the merged one
  carries 4. The city's hazard rests on a handful of nearby events in either
  catalogue, which makes it the least stable value in the model. Worth saying so
  explicitly in the paper rather than letting the number stand unqualified.

## The UAE grid: run 2026-11-28 (calcs 34, 25-29, 35-38)

`merged_model/2_UAE2026_UAE_map_10chunks_merged.zip` is the map run rebuilt on
the merged model - the ten chunk job files and site files unchanged, `ssm/`
replaced with the merged source models, `ssmLT.xml` carrying the new crustal
weights. Every chunk keeps `max_sites_disagg = 400` for 281 sites.

All ten chunks are done: chunk 00 = calc 34 (calc 23 had been deleted from the
engine database, together with calcs 22 and 24), chunks 01-05 = calcs 25-29,
chunks 06-09 = calcs 35-38. Every calculation has 281 sites, all 14 source
groups, and `max_sites_disagg` 400, so none took the "classical" path. Run
times 9-25 min per chunk (the northern chunks are the slow ones).

`make_design_maps.py 34,25,26,27,28,29,35,36,37,38 results_design_values_merged`
produced `results_design_values_merged/` (R5, R6, FigR4 on the merged model).
`results_design_values/` is untouched.

**These chunks ran on rock (Vs30 760), not on site Vs30.** The job files use
`sites_csv` together with `reference_vs30_value = 760`. In OpenQuake 3.26.2 a
`sites_csv` sets the internal flag `prefer_global_site_params`, and the
reference value then overrides the per-site columns: the stored `sitecol` has
Vs30 760 at every site and NaN z1pt0/z2pt5, although the csv (Vs30 180-830) is
stored as `site_model`. The same holds for the original
`2_UAE2026_UAE_map_10chunks.zip`, so the paper's statement that the maps use
the GEM 2026 site conditions (`make_paper_doc.py`, lines 179 and 353) is not
what was computed. The grid is the same 2,810 points as the rock grid, so these
results are a like-for-like update of R5/R6/FigR4 and the comparison below is
valid. `merged_model/2_UAE2026_UAE_map_10chunks_merged.zip` has since been
corrected to `site_model_file` (the engine then reads 220-222 distinct Vs30
values per chunk and no NaN depths); calcs 34, 25-29 and 35-38 were run with the
pre-correction job files and are rock. The corrected jobs have not been run.
See the erratum in the main README.

**Merged vs published rock grid**, ratio new/old at the same 2,810 sites:

| | median | 5 % | 95 % | min |
|---|---|---|---|---|
| PGA 475 yr | 0.98 | 0.88 | 1.04 | 0.84 |
| PGA 2475 yr | 0.95 | 0.78 | 1.02 | 0.68 |
| S_S | 0.97 | 0.79 | 1.02 | 0.64 |
| S_1 | 0.86 | 0.65 | 1.01 | 0.51 |

Same pattern as the cities: short periods within a few per cent, slightly up in
Ajman and Umm Al Quwain (coupling 0.645), S_1 down everywhere (lighter smoothed
background), and the largest drops in the Al Ain part of Abu Dhabi emirate
(maximum PGA 2475 yr in the emirate 0.167 -> 0.128 g, S_1 0.133 -> 0.084 g).
Emirate maxima elsewhere: Ras Al Khaimah PGA 2475 yr 0.256 -> 0.255 g, S_S
0.628 -> 0.621 g; Sharjah S_S 0.504 -> 0.434 g. About 4 % of the sites, on
emirate borders, are assigned to a different emirate than in the published R5
(nearest-polygon tie-breaking), which moves R6 counts by a few sites at most.

## Two caveats to carry into the paper

1. **Stepp returns 1883 for Mw >= 6.5.** That is an artefact of 43 sparse
   historical events; the pre-1900 record is not complete at Mw 6.5 from 1883.
   Keep the conservative 1900 for rates and use the historical events for Mmax
   and for the Makran priors instead.
2. **Completeness is now spatially inhomogeneous.** Inside the Sawires box the
   record is better compiled before 1964 than in the ComCat-only margin. One
   global completeness table applied to both biases rates in the margin;
   consider a region-dependent table, or restrict the pre-1964 events to the
   zone models.

## Files

| File | Content |
|---|---|
| `step1b_catalogue_sawires.py` | The merge. Run with the OpenQuake python; needs `xlrd` for the .xls. |
| `catalogue_merged_declustered.csv` | 2,903 mainshocks, Mw >= 4, with a `source` column |
| `catalogue_merged_shallow.csv` | the 2,544 of them at depth <= 35 km |
| `build_log.txt` | console output of the catalogue merge |
| `merged_model/ssm/` | source models A-D regenerated from the merged catalogue (A is byte-identical to the current one, B/C/D differ); B and D include the Dibba and Oman Range Frontal faults since 2026-11-30 |
| `merged_model/ssmLT_merged_weights.xml` | the logic tree with the new crustal weights; Makran branches unchanged |
| `merged_model/model_test_results_merged.csv`, `weights_merged.json` | the re-run tests, weights and the 0.645 coupling |
| `merged_model/step2_merged_log.txt` | console output of the step 2 re-run |
| `results_cities_merged/` | the 8-city hazard on the corrected merged model (calc 96, 2026-11-30), same outputs as `results_cities_run71/` |
| `results_design_values_merged/` | R1-R6 and FigR1-R4 on the corrected merged model, rock: cities calc 96, grid calcs 97-106 (2026-11-30) |
| `merged_model/2_UAE2026_UAE_map_10chunks_merged.zip` | the ten map chunks on the merged model, corrected 2026-11-28 to `site_model_file` so the per-site Vs30 is applied; the corrected version is not run yet |
