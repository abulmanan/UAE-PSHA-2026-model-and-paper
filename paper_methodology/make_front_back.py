"""
Title page, abstract, introduction, seismotectonic setting (front) and
discussion, conclusions, declarations (back) of the UAE-PSHA-2026 paper.
Numbers are read from the result files. Used by make_paper_doc.py.
"""
import os

import pandas as pd

TITLE = ('Testing the Published Seismic Source Models of the United Arab Emirates '
         'Against the Earthquake Record: Controlling Uncertainties of the Hazard and '
         'ASCE 7-16 Risk-Targeted Design Parameters')
# author block as in the author's companion paper (performance-based design of
# high-rise RC buildings in Dubai)
AUTHOR = 'Abdul Manan'
AFFIL = 'Structural Manager, Chawla Architectural &amp; Consulting Engineers, Dubai, United Arab Emirates'
EMAIL = 'Manan@chawladxb.ae'
ORCID = '0009-0009-8681-5932'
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
    order = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain',
             'Ras Al Khaimah', 'Fujairah']
    d = d.loc[order]
    join = lambda x: list(x)[0] if len(x) == 1 else ', '.join(list(x)[:-1]) + ' and ' + list(x)[-1]
    top = max(d)
    cats = sorted(set(d), reverse=True)
    parts = ['%s into SDC %s' % (join(d[d == k].index), k) for k in cats]
    parts[0] = parts[0].replace(' into', ' fall%s into' % ('' if (d == top).sum() > 1 else 's'), 1)
    sdc_txt = parts[0] if len(parts) == 1 else '; '.join(parts[:-1]) + '; and ' + parts[-1]
    nC = (d == 'C').sum()
    ad = r6.set_index('Emirate').loc['Abu Dhabi']
    return dict(sdc=sdc_txt, nC=nC, sdc_top=top, sdc_top_c=join(d[d == top].index),
                ad_ss=(ad['S_S min'], ad['S_S max']),
                year0=int(cat.year.min()),
        ncat=len(cat), w=tests.weight.to_dict(),
        p475=(lv('10%')['PGA mean'].min(), lv('10%')['PGA mean'].max()),
        p2475=(lv('2%')['PGA mean'].min(), lv('2%')['PGA mean'].max()),
        dxb475=lv('10%').set_index('City').loc['Dubai', 'PGA mean'],
        ss=(r3.S_S.min(), r3.S_S.max()), s1=(r3.S_1.min(), r3.S_1.max()),
        ssmax=r6[~r6.Emirate.str.startswith('Outside')]['S_S max'].max(),
        s1max=r6[~r6.Emirate.str.startswith('Outside')]['S_1 max'].max(),
        cr=(min(r3.C_RS.min(), r3.C_R1.min()), max(r3.C_RS.max(), r3.C_R1.max())),
        spread=(spread.min(), spread.max()), half=(half.min(), half.max()),
        gmpe=fac('GMPE Active Shallow Crust', 'PGA_2475'),
        cs_close=(lambda f: join([CITY.get(c, c) for c in f.index[
            f['Crustal source model'] / f['GMPE Active Shallow Crust'] > 0.9]]))(
            tor.groupby(['city', 'group']).PGA_2475.agg(lambda x: x.max() / x.min()).unstack()),
        gmpe_rng=tuple(tor[tor.group == 'GMPE Active Shallow Crust'].groupby('city').PGA_2475.agg(
            lambda x: x.max() / x.min()).agg(['min', 'max'])),
        crust=fac('Crustal source model', 'PGA_2475'),
        mak1=fac('Makran branch', 'SA(1.0)_2475'),
        sdcD=d.to_dict(), **extra(work, tests))


