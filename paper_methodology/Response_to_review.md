# Response to the technical review

The model was rebuilt and re-run (`model_v2/`, OpenQuake 3.26.2) and the
manuscript regenerated from the new results (`UAE_PSHA_2026_Manuscript_rev.docx`).
Section and table numbers refer to the revised manuscript.

## 1. Critical technical findings

**1.1 Calibration data in the test (data leakage).** Corrected. All four crustal
models are now learnt from data before 2011 only, with the same procedure: zone
activity rates by maximum likelihood over the completeness windows (published
geometry, b and Mmax), smoothed seismicity 1975–2010, kernel tuning 1975–2000 →
2001–2010, fault coupling 1900–2010 (χ = 0.59). They are tested on 2011.0–2026.90.
The hazard model applies the same procedure to the whole catalogue (χ = 0.52).
Section 3.4.1, Table 8. Result: weights A 0.239, B 0.253, C 0.269, D 0.239
(earlier 0.205/0.272/0.298/0.225). The earlier contrast came from the overlapping
data; the paper now states that the catalogue separates the models only weakly
(Sections 3.4.1, 5.1).

**1.2 T1 and T2 not independent.** Corrected. A single test with one joint
Poisson likelihood over cells × magnitude bins (5.0–5.5, 5.5–6.0, 6.0–6.5, ≥ 6.5);
each of the 105 events enters once. Eq. (2) revised.

**1.3 Prospective vs retrospective.** The test is described as
pseudo-prospective for everything estimated from the catalogue, and its
remaining retrospective elements are stated (Sawires geometry, b and Mmax from a
catalogue to 2019; fault database compiled after 2010). Section 3.4.1, 5.6.

**1.4 GMPE applicability.** New Table 10 (data, magnitude, distance, periods,
site condition at 760 m/s, mechanism, regional terms) and Section 3.5: Zafarani
EC8 class B at 760 m/s; ASK14 California attenuation (no Middle East term);
Kotha generic c3, branches at the 10th/50th/90th percentiles (weights
0.2/0.6/0.2, ≈ 80 % of τ_c3, our discretisation, narrower than ESHM20); NGA-Sub
global coefficients, forearc applicability, recommended extra epistemic
uncertainty not included. GMPE weights stated as judgement-based.

**1.5 Fault recurrence.**
A. Single coupling: justified as a regional calibration, sensitivity at the
bounds of the 95 % Poisson interval of the 8 events (χ 0.22, and 1.0 where the
upper bound of 1.02 is capped at full coupling): −9 to +15 % at short periods,
−18 to +26 % at 3 s (Table 20).
B. UAE faults now use the same coupling (χ = 0.52) as the GEM/EMME faults.
C. Geometry documented: W = (h_low − h_up)/sin δ, A = L·W; Appendix A now lists
dip, depths, length, width, area, slip rate, Mmax, b, a, return period.
D. Recurrence: truncated G-R Mw 6.5–Mmax, host-zone b, closed-form moment
balance with log M0 = 1.5 Mw + 9.05, bins of 0.1; UAE faults Youngs–Coppersmith
from Mw 6.0. Mmax ± 0.3 at constant moment rate, applied to all faults
including Dibba and Oman Range Frontal (whole Youngs–Coppersmith distribution
shifted): lowering Mmax raises the short-period hazard at Al Ain by 22 % and at
Ras Al Khaimah by 7 %, elsewhere by ≤ 3 %; raising it lowers the hazard by up to
6 % (Table 20, Section 4.5).
E. ME_IR30: two adjacent segments with one database id (checked against the GEM
database), kept as ME_IR30 and ME_IR30_2.

## 2. Mathematical and numerical checks

**2.1** Worked example of Eq. (1) for Sh-02 added (Section 3.3.1).
**2.2** Equal priors and the per-event tempering of the information gain
explained (Section 3.4.1).
**2.3** Input files are in the repository (`model_v2/model`).
**2.4** OpenQuake verification (Section 3.6, Table 12): 14 source groups in the
city run and all 10 grid blocks (listed), identical 2,160 realisations, complete
calculation path, Vs30 760; full mean hazard curves at the nearest grid site
within 2.1 % of the city run at rates 10⁻² – 10⁻⁴. The omission occurs on the
"classical" path for jobs above max_sites_disagg; reported to the developers.
**2.5** RTGM procedure specified (annual rates from the mean curve, log–log
interpolation, integration range, β in ln space, θ = RTGM·exp(1.2816β), mean
curve not mean of RTGMs) and verified by an independent implementation (agreement
< 0.01 % at all cities); Dubai worked example (Table 14, supplementary CSV).
**2.6** Terminology: 2475-year values are UHGM (MCE_G for PGA); MCE_R only for
the risk-targeted parameters.
**2.7** Section 11.4.8 statement limited to Site Class D; Site Classes E and F
and the mapped-value caveat stated (Sections 4.6, 5.5).
**2.8** SDC from both S_DS and S_D1; Risk Category IV added (Table 22).

