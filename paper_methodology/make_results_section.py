"""
Results section (4. Results) for the UAE-PSHA-2026 paper, generated from the
result files so that text, tables and figures always agree with the runs.
Called by make_paper_doc.py:  results_html(res_dir, pp_dir, fig_no, tab_no)
  res_dir: results_design_values (make_design_values.py, make_design_maps.py)
  pp_dir : postprocess_results (postprocess.py)
"""
import math
import os

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
ORDER = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain',
         'Ras Al Khaimah', 'Fujairah']
PPCITY = {'AbuDhabi': 'Abu Dhabi', 'AlAin': 'Al Ain', 'Dubai': 'Dubai',
          'Sharjah': 'Sharjah', 'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain',
          'RasAlKhaimah': 'Ras Al Khaimah', 'Fujairah': 'Fujairah'}
LEVELS = ['10% in 50 yr (475 yr)', '5% in 50 yr (975 yr)', '2% in 50 yr (2475 yr)']
# published values (rock): PGA (g)
SAWIRES20_475 = {'Ras Al Khaimah': 0.13, 'Umm Al Quwain': 0.12, 'Ajman': 0.11,
                 'Sharjah': 0.10, 'Dubai': 0.09, 'Fujairah': 0.13, 'Al Ain': 0.07,
                 'Abu Dhabi': 0.05}
BARAKAT_475 = {'Ras Al Khaimah': 0.103, 'Umm Al Quwain': 0.110, 'Ajman': 0.087,
               'Sharjah': 0.077, 'Dubai': 0.062, 'Fujairah': 0.083, 'Al Ain': 0.076,
               'Abu Dhabi': 0.020}
BARAKAT_2475 = {'Ras Al Khaimah': 0.215, 'Umm Al Quwain': 0.210, 'Ajman': 0.170,
                'Sharjah': 0.150, 'Dubai': 0.117, 'Fujairah': 0.175, 'Al Ain': 0.200,
                'Abu Dhabi': 0.039}


def f3(v):
    if pd.isna(v):
        return '&lt;0.001'
    return '%.3f' % v


def table(df, cap, num, note=None):
    h = '<p class="cap"><b>Table %s.</b> %s</p>\n<table>\n<tr>' % (num, cap)
    h += ''.join('<th>%s</th>' % c for c in df.columns) + '</tr>\n'
    for _, r in df.iterrows():
        h += '<tr>' + ''.join('<td>%s</td>' % v for v in r.values) + '</tr>\n'
    h += '</table>\n'
    if note:
        h += '<p class="tnote">%s</p>\n' % note
    return h


def fig(src, num, cap):
    """the figures are drawn by make_results_figures.py into this folder"""
    name = os.path.basename(src)
    assert os.path.exists(os.path.join(OUT, name)), 'run make_results_figures.py first: ' + name
    return ('<p class="figp"><img src="%s" style="width:100%%"></p>\n'
            '<p class="cap"><b>Fig. %s.</b> %s</p>\n' % (name, num, cap))


def pct(a, b):
    return (a / b - 1) * 100


def join(names):
    names = list(names)
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]



