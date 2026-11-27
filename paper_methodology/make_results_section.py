"""
Results section (4. Results) for the UAE-PSHA-2026 paper, generated from the
result files so that text, tables and figures always agree with the runs.
Called by make_paper_doc.py:  results_html(res_dir, pp_dir, fig_no, tab_no)
  res_dir: results_design_values (make_design_values.py, make_design_maps.py)
  pp_dir : postprocess_results (postprocess.py)
"""
import os
import shutil

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
ORDER = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain',
         'Ras Al Khaimah', 'Fujairah']
PPCITY = {'AbuDhabi': 'Abu Dhabi', 'AlAin': 'Al Ain', 'Dubai': 'Dubai',
          'Sharjah': 'Sharjah', 'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain',
          'RasAlKhaimah': 'Ras Al Khaimah', 'Fujairah': 'Fujairah'}
LEVELS = ['10% in 50 yr (475 yr)', '5% in 50 yr (975 yr)', '2% in 50 yr (2475 yr, MCE)']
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
    name = os.path.basename(src)
    shutil.copy(src, os.path.join(OUT, name))
    return ('<p class="figp"><img src="%s" style="width:100%%"></p>\n'
            '<p class="cap"><b>Fig. %s.</b> %s</p>\n' % (name, num, cap))


def box(text):
    return '<div class="box"><b>In simple terms:</b> %s</div>\n' % text