def extra(work, tests):
    """numbers of the v2 tests and of the sensitivity runs (model_v2/results)"""
    R = os.path.join(work, 'results')
    ws = pd.read_csv(os.path.join(R, 'weight_sensitivity_2475.csv'))
    sr = pd.read_csv(os.path.join(R, 'sensitivity_runs.csv'))
    lp = pd.read_csv(os.path.join(R, 'longperiod_uhs.csv'))
    sc = pd.read_csv(os.path.join(R, 'source_contributions.csv'))
    sc['city'] = sc.city.map(CITY).fillna(sc.city)
    rng = lambda d, cols: (d[cols].min().min(), d[cols].max().max())
    pick = lambda key: ws[ws.case.str.contains(key, regex=False)]
    ratios = ['PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio', 'SA(3.0)_ratio']
    cpl = sr[sr.case.str.startswith('coupling')]
    mmx = sr[sr.case.str.startswith('fault_mmax')]
    fault = sc[(sc.return_period == 2475) & (sc.imt == 'PGA')].pivot(
        index='city', columns='category', values='fraction')
    from make_appendix_b import appendix_b
    B = appendix_b(work, lambda *a, **k: '')[1]
    rp = pd.read_csv(os.path.join(R, 'test_rates_by_period.csv'))
    mk = pd.read_csv(os.path.join(R, 'makran_longperiod.csv'))
    mk = mk[(mk.return_period == 2475) & (mk.grouping == 'branch')]
    mkr = lambda tree, imts: (mk[(mk.tree == tree) & mk.imt.isin(imts)].factor.min(),
                              mk[(mk.tree == tree) & mk.imt.isin(imts)].factor.max())
    return dict(
        B=B, n56=int(tests.N_obs.iloc[0] - tests.N_obs_M6.iloc[0]),
        fc56=((tests.N_fc - tests.N_fc_M6).min(), (tests.N_fc - tests.N_fc_M6).max()),
        rate_pre=(rp[rp.period.str.startswith(('1975', '1990', '2001'))].rate.min(),
                  rp[rp.period.str.startswith(('1975', '1990', '2001'))].rate.max()),
        rate_0711=rp[rp.period.str.startswith('2007')].rate.iloc[0],
        rate_test=rp[rp.period.str.startswith('2011')].rate.iloc[0],
        mk1=mkr('main', ['SA(1.0)']), mk4=mkr('main', ['SA(4.0)']),
        mklp=mkr('long period', ['SA(3.0)', 'SA(4.0)', 'SA(5.0)']),
        wmin=tests.weight.min(), wmax=tests.weight.max(), igmax=tests.IG_per_eq_vs_A.max(),
        ntest=int(tests.N_obs.iloc[0]), nfc=(tests.N_fc.min(), tests.N_fc.max()),
        nt6=int(tests.N_obs_M6.iloc[0]), nfc6=(tests.N_fc_M6.min(), tests.N_fc_M6.max()),
        crust_v1=rng(pick('C1 v1 weights'), ratios),
        mak_eq=rng(pick('M1 equal priors'), ratios), mak_ex=rng(pick('M4 1945 event excluded'), ratios),
        senslp=100 * max(abs(sr[sr.case.str.startswith(('coupling', 'fault_mmax'))]['SA(3.0)_ratio'] - 1).max(),
                         abs(pd.concat([pick('M1 equal'), pick('M4 1945')])['SA(3.0)_ratio'] - 1).max()),
        cpl=rng(cpl, ['PGA_ratio', 'SA(0.2)_ratio']), mmx=rng(mmx, ['PGA_ratio', 'SA(0.2)_ratio']),
        lp34=rng(lp[lp.return_period == 2475], ['ratio 3.0 s (long-period / main)', 'ratio 4.0 s (long-period / main)']),
        lp8=rng(lp[lp.return_period == 2475], ['SA(8.0)']),
        uaef=(fault['UAE faults (Dibba, Oman Range Frontal)'].loc[['Al Ain', 'Fujairah', 'Ras Al Khaimah']].min(),
              fault['UAE faults (Dibba, Oman Range Frontal)'].loc[['Al Ain', 'Fujairah', 'Ras Al Khaimah']].max()))


