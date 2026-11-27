"""
Title page, abstract, introduction, seismotectonic setting (front) and
discussion, conclusions, declarations (back) of the UAE-PSHA-2026 paper.
Numbers are read from the result files. Used by make_paper_doc.py.
"""
import os

import pandas as pd

CITY = {'AbuDhabi': 'Abu Dhabi', 'AlAin': 'Al Ain', 'Dubai': 'Dubai', 'Sharjah': 'Sharjah',
        'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain', 'RasAlKhaimah': 'Ras Al Khaimah',
        'Fujairah': 'Fujairah'}


def numbers(work):
    m = os.path.join(work, 'model')
    S = os.path.join(work, 'scripts')
    r1 = pd.read_csv(os.path.join(m, 'results_design_values', 'R1_hazard_10_5_2pct_in_50yr.csv'))
    r3 = pd.read_csv(os.path.join(m, 'results_design_values', 'R3_ASCE7-16_Ss_S1_PGAM.csv'))
    r4 = pd.read_csv(os.path.join(m, 'results_design_values', 'R4_site_classes_SDS_SD1_SDC.csv'))
    r6 = pd.read_csv(os.path.join(m, 'results_design_values', 'R6_summary_by_emirate.csv'))
    sc = pd.read_csv(os.path.join(m, 'postprocess_results', '1_scenarios_UHS.csv'))
    en = pd.read_csv(os.path.join(m, 'postprocess_results', '2_ensemble_range.csv'))
    tor = pd.read_csv(os.path.join(m, 'postprocess_results', '3_tornado_branches.csv'))
    tests = pd.read_csv(os.path.join(S, 'model_test_results.csv')).set_index('model')
    cat = pd.read_csv(os.path.join(S, 'data', 'catalogue_declustered.csv'))
    lv = lambda lvl: r1[r1.Hazard_level.str.startswith(lvl)]
    s = sc[sc.return_period == 2475].pivot(index='city', columns='scenario', values='PGA')
    spread = (s.max(axis=1) / s.min(axis=1) - 1) * 100
    e = en[(en.return_period == 2475) & (en.imt == 'PGA')]
    half = (e.p95 - e.p05) / e.tested * 50
    td = tor[tor.city == 'Dubai'].groupby('group')
    fac = lambda g, c: td.get_group(g)[c].max() / td.get_group(g)[c].min()
    d = r4[r4.Site_class == 'D'].set_index('City').SDC_RiskCat_I_II_III
    return dict(
        ncat=len(cat), w=tests.weight.to_dict(),
        p475=(lv('10%')['PGA mean'].min(), lv('10%')['PGA mean'].max()),
        p2475=(lv('2%')['PGA mean'].min(), lv('2%')['PGA mean'].max()),
        dxb475=lv('10%').set_index('City').loc['Dubai', 'PGA mean'],
        ss=(r3.S_S.min(), r3.S_S.max()), s1=(r3.S_1.min(), r3.S_1.max()),
        ssmax=r6['S_S max'].max(), s1max=r6['S_1 max'].max(),
        cr=(min(r3.C_RS.min(), r3.C_R1.min()), max(r3.C_RS.max(), r3.C_R1.max())),
        spread=(spread.min(), spread.max()), half=(half.min(), half.max()),
        gmpe=fac('GMPE Active Shallow Crust', 'PGA_2475'),
        crust=fac('Crustal source model', 'PGA_2475'),
        mak1=fac('Makran branch', 'SA(1.0)_2475'),
        sdcD=d.to_dict(), largeN=(tests.loc['A', 'T2_N_fc'], tests.loc['A', 'T2_N_obs']))