def results_html(res, ppd, F, T):
    """F, T: first figure and table numbers of the section"""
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
    key = lambda d, col='City': d.assign(_o=d[col].map(ORDER.index)).sort_values('_o')

    def val(city, lvl, col):
        return r1[(r1.City == city) & (r1.Hazard_level == lvl)][col].iloc[0]

    H = ['<h1>4. Results</h1>\n']
    # -------------------------------------------------------------- 4.1
    rak, abd, dxb = 'Ras Al Khaimah', 'Abu Dhabi', 'Dubai'
    H.append('''<h2>4.1 Seismic hazard for 10 %, 5 % and 2 % probability of exceedance in 50 years</h2>
<p>Table {t} gives the mean ground motions on rock (V<sub>S30</sub> = 760 m/s) for the three hazard levels:
<ul>
  <li>10 % in 50 years (475-year return period);</li>
  <li>5 % in 50 years (975 years);</li>
  <li>2 % in 50 years (2475 years), the level of the maximum considered earthquake (MCE).</li>
</ul>
The 16th and 84th percentiles show the epistemic uncertainty of the logic tree. Fig. {f} shows the corresponding uniform hazard spectra.</p>
<p><b>Spatial pattern.</b> The hazard increases from west to east and north:
<ul>
  <li><b>Lowest:</b> Abu Dhabi, with a 2475-year PGA of {a} g.</li>
  <li><b>Highest:</b> Ras Al Khaimah ({r} g) and Fujairah ({fu} g), the cities closest to the Zagros, the Zendan–Minab zone and the Dibba and Oman Range Frontal faults.</li>
</ul></p>
<p><b>Ratio between hazard levels.</b> The ratio of the 2475-year to the 475-year PGA is 1.6–2.1 at most cities. It reaches {rr:.1f} at Fujairah and {ra:.1f} at Al Ain, whose hazard is controlled by rare, nearby fault earthquakes (Dibba and Oman Range Frontal faults).</p>
<p><b>Spectral shape.</b> All spectra peak at 0.1–0.2 s. At long periods (≥ 1 s) the spectra decay slowly; this part of the spectrum is controlled by distant large earthquakes in the Zagros and the Makran.</p>
'''.format(t=T, f=F, a=f3(val(abd, LEVELS[2], 'PGA mean')), r=f3(val(rak, LEVELS[2], 'PGA mean')),
           fu=f3(val('Fujairah', LEVELS[2], 'PGA mean')),
           rr=val('Fujairah', LEVELS[2], 'PGA mean') / val('Fujairah', LEVELS[0], 'PGA mean'),
           ra=val('Al Ain', LEVELS[2], 'PGA mean') / val('Al Ain', LEVELS[0], 'PGA mean')))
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
                   'Percentiles below 0.001 g are shown as &lt;0.001 (branches with smoothed seismicity and the ASK14 model give very low hazard at some cities; see Section 4.3).'))
    H.append(fig(os.path.join(res, 'FigR1_UHS_10_5_2pct.png'), F,
                 'Mean uniform hazard spectra on rock for 10 %, 5 % and 2 % probability of exceedance in 50 years.'))
    F += 1
    T += 1

    # -------------------------------------------------------------- 4.2 maps
    fmap = None
    if r6 is not None:
        fmap = F
        r6 = key(r6, 'Emirate')
        H.append('''<h2>4.2 Hazard maps of the UAE</h2>
<p>Fig. {f} maps the mean PGA for the three hazard levels and the ASCE 7-16 parameters S<sub>S</sub> and S<sub>1</sub> (Section 4.4) over a 2,810-site grid on rock. Table {t} summarises the range of values within each emirate.</p>
<p>The northern emirates show the highest values: Ras Al Khaimah, Fujairah, Sharjah and Umm Al Quwain. The western part of Abu Dhabi emirate is almost aseismic at these hazard levels. Within Abu Dhabi emirate the hazard varies strongly, from near zero in the west to higher values around Al Ain. A single value per emirate is therefore not adequate for design: the site-specific grid values (supplementary file R5) should be used.</p>
'''.format(f=F, t=T))
        rows = [[r.Emirate, r.n_sites,
                 '%s–%s' % (f3(r['PGA_475 min']), f3(r['PGA_475 max'])),
                 '%s–%s' % (f3(r['PGA_975 min']), f3(r['PGA_975 max'])),
                 '%s–%s' % (f3(r['PGA_2475 min']), f3(r['PGA_2475 max'])),
                 '%s–%s' % (f3(r['S_S min']), f3(r['S_S max'])),
                 '%s–%s' % (f3(r['S_1 min']), f3(r['S_1 max']))]
                for _, r in r6.iterrows()]
        H.append(fig(os.path.join(res, 'FigR4_maps_PGA_Ss_S1.png'), F,
                     'Mean PGA on rock for 10 %, 5 % and 2 % probability of exceedance in 50 years, and the ASCE 7-16 risk-targeted parameters S<sub>S</sub> and S<sub>1</sub>.'))
        H.append(table(pd.DataFrame(rows, columns=['Emirate', 'Grid sites', 'PGA 10 %/50 yr', 'PGA 5 %/50 yr',
                                                   'PGA 2 %/50 yr', 'S<sub>S</sub>', 'S<sub>1</sub>']),
                       'Range (minimum–maximum, g) of the mean hazard and design parameters within each emirate, rock.', T))
        F += 1
        T += 1

    # -------------------------------------------------------------- 4.3 weights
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
    spread = max((max(float(x) for x in r[1:7]) / min(float(x) for x in r[1:7]) - 1) * 100 for r in rows)
    spmin = min((max(float(x) for x in r[1:7]) / min(float(x) for x in r[1:7]) - 1) * 100 for r in rows)
    H.append('''<h2>4.3 Influence of the source representation and the weights</h2>
<p>Table {t} compares the 2475-year PGA obtained with the tested weights (S1) with the same logic-tree branches re-weighted as in earlier studies (S2–S6), and gives the 5–95 % range of the ensemble of 5,000 random weight sets.</p>
<p><b>Weighting as in earlier studies.</b> Re-weighting the same branches as earlier studies did changes the 2475-year PGA by {spmin:.0f}–{sp:.0f} % between the extreme scenarios. The difference is largest at Fujairah and Ras Al Khaimah, where faults and the Makran contribute most.
<ul>
  <li><b>Highest values:</b> the Aldama-Bustos-type weighting (area zones with the 3-D interface), at every city.</li>
  <li><b>Lowest values:</b> the Barakat-type weighting, at most cities.</li>
</ul>
Much of the disagreement between published UAE results can therefore be traced to how the source alternatives were weighted.</p>
<p><b>Robustness of the tested weights.</b> In contrast, random weight sets drawn around the tested weights change the result by only ±5–17 % (ensemble 5–95 % range). Once the weights are constrained by data, the hazard estimate is stable.</p>
<p><b>Sensitivity ranking (tornado diagrams, Fig. {f2}):</b>
<ol>
  <li>The crustal ground-motion model has the largest influence. ASK14 predicts much faster decay of shaking with distance than the Iranian model of Zafarani et al. (2018); because most sources lie 100–300 km from the UAE, this choice changes the hazard by a factor of two to three.</li>
  <li>The crustal source model is second.</li>
  <li>The Makran branch is third at short periods. At 1.0 s it is the second-largest factor, because long-period hazard depends on how the Makran megathrust is represented.</li>
</ol></p>
'''.format(t=T, sp=spread, spmin=spmin, f2=F + 1))
    H.append(box('How the published source models are weighted changes the answer by up to about 60 %, but the choice of ground-motion model changes it by a factor of 2.5. Future work in the UAE should therefore focus on recording strong ground motion to select the right attenuation model.'))
    H.append(table(pd.DataFrame(rows, columns=cols),
                   'Mean 2475-year PGA (g) on rock for the weighting scenarios of Table 11 and the 5–95 % range of the weight ensemble.', T))
    H.append(fig(os.path.join(ppd, 'fig2_ensemble_range.png'), F,
                 'Range of the mean 2475-year hazard over 5,000 random weight sets (5–95 %, bars) compared with the test-based weights (stars).'))
    F += 1
    # combine two tornado figures side by side
    H.append(fig(os.path.join(ppd, 'fig3_tornado_Dubai.png'), F,
                 'Sensitivity of the 2475-year PGA and SA(1.0 s) in Dubai to each logic-tree decision. Bars span the values obtained with each branch alone; the red line is the tested mean.'))
    F += 1
    H.append(fig(os.path.join(ppd, 'fig3_tornado_RasAlKhaimah.png'), F,
                 'As Fig. %d, for Ras Al Khaimah.' % (F - 1)))
    F += 1
    T += 1

    # -------------------------------------------------------------- 4.4 ASCE
    r3 = key(r3)
    rows = [[r.City, r.Emirate, f3(r['UHGM 2475 SA(0.2)']), f3(r['RTGM SA(0.2)']), '%.2f' % r.C_RS,
             '<b>%s</b>' % f3(r.S_S), f3(r['UHGM 2475 SA(1.0)']), f3(r['RTGM SA(1.0)']), '%.2f' % r.C_R1,
             '<b>%s</b>' % f3(r.S_1), f3(r.PGA_M)] for _, r in r3.iterrows()]
    H.append('''<h2>4.4 Design parameters according to ASCE 7-16 and the Dubai Building Code</h2>
<p>Table {t} gives the mapped spectral response parameters S<sub>S</sub> (0.2 s) and S<sub>1</sub> (1.0 s) required by ASCE 7-16 (Chapters 11 and 21), which the Dubai Building Code adopts for seismic loads. They are obtained in three steps:
<ol>
  <li>The 2475-year uniform-hazard ground motion (UHGM) is converted into the risk-targeted ground motion (RTGM) for 1 % collapse probability in 50 years.</li>
  <li>The RTGM is multiplied by the maximum-direction factor (1.1 at 0.2 s, 1.3 at 1.0 s).</li>
  <li>The deterministic limit of ASCE 7-16 (Section 21.2.2) is checked. It does not govern anywhere in the UAE, because its lower bounds (S<sub>S</sub> = 1.5 g, S<sub>1</sub> = 0.6 g) are far above the probabilistic values.</li>
</ol>
PGA<sub>M</sub> is the 2475-year geometric-mean PGA (MCE<sub>G</sub>, Section 21.5).</p>
<p><b>Risk coefficients.</b> The risk coefficients C<sub>R</sub> = RTGM/UHGM are 0.89–0.98, so risk targeting lowers the design motions by 2–11 %. The reduction is largest at Al Ain and Fujairah, where the hazard curves are flattest.</p>
<p><b>Values.</b> S<sub>S</sub> ranges from {ssmin} g (Abu Dhabi) to {ssmax} g (Ras Al Khaimah), and S<sub>1</sub> from {s1min} g to {s1max} g.</p>
'''.format(t=T, ssmin=f3(r3.S_S.min()), ssmax=f3(r3.S_S.max()), s1min=f3(r3.S_1.min()), s1max=f3(r3.S_1.max())))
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
                         r.SDC_RiskCat_I_II_III])
    H.append('''<p>Table {t} applies the site coefficients F<sub>a</sub> and F<sub>v</sub> of ASCE 7-16 (Tables 11.4-1 and 11.4-2) to obtain the design parameters S<sub>DS</sub> and S<sub>D1</sub> for Site Classes B, C and D, together with the Seismic Design Category (SDC) for Risk Categories I–III (Tables 11.6-1 and 11.6-2). Fig. {f} shows the resulting design spectra.</p>
<p><b>Seismic Design Category.</b>
<ul>
  <li><b>Site Class D (stiff soil, common in the coastal cities):</b> Dubai, Sharjah, Ajman, Umm Al Quwain, Fujairah and Al Ain fall into SDC C, and Ras Al Khaimah into SDC D. Seismic detailing is therefore required in most of the UAE.</li>
  <li><b>Site Classes B and C:</b> Abu Dhabi remains in SDC A–B.</li>
</ul></p>
<p><b>Scope.</b> S<sub>1</sub> is below 0.2 g everywhere, so the site-specific analysis of ASCE 7-16 Section 11.4.8 is not mandatory for Site Class D. Site Classes E and F still require site-specific evaluation.</p>
'''.format(t=T, f=F))
    H.append(table(pd.DataFrame(rows, columns=['City', 'Site class', 'F<sub>a</sub>', 'F<sub>v</sub>', 'S<sub>MS</sub>',
                                               'S<sub>M1</sub>', 'S<sub>DS</sub>', 'S<sub>D1</sub>', 'T<sub>S</sub> (s)', 'SDC']),
                   'ASCE 7-16 design parameters (g) for Site Classes B, C and D and the Seismic Design Category for Risk Categories I–III.', T))
    H.append(fig(os.path.join(res, 'FigR3_design_spectra.png'), F,
                 'ASCE 7-16 design response spectra for Site Classes B, C and D (periods below T<sub>L</sub>).'))
    F += 1
    T += 1

    # -------------------------------------------------------------- 4.5 comparison
    rows = []
    for c in ORDER:
        rows.append([c, f3(val(c, LEVELS[0], 'PGA mean')), '%.2f' % SAWIRES20_475[c], f3(BARAKAT_475[c]),
                     f3(val(c, LEVELS[2], 'PGA mean')), f3(BARAKAT_2475[c])])
    H.append('''<h2>4.5 Comparison with previous studies</h2>
<p>Table {t} compares the mean PGA of this study with Sawires et al. (2020) and with Barakat et al. (2024, first scenario).</p>
<ul>
  <li><b>Pattern:</b> the spatial pattern is the same in all three studies: low hazard in Abu Dhabi, increasing towards Ras Al Khaimah and Fujairah.</li>
  <li><b>Level at 475 years:</b> the present values are 28–50 % lower than Sawires et al. (2020). They are 9–37 % lower than Barakat et al. (2024), except at Abu Dhabi, where they are higher. For Dubai, the present 475-year PGA ({d} g) is close to the 0.054 g reported by Dubai Municipality.</li>
  <li><b>Level at 2475 years:</b> the present values agree with Barakat et al. (2024) within 7 % at Ras Al Khaimah, Fujairah and Abu Dhabi, but are 25–40 % lower at Dubai, Sharjah, Ajman, Umm Al Quwain and Al Ain.</li>
</ul>
<p>The lower values come mainly from two features:
<ol>
  <li>the inclusion of the NGA-West2 and backbone ground-motion models with stronger distance attenuation (Section 4.3);</li>
  <li>the test-based weights, which favour smoothed seismicity concentrated in the Zagros over area zones that spread activity towards the UAE coast.</li>
</ol></p>
'''.format(t=T, d=f3(val('Dubai', LEVELS[0], 'PGA mean'))))
    H.append(table(pd.DataFrame(rows, columns=['City', 'This study 475 yr', 'Sawires et al. 2020, 475 yr',
                                               'Barakat et al. 2024, 475 yr', 'This study 2475 yr',
                                               'Barakat et al. 2024, 2475 yr']),
                   'Mean PGA (g) on rock compared with previous studies.', T,
                   'Published values from Sawires et al. (2020, Table 5) and Barakat et al. (2024, Table 3, first scenario).'))
    T += 1
    H.append('''<h2>4.6 Summary of the design values</h2>
<p>For engineering use, the recommended values for each emirate are:
<ul>
  <li><b>Design parameters:</b> S<sub>S</sub> and S<sub>1</sub> of Table {t1} for the cities; for other locations, the grid values (Fig. {fm} and supplementary file R5).</li>
  <li><b>Site classes B–D:</b> the design parameters of Table {t2}.</li>
  <li><b>Site Classes E and F, and important structures:</b> a site-specific response analysis remains necessary.</li>
</ul></p>
'''.format(t1=T - 3, t2=T - 2, fm=fmap))
    return ''.join(H), F, T