def front(work):
    n = numbers(work)
    return '''
<p class="title">{title}</p>
<p class="author"><b>{author}<sup>1,*</sup></b></p>
<p class="affil"><sup>1</sup><i>{affil}</i></p>
<p class="email"><i>Email: {email}</i></p>
<p class="corresp"><sup>*</sup>Corresponding author: {author}, {email}</p>
<p class="orcid">ORCID: {orcid}</p>

<h1>Acknowledgments</h1>
<p>The OpenQuake engine and the GEM Global Active Faults database were provided by the Global Earthquake Model (GEM) Foundation.</p>

<h1>Abstract</h1>
<p class="abstract">Published probabilistic seismic hazard assessments for the United Arab Emirates (UAE) disagree substantially, and each weights its alternative seismic source models by expert judgement. This study asks whether the earthquake record can discriminate between the published source representations, and which modelling choices control the hazard. Four crustal source models and three representations of the Makran subduction zone are implemented in one logic tree of 2,160 branches. The crustal models are built from a published regional catalogue up to 2010 and tested on the {ntest} earthquakes of moment magnitude 5 and above of 2011 to May 2019. All four under-forecast the number of magnitude 5–6 earthquakes, pass the rate-corrected spatial and magnitude tests, and forecast the test earthquakes almost equally well (relative weights {wmin:.2f}–{wmax:.2f}): the record cannot yet discriminate between them. Perturbing these weights changes the 2475-year peak ground acceleration (PGA) by only ±{h1:.0f}–{h2:.0f}%, whereas the selective weightings of earlier studies change it by {s1:.0f}–{s2:.0f}% and the crustal ground-motion model by a factor of {n[gmpe_rng][0]:.1f}–{n[gmpe_rng][1]:.1f}. Reducing the hazard uncertainty therefore requires ground-motion data rather than further source models. On rock, the mean 475-year PGA at the eight main cities ranges from {a1:.3f} g (Abu Dhabi) to {a2:.3f} g (Ras Al Khaimah). The risk-targeted spectral accelerations of the American Society of Civil Engineers standard ASCE 7-16 are {ss1:.2f}–{ss2:.2f} g at 0.2 s and {t1:.2f}–{t2:.2f} g at 1.0 s. For Dubai they are less than half of the Dubai Building Code values, which correspond to return periods above 10,000 years.</p>
<p class="keywords"><b>Keywords: </b>Probabilistic seismic hazard; United Arab Emirates; Logic tree; Earthquake forecast testing; Makran subduction zone; Risk-targeted ground motion</p>

<h1>1. Introduction</h1>
<p>The UAE has one of the highest construction rates in the world, including some of the tallest buildings ever built. The country lies on the stable Arabian platform, but within a few hundred kilometres of two of the most active plate-boundary regions of the Middle East: the Zagros fold-and-thrust belt and the Makran subduction zone. Earthquakes there are regularly felt in the UAE, and smaller events occur within the Oman Mountains in the north-east of the country. Since 2021 the Dubai Building Code requires seismic loads according to ASCE 7-16 (ASCE 2017). This requires reliable values of the mapped spectral accelerations S<sub>S</sub> and S<sub>1</sub>.</p>
<p><b>Disagreement between earlier studies.</b> More than ten PSHA studies have been published for the UAE (e.g. Abdalla and Al-Homoud 2004; Sigbjornsson and Elnashai 2006; Aldama-Bustos et al. 2009; Sawires et al. 2020; Barakat et al. 2024). Their results differ widely: for Dubai, published 475-year PGA values on rock range from about 0.05 g to 0.17 g (Sawires et al. 2020, Table 2). Much of this scatter comes from the seismic source model:
<ul>
  <li>how the regional seismicity is divided into zones;</li>
  <li>whether faults and smoothed seismicity are used;</li>
  <li>how the Makran subduction zone is represented.</li>
</ul>
The most recent studies treat some of these choices as epistemic uncertainty in a logic tree (Sawires et al. 2020; Barakat et al. 2024), but their logic-tree weights are subjective (Table 1). The final hazard therefore still depends on an untested judgement.</p>
<p><b>Testing models against data.</b> In other regions, competing seismicity models are routinely tested against observed earthquakes within the Collaboratory for the Study of Earthquake Predictability (CSEP; Schorlemmer et al. 2007; Zechar et al. 2010). Such tests were used to support the weighting of recent national and regional hazard models (Meletti et al. 2021; Danciu et al. 2021; Gerstenberger et al. 2024), and ensemble modelling offers a consistent way to treat the resulting uncertainty (Marzocchi et al. 2015). Neither approach, to the author's knowledge, has been applied in the UAE. Nor have risk-targeted ground motions (Luco et al. 2007), the basis of the ASCE 7-16 design maps, been derived for the UAE.</p>
<p><b>Aims.</b> This study:
<ol>
  <li>implements the published UAE source representations as competing alternatives in one OpenQuake logic tree;</li>
  <li>tests the crustal source models against earthquakes not used to build them, and examines whether this pseudo-prospective test can discriminate between them;</li>
  <li>quantifies how much the hazard depends on the representation, its weight and the main model parameters;</li>
  <li>provides hazard for 10 %, 5 % and 2 % probability of exceedance in 50 years, and the ASCE 7-16 risk-targeted design parameters for all emirates.</li>
</ol></p>

<h1>2. Seismotectonic setting</h1>
<p>The Arabian plate moves almost northward relative to Eurasia, at about 22 mm/yr near the longitude of the UAE (Vernant et al. 2004). Near the UAE this convergence is taken up by three systems (Fig. 1):</p>
<ul>
  <li><b>Zagros fold-and-thrust belt (west of about 57°E).</b> Continental collision is absorbed by distributed thrust and fold deformation. This produces the highest rate of shallow earthquakes in the region (Fig. 2), mostly of magnitude 5–6 with occasional events above 7, at 100–400 km from the UAE coast.</li>
  <li><b>Makran (east of about 58°E).</b> The oceanic crust of the Gulf of Oman subducts beneath Eurasia along the Makran subduction zone. Its eastern part produced the 1945 M<sub>w</sub> 8.1 earthquake and tsunami. Its western part, closest to the UAE, has no great earthquake in the instrumental record, but geological evidence suggests that it can also rupture.</li>
  <li><b>Zendan–Minab–Palami fault system.</b> This transfers the deformation between the two.</li>
</ul>
<p><b>Intermediate-depth earthquakes</b> (35–70 km) occur beneath the Zagros and the Makran. <b>Within the UAE,</b> moderate seismicity is associated with the Oman Mountains, including the Dibba fault zone and the frontal faults of the mountain range near Ras Al Khaimah, Fujairah and Al Ain. Elsewhere in the UAE, the Arabian platform is almost aseismic. The source models of Section 3 represent all these systems.</p>
'''.format(n=n, title=TITLE, author=AUTHOR, affil=AFFIL, email=EMAIL, orcid=ORCID, ntest=n['ntest'], wmin=n['wmin'], wmax=n['wmax'],
           sens=100 * max(abs(n[k][j] - 1) for k in ('cpl', 'mmx', 'mak_eq', 'mak_ex') for j in (0, 1)),
           a1=n['p475'][0], a2=n['p475'][1],
           b1=n['p2475'][0], b2=n['p2475'][1], s1=n['spread'][0], s2=n['spread'][1],
           h1=n['half'][0], h2=n['half'][1], g=n['gmpe'], ss1=n['ss'][0], ss2=n['ss'][1],
           t1=n['s1'][0], t2=n['s1'][1], ssm=n['ssmax'], s1m=n['s1max'])