def front(work):
    n = numbers(work)
    return '''
<p style="font-size:16pt;font-weight:bold;line-height:1.3">Testing the published seismic source models of the United Arab Emirates: a data-weighted probabilistic seismic hazard assessment and ASCE 7-16 risk-targeted design parameters</p>
<p>[Author names]<br>[Affiliations]<br>[Corresponding author e-mail]</p>

<h2>Abstract</h2>
<p><b>Problem.</b> Published probabilistic seismic hazard assessments (PSHA) for the United Arab Emirates (UAE) disagree substantially. The disagreement arises mainly because each study represents the seismic sources differently and weights its alternatives by expert judgement.</p>
<p><b>Approach.</b> We collect the published representations into one logic tree:
<ul>
  <li>four alternative crustal models: area zones; area zones with line faults (including the Dibba and Oman Range Frontal faults); faults with smoothed seismicity; and adaptive smoothed seismicity;</li>
  <li>three alternative representations of the Makran subduction zone: 3-D interface, line fault and area zone.</li>
</ul>
Instead of judgement, the weights come from likelihood tests of each model against a homogenised, declustered catalogue of {nc:,} earthquakes (1900–2026). Adaptive smoothed seismicity receives the highest weight ({wc:.2f}) and the area zones the lowest ({wa:.2f}). Hazard is computed with the OpenQuake engine for all 2,160 logic-tree branches, using NGA-Sub ground-motion models for the Makran.</p>
<p><b>Results.</b>
<ul>
  <li><b>Hazard levels:</b> on rock, the mean 475-year PGA ranges from {a1:.3f} g (Abu Dhabi) to {a2:.3f} g (Ras Al Khaimah), and the 2475-year PGA from {b1:.3f} to {b2:.3f} g.</li>
  <li><b>Effect of weighting:</b> re-weighting the same branches as earlier studies did changes the 2475-year PGA by {s1:.0f}–{s2:.0f} %. Random weights around the tested values change it by only ±{h1:.0f}–{h2:.0f} %.</li>
  <li><b>Dominant uncertainty:</b> the crustal ground-motion model (a factor of {g:.1f}).</li>
  <li><b>Design parameters:</b> the ASCE 7-16 risk-targeted S<sub>S</sub> and S<sub>1</sub> are {ss1:.2f}–{ss2:.2f} g and {t1:.2f}–{t2:.2f} g at the eight main cities, reaching {ssm:.2f} g and {s1m:.2f} g in the northeast. On Site Class D, most cities fall into Seismic Design Category C and Ras Al Khaimah into D.</li>
</ul></p>

<p><b>Keywords:</b> probabilistic seismic hazard; United Arab Emirates; logic-tree weights; earthquake forecast testing; Makran subduction zone; risk-targeted ground motion; ASCE 7-16; Dubai Building Code</p>

<h1>1. Introduction</h1>
<p>The UAE has one of the highest construction rates in the world, including some of the tallest buildings ever built. The country lies on the stable Arabian platform, but within a few hundred kilometres of two of the most active plate-boundary regions of the Middle East: the Zagros fold-and-thrust belt and the Makran subduction zone. Earthquakes there are regularly felt in the UAE, and smaller events occur within the Oman Mountains in the north-east of the country. Since 2021 the Dubai Building Code requires seismic loads according to ASCE 7-16 (ASCE 2017). This requires reliable values of the mapped spectral accelerations S<sub>S</sub> and S<sub>1</sub>.</p>
<p><b>Disagreement between earlier studies.</b> More than ten PSHA studies have been published for the UAE (e.g. Abdalla and Al-Homoud 2004; Sigbjornsson and Elnashai 2006; Aldama-Bustos et al. 2009; Sawires et al. 2020; Barakat et al. 2024). Their results differ widely: for Dubai, published 475-year PGA values on rock range from about 0.05 g to 0.16 g (Sawires et al. 2020, Table 2). Much of this scatter comes from the seismic source model:
<ul>
  <li>how the regional seismicity is divided into zones;</li>
  <li>whether faults and smoothed seismicity are used;</li>
  <li>how the Makran subduction zone is represented.</li>
</ul>
The most recent studies treat some of these choices as epistemic uncertainty in a logic tree (Sawires et al. 2020; Barakat et al. 2024), but their logic-tree weights are subjective (Table 1). The final hazard therefore still depends on an untested judgement.</p>
<p><b>Testing models against data.</b> In other regions, competing seismicity models are routinely tested against observed earthquakes within the Collaboratory for the Study of Earthquake Predictability (CSEP; Schorlemmer et al. 2007; Zechar et al. 2010). Such tests were used to support the weighting of recent national and regional hazard models (Meletti et al. 2021; Danciu et al. 2021; Gerstenberger et al. 2024), and ensemble modelling offers a consistent way to treat the resulting uncertainty (Marzocchi et al. 2015). Neither approach, as far as we are aware, has been applied in the UAE. Nor have risk-targeted ground motions (Luco et al. 2007), the basis of the ASCE 7-16 design maps, been derived for the UAE.</p>
<p><b>Aims.</b> This study:
<ol>
  <li>implements the published UAE source representations as competing alternatives in one OpenQuake logic tree;</li>
  <li>weights them by likelihood tests against the earthquake catalogue;</li>
  <li>quantifies how much the hazard depends on the representation and its weight;</li>
  <li>provides hazard for 10 %, 5 % and 2 % probability of exceedance in 50 years, and the ASCE 7-16 risk-targeted design parameters for all emirates.</li>
</ol>
Section 2 summarises the seismotectonic setting, Section 3 describes the data and the method, Section 4 presents the results, and Sections 5 and 6 discuss them and draw conclusions.</p>

<h1>2. Seismotectonic setting</h1>
<p>The Arabian plate moves north-north-east relative to Eurasia at about 20–25 mm/yr (Vernant et al. 2004). Near the UAE this convergence is taken up by three systems (Fig. 1):</p>
<ul>
  <li><b>Zagros fold-and-thrust belt (west of about 57°E).</b> Continental collision is absorbed by distributed thrust and fold deformation. This produces the highest rate of shallow earthquakes in the region (Fig. 2), mostly of magnitude 5–6 with occasional events above 7, at 100–400 km from the UAE coast.</li>
  <li><b>Makran (east of about 58°E).</b> The oceanic crust of the Gulf of Oman subducts beneath Eurasia along the Makran subduction zone. Its eastern part produced the 1945 M<sub>w</sub> 8.1 earthquake and tsunami. Its western part, closest to the UAE, has no great earthquake in the instrumental record, but geological evidence suggests that it can also rupture.</li>
  <li><b>Zendan–Minab–Palami fault system.</b> This transfers the deformation between the two.</li>
</ul>
<p><b>Intermediate-depth earthquakes</b> (35–70 km) occur beneath the Zagros and the Makran. <b>Within the UAE,</b> moderate seismicity is associated with the Oman Mountains, including the Dibba fault zone and the frontal faults of the mountain range near Ras Al Khaimah, Fujairah and Al Ain. Elsewhere in the UAE, the Arabian platform is almost aseismic. The source models of Section 3 represent all these systems.</p>
'''.format(nc=n['ncat'], wc=n['w']['C'], wa=n['w']['A'], a1=n['p475'][0], a2=n['p475'][1],
           b1=n['p2475'][0], b2=n['p2475'][1], s1=n['spread'][0], s2=n['spread'][1],
           h1=n['half'][0], h2=n['half'][1], g=n['gmpe'], ss1=n['ss'][0], ss2=n['ss'][1],
           t1=n['s1'][0], t2=n['s1'][1], ssm=n['ssmax'], s1m=n['s1max'])