## 3. Results and interpretation

**3.1 Abu Dhabi.** Deaggregation: mean distance 198 km, mean ε 2.3 at PGA; the
low value is controlled by distant Zagros sources and GMPE attenuation (Section
4.3). Percentiles < 0.001 g explained (below the lowest computed level; ASK14
combined with crustal models B, C and D, about 17 % of the weight; real, not
numerical).
**3.2 Al Ain.** Deaggregation and source shares (Table 17, Fig. 10): the Dibba
and Oman Range Frontal faults give 30 % of the 2475-year PGA hazard and 46 % at
1 s; mean distance 33 km at PGA. These faults also make Al Ain the city most
sensitive to the fault Mmax (+22 % for Mmax − 0.3).
**3.3 Long periods.** Spectra extended to 8 s (Section 4.4, Table 18) with the
GMPEs defined there; the effect of removing Zafarani and Zhao (factor 0.68–0.86
at 3–4 s, 2475 yr) is reported; Makran interface share 16–45 % at 1 s and 29–55 % at 2 s;
basin effects stated as not included.
**3.4 Makran weights.** Treated as conditional; sensitivity (Table 20): equal
priors +1 to +16 %, 1945 excluded 0 to −7 %, coupling and segmentation priors
≤ 1 %. The equal-prior and priors-only cases are stated as lower bounds, because
the highest-rate branch (segmented, coupling 0.30) received < 0.1 % weight and is
not in the model.
**3.5 Robustness.** Weight robustness separated from model uncertainty
(Sections 3.7, 5.3).
**3.6 Data-driven claim.** Rephrased: data-weighted source models with
judgement-based GMPE weights (abstract, conclusions).

## 4. Inconsistencies

Eight-city ranges stated as such; Table 16 now lists the 398 grid sites outside
the UAE separately (153 in Oman, 65 in Saudi Arabia, 180 at sea more than 5 km
offshore); grid maxima are quoted for UAE sites only; catalogue extraction date 25 November 2026
(2026.90) stated and used in all rates and tests.

## 5. Not changed

- GMPE weights remain judgement-based (no UAE strong-motion data); the dominant
  uncertainty (factor 2.9–6.3 at 2475-year PGA, the largest at all eight cities)
  is reported, not reduced.
- The Kotha c3 discretisation and the NGA-Sub models are kept as they were and
  described accurately rather than changed; changing them would require a new
  ground-motion logic tree.
- Site-specific (soil) hazard, basin effects and T_L are outside the scope.

## 6. Further corrections after an independent pre-submission check

All tables were recomputed independently from the OpenQuake output and the
published sources, and the model was re-run (calcs 130–150). Corrections:

- Intraslab zones IN-01 and IN-02 now use the published polygons of Sawires et
  al. (2019) (the earlier outlines were simplified).
- The Makran area-source rate (M3) now uses the re-estimated Sh-08 rate, as all
  other zones do, instead of the published one; Makran weights updated (Table 7).
- Grid sites are assigned to an emirate only if they lie in it or within 5 km of
  it; earlier a 0.1° buffer assigned sites in Oman to the emirates. The UAE grid
  maxima of S_S and S_1 are 0.56 g and 0.16 g (Ras Al Khaimah); the earlier
  0.67 g was in Musandam.
- The fault Mmax sensitivity now includes the Dibba and Oman Range Frontal faults
  (see 1.5 D); this changes the conclusion that Mmax hardly matters.
- Zone names Sh-05 (Nayband–Gowk) and Sh-06 (Zagros–Makran transition) were
  swapped in Table 3; Sawires-type scenario weights corrected to 0.6/0.4
  (two zone models 0.4 + 0.2, smoothed seismicity 0.4); Table 1, the published
  Dubai PGA range (0.05–0.17 g), the Arabia–Eurasia motion (≈ 22 mm/yr, nearly
  northward), the Zhao et al. (2006) applicability range and the Dubai
  Municipality (2008) reference corrected or added.
- Stated explicitly: point sources collapsed on a 25 km grid; Dirichlet
  concentration of the weight ensemble; fault return periods in Appendix A as
  modelled by OpenQuake (0.1 magnitude bins).