def back(work):
    n = numbers(work)
    return '''
<h1>5. Discussion</h1>
<h2>5.1 Which source representation agrees with the observations?</h2>
<p><b>Weak discrimination.</b> When every model is learnt only from the data before 2011, the four crustal models forecast the {ntest} earthquakes of 2011 to May 2019 almost equally well: the best model (adaptive smoothed seismicity) gains only {igmax:.2f} log-likelihood units per earthquake over the area zones, and the weights stay between {wmin:.2f} and {wmax:.2f}. With eight years of test data the catalogue cannot yet tell the published source representations apart. The weights are relative: they rank four imperfect models and do not show that any of them is an adequate absolute forecast. They also depend on how the likelihood is converted into weights: with the untempered likelihood ratio the weights would range from {wu_min:.3f} (model {wu_kmin}) to {wu_max:.2f} (model {wu_kmax}), and with priors that favour zones or smoothed seismicity the weights follow the priors (Table B1). The test therefore does not identify a correct source model; the weights should be regarded as provisional and updated as the record grows.</p>
<p><b>Recent rates.</b> All models forecast {nfca:.0f}–{nfcb:.0f} events of M<sub>w</sub> ≥ 5.0 for 2011 to May 2019, against {ntest} observed, and fail the N-test. The excess lies in M<sub>w</sub> 5.0–6.0 ({n[n56]} events against {n[fc56][0]:.0f}–{n[fc56][1]:.0f} forecast), whereas the M<sub>w</sub> ≥ 6.0 events agree with the forecast. The rate of M<sub>w</sub> ≥ 5.0 events in the catalogue rises from {n[rate_pre][0]:.1f}–{n[rate_pre][1]:.1f} per year in 1975–2007 to {n[rate_0711]:.1f} in 2007–2010 and {n[rate_test]:.1f} in the test period, at the same time as the rate of M<sub>w</sub> 4.5–5.0 events triples (Section 3.2), and the excess is spread over the whole test period and region rather than concentrated in one sequence. The rate of M<sub>w</sub> ≥ 5.5 events rose as well (from 0.6–1.2 per year before 2007 to about 2.1 in the test period), whereas the rate of M<sub>w</sub> ≥ 6.0 events (0.5 per year) stayed within the range of the preceding decade. The catalogue does not give the original magnitude type of each event, so the cause cannot be established here. Candidate explanations are a change in the magnitude determination of moderate events around 2007 (more direct moment magnitudes, fewer values converted from m<sub>b</sub> and M<sub>S</sub>), residual clustering after declustering, and a genuine fluctuation of the rate. The under-forecast is therefore reported as a result of the test and carried into the hazard as a sensitivity case (below), not explained away. All models are affected alike, and the conditional tests show that their spatial and magnitude distributions remain consistent with the observations, so the shortfall does not drive the weights (Table B1).</p>
<p><b>Effect on the hazard.</b> The published activity rates of the hazard model were fitted to the whole catalogue to 2019, so they include the recent events, but at the long-term average rate. Earthquakes below M<sub>w</sub> 6 contribute {m1:.0f}–{m2:.0f} % of the 2475-year PGA hazard at the cities. If the 2011–2019 rate of M<sub>w</sub> 5–6 events, {n[B][rate_f]:.2f} times the long-term rate, persists, the 2475-year hazard would be {r1:.0f}–{r2:.0f} % higher at short periods and {q1:.0f}–{q2:.0f} % higher at 1 s (Table B6). This is the largest of the parameter sensitivities at short periods for most cities and should be revisited as the record grows.</p>

<h2>5.2 Why are the present values lower than in earlier studies?</h2>
<p>At 475 years the present PGA values are lower than those of Sawires et al. (2020) and Barakat et al. (2024) for most cities. For Dubai ({dxb:.3f} g), the value is close to the 0.054 g reported by Dubai Municipality (2008). The step-by-step reconciliation with Sawires et al. (2020) in Section 4.7 shows that, with the same published zone rates, two factors explain most of the difference:
<ol>
  <li><b>The ground-motion models.</b> The tornado analysis shows that the crustal ground-motion model is the largest single source of uncertainty: a factor of {g:.1f} at Dubai. Most of the hazard comes from Zagros earthquakes 100–300 km away. At these distances the Iranian model of Zafarani et al. (2018) predicts much stronger shaking than ASK14 and the Kotha et al. (2020) backbone. Sawires et al. (2020) gave two thirds of the weight to two Iranian models (Zafarani et al. 2018; Farajpour et al. 2019) and one third to ASK14, whereas the present logic tree gives one third to the Iranian model; the relative weight of the ground-motion models differs between studies.</li>
  <li><b>The source representation.</b> The smoothed-seismicity models concentrate the activity in the Zagros, whereas the area zones spread it uniformly over each zone towards the UAE coast; zone-based weighting therefore raises the hazard, most at Al Ain, which lies in the Oman Mountains zone Sh-09. Sawires et al. (2020) also used crustal ground-motion models for the Makran zones and the Iranian model of Farajpour et al. (2019), which the present logic tree does not include.</li>
</ol>
Since no strong-motion records from the UAE were available to test the ground-motion models, the weights of the ground-motion models remain judgement-based. Recording and analysing ground motions from regional earthquakes with the UAE seismic networks is the most effective way to reduce the hazard uncertainty in future.</p>

<h2>5.3 The role of the weights</h2>
<p>Re-weighting the same branches in the manner of earlier studies changes the 2475-year PGA by {s1:.0f}–{s2:.0f} %. This is a large part of the disagreement in the literature, and it arises even with identical catalogues, software and ground-motion models.</p>
<p>Within this model the result is robust to the crustal weights: random perturbations of the tested weights change the 2475-year PGA by only ±{h1:.0f}–{h2:.0f} %. This robustness arises because the four crustal models give similar hazard at the cities once they are calibrated to the same catalogue, not because the test has identified the correct model. It concerns the weights only; the uncertainty of the model components is addressed separately (Section 4.5): the fault coupling changes the short-period hazard by −{cplam:.0f} to +{cplb:.0f} %, lowering the fault M<sub>max</sub> by 0.3 at constant moment rate raises it by up to +{mmxb:.0f} % (at Al Ain), and the choice of crustal ground-motion model by a factor of {n[gmpe_rng][0]:.1f}–{n[gmpe_rng][1]:.1f}. The methodological contribution of the study is therefore a reproducible weighting procedure and a transparent account of which choices control the hazard, rather than a definitive ranking of the published source models.</p>

<h2>5.4 The Makran subduction zone and long periods</h2>
<p>The Makran representation affects short-period hazard modestly but becomes important at long periods: at 1 s, the Makran branches change the hazard at Dubai by a factor of {mk:.1f}. Over the eight cities the factor between the nine Makran branches is {n[mk1][0]:.1f}–{n[mk1][1]:.1f} at 1 s and {n[mk4][0]:.1f}–{n[mk4][1]:.1f} at 4 s in the main logic tree, and {n[mklp][0]:.1f}–{n[mklp][1]:.1f} at 3–5 s in the long-period tree (Table B10). This matters for the many tall buildings of the UAE, whose fundamental periods are several seconds.</p>
<p>The Makran weights rest on a single large earthquake (1945) and should be read as prior-dependent, illustrative weights (Table B4). They favour the line-fault representation, which has the lowest rate of large events, but this preference is conditional on the adopted priors and recurrence models. With equal priors for all branches the 2475-year hazard at the cities rises by {meqa:.0f}–{meqb:.0f} %, mostly at long periods; excluding the 1945 event lowers it by {mexb:.0f}–{mexa:.0f} %. Palaeo-tsunami and coastal-uplift studies of the western Makran would constrain this branch far better than the instrumental catalogue.</p>

<h2>5.5 Implications for design</h2>
<p>The risk coefficients C<sub>R</sub> = RTGM/UHGM are {cr1:.2f}–{cr2:.2f}, so risk targeting reduces the 2475-year motions by only a few percent. The larger effect for design is the spatial variability:
<ul>
  <li>S<sub>S</sub> varies by a factor of about four between Abu Dhabi and Ras Al Khaimah.</li>
  <li>S<sub>S</sub> also varies strongly within single emirates: in Abu Dhabi emirate it rises from {ad1:.2f} g in the west to {ad2:.2f} g near Al Ain.</li>
</ul>
Design values should therefore be taken from the grid (supplementary file R5) rather than as one value per emirate.</p>
<p><b>Scope.</b> The values are mapped regional values on reference rock. They do not replace the site classification and, where required by ASCE 7-16 Section 11.4.8, the site-specific ground-motion or site-response analysis of an individual project: for Site Class F, for Site Class E above the thresholds of that section, and for Site Class D where S<sub>1</sub> ≥ 0.2 g. The last condition is not reached at any grid site of this model, but this does not remove the site-specific requirements for Site Classes E and F or the other cases of Section 11.4.8. ASCE 7-16 is applied with Supplement 1 (Table B8 gives a worked example). The long-period transition period T<sub>L</sub> is not derived here; the value of the Dubai Building Code (24 s) applies in Dubai.</p>
<p><b>Relation to the Dubai Building Code.</b> For the Emirate of Dubai the code prescribes S<sub>S</sub> = 0.51 g and S<sub>1</sub> = 0.18 g. The values found here for Dubai are less than half of these, and the code values exceed even those found for Ras Al Khaimah, the highest of the eight cities (Section 4.6). On the mean hazard curve of this study the code values correspond to return periods above 10,000 years. This is not an argument for lowering the code values. The mean hazard of this study carries large unresolved uncertainties, all of which are identified above: the crustal ground-motion model alone changes the result by a factor of about three at Dubai, the recent rate of moderate earthquakes is higher than the long-term rate, and the Makran is constrained by one earthquake. A code value also covers considerations that a mean hazard estimate does not, such as a minimum level of robustness for a city of tall buildings. The contribution of the present values is to quantify the margin of the code, to show how the hazard varies within and between the emirates, and to provide consistent values where no mapped value exists.</p>

<h2>5.6 Limitations</h2>
<ul>
  <li><b>Catalogue.</b> Only the Sawires et al. (2019) catalogue is used: it ends in May 2019 and covers 47–66°E, 21–31°N, so the easternmost part of the Makran interface and the events after May 2019 are not represented in the rates and the test. The magnitudes of moderate events may be heterogeneous around 2007 (Section 5.1). Extending the catalogue beyond 2019 with a homogeneous magnitude scale would lengthen the test period substantially and is the most direct way to sharpen the test.</li>
  <li><b>Recent rate of moderate earthquakes.</b> The models under-forecast the M<sub>w</sub> 5–6 rate of 2011–2019; if that rate persists, the short-period hazard is underestimated by up to {r2:.0f} % (Table B6).</li>
  <li><b>Sparse data for large events.</b> The fault coupling (8 events) and the Makran weights (1 event) rest on few data; a single regional coupling is applied to all faults. The catalogue contains historical events back to 658, but these reach only to 60.5°E, west of the Makran segment that produced the 1945 earthquake.</li>
  <li><b>Ground-motion models.</b> Their weights are judgement-based, and none of the crustal models was developed with records from the UAE. The model of Zafarani et al. (2018) is extrapolated beyond 200 km, which matters mainly at Abu Dhabi (Table B5), and no regional or backarc adjustment is applied to the NGA-Sub models. The crustal models were not tested against Iranian strong-motion records at 100–300 km, the distance range that controls the hazard of the UAE; since the ground-motion model is the dominant uncertainty, such a test is the most effective next step.</li>
  <li><b>Faults of the UAE.</b> The Dibba and Oman Range Frontal faults are the least constrained sources of the model: their slip rates are small and uncertain, their traces are digitised from a published figure, and they are part of every branch, so the test does not address them. Shifting the traces by 5 km changes the hazard by at most {tr:.0f} % (Table B6). Without the two faults the 2475-year PGA is lower by at most 4 % at seven cities and by 15 % at Al Ain (Section 4.5).</li>
</ul>

<h1>6. Conclusions</h1>
<p>The main conclusions of this study are:</p>
<ul class="concl">
  <li><b>Source models and weights:</b> the published representations of the UAE seismic sources were implemented as competing alternatives in one logic tree. The crustal models were weighted by a pseudo-prospective likelihood test, and the ground-motion models by judgement. The test leaves the weights close to equal, so the logic tree is tested against the data rather than determined by them.</li>
  <li><b>Tested representations:</b> learnt from the same data before 2011, all four crustal models under-forecast the number of M<sub>w</sub> 5–6 earthquakes of 2011–2019 but pass the rate-corrected spatial and magnitude tests, and they forecast these earthquakes almost equally well (relative weights {wmin:.2f}–{wmax:.2f}, adaptive smoothed seismicity best). The available record therefore discriminates only weakly among the published crustal models; the weights rank them and do not validate them. For the Makran, the likelihood of the single great earthquake favours the line-fault representation, a result conditional on the priors.</li>
  <li><b>Hazard levels:</b> the mean PGA on rock for 10%, 5% and 2% probability of exceedance in 50 years increases from Abu Dhabi ({a1:.3f}–{b1:.3f} g) to Ras Al Khaimah ({a2:.3f}–{b2:.3f} g). The highest values occur in the north-east, near the Dibba and Oman Range Frontal faults.</li>
  <li><b>Effect of the weights:</b> re-weighting the same branches as in earlier studies changes the 2475-year PGA by up to {s2:.0f}%, which explains much of the disagreement between published UAE hazard estimates. Around the tested weights the result varies by only ±{h1:.0f}–{h2:.0f}%, and the fault coupling, M<sub>max</sub> and Makran priors change the short-period motions by at most {sens:.0f}% and the 3-s motions by at most {n[senslp]:.0f}% (mainly through the fault coupling).</li>
  <li><b>Dominant uncertainty:</b> the crustal ground-motion model is the largest source of uncertainty (a factor of {n[gmpe_rng][0]:.1f}–{n[gmpe_rng][1]:.1f} between its branches); at {n[cs_close]} the crustal source model is comparable. Calibration with strong-motion records from the UAE should be the next priority.</li>
  <li><b>Design parameters:</b> the ASCE 7-16 risk-targeted parameters on reference rock are S<sub>S</sub> = {ss1:.2f}–{ss2:.2f} g and S<sub>1</sub> = {t1:.2f}–{t2:.2f} g at the eight main cities and reach {ssm:.2f} g and {s1m:.2f} g on the national grid. On Site Class D and for Risk Categories I–III, {sdc}. They are regional values, to be complemented by the site classification and, where ASCE 7-16 requires it, by site-specific analysis.</li>
  <li><b>Relation to the Dubai Building Code:</b> for Dubai the values on rock are less than half of the code values (S<sub>S</sub> = 0.51 g, S<sub>1</sub> = 0.18 g), which correspond to return periods above 10,000 years on the mean hazard curve of this study. The results quantify the margin of the code with respect to the mean hazard; given the unresolved uncertainties, they do not justify lowering it.</li>
</ul>

<h1>Statements and Declarations</h1>
<p><b>Funding</b> No funding was received for conducting this study.</p>
<p><b>Competing interests</b> The author has no competing interests to declare that are relevant to the content of this article.</p>
<p><b>Author contribution</b> The author conceived the study, built the model, performed the analysis and wrote the manuscript.</p>
<p><b>Data availability</b> The supporting analyses are given in Online Resource 1 and the gridded hazard and design values in Online Resource 2. The OpenQuake input model, the processed earthquake catalogue and the scripts for the model tests, post-processing and figures are available from the corresponding author on reasonable request. The earthquake data were obtained from the unified catalogue of Sawires et al. (2019) and the fault data from the GEM Global Active Faults database (https://github.com/GEMScienceTools/gem-global-active-faults).</p>
'''.format(n=n, sdc=n['sdc'], ad1=n['ad_ss'][0], ad2=n['ad_ss'][1],
           m1=100 * n['B']['mlt6'][0], m2=100 * n['B']['mlt6'][1],
           r1=100 * (n['B']['rate_short'][0] - 1), r2=100 * (n['B']['rate_short'][1] - 1),
           q1=100 * (n['B']['rate_1s'][0] - 1), q2=100 * (n['B']['rate_1s'][1] - 1),
           tr=100 * max(1 - n['B']['trace'][0], n['B']['trace'][1] - 1),
           bb=100 * max(1 - n['B']['beta57'][0], n['B']['beta57'][1] - 1), dxb=n['dxb475'], g=n['gmpe'], s1=n['spread'][0],
           ntest=n['ntest'], igmax=n['igmax'], wmin=n['wmin'], wmax=n['wmax'], nt6=n['nt6'],
           nfc6a=n['nfc6'][0], nfc6b=n['nfc6'][1], nfca=n['nfc'][0], nfcb=n['nfc'][1],
           cv1a=('%.0f' % (100 * (n['crust_v1'][0] - 1))).replace('-', '−'), cv1b=100 * (n['crust_v1'][1] - 1),
           wu_min=min(n['B']['w_untempered'].values()), wu_max=max(n['B']['w_untempered'].values()),
           wu_kmin=min(n['B']['w_untempered'], key=n['B']['w_untempered'].get),
           wu_kmax=max(n['B']['w_untempered'], key=n['B']['w_untempered'].get),
           cpla=100 * (n['cpl'][0] - 1), cplb=100 * (n['cpl'][1] - 1),
           mmxa=100 * (n['mmx'][0] - 1), cplam=-100 * (n['cpl'][0] - 1), mmxb=100 * (n['mmx'][1] - 1),
           meqa=100 * (n['mak_eq'][0] - 1), meqb=100 * (n['mak_eq'][1] - 1),
           mexa=-100 * (n['mak_ex'][0] - 1), mexb=-100 * (n['mak_ex'][1] - 1),
           mmxm=100 * max(abs(n['mmx'][0] - 1), abs(n['mmx'][1] - 1)),
           lpa=n['lp34'][0], lpb=n['lp34'][1],
           sens=100 * max(abs(n[k][j] - 1) for k in ('cpl', 'mmx', 'mak_eq', 'mak_ex') for j in (0, 1)),
           s2=n['spread'][1], h1=n['half'][0], h2=n['half'][1], mk=n['mak1'], cr1=n['cr'][0],
           cr2=n['cr'][1], wc=n['w']['C'], wa=n['w']['A'], a1=n['p475'][0], a2=n['p475'][1],
           b1=n['p2475'][0], b2=n['p2475'][1], ss1=n['ss'][0], ss2=n['ss'][1], t1=n['s1'][0],
           t2=n['s1'][1], ssm=n['ssmax'], s1m=n['s1max'])