def back(work):
    n = numbers(work)
    return '''
<h1>5. Discussion</h1>
<h2>5.1 Which source representation agrees with the observations?</h2>
<p><b>Location of earthquakes.</b> The smoothed-seismicity models locate future earthquakes better than the area zones. Both the recent M<sub>w</sub> ≥ 5 earthquakes (test T1) and the large earthquakes since 1920 (test T2) fall where past seismicity is concentrated: mainly along the Zagros front and in the Zagros–Makran transition. Area zones spread the activity uniformly over each zone, including towards the UAE coast.</p>
<p><b>Number of large earthquakes.</b> The area zones also forecast more large earthquakes than observed: {lf:.0f} forecast against {lo:.0f} observed for M<sub>w</sub> ≥ 6 since 1920.</p>
<p><b>Faults.</b> The fault-based models (B and D) gain only modestly, because the slip rates of the Zagros faults are low and their large earthquakes are rare compared with the length of the catalogue.</p>
<p><b>Recent rates.</b> All models under-forecast the number of earthquakes in 2011–2026. This partly reflects improved detection and partly the clustered nature of seismicity. It is a known limitation of time-independent models.</p>

<h2>5.2 Why are the present values lower than in earlier studies?</h2>
<p>At 475 years the present PGA values are lower than those of Sawires et al. (2020) and Barakat et al. (2024) for most cities. For Dubai ({dxb:.3f} g), the value is close to the 0.054 g reported by Dubai Municipality. Two factors explain most of the difference:
<ol>
  <li><b>The ground-motion models.</b> The tornado analysis shows that the crustal ground-motion model is the largest single source of uncertainty: a factor of {g:.1f} at Dubai. Most of the hazard comes from Zagros earthquakes 100–300 km away. At these distances the Iranian model of Zafarani et al. (2018) predicts much stronger shaking than ASK14 and the Kotha et al. (2020) backbone. Sawires et al. (2020) gave most weight to Iranian models (Zafarani et al. 2018; Farajpour et al. 2019), and the relative weight of the ground-motion models differs between studies.</li>
  <li><b>The weights.</b> The test-based weights favour smoothed seismicity, which concentrates activity in the Zagros, over area zones that extend it towards the UAE coast.</li>
</ol>
Since no strong-motion records from the UAE were available to test the ground-motion models, the weights of the ground-motion models remain judgement-based. Recording and analysing ground motions from regional earthquakes with the UAE seismic networks is the most effective way to reduce the hazard uncertainty in future.</p>

<h2>5.3 The role of the weights</h2>
<p>Re-weighting the same branches in the manner of earlier studies changes the 2475-year PGA by {s1:.0f}–{s2:.0f} %. This is a large part of the disagreement in the literature, and it arises even with identical catalogues, software and ground-motion models.</p>
<p>When the weights are constrained by the earthquake record, the result becomes robust: random perturbations of the tested weights change it by only ±{h1:.0f}–{h2:.0f} %. This is the main methodological contribution of the study: it replaces a debate about whose source model is right with a reproducible, data-based weighting.</p>

<h2>5.4 The Makran subduction zone and long periods</h2>
<p>The Makran representation affects short-period hazard modestly but becomes important at long periods: at 1 s, the Makran branches change the hazard at Dubai by a factor of {mk:.1f}. This matters for the many tall buildings of the UAE, whose fundamental periods are several seconds.</p>
<p>The Makran weights rest on a single large earthquake (1945). They favour the line-fault representation, which has the lowest rate of large events, but they are only indicative. Palaeo-tsunami and coastal-uplift studies of the western Makran would constrain this branch far better than the instrumental catalogue.</p>

<h2>5.5 Implications for design</h2>
<p>The risk coefficients C<sub>R</sub> = RTGM/UHGM are {cr1:.2f}–{cr2:.2f}, so risk targeting reduces the 2475-year motions by only a few percent. The larger effect for design is the spatial variability:
<ul>
  <li>S<sub>S</sub> varies by a factor of about four between Abu Dhabi and Ras Al Khaimah.</li>
  <li>S<sub>S</sub> also varies strongly within single emirates: in Abu Dhabi emirate it rises from near zero in the west to about 0.4 g near Al Ain.</li>
</ul>
Design values should therefore be taken from the grid (supplementary file R5) rather than as one value per emirate.</p>
<p><b>Seismic Design Category.</b> On Site Class D, which is common in the coastal cities, Dubai, Sharjah, Ajman, Umm Al Quwain, Fujairah and Al Ain fall into SDC C, and Ras Al Khaimah into SDC D. In SDC C and D, ASCE 7-16 restricts the permitted structural systems and requires seismic detailing. For example, reinforced-concrete ordinary moment frames are not permitted. This affects most buildings in the northern emirates.</p>
<p><b>Still to be added.</b> The long-period transition period T<sub>L</sub>, and site-specific analyses for Site Classes E and F, are not derived here.</p>

<h2>5.6 Limitations</h2>
<ul>
  <li><b>Catalogue.</b> It is based on USGS ComCat, with m<sub>b</sub> converted to M<sub>w</sub> using a regional relation. Using the catalogue of Sawires et al. (2019) would provide an independent check.</li>
  <li><b>Test independence.</b> Model A was built with data that overlap the test period, so its test is not strictly prospective.</li>
  <li><b>Sparse data for large events.</b> The fault coupling (9 events) and the Makran weights (1 event) rest on few data.</li>
  <li><b>Fault traces.</b> The traces of the Dibba and Oman Range Frontal faults are digitised from a published figure.</li>
  <li><b>Fragility.</b> The risk-targeted values use the generic ASCE fragility (β = 0.6).</li>
  <li><b>Software.</b> With the OpenQuake version used (3.26.2), large site collections followed a calculation path that omitted part of the source model. All results were therefore checked against single-site calculations (Section 3.6).</li>
</ul>

<h1>6. Conclusions</h1>
<ol>
  <li>The published representations of UAE seismic sources were implemented as competing alternatives in one logic tree, and their weights were derived from likelihood tests against the earthquake catalogue instead of expert judgement.</li>
  <li>Adaptive smoothed seismicity explains the observed seismicity best (weight {wc:.2f}), and the area zones least well ({wa:.2f}). For the Makran, the available data favour the line-fault representation, but this rests on a single great earthquake.</li>
  <li>The mean PGA on rock for 10 %, 5 % and 2 % probability of exceedance in 50 years increases from Abu Dhabi ({a1:.3f}–{b1:.3f} g) to Ras Al Khaimah ({a2:.3f}–{b2:.3f} g). The highest values occur in the north-east, near the Dibba and Oman Range Frontal faults.</li>
  <li>Re-weighting the same branches as in earlier studies changes the 2475-year PGA by up to {s2:.0f} %, which explains much of the disagreement between published UAE hazard estimates. With data-based weights the result varies by only ±{h1:.0f}–{h2:.0f} %.</li>
  <li>The crustal ground-motion model is the dominant remaining uncertainty (a factor of {g:.1f}). Calibration with strong-motion data from the UAE should be the next priority.</li>
  <li>The ASCE 7-16 risk-targeted design parameters for the Dubai Building Code are S<sub>S</sub> = {ss1:.2f}–{ss2:.2f} g and S<sub>1</sub> = {t1:.2f}–{t2:.2f} g at the eight main cities, reaching {ssm:.2f} g and {s1m:.2f} g in the north-east. Most northern cities fall into SDC C on Site Class D, and Ras Al Khaimah into SDC D.</li>
</ol>

<h2>Data availability</h2>
<p>The complete OpenQuake input model, the earthquake catalogue, the scripts for the tests, post-processing and figures, and the gridded design values (supplementary files R1–R6) are available from the corresponding author [or: repository link].</p>
<h2>Acknowledgements</h2>
<p>[To be added.]</p>
<h2>Declarations</h2>
<p>Competing interests: [The authors declare no competing interests.] Funding: [to be added].</p>
'''.format(lf=n['largeN'][0], lo=n['largeN'][1], dxb=n['dxb475'], g=n['gmpe'], s1=n['spread'][0],
           s2=n['spread'][1], h1=n['half'][0], h2=n['half'][1], mk=n['mak1'], cr1=n['cr'][0],
           cr2=n['cr'][1], wc=n['w']['C'], wa=n['w']['A'], a1=n['p475'][0], a2=n['p475'][1],
           b1=n['p2475'][0], b2=n['p2475'][1], ss1=n['ss'][0], ss2=n['ss'][1], t1=n['s1'][0],
           t2=n['s1'][1], ssm=n['ssmax'], s1m=n['s1max'])