def results_html(res, ppd, F, T, extra):
    """F, T: first figure and table numbers of the section; extra: model_v2/results
    (deaggregation, source contributions, long periods, sensitivity runs)"""
    r1 = pd.read_csv(os.path.join(res, 'R1_hazard_10_5_2pct_in_50yr.csv'))
    r2 = pd.read_csv(os.path.join(res, 'R2_UHS_mean.csv'))
    r3 = pd.read_csv(os.path.join(res, 'R3_ASCE7-16_Ss_S1_PGAM.csv'))
    r4 = pd.read_csv(os.path.join(res, 'R4_site_classes_SDS_SD1_SDC.csv'))
    r6p = os.path.join(res, 'R6_summary_by_emirate.csv')
    r6 = pd.read_csv(r6p) if os.path.exists(r6p) else None
    sc = pd.read_csv(os.path.join(ppd, '1_scenarios_UHS.csv'))
    en = pd.read_csv(os.path.join(ppd, '2_ensemble_range.csv'))
    for d in (sc, en):
        d['city'] = d.city.map(PPCITY)
    EM_ORDER = ['Abu Dhabi', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah',
                'Fujairah', 'Outside the UAE (Oman)', 'Outside the UAE (Saudi Arabia)',
                'Outside the UAE (Qatar)', 'Outside the UAE (Iran)', 'Outside the UAE (sea)']
    key = lambda d, col='City': d.assign(_o=d[col].map(
        (EM_ORDER if col == 'Emirate' else ORDER).index)).sort_values('_o')

    _dg = pd.read_csv(os.path.join(extra, 'deagg_summary.csv'))
    _dg['city'] = _dg.city.map(PPCITY).fillna(_dg.city)

    def dgv(city, imt='PGA', rp=2475):
        """mean distance of the deaggregation (km)"""
        return _dg[(_dg.city == city) & (_dg.imt == imt) & (_dg.return_period == rp)].R_mean.iloc[0]

    def val(city, lvl, col):
        return r1[(r1.City == city) & (r1.Hazard_level == lvl)][col].iloc[0]

    H = ['<h1>4. Results</h1>\n']
    T_LEVELS = T          # number of the first results table (hazard levels)
    # -------------------------------------------------------------- 4.1
    rak, abd, dxb = 'Ras Al Khaimah', 'Abu Dhabi', 'Dubai'
    ratio = {c: val(c, LEVELS[2], 'PGA mean') / val(c, LEVELS[0], 'PGA mean') for c in ORDER}
    # the text names Fujairah and Al Ain as the cities with the flattest curves
    assert sorted(ratio, key=ratio.get)[-2:] in (['Fujairah', 'Al Ain'], ['Al Ain', 'Fujairah'])
    H.append('''<h2>4.1 Seismic hazard for 10 %, 5 % and 2 % probability of exceedance in 50 years</h2>
<p>Table {t} gives the mean ground motions on rock (V<sub>S30</sub> = 760 m/s) for the three hazard levels:
<ul>
  <li>10 % in 50 years (475-year return period);</li>
  <li>5 % in 50 years (975 years);</li>
  <li>2 % in 50 years (2475 years): the uniform-hazard ground motion (UHGM), which for PGA is MCE<sub>G</sub> and which is the starting point of the risk-targeted MCE<sub>R</sub> of Section 4.6.</li>
</ul>
The 16th and 84th percentiles show the epistemic uncertainty of the logic tree. Fig. {f} shows the corresponding uniform hazard spectra.</p>
<p><b>Spatial pattern.</b> The hazard increases from west to east and north:
<ul>
  <li><b>Lowest:</b> Abu Dhabi, with a 2475-year PGA of {a} g.</li>
  <li><b>Highest:</b> Ras Al Khaimah ({r} g) and Fujairah ({fu} g), the cities closest to the Zagros, the Zendan–Minab zone and the Dibba and Oman Range Frontal faults.</li>
</ul></p>
<p><b>Ratio between hazard levels.</b> The ratio of the 2475-year to the 475-year PGA is {rlo:.1f}–{rhi:.1f} at most cities. It reaches {rr:.2f} at Fujairah and {ra:.2f} at Al Ain, whose hazard is controlled by rare, nearby fault earthquakes (Dibba and Oman Range Frontal faults). Al Ain and Dubai therefore have almost the same 475-year PGA ({al475} and {dx475} g) but differ by {d2475:.0f} % at 2475 years: Dubai is shaken mainly by frequent, distant Zagros earthquakes (mean distance {dxr:.0f} km), Al Ain by rarer earthquakes within about {alr:.0f} km.</p>
<p><b>Spectral shape.</b> All spectra peak at 0.1–0.2 s. At long periods (≥ 1 s) the spectra decay slowly; this part of the spectrum is controlled by distant large earthquakes in the Zagros and the Makran.</p>
'''.format(al475=f3(val('Al Ain', LEVELS[0], 'PGA mean')), dx475=f3(val('Dubai', LEVELS[0], 'PGA mean')), d2475=100 * (val('Al Ain', LEVELS[2], 'PGA mean') / val('Dubai', LEVELS[2], 'PGA mean') - 1), dxr=dgv('Dubai'), alr=dgv('Al Ain'), t=T, f=F, a=f3(val(abd, LEVELS[2], 'PGA mean')), r=f3(val(rak, LEVELS[2], 'PGA mean')),
           fu=f3(val('Fujairah', LEVELS[2], 'PGA mean')),
           rr=ratio['Fujairah'], ra=ratio['Al Ain'],
           rlo=min(v for c, v in ratio.items() if c not in ('Fujairah', 'Al Ain')),
           rhi=max(v for c, v in ratio.items() if c not in ('Fujairah', 'Al Ain'))))
    rows = []
    for c in ORDER:
        for i, lvl in enumerate(LEVELS):
            g = r1[(r1.City == c) & (r1.Hazard_level == lvl)].iloc[0]
            rows.append([c if i == 0 else '', lvl.replace(' (', '<br>('),
                         '%s (%s–%s)' % (f3(g['PGA mean']), f3(g['PGA p16']), f3(g['PGA p84'])),
                         '%s (%s–%s)' % (f3(g['SA(0.2) mean']), f3(g['SA(0.2) p16']), f3(g['SA(0.2) p84'])),
                         '%s (%s–%s)' % (f3(g['SA(1.0) mean']), f3(g['SA(1.0) p16']), f3(g['SA(1.0) p84']))])
    H.append(table(pd.DataFrame(rows, columns=['City', 'Hazard level', 'PGA (g)', 'SA(0.2 s) (g)', 'SA(1.0 s) (g)']),
                   'Mean ground motions on rock (V<sub>S30</sub> = 760 m/s) with 16th–84th percentiles in brackets.', T,
                   'Percentiles below 0.001 g are shown as &lt;0.001. They fall below the lowest intensity level of the calculation (0.001 g for PGA and SA(0.2 s), 0.0005 g for SA(1.0 s)): at Abu Dhabi the branches that combine the ASK14 model with crustal models B, C and D (about 17 % of the total weight) give a 475-year PGA below 0.001 g, because these models place little seismicity near the city and ASK14 attenuates strongly with distance (Section 4.5). The value is therefore real and not a numerical artefact.'))
    H.append(fig(os.path.join(res, 'FigR1_UHS_10_5_2pct.png'), F,
                 'Mean uniform hazard spectra on rock (V<sub>S30</sub> = 760 m/s) at the eight cities for 10 %, 5 % and 2 % probability of exceedance in 50 years.'))
    F += 1
    T += 1

    # -------------------------------------------------------------- 4.2 maps
    fmap = None
    if r6 is not None:
        fmap = F
        r6 = key(r6, 'Emirate')
        H.append('''<h2>4.2 Hazard maps of the UAE</h2>
<p>Fig. {f} maps the mean PGA for the three hazard levels and the ASCE 7-16 parameters S<sub>S</sub> and S<sub>1</sub> (Section 4.6) over a 2,810-site grid on rock. Table {t} summarises the range of values within each emirate. The grid extends beyond the emirates: {noman} of its sites lie in Oman (mainly Musandam, the Madha enclave and the area near Al Ain), {nland} in other neighbouring countries and {nsea} at sea more than 5 km from the coast; they are listed separately, so that the emirate rows contain {nin:,} sites. A site is assigned to the emirate that contains it or lies within 5 km of it.</p>
<p>The northern emirates show the highest values: Ras Al Khaimah, Fujairah, Sharjah and Umm Al Quwain. The western part of Abu Dhabi emirate is almost aseismic at these hazard levels. Within Abu Dhabi emirate the hazard varies strongly, from near zero in the west to higher values around Al Ain. A single value per emirate is therefore not adequate for design: the site-specific grid values (supplementary file R5) should be used.</p>
'''.format(f=F, t=T, noman=int(r6[r6.Emirate == 'Outside the UAE (Oman)'].n_sites.sum()),
           nsea=int(r6[r6.Emirate == 'Outside the UAE (sea)'].n_sites.sum()),
           nland=int(r6[r6.Emirate.str.startswith('Outside') & ~r6.Emirate.isin(
               ['Outside the UAE (Oman)', 'Outside the UAE (sea)'])].n_sites.sum()),
           nin=int(r6[~r6.Emirate.str.startswith('Outside')].n_sites.sum())))
        rows = [[r.Emirate, r.n_sites,
                 '%s–%s' % (f3(r['PGA_475 min']), f3(r['PGA_475 max'])),
                 '%s–%s' % (f3(r['PGA_975 min']), f3(r['PGA_975 max'])),
                 '%s–%s' % (f3(r['PGA_2475 min']), f3(r['PGA_2475 max'])),
                 '%s–%s' % (f3(r['S_S min']), f3(r['S_S max'])),
                 '%s–%s' % (f3(r['S_1 min']), f3(r['S_1 max']))]
                for _, r in r6.iterrows()]
        H.append(fig(os.path.join(res, 'FigR4_maps_PGA_Ss_S1.png'), F,
                     'Hazard maps of the UAE on rock (V<sub>S30</sub> = 760 m/s), mean of the logic tree: PGA for (a) 10 %, (b) 5 % and (c) 2 % probability of exceedance in 50 years; ASCE 7-16 risk-targeted parameters (d) S<sub>S</sub> and (e) S<sub>1</sub>; (f) emirates and main cities.'))
        H.append(table(pd.DataFrame(rows, columns=['Emirate', 'Grid sites', 'PGA 10 %/50 yr', 'PGA 5 %/50 yr',
                                                   'PGA 2 %/50 yr', 'S<sub>S</sub>', 'S<sub>1</sub>']),
                       'Range (minimum–maximum, g) of the mean hazard and design parameters within each emirate, rock.', T))
        F += 1
        T += 1

    # -------------------------------------------------------------- 4.3 deaggregation
    srcc = pd.read_csv(os.path.join(extra, 'source_contributions.csv'))
    dg = pd.read_csv(os.path.join(extra, 'deagg_summary.csv'))
    srcc['city'] = srcc.city.map(PPCITY).fillna(srcc.city)
    dg['city'] = dg.city.map(PPCITY).fillna(dg.city)
    CATS = ['Crustal distributed seismicity', 'Iranian faults (GEM/EMME)',
            'UAE faults (Dibba, Oman Range Frontal)', 'Makran interface', 'Intraslab zones']
    sc24 = srcc[srcc.return_period == 2475].pivot_table(index=['city', 'imt'], columns='category',
                                                         values='fraction').reindex(columns=CATS).fillna(0)
    uaef = sc24.xs('PGA', level=1)['UAE faults (Dibba, Oman Range Frontal)']
    mak1 = sc24.xs('SA(1.0)', level=1)['Makran interface']
    mak2 = sc24.xs('SA(2.0)', level=1)['Makran interface']
    slab = sc24['Intraslab zones']
    d24p = dg[(dg.return_period == 2475) & (dg.imt == 'PGA')]
    d24l = dg[(dg.return_period == 2475) & dg.imt.isin(['SA(1.0)', 'SA(2.0)'])]
    H.append('''<h2>4.3 Deaggregation and Source Contributions</h2>
<p>Table {t} gives, for the 2475-year mean hazard, the mean magnitude, distance and ε of the deaggregation (mean over all 2,160 branches), and Fig. {f} the contribution of each source type to the annual rate of exceeding the 2475-year ground motion.</p>
<p><b>Short periods.</b> At PGA the mean magnitude is M<sub>w</sub> {pm1:.1f}–{pm2:.1f} at all cities, but the mean distance ranges from {pr1:.0f} km at the cities near the Oman Mountains to {pr2:.0f} km at Abu Dhabi. Crustal earthquakes dominate everywhere. At Ras Al Khaimah, Fujairah and Al Ain the hazard comes from sources within about 40 km, mainly the distributed seismicity of the Oman Mountains and the Zagros–Makran transition; the Dibba and Oman Range Frontal faults contribute {u1:.0f}–{u2:.0f} % of the 2475-year PGA hazard at these three cities, the most at Al Ain.</p>
<p><b>Long periods.</b> At 1.0 s and 2.0 s the mean magnitude rises to M<sub>w</sub> {lm1:.1f}–{lm2:.1f} and the Makran interface becomes a main contributor: {m1:.0f}–{m2:.0f} % of the 1.0-s hazard and {n1:.0f}–{n2:.0f} % of the 2.0-s hazard at the eight cities, the largest share at Fujairah. Intermediate-depth earthquakes contribute at most {sl:.0f} % of the 2475-year hazard at any city and period.</p>
<p><b>Low hazard of Abu Dhabi.</b> Abu Dhabi lies far from every source with significant activity: its 2475-year PGA hazard comes from earthquakes at a mean distance of {pr2:.0f} km, mostly in the Zagros, and requires ground motions {ae:.1f} standard deviations above the median (mean ε). The value is therefore controlled by the attenuation of the ground-motion models and by their aleatory variability (Section 4.5), which explains both the low mean values and the wide 16–84 % range of Table {tl}. The same pattern of low values in Abu Dhabi is found in the earlier studies (Section 4.7). The mean values for Abu Dhabi are the least robust of the eight cities: the 16th-percentile motion is more than an order of magnitude below the mean, and the mean is controlled by the ground-motion branches with the slowest attenuation. They should be read as indicative of a low hazard, not as precise design values.</p>
'''.format(t=T, f=F, u1=100 * uaef.loc[['Al Ain', 'Fujairah', 'Ras Al Khaimah']].min(),
           u2=100 * uaef.loc[['Al Ain', 'Fujairah', 'Ras Al Khaimah']].max(),
           m1=100 * mak1.min(), m2=100 * mak1.max(), tl=T_LEVELS,
           n1=100 * mak2.min(), n2=100 * mak2.max(), sl=100 * slab.max(),
           ae=float(d24p[d24p.city == 'Abu Dhabi'].eps_mean.iloc[0]), pm1=d24p.M_mean.min(), pm2=d24p.M_mean.max(), pr1=d24p.R_mean.min(), pr2=d24p.R_mean.max(),
           lm1=d24l.M_mean.min(), lm2=d24l.M_mean.max()))
    rows = []
    for c in ORDER:
        r = [c]
        for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(2.0)'):
            d = dg[(dg.city == c) & (dg.imt == imt) & (dg.return_period == 2475)].iloc[0]
            r.append('%.1f / %.0f / %.1f' % (d.M_mean, d.R_mean, d.eps_mean))
        rows.append(r)
    H.append(table(pd.DataFrame(rows, columns=['City', 'PGA', 'SA(0.2 s)', 'SA(1.0 s)', 'SA(2.0 s)']),
                   'Deaggregation of the 2475-year mean hazard on rock: mean magnitude M<sub>w</sub> / distance R<sub>rup</sub> (km) / ε.', T))
    H.append(fig(os.path.join(res, 'FigR5_source_contributions.png'), F,
                 'Contribution of each source type to the annual rate of exceeding the 2475-year mean ground motion at the eight cities, (a) PGA and (b) SA(1.0 s); mean over all logic-tree branches.'))
    F += 1
    T += 1
    if os.path.exists(os.path.join(res, 'FigR6_deaggregation_3d.png')):
        H.append('''<p>Fig. {f} shows the full magnitude–distance–ε deaggregation for four cities. At PGA the hazard of Ras Al Khaimah and Fujairah is concentrated within 50 km (the Oman Mountains zone and the Dibba and Oman Range Frontal faults), that of Dubai at 50–150 km, and that of Abu Dhabi is spread over 100–300 km (Zagros). At 1.0 s a second mode appears at M<sub>w</sub> 7.5–8.5 and 150–400 km: the great Makran earthquakes. The large positive ε at Abu Dhabi and Dubai shows that their hazard depends on the upper tail of the ground-motion distribution.</p>
'''.format(f=F))
        H.append(fig(os.path.join(res, 'FigR6_deaggregation_3d.png'), F,
                     'Magnitude–distance–ε deaggregation of the 2475-year mean hazard on rock (mean over all logic-tree branches) for Abu Dhabi, Dubai, Ras Al Khaimah and Fujairah: left column (a, c, e, g) PGA, right column (b, d, f, h) SA(1.0 s). Bar height: contribution to the hazard (%) per bin of 0.5 magnitude units and 25 km, stacked by ε class; sources beyond 400 km and bins contributing less than 0.25% are not shown. M̄ and R̄: mean magnitude and distance (Table {t}).'.format(t=T - 1)))
        F += 1

    # -------------------------------------------------------------- 4.4 long periods
    lp = pd.read_csv(os.path.join(extra, 'longperiod_uhs.csv'))
    lp['city'] = lp.city.map(PPCITY).fillna(lp.city)
    l24 = lp[lp.return_period == 2475].set_index('city').loc[ORDER]
    rat = l24[['ratio 3.0 s (long-period / main)', 'ratio 4.0 s (long-period / main)']]
    rat475 = lp[lp.return_period == 475][['ratio 3.0 s (long-period / main)', 'ratio 4.0 s (long-period / main)']]
    H.append('''<h2>4.4 Long-Period Hazard</h2>
<p>Tall buildings in the UAE have fundamental periods of several seconds, beyond the period limits of two of the ground-motion models of the main logic tree: Zafarani et al. (2018) is defined to 4 s and Zhao et al. (2006) to 5 s. The spectra were therefore extended to 8 s with a separate calculation in which these two models are removed and their weights redistributed in proportion among the models defined to at least 8 s: Kotha et al. (2020) to 8 s, and ASK14 and the NGA-Sub models to 10 s. Table {t} gives the 2475-year mean spectral accelerations from 3 to 8 s. At 3 and 4 s, where both logic trees are defined, the long-period tree gives {r1:.2f}–{r2:.2f} times the 2475-year values of the main tree ({q1:.2f}–{q2:.2f} at 475 years); this ratio indicates the additional epistemic uncertainty of the values beyond 4 s, which are conditional on the reduced ground-motion logic tree and therefore do not have the same epistemic basis as the main-tree values to 4 s. Table B9 gives the weights of both trees, and Table B10 the effect of the Makran representation from 1 to 5 s.</p>
'''.format(t=T, r1=rat.min().min(), r2=rat.max().max(), q1=rat475.min().min(), q2=rat475.max().max()))
    cols = ['SA(3.0)', 'SA(4.0)', 'SA(5.0)', 'SA(6.0)', 'SA(7.5)', 'SA(8.0)']
    rows = [[c] + ['%.4f' % l24.loc[c, k] for k in cols] + ['%.2f' % l24.loc[c, 'ratio 3.0 s (long-period / main)']]
            for c in ORDER]
    H.append(table(pd.DataFrame(rows, columns=['City', '3.0 s', '4.0 s', '5.0 s', '6.0 s', '7.5 s', '8.0 s',
                                               'Ratio to main tree at 3.0 s']),
                   'Mean 2475-year spectral acceleration (g) on rock from 3 to 8 s, ground-motion models defined to at least 8 s.', T,
                   'Values beyond 4 s are conditional on the reduced ground-motion logic tree. For continuity with the main logic tree, they can be multiplied by the inverse of the 4.0-s ratio (%.2f–%.2f).'
                   % (1 / l24['ratio 4.0 s (long-period / main)'].max(), 1 / l24['ratio 4.0 s (long-period / main)'].min())))
    T += 1

    # -------------------------------------------------------------- 4.5 weights
    s1 = sc[sc.scenario.str.startswith('S1') & (sc.return_period == 2475)].set_index('city')
    rows = []
    for c in ORDER:
        row = [c]
        for s in sc.scenario.unique():
            row.append(f3(sc[(sc.scenario == s) & (sc.city == c) & (sc.return_period == 2475)].PGA.iloc[0]))
        e = en[(en.city == c) & (en.imt == 'PGA') & (en.return_period == 2475)].iloc[0]
        row.append('%s–%s' % (f3(e.p05), f3(e.p95)))
        rows.append(row)
    cols = ['City'] + [s.split(' ', 1)[0] + '<br>' + s.split(' ', 1)[1] for s in sc.scenario.unique()] + ['Ensemble<br>5–95 %']
    s2475 = sc[sc.return_period == 2475].pivot(index='city', columns='scenario', values='PGA')
    sp = ((s2475.max(axis=1) / s2475.min(axis=1) - 1) * 100).to_dict()
    spread, spmin = max(sp.values()), min(sp.values())
    top2 = sorted(sp, key=sp.get)[-2:][::-1]
    hi_s, lo_s = s2475.idxmax(axis=1), s2475.idxmin(axis=1)
    assert (hi_s.str.startswith('S4')).mean() > 0.5, 'text: Aldama-Bustos-type highest at most cities'
    SCN = {'S1': 'the tested weights', 'S2': 'the Sawires-type', 'S3': 'the Barakat-type',
           'S5': 'the equal', 'S6': 'the fault-dominant'}
    hi_exc = ['%s (%s weighting)' % (PPCITY.get(c, c), SCN[s[:2]]) for c, s in hi_s.items() if not s.startswith('S4')]
    hi_txt = 'at every city' if not hi_exc else 'at %d of the eight cities; the exceptions, with nearly the same values, are %s' % (
        8 - len(hi_exc), ' and '.join(hi_exc))
    lo_all = (lo_s.str.startswith('S3')).all()
    LONG = {'S1': 'tested', 'S2': 'Sawires-type', 'S3': 'Barakat-type', 'S4': 'Aldama-Bustos-type',
            'S5': 'equal', 'S6': 'fault-dominant'}
    lo_grp = lo_s.str[:2].groupby(lo_s.str[:2]).groups
    lo_txt = '; '.join('the %s weighting at %s' % (LONG[k], join([PPCITY.get(c, c) for c in v]))
                       for k, v in sorted(lo_grp.items(), key=lambda kv: -len(kv[1])))
    e = en[(en.imt == 'PGA') & (en.return_period == 2475)]
    half = (e.p95 - e.p05) / e.tested * 50
    # tornado: ratio max/min branch value of each decision
    tor = pd.read_csv(os.path.join(ppd, '3_tornado_branches.csv'))
    tor['city'] = tor.city.map(PPCITY)
    fac = tor.groupby(['city', 'group'])[['PGA_2475', 'SA(1.0)_2475']].agg(
        lambda x: x.max() / x.min())
    first = {imt: fac[imt].groupby(level=0).idxmax().map(lambda x: x[1]) for imt in fac}
    gm = 'GMPE Active Shallow Crust'
    pga_not_gmpe = [c for c in ORDER if first['PGA_2475'][c] != gm]
    fac_cs = fac['PGA_2475'].xs('Crustal source model', level=1)
    _gm = fac['PGA_2475'].xs(gm, level=1)
    cs_close = [c for c in ORDER if fac_cs[c] / _gm[c] > 0.9]
    assert all(first['PGA_2475'][c] == 'Crustal source model' for c in pga_not_gmpe)
    fac_gm = fac.xs(gm, level=1)['PGA_2475']
    mk1 = fac.xs('Makran branch', level=1)['SA(1.0)_2475']
    mk_first = [c for c in ORDER if first['SA(1.0)_2475'][c] == 'Makran branch']
    rank_mk1 = fac['SA(1.0)_2475'].groupby(level=0).rank(ascending=False).xs(
        'Makran branch', level=1)
    H.append('''<h2>4.5 Influence of the source representation, the weights and the model parameters</h2>
<p>Table {t} compares the 2475-year PGA obtained with the tested weights (S1) with the same logic-tree branches re-weighted as in earlier studies (S2–S6), and gives the 5–95 % range of the ensemble of 5,000 random weight sets.</p>
<p><b>Weighting as in earlier studies.</b> Re-weighting the same branches as earlier studies did changes the 2475-year PGA by {spmin:.0f}–{sp:.0f} % between the extreme scenarios. The difference is largest at {top}, where faults and the Makran contribute most.
<ul>
  <li><b>Highest values:</b> the Aldama-Bustos-type weighting (area zones with the 3-D interface), {hi_txt}.</li>
  <li><b>Lowest values:</b> {lo_txt}.</li>
</ul>
Much of the disagreement between published UAE results can therefore be traced to how the source alternatives were weighted.</p>
<p><b>Robustness of the tested weights.</b> In contrast, random weight sets drawn around the tested weights change the 2475-year PGA by only ±{h1:.0f}–{h2:.0f} % (ensemble 5–95 % range, Fig. {f1}). The hazard is therefore insensitive to the exact weights of the crustal models. The reason is that the four models give similar hazard at the cities (Section 5.3), not that the test has selected one of them.</p>
<p><b>Sensitivity ranking (tornado diagrams, Fig. {f2}):</b>
<ol>
  <li>The crustal ground-motion model has the largest influence on the 2475-year PGA at {n_gm_txt}. ASK14 predicts much faster decay of shaking with distance than the Iranian model of Zafarani et al. (2018); because most sources lie 100–300 km from the UAE, this choice changes the PGA by a factor of {g1:.1f}–{g2:.1f}.</li>
  <li>The crustal source model is second (a factor of {cs1:.1f}–{cs2:.1f}){cs_txt}, where the nearby Dibba and Oman Range Frontal faults make the choice between fault-based and zone-based models decisive.</li>
  <li>The Makran branch is third at short periods. At 1.0 s it ranks first to third ({mk_first_txt}), because long-period hazard depends on how the Makran megathrust is represented; its branches change SA(1.0 s) by a factor of up to {mk:.1f}.</li>
</ol></p>
'''.format(t=T, sp=spread, spmin=spmin, top=join(top2), f1=F, f2=F + 1,
           lo_txt=lo_txt, hi_txt=hi_txt,
           h1=half.min(), h2=half.max(), n_gm=8 - len(pga_not_gmpe),
           g1=fac_gm.min(), g2=fac_gm.max(),
           n_gm_txt='all eight cities' if not pga_not_gmpe else '%d of the eight cities' % (8 - len(pga_not_gmpe)),
           cs1=fac_cs.min(), cs2=fac_cs.max(),
           cs_txt=(', and first at ' + join(pga_not_gmpe)) if pga_not_gmpe else (
               ' and comes close to it at ' + join(cs_close)),
           mk=mk1.max(), mk_first_txt=('first at ' + join(mk_first)) if mk_first else
           'second at %d cities' % (rank_mk1 == 2).sum()))
    H.append(table(pd.DataFrame(rows, columns=cols),
                   'Mean 2475-year PGA (g) on rock for the weighting scenarios of Table 13 and the 5–95 % range of the weight ensemble.', T))
    H.append(fig(os.path.join(ppd, 'fig2_ensemble_range.png'), F,
                 '2475-year mean ground motion at the eight cities for (a) PGA, (b) SA(0.2 s), (c) SA(1.0 s) and (d) SA(3.0 s): 5–95 % range and median over 5,000 random weight sets (Dirichlet distribution around the test-based weights) compared with the test-based weights.'))
    F += 1
    H.append(fig(os.path.join(ppd, 'fig3_tornado.png'), F,
                 'Sensitivity of the 2475-year (a, c) PGA and (b, d) SA(1.0 s) in Dubai and Ras Al Khaimah to each logic-tree decision, with all other decisions at their test-based weights. Bars span the values obtained with the lowest and the highest branch of each decision (labelled at the bar ends: A–D crustal models, M1–M3 Makran representations with coupling value, ground-motion models); the vertical line is the mean with the test-based weights.'))
    F += 1
    T += 1
    # sensitivity to model parameters and Makran priors (separate runs and re-weighting)
    sr = pd.read_csv(os.path.join(extra, 'sensitivity_runs.csv'))
    ws = pd.read_csv(os.path.join(extra, 'weight_sensitivity_2475.csv'))
    lab = {'coupling_low': 'Fault coupling, lower 95 % bound (χ = 0.22)',
           'coupling_high': 'Fault coupling, upper 95 % bound, capped at χ = 1',
           'fault_mmax_minus': 'Fault M<sub>max</sub> − 0.3, all faults (moment rate kept)',
           'fault_mmax_plus': 'Fault M<sub>max</sub> + 0.3, all faults (moment rate kept)',
           'reestimated_rates': 'Zone rates re-estimated from the catalogue (Eq. 1) instead of published',
           'elhussain_sh09': 'Oman Mountains zone Sh-09 with the rate of El-Hussain et al. (2018)'}
    rr = ['PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio', 'SA(3.0)_ratio']
    rows = [[lab[k]] + ['%.2f–%.2f' % (g[c].min(), g[c].max()) for c in rr] for k, g in sr.groupby('case', sort=False)]
    fr = pd.read_csv(os.path.join(extra, 'fault_removal_sensitivity.csv'))
    for k, name in (('no_uae_faults', 'Without the Dibba and Oman Range Frontal faults'),
                    ('no_faults', 'Without any fault source')):
        g = fr[fr.case == k]
        rows.append([name] + ['%.2f–%.2f' % (g[c].min(), g[c].max()) for c in rr])
    _nu = fr[fr.case == 'no_uae_faults'].set_index('city')
    _oth = _nu.drop('AlAin')
    for k, g in ws.groupby('case', sort=False):
        if k.startswith('C0 test-based v2 | M0') or 'C1 v1 weights' in k:
            continue
        name = k.split(' | ')[1] if k.startswith('C0') else k.split(' | ')[0]
        name = {'M1 equal priors': 'Makran: equal priors for all branches',
                'M2 uniform coupling prior': 'Makran: uniform coupling prior',
                'M3 segmentation prior 0.5/0.5': 'Makran: segmentation prior 0.5/0.5',
                'M4 1945 event excluded': 'Makran: 1945 event excluded',
                'M5 priors only': 'Makran: priors only, no likelihood',
                'C1 v1 weights (overlapping tests)': 'Crust: weights of the earlier, overlapping tests',
                'C2 equal': 'Crust: equal weights'}.get(name, name)
        rows.append([name] + ['%.2f–%.2f' % (g[c].min(), g[c].max()) for c in rr])
    H.append('''<p><b>Model parameters and Makran priors.</b> Table {t} gives the ratio of the 2475-year hazard at the eight cities to the reference model when the fault coupling is set to the bounds of the 95 % Poisson interval of the calibrating events, when the fault M<sub>max</sub> is changed by ± 0.3 at constant moment rate, and when the Makran and crustal weights are changed. The fault parameters matter only near the Dibba and Oman Range Frontal faults: elsewhere they change the short-period hazard by at most {moth:.0f} %. A lower fault M<sub>max</sub> at constant moment rate means more frequent moderate earthquakes, and lowering M<sub>max</sub> by 0.3 raises the short-period hazard at Al Ain by {mal:.0f} % and at Ras Al Khaimah by {mrk:.0f} %; the upper coupling bound raises it by up to {ch:.0f} %, and by up to {cl:.0f} % at 3 s. Replacing the published zone rates by those re-estimated from the catalogue lowers the 2475-year hazard by at most {re:.0f} %, because with the completeness periods of Table 2 the catalogue reproduces the published rates closely. The rate of the Oman Mountains zone Sh-09 is the most uncertain of the published parameters: with the rate of El-Hussain et al. (2018), about one third of that of Sawires et al. (2019), the 2475-year PGA falls by {eh_al:.0f} % at Al Ain, {eh_fj:.0f} % at Fujairah and {eh_rk:.0f} % at Ras Al Khaimah. The Makran priors matter mainly at long periods, and the crustal weights hardly matter, because the four crustal models give similar hazard. All these effects are smaller than that of the crustal ground-motion model.</p>
'''.format(t=T, ch=100 * (sr[sr.case == 'coupling_high'][['PGA_ratio', 'SA(0.2)_ratio']].max().max() - 1),
           cl=100 * (sr[sr.case == 'coupling_high']['SA(3.0)_ratio'].max() - 1),
           mal=100 * (sr[(sr.case == 'fault_mmax_minus') & (sr.city == 'AlAin')][['PGA_ratio', 'SA(0.2)_ratio']].max().max() - 1),
           mrk=100 * (sr[(sr.case == 'fault_mmax_minus') & (sr.city == 'RasAlKhaimah')][['PGA_ratio', 'SA(0.2)_ratio']].max().max() - 1),
           moth=100 * (sr[~sr.city.isin(['AlAin', 'RasAlKhaimah']) & sr.case.str.startswith(('coupling', 'fault_mmax'))][['PGA_ratio', 'SA(0.2)_ratio']] - 1).abs().max().max(),
           re=100 * (1 - sr[sr.case == 'reestimated_rates'][['PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio']].min().min()),
           eh_al=100 * (1 - sr[(sr.case == 'elhussain_sh09') & (sr.city == 'AlAin')].PGA_ratio.iloc[0]),
           eh_fj=100 * (1 - sr[(sr.case == 'elhussain_sh09') & (sr.city == 'Fujairah')].PGA_ratio.iloc[0]),
           eh_rk=100 * (1 - sr[(sr.case == 'elhussain_sh09') & (sr.city == 'RasAlKhaimah')].PGA_ratio.iloc[0])))
    H.append('<p><b>Faults of the UAE.</b> The Dibba and Oman Range Frontal faults are the least constrained sources of the model (Section 3.3.3). Removing them altogether lowers the 2475-year PGA by %.0f–%.0f %% at seven cities and by %.0f %% at Al Ain; at 1.0 s the reduction is %.0f–%.0f %% and %.0f %% at Al Ain. Their uncertain parameters therefore affect mainly Al Ain and the long periods, and the short-period design values of the other cities do not depend on them.</p>\n' % (
        100 * (1 - _oth.PGA_ratio.max()), 100 * (1 - _oth.PGA_ratio.min()), 100 * (1 - _nu.loc['AlAin', 'PGA_ratio']),
        100 * (1 - _oth['SA(1.0)_ratio'].max()), 100 * (1 - _oth['SA(1.0)_ratio'].min()),
        100 * (1 - _nu.loc['AlAin', 'SA(1.0)_ratio'])))
    H.append(table(pd.DataFrame(rows, columns=['Case', 'PGA', 'SA(0.2 s)', 'SA(1.0 s)', 'SA(3.0 s)']),
                   'Sensitivity of the 2475-year mean hazard: range over the eight cities of the ratio to the reference model.', T,
                   'The Makran cases with equal priors and with priors only are lower bounds: the branch with the highest rate (segmented, coupling 0.30) received less than 0.1 % weight and is not in the model, so its prior weight is redistributed among the other branches.'))
    T += 1

    # -------------------------------------------------------------- 4.6 ASCE
    r3 = key(r3).reset_index(drop=True)
    cr = pd.concat([r3.C_RS, r3.C_R1])
    rows = [[r.City, r.Emirate, f3(r['UHGM 2475 SA(0.2)']), f3(r['RTGM SA(0.2)']), '%.2f' % r.C_RS,
             '<b>%s</b>' % f3(r.S_S), f3(r['UHGM 2475 SA(1.0)']), f3(r['RTGM SA(1.0)']), '%.2f' % r.C_R1,
             '<b>%s</b>' % f3(r.S_1), f3(r.PGA_M)] for _, r in r3.iterrows()]
    H.append('''<h2>4.6 Design parameters according to ASCE 7-16 and the Dubai Building Code</h2>
<p>Table {t} gives the mapped spectral response parameters S<sub>S</sub> (0.2 s) and S<sub>1</sub> (1.0 s) required by ASCE 7-16 with Supplement 1 (Chapters 11 and 21), which the Dubai Building Code adopts for seismic loads. They are obtained in three steps:
<ol>
  <li>The 2475-year uniform-hazard ground motion (UHGM) is converted into the risk-targeted ground motion (RTGM) for 1 % collapse probability in 50 years.</li>
  <li>The RTGM is multiplied by the maximum-direction factor (1.1 at 0.2 s, 1.3 at 1.0 s).</li>
  <li>The deterministic limit of ASCE 7-16 (Section 21.2.2) is checked. It does not govern anywhere in the UAE, because its lower bounds (S<sub>S</sub> = 1.5 g, S<sub>1</sub> = 0.6 g) are far above the probabilistic values.</li>
</ol>
PGA<sub>M</sub> is the 2475-year geometric-mean PGA (MCE<sub>G</sub>, Section 21.5).</p>
<p><b>Risk coefficients.</b> The risk coefficients C<sub>R</sub> = RTGM/UHGM are {cr1:.2f}–{cr2:.2f}, so risk targeting lowers the design motions by {d1:.0f}–{d2:.0f} %. The reduction is largest at {crlow}, where the hazard curves are flattest.</p>
<p><b>Values.</b> S<sub>S</sub> ranges from {ssmin} g ({ssmin_c}) to {ssmax} g ({ssmax_c}), and S<sub>1</sub> from {s1min} g to {s1max} g (Fig. {f}).</p>
'''.format(t=T, f=F, ssmin=f3(r3.S_S.min()), ssmax=f3(r3.S_S.max()), s1min=f3(r3.S_1.min()),
           s1max=f3(r3.S_1.max()), ssmin_c=r3.City[r3.S_S.idxmin()], ssmax_c=r3.City[r3.S_S.idxmax()],
           cr1=cr.min(), cr2=cr.max(), d1=(1 - cr.max()) * 100, d2=(1 - cr.min()) * 100,
           crlow=join(r3.assign(c=r3[['C_RS', 'C_R1']].mean(axis=1)).nsmallest(2, 'c').City)))
    _cc = pd.read_csv(os.path.join(extra, 'code_comparison.csv')).set_index('city').loc['Dubai']
    _dx = r3.set_index('City').loc['Dubai']
    _rk = r3.set_index('City').loc['Ras Al Khaimah']
    _r6 = pd.read_csv(os.path.join(res, 'R6_summary_by_emirate.csv')).set_index('Emirate').loc['Dubai']
    _rp = lambda v: '{:,.0f}'.format(round(v, -3))
    assert _rk.S_S < 0.51 and _rk.S_1 < 0.18 and _r6['S_S max'] < 0.51 and _r6['S_1 max'] < 0.18
    H.append("<p><b>Comparison with the Dubai Building Code.</b> For the Emirate of Dubai the Dubai Building Code (Dubai Municipality 2021) "
             "prescribes S<sub>S</sub> = 0.51 g, S<sub>1</sub> = 0.18 g and a long-period transition period T<sub>L</sub> = 24 s. "
             "The values of this study for the city of Dubai on reference rock, S<sub>S</sub> = %s g and S<sub>1</sub> = %s g, are %.0f %% and %.0f %% of the code values; "
             "the largest values on the grid within the emirate (%s g and %s g) and the values for Ras Al Khaimah, the highest of the eight cities, are also below them. "
             "Expressed as geometric-mean motions (S<sub>S</sub>/1.1 and S<sub>1</sub>/1.3), the code values correspond on the mean hazard curve of Dubai to return periods of about %s and %s years, "
             "and on the 84th-percentile curve to about %s and %s years; these return periods lie beyond the range in which the hazard curves are well constrained and indicate an order of magnitude only. "
             "The code values therefore include a large margin with respect to the mean hazard of the present logic tree. "
             "The implications are discussed in Section 5.5; T<sub>L</sub> is not derived in this study.</p>\n" % (
        f3(_dx.S_S), f3(_dx.S_1), 100 * _dx.S_S / 0.51, 100 * _dx.S_1 / 0.18, f3(_r6['S_S max']), f3(_r6['S_1 max']),
        _rp(_cc['SA(0.2) mean: return period of code value (yr)']), _rp(_cc['SA(1.0) mean: return period of code value (yr)']),
        _rp(_cc['SA(0.2) quantile-0.84: return period of code value (yr)']),
        _rp(_cc['SA(1.0) quantile-0.84: return period of code value (yr)'])))
    H.append(table(pd.DataFrame(rows, columns=['City', 'Emirate', 'UHGM 2475 SA(0.2)', 'RTGM SA(0.2)', 'C<sub>RS</sub>',
                                               'S<sub>S</sub>', 'UHGM 2475 SA(1.0)', 'RTGM SA(1.0)', 'C<sub>R1</sub>',
                                               'S<sub>1</sub>', 'PGA<sub>M</sub>']),
                   'ASCE 7-16 risk-targeted MCE<sub>R</sub> parameters for Site Class B (V<sub>S30</sub> = 760 m/s), in g.', T,
                   'S<sub>S</sub> = 1.1 RTGM(0.2 s); S<sub>1</sub> = 1.3 RTGM(1.0 s); generic fragility β = 0.6, 10 % collapse probability at the RTGM, 1 % collapse in 50 years. Deterministic limit not governing.'))
    H.append(fig(os.path.join(res, 'FigR2_Ss_S1.png'), F,
                 'ASCE 7-16 risk-targeted parameters S<sub>S</sub> and S<sub>1</sub> for the eight cities (Site Class B).'))
    F += 1
    T += 1
    rows = []
    for c in ORDER:
        for i, scl in enumerate(('B', 'C', 'D')):
            r = r4[(r4.City == c) & (r4.Site_class == scl)].iloc[0]
            rows.append([c if i == 0 else '', scl, '%.2f' % r.F_a, '%.2f' % r.F_v, f3(r.S_MS), f3(r.S_M1),
                         '<b>%s</b>' % f3(r.S_DS), '<b>%s</b>' % f3(r.S_D1), '%.2f' % r.T_S,
                         r.SDC_RiskCat_I_II_III, r.SDC_RiskCat_IV])
    assert r3.S_1.max() < 0.2
    r5p = os.path.join(res, 'R5_grid_values_rock.csv')
    g5 = pd.read_csv(r5p) if os.path.exists(r5p) else None
    grid_s1 = (' and at every grid site (maximum %.2f g)' % g5.S_1.max()
               if g5 is not None and g5.S_1.max() < 0.2 else '')
    sd = r4[r4.Site_class == 'D'].set_index('City').SDC_RiskCat_I_II_III.loc[ORDER]
    sdc_d = '; '.join('%s in SDC %s' % (join(sd[sd == k].index), k) for k in sorted(sd.unique()))
    sbc = r4[r4.Site_class.isin(['B', 'C'])].groupby('City').SDC_RiskCat_I_II_III.agg(
        lambda x: '–'.join(sorted(set(x)))).loc[ORDER]
    sdc_bc = '; '.join('%s in SDC %s' % (join(sbc[sbc == k].index), k) for k in sorted(sbc.unique()))
    s4 = r4[r4.Site_class == 'D'].set_index('City').SDC_RiskCat_IV.loc[ORDER]
    sdc_iv = '; '.join('%s in SDC %s' % (join(s4[s4 == k].index), k) for k in sorted(s4.unique()))
    H.append('''<p>Table {t} applies the site coefficients F<sub>a</sub> and F<sub>v</sub> of ASCE 7-16 (Tables 11.4-1 and 11.4-2) to obtain the design parameters S<sub>DS</sub> and S<sub>D1</sub> for Site Classes B, C and D, together with the Seismic Design Category (SDC) for Risk Categories I–III (Tables 11.6-1 and 11.6-2). Fig. {f} shows the resulting design spectra.</p>
<p><b>Seismic Design Category.</b> The category is the more severe of those given by S<sub>DS</sub> and S<sub>D1</sub> (ASCE 7-16 Tables 11.6-1 and 11.6-2).
<ul>
  <li><b>Site Class D (stiff soil, common in the coastal cities):</b> {sdc_d}. Seismic detailing is therefore required in most of the UAE.</li>
  <li><b>Site Classes B and C:</b> {sdc_bc}.</li>
  <li><b>Risk Category IV</b> (essential facilities): on Site Class D, {sdc_iv}.</li>
</ul></p>
<p><b>Scope.</b> S<sub>1</sub> is below 0.2 g at all eight cities{grid_s1}, so the ground-motion hazard analysis that ASCE 7-16 Section 11.4.8 requires for Site Class D sites with S<sub>1</sub> ≥ 0.2 g is not triggered. This conclusion is limited to Site Class D: Site Class F requires a site-response analysis, and Site Class E requires a site-specific evaluation above the thresholds of Section 11.4.8. The values are mapped regional values for reference rock and do not replace the geotechnical site classification of a project.</p>
'''.format(t=T, f=F, sdc_d=sdc_d, sdc_bc=sdc_bc, grid_s1=grid_s1, sdc_iv=sdc_iv))
    H.append(table(pd.DataFrame(rows, columns=['City', 'Site class', 'F<sub>a</sub>', 'F<sub>v</sub>', 'S<sub>MS</sub>',
                                               'S<sub>M1</sub>', 'S<sub>DS</sub>', 'S<sub>D1</sub>', 'T<sub>S</sub> (s)',
                                               'SDC, RC I–III', 'SDC, RC IV']),
                   'ASCE 7-16 design parameters (g) for Site Classes B, C and D and the Seismic Design Category (SDC) for Risk Categories (RC) I–III and IV.', T,
                   'SDC from ASCE 7-16 Tables 11.6-1 and 11.6-2: the more severe of the categories from S<sub>DS</sub> and S<sub>D1</sub>.'))
    H.append(fig(os.path.join(res, 'FigR3_design_spectra.png'), F,
                 'ASCE 7-16 design response spectra for Site Classes B, C and D (periods below T<sub>L</sub>), with the Seismic Design Category for Risk Categories I–III (SDC: the three letters refer to Site Classes B, C and D).'))
    F += 1
    T += 1

    # -------------------------------------------------------------- 4.5 comparison
    d_saw = {c: pct(val(c, LEVELS[0], 'PGA mean'), SAWIRES20_475[c]) for c in ORDER}
    d_b475 = {c: pct(val(c, LEVELS[0], 'PGA mean'), BARAKAT_475[c]) for c in ORDER}
    d_b2475 = {c: pct(val(c, LEVELS[2], 'PGA mean'), BARAKAT_2475[c]) for c in ORDER}
    assert max(d_saw.values()) < 0 and d_b475['Abu Dhabi'] > 0
    CLOSE = 10      # per cent: "agree" with a published value
    b_close = [c for c in ORDER if abs(d_b475[c]) <= CLOSE]
    b_low = [c for c in ORDER if d_b475[c] < -CLOSE]
    c_close = [c for c in ORDER if abs(d_b2475[c]) <= CLOSE]
    c_low = [c for c in ORDER if d_b2475[c] < -CLOSE]
    assert len(c_close) + len(c_low) == 8 and len(b_close) + len(b_low) == 7
    def versus(d, close, low, extra=''):
        parts = []
        if close:
            parts.append('within %d %% at %s' % (math.ceil(max(abs(d[c]) for c in close)), join(close)))
        if low:
            parts.append('%.0f–%.0f %% lower at %s' % (-max(d[c] for c in low), -min(d[c] for c in low),
                                                    'all other cities' if close and len(low) + len(close) + bool(extra) == 8
                                                    and len(low) > 3 else join(low)))
        if extra:
            parts.append(extra)
        return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]
    cmp = dict(s1=-max(d_saw.values()), s2=-min(d_saw.values()),
               v475=versus(d_b475, b_close, b_low, 'higher at Abu Dhabi'),
               v2475=versus(d_b2475, c_close, c_low))
    rows = []
    for c in ORDER:
        rows.append([c, f3(val(c, LEVELS[0], 'PGA mean')), '%.2f' % SAWIRES20_475[c], f3(BARAKAT_475[c]),
                     f3(val(c, LEVELS[2], 'PGA mean')), f3(BARAKAT_2475[c])])
    H.append('''<h2>4.7 Comparison with previous studies</h2>
<p>Table {t} compares the mean PGA of this study with Sawires et al. (2020) and with Barakat et al. (2024, first scenario).</p>
<ul>
  <li><b>Pattern:</b> the spatial pattern is the same in all three studies: low hazard in Abu Dhabi, increasing towards Ras Al Khaimah and Fujairah.</li>
  <li><b>Level at 475 years:</b> the present values are {s1:.0f}–{s2:.0f} % lower than Sawires et al. (2020). Compared with Barakat et al. (2024) they are {v475}. For Dubai, the present 475-year PGA ({d} g) is close to the 0.054 g reported by Dubai Municipality (2008).</li>
  <li><b>Level at 2475 years:</b> compared with Barakat et al. (2024) the present values are {v2475}.</li>
</ul>
'''.format(t=T, d=f3(val('Dubai', LEVELS[0], 'PGA mean')), **cmp))
    H.append(table(pd.DataFrame(rows, columns=['City', 'This study 475 yr', 'Sawires et al. (2020), 475 yr',
                                               'Barakat et al. (2024), 475 yr', 'This study 2475 yr',
                                               'Barakat et al. (2024), 2475 yr']),
                   'Mean PGA (g) on rock compared with previous studies.', T,
                   'Published values from Sawires et al. (2020, Table 5) and Barakat et al. (2024, Table 3, first scenario).'))
    T += 1

    # step-by-step reconciliation with Sawires et al. (2020)
    rc = pd.read_csv(os.path.join(extra, 'reconcile_sawires.csv'))
    rc['city'] = rc.city.map(PPCITY)
    rc = rc.set_index('city').loc[ORDER]
    steps = [c for c in rc.columns if c[0].isdigit()]
    # step 0 exactly as in Table R1 / the comparison table (same rounding)
    rc[steps[0]] = [val(c, LEVELS[0], 'PGA mean') for c in ORDER]
    pub = rc['Sawires et al. (2020)']
    ratio = rc[steps].div(pub, axis=0)
    inc = {k: (rc[steps[k]] / rc[steps[k - 1]] - 1) * 100 for k in range(1, len(steps))}
    rng = lambda x: '%s to %s' % (('%+.0f' % x.min()).replace('-', '−'), ('%+.0f' % x.max()).replace('-', '−'))
    gap = (1 - ratio[steps[-1]]) * 100
    rows = [[c] + ['%s (%.0f %%)' % (f3(rc.loc[c, s]), 100 * ratio.loc[c, s]) for s in steps] + ['%.2f' % pub[c]]
            for c in ORDER]
    labels = ['This study', '+ source-model weights', '+ Makran as area zone', '+ ground-motion weights']
    H.append('''<p><b>Reconciliation with Sawires et al. (2020).</b> To identify the causes of the difference, the modelling choices of Sawires et al. (2020) were introduced into the present model one at a time (Table {t}), by re-weighting the branches of the present calculation; the zones already carry the published activity rates of Sawires et al. (2019):
<ol>
  <li><b>Source-model weights</b> (zones 0.6, smoothed seismicity 0.4): {i1}%;</li>
  <li><b>Makran as an area zone</b> only: {i2}%;</li>
  <li><b>Ground-motion weights</b> (Iranian model 2/3, ASK14 1/3; Zhao et al. 2006 for intraslab events): {i3}%.</li>
</ol>
Together these choices raise the present 475-year PGA from {r0a:.0f}–{r0b:.0f} % to {r4a:.0f}–{r4b:.0f} % of the published values. The ground-motion weights have the largest effect at most cities; the source-model weights matter most at {top_src}, which lies in the Oman Mountains zone Sh-09, where the zone models give much higher hazard than the smoothed-seismicity models. The remaining difference ({g1:.0f}–{g2:.0f} % at the cities below the published values) cannot be reproduced with the present logic tree: Sawires et al. (2020) also used the Iranian model of Farajpour et al. (2019), the zone model of El-Hussain et al. (2018) as a separate branch, and their own smoothed seismicity with a fixed Gaussian kernel (represented here by the adaptive model C); the remaining difference is largest at {top_gap}.</p>
'''.format(t=T, i1=rng(inc[1]), i2=rng(inc[2]), i3=rng(inc[3]),
           r0a=100 * ratio[steps[0]].min(), r0b=100 * ratio[steps[0]].max(),
           r4a=100 * ratio[steps[-1]].min(), r4b=100 * ratio[steps[-1]].max(),
           top_src=inc[1].idxmax(), g1=gap[gap > 0].min(), g2=gap.max(), top_gap=join(list(gap.sort_values().index[-2:][::-1]))))
    H.append(table(pd.DataFrame(rows, columns=['City'] + ['%d. %s' % (k, l) for k, l in enumerate(labels)] + ['Sawires et al. (2020)']),
                   'Step-by-step reconciliation of the mean 475-year PGA (g) on rock with Sawires et al. (2020). Each step adds one choice of Sawires et al. (2020) to the previous one; in brackets, the percentage of the published value.', T,
                   'Source-model weights: Sawires zones 0.4 and El-Hussain et al. (2018) zones 0.2 are both area zones (model A, 0.6), smoothed seismicity 0.4 (model C, an approximation of their fixed-kernel model). Supplementary file reconcile_sawires.csv.'))
    T += 1
    H.append('''<h2>4.8 Summary of the Design Values</h2>
<p>For engineering use, the values of this study are:
<ul>
  <li><b>Design parameters:</b> S<sub>S</sub> and S<sub>1</sub> of Table {t1} for the cities; for other locations, the grid values (Fig. {fm} and supplementary file R5).</li>
  <li><b>Site classes B–D:</b> the design parameters of Table {t2}.</li>
  <li><b>Site Classes E and F, and important structures:</b> a site-specific response analysis remains necessary.</li>
  <li><b>Emirate of Dubai:</b> the mapped values of the Dubai Building Code govern design; the values of this study are lower (Section 4.6) and quantify the margin of the code.</li>
</ul></p>
'''.format(t1=T - 4, t2=T - 3, fm=fmap))
    return ''.join(H), F, T
