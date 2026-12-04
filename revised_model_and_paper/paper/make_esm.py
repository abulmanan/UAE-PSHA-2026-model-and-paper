"""
Online Resource 1 (supporting tables and detailed methods) as an HTML file,
built from the result tables of the model (model_v3 by default); the HTML is
converted to .docx and .pdf with Word (build_paper.ps1).

Usage (OpenQuake python):  python make_esm.py [model folder] [output html]
"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, '..', 'model_v3')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'build', 'ESM_1.html')
RES, PPD, EX, SC = (os.path.join(V, 'model', 'results_design_values'), os.path.join(V, 'model', 'postprocess_results'),
                    os.path.join(V, 'results'), os.path.join(V, 'scripts'))
V3 = os.path.exists(os.path.join(V, 'model', 'ssm', 'dibba_long.xml'))
TITLE = ('Testing Published Seismic Source Models of the United Arab Emirates: Hazard Uncertainties and '
         'Risk-Targeted Design Parameters')
CITY = [('AbuDhabi', 'Abu Dhabi'), ('Dubai', 'Dubai'), ('Sharjah', 'Sharjah'), ('Ajman', 'Ajman'),
        ('UmmAlQuwain', 'Umm Al Quwain'), ('RasAlKhaimah', 'Ras Al Khaimah'), ('Fujairah', 'Fujairah'), ('AlAin', 'Al Ain')]
rd = lambda d, f, **k: pd.read_csv(os.path.join(d, f), **k)
pct = lambda x: int(round(100 * x))
MINUS = lambda s: s.replace('-', '−')
sgn = lambda v: MINUS('%+d' % v) if v else '0'


def rng(v, f='%.2f'):
    return (f + '–' + f) % (min(v), max(v))


def table(caption, head, rows, note=None, widths=None):
    h = '<p class="cap"><b>%s</b> %s</p>\n<table>\n<tr>%s</tr>\n' % (
        caption.split(' ', 2)[0] + ' ' + caption.split(' ', 2)[1], caption.split(' ', 2)[2],
        ''.join('<th%s>%s</th>' % (' style="width:%s"' % widths[i] if widths else '', c) for i, c in enumerate(head)))
    for r in rows:
        h += '<tr>%s</tr>\n' % ''.join('<td>%s</td>' % c for c in r)
    return h + '</table>\n' + ('<p class="note">%s</p>\n' % note if note else '')


# ------------------------------------------------------------------ data
w = json.load(open(os.path.join(SC, 'weights.json')))
chi = w['coupling']
mt = rd(SC, 'model_test_results.csv')
chi_train = float(mt.coupling_train.iloc[0])
ce = rd(EX, 'coupling_events.csv')
full_rate = len(ce) / (2019.36 - 1920) / chi
mk = rd(EX, 'makran_likelihood.csv', index_col=0)
tor = rd(PPD, '3_tornado_branches.csv')
r4 = rd(RES, 'R4_site_classes_SDS_SD1_SDC.csv')
r3 = rd(RES, 'R3_ASCE7-16_Ss_S1_PGAM.csv').set_index('City')
sr = pd.concat([rd(EX, 'sensitivity_runs.csv'), rd(EX, 'fault_removal_sensitivity.csv')])
zr = rd(SC, 'zone_rates_refit.csv').set_index('zone')
ch = rd(EX, 'oq_city_vs_grid_curves.csv')
oq = rd(EX, 'oq_runs_check.csv')
n_rlz, n_grp = int(oq.n_rlzs.iloc[0]), int(oq.n_groups.iloc[0])
n_paths = n_rlz // 60
S = []          # html parts

# ------------------------------------------------------------------ Table S1 (unchanged input data)
s1 = rd(os.path.join(HERE, 'source'), 'table_S1_faults.csv', dtype=str)
S.append('<h2>GEM/EMME faults used in models B and D</h2>')
S.append(table('Table S1 Parameters of the 40 GEM/EMME faults (truncated Gutenberg–Richter, M<sub>w</sub> 6.5–M<sub>max</sub>, '
               'seismic coupling %.2f)' % chi,
               ['EMME ID', 'Mechanism', 'Dip (°)', 'Depth (km)', 'Length (km)', 'Width (km)', 'Area (km²)',
                'Slip rate (mm/yr)', 'M<sub>max</sub>', 'b', 'a', 'RP M<sub>w</sub> ≥ 6.5 (yr)'], s1.values.tolist()))

# ------------------------------------------------------------------ Table S2
S.append('<h2>Supporting analyses</h2>')
tw = rd(EX, 'test_weight_variants.csv', index_col=0)
S.append(table('Table S2 Weights of the crustal models A–D under alternative weighting rules (test of Section 3.3)',
               ['Weighting rule', 'A', 'B', 'C', 'D'], [[k] + ['%.3f' % v for v in r] for k, r in tw.iterrows()],
               'Tempered: information gain per earthquake, Eq. (1). Untempered: likelihood ratio exp(L<sub>k</sub> − L<sub>A</sub>). '
               'Rate-normalised: forecasts scaled to the observed number of events before the likelihood is computed, so that only '
               'the location and magnitude of the events are scored. Alternative priors are combined with the tempered likelihood.'))

# ------------------------------------------------------------------ Table S3
S.append(table('Table S3 Data provenance of the model parameters with respect to the test period 2011.0–2019.36',
               ['Parameter (models)', 'Source', 'Data and period', 'Could post-2010 events have influenced it?', 'Role in the test'],
               [['Zone geometry, activity rate, b-value, M<sub>max</sub>, depths (A, D; M3; IN-01, IN-02)', 'Sawires et al. (2019)',
                 'Catalogue to 2019', 'Yes (2011–2019)', 'Hazard model only; not used in the test'],
                ['Zone activity rates in the test (A, D)', 'This study, Eq. (1)', 'Catalogue before 2011', 'No', 'Learnt'],
                ['Smoothed seismicity (B, C)', 'This study', 'M<sub>w</sub> ≥ 5.0, 1975–2010 (test)', 'No', 'Learnt'],
                ['Kernel parameters c, n', 'This study', '1975–2000 → 2001–2010', 'No', 'Learnt'],
                ['Completeness table', 'Sawires et al. (2019), checked in this study', 'Whole catalogue to 2019',
                 'Yes (estimated from the whole catalogue)', 'Not re-estimated'],
                ['Declustering', 'Gardner and Knopoff (1974) window', 'Whole catalogue', 'Indirectly (aftershock removal)', 'Fixed method'],
                ['Fault traces, dip, depths, slip rates (GEM/EMME)', 'Styron and Pagani (2020)',
                 'Geological and geodetic studies compiled for the EMME project and the GEM database (published 2020)',
                 'Possibly (compilation after 2010)', 'Not re-estimated'],
                ['Fault M<sub>max</sub>', 'Wells and Coppersmith (1994), from fault area', 'Geometry', 'No (no catalogue input)', 'Derived'],
                ['Fault coupling χ (B, D)', 'This study', 'M<sub>w</sub> ≥ 6.5, 1920–2010 (test)', 'No', 'Learnt'],
                ['Dibba and Oman Range Frontal faults', 'Barakat et al. (2024)', 'Published 2024', 'Possibly', 'Not re-estimated'],
                ['Makran convergence, geometry', 'Vernant et al. (2004); EMME14/GEM', 'GPS and slab model', 'No (not seismicity-based)', 'Fixed']],
               'Only the rows marked "Learnt" are estimated from the training catalogue; the others are common to the models that '
               'use them and were not adjusted to the test events.'))

# ------------------------------------------------------------------ Table S4
S.append(table('Table S4 The earthquakes of M<sub>w</sub> ≥ 6.5 inside the crustal zones and outside the Makran (1920–2019) that '
               'calibrate the fault coupling χ',
               ['Date', 'Longitude (°E)', 'Latitude (°N)', 'Depth (km)', 'M<sub>w</sub>', 'Zone'],
               [['%04d-%02d-%02d' % (r.year, r.month, r.day), '%.2f' % r.longitude, '%.2f' % r.latitude, '%.0f' % r.depth,
                 '%.1f' % r.mw, r.zone] for r in ce.itertuples()],
               'All %d events precede the test period. χ = observed rate / rate of the 40 GEM/EMME faults at full coupling: '
               '%d/91.0 yr ÷ %.3f yr<sup>−1</sup> = %.3f (test, to 2010) and %d/99.4 yr ÷ %.3f yr<sup>−1</sup> = %.3f (hazard model, to '
               '2019.36). Only earthquakes inside the crustal source zones are counted; the M<sub>w</sub> 6.7 earthquake of 13 June 1934 '
               '(62.64°E, 27.63°N), about 70 km north of zone Sh-07, lies outside them.'
               % (len(ce), len(ce), full_rate, chi_train, len(ce), full_rate, chi)))

# ------------------------------------------------------------------ Table S5
lab = lambda k: 'M3 area zone' if k == 'area' else '%s, χ = %.2f' % (
    {'seg': 'M1 segmented', 'full': 'M1 full margin', 'line': 'M2 line fault'}[k.split('_')[0]], int(k[-3:]) / 100)
by = lambda col: mk.groupby(mk.type.map({'seg': '3d', 'full': '3d', 'line': 'line', 'area': 'area'}))[col].sum()
wx = by('weight_if_2013_counted')
S.append(table('Table S5 Poisson likelihood of the Makran branches: expected number of interface earthquakes of M<sub>w</sub> ≥ 6.5 '
               'west and east of 60.7°E in 1920–2019 (observed: 0 west, 1 east, the 1945 M<sub>w</sub> 8.1 event; the 2013 M<sub>w</sub> 7.8 '
               'Balochistan strike-slip earthquake is not counted)',
               ['Branch', 'Prior', 'Expected W / E, 1920–2019', 'ln L', 'Relative likelihood', 'Posterior weight'],
               [[lab(k), '%.3f' % r.prior, '%.2f / %.2f' % (r.expected_W, r.expected_E), MINUS('%.2f' % r.lnL),
                 '%.3f' % r.likelihood_rel, '%.3f' % r.weight] for k, r in mk.iterrows()],
               'ln L = −λ<sub>W</sub> − λ<sub>E</sub> + n<sub>E</sub> ln λ<sub>E</sub> + n<sub>W</sub> ln λ<sub>W</sub> (constant terms omitted). '
               'The area zone carries its rate east of 60.7°E only. Posterior ∝ prior × likelihood; branches below 0.1%% are removed. '
               'If the 24 September 2013 M<sub>w</sub> 7.8 Balochistan earthquake, a strike-slip rupture of the overriding wedge '
               '(Avouac et al., 2014), were counted as a second interface event in the east, the weights of the three representations '
               'would be %.2f (3-D interface), %.2f (line fault) and %.2f (area zone).' % (wx['3d'], wx['line'], wx['area'])))

# ------------------------------------------------------------------ Table S6
ds = rd(EX, 'deagg_distance_shares.csv')
ds = ds[ds.return_period == 2475].set_index(['city', 'imt'])
gc = rd(EX, 'gmpe_distance_cut.csv')
gc = gc[gc.return_period == 2475].set_index(['city', 'imt'])
rows = []
for c, n in CITY:
    rows.append([n] + ['%d' % pct(ds.loc[(c, i), 'share_R_gt_200']) for i in ('PGA', 'SA(1.0)', 'SA(2.0)')]
                + ['%d' % pct(ds.loc[(c, 'SA(2.0)'), 'share_R_gt_300'])]
                + [sgn(pct(gc.loc[(c, i), 'ratio_zafarani_cut200'] - 1)) for i in ('PGA', 'SA(1.0)', 'SA(3.0)')])
S6 = rows
S.append(table('Table S6 Distance range of the controlling earthquakes and the ground-motion models (2475-year mean hazard): share '
               'of the hazard from sources beyond 200 km (limit of Zafarani et al., 2018) and 300 km, and the change of the hazard '
               'when the Zafarani et al. (2018) branches ignore crustal sources beyond 200 km',
               ['City', 'R > 200 km: PGA (%)', 'R > 200 km: SA(1.0 s) (%)', 'R > 200 km: SA(2.0 s) (%)', 'R > 300 km: SA(2.0 s) (%)',
                'Zafarani cut at 200 km: PGA (%)', 'Zafarani cut at 200 km: SA(1.0 s) (%)', 'Zafarani cut at 200 km: SA(3.0 s) (%)'], rows,
               'Shares from the M–R–ε deaggregation (all branches). Crustal and intraslab sources are integrated to 300 km (the limit '
               'of ASK14 and of the NGA-Sub slab models) and interface sources to 500 km (the limit of Abrahamson and Gülerce, 2020), '
               'so beyond 300 km only the Makran interface contributes. The cut is a bound: it removes the distant contribution of the '
               'Zafarani et al. (2018) branches entirely rather than correcting it.'))

# ------------------------------------------------------------------ Table S7
rr = rd(EX, 'recent_rate_sensitivity.csv').set_index(['city', 'imt'])
ts = rd(EX, 'trace_shift.csv')
ts = ts[ts.return_period == 2475].set_index(['city', 'imt', 'case']).ratio
rows = [[n, sgn(pct(rr.loc[(c, 'PGA'), 'ratio'] - 1)), sgn(pct(rr.loc[(c, 'SA(1.0)'), 'ratio'] - 1))]
        + ['%s / %s' % (sgn(pct(ts[(c, i, 'trace_ne')] - 1)), sgn(pct(ts[(c, i, 'trace_sw')] - 1))) for i in ('PGA', 'SA(1.0)')]
        for c, n in CITY]
rate_f = float(rr.rate_factor_M5_6.iloc[0])
S.append(table('Table S7 Further sensitivities of the 2475-year mean hazard: (i) the rate of M<sub>w</sub> 5–6 earthquakes of the test '
               'period instead of the long-term rate; (ii) the traces of the Dibba and Oman Range Frontal faults shifted 5 km '
               'perpendicular to their strike',
               ['City', 'Recent M<sub>w</sub> 5–6 rate: PGA (%)', 'Recent M<sub>w</sub> 5–6 rate: SA(1.0 s) (%)',
                'UAE fault traces 5 km NE / SW: PGA (%)', 'UAE fault traces 5 km NE / SW: SA(1.0 s) (%)'], rows,
               '(i) The 2011–2019 rate of M<sub>w</sub> 5.0–6.0 events is %.2f times the 1975–2019 rate; the contribution of M<sub>w</sub> '
               '&lt; 6 (from the deaggregation) is scaled by this factor. (ii) Separate OpenQuake runs%s.'
               % (rate_f, '; both traces of the Dibba fault are shifted, and the mean over the two Dibba branches is given' if V3 else '')))

# ------------------------------------------------------------------ Table S8
rb = rd(EX, 'rtgm_beta_sensitivity.csv')
rows = [['%.1f' % b, imt, rng(x.C_R), rng(x.ratio_to_beta06, '%.3f')] for (b, imt), x in rb.groupby(['beta', 'imt'])]
b57 = rb[rb.beta.isin([0.5, 0.7])].ratio_to_beta06
S.append(table('Table S8 Sensitivity of the risk-targeted ground motion to the dispersion β of the generic collapse fragility (range '
               'over the eight cities)', ['β', 'Period', 'C<sub>R</sub> = RTGM/UHGM', 'RTGM / RTGM(β = 0.6)'], rows))

# ------------------------------------------------------------------ Table S9
d = r4[r4.City == 'Dubai']
rows = [[r.Site_class, '%.3f' % r.S_S, '%.3f' % r.S_1, '%.2f' % r.F_a, '%.2f' % r.F_v,
         '%.2f × %.3f = %.3f' % (r.F_a, r.S_S, r.S_MS), '%.2f × %.3f = %.3f' % (r.F_v, r.S_1, r.S_M1),
         '⅔ × %.3f = %.3f' % (r.S_MS, r.S_DS), '⅔ × %.3f = %.3f' % (r.S_M1, r.S_D1), r.SDC_RiskCat_I_II_III, r.SDC_RiskCat_IV]
        for r in d.itertuples()]
S.append(table('Table S9 Worked example of the ASCE 7-16 design parameters for Dubai on Site Classes B, C and D',
               ['Site class', 'S<sub>S</sub> (g)', 'S<sub>1</sub> (g)', 'F<sub>a</sub>', 'F<sub>v</sub>', 'S<sub>MS</sub> = F<sub>a</sub>S<sub>S</sub>',
                'S<sub>M1</sub> = F<sub>v</sub>S<sub>1</sub>', 'S<sub>DS</sub>', 'S<sub>D1</sub>', 'SDC (RC I–III)', 'SDC (RC IV)'], rows,
               'F<sub>a</sub> and F<sub>v</sub> from ASCE 7-16 Tables 11.4-1 and 11.4-2 (unchanged by Supplement 1), linear interpolation '
               'between the tabulated S<sub>S</sub> and S<sub>1</sub>. The SDC is the more severe of the categories from S<sub>DS</sub> '
               '(Table 11.6-1: A &lt; 0.167 g ≤ B &lt; 0.33 g ≤ C &lt; 0.50 g ≤ D) and from S<sub>D1</sub> (Table 11.6-2: A &lt; 0.067 g ≤ B '
               '&lt; 0.133 g ≤ C &lt; 0.20 g ≤ D), with the Risk Category IV column of each table for RC IV. The values for all cities and '
               'site classes are in the repository named in the data availability statement of the article.'))

# ------------------------------------------------------------------ Table S10
gw = rd(EX, 'gmpe_weights_main_lp.csv')
GN = [('Zafarani', 'Zafarani et al. (2018)'), ('AbrahamsonEtAl2014', 'Abrahamson et al. (2014)'),
      ('= -1.28', 'Kotha et al. (2020), c<sub>3</sub> − 1.28τ<sub>c3</sub>'), ('= 0.0', 'Kotha et al. (2020), c<sub>3</sub>'),
      ('= 1.28', 'Kotha et al. (2020), c<sub>3</sub> + 1.28τ<sub>c3</sub>'), ('Parker', 'Parker et al. (2020)'),
      ('Kuehn', 'Kuehn et al. (2020)'), ('AbrahamsonGulerce', 'Abrahamson and Gülerce (2020)'), ('Zhao', 'Zhao et al. (2006)')]
rows, last = [], None
for r in gw.itertuples():
    nm = next(v for k, v in GN if k in r.gmpe)
    rows.append([r.trt if r.trt != last else '', nm, '%g' % r.main, '—' if pd.isna(r._4) else '%g' % r._4])
    last = r.trt
S.append(table('Table S10 Ground-motion weights of the main and the long-period logic trees',
               ['Tectonic region', 'Model', 'Main tree (PGA–4 s)', 'Long-period tree (3–8 s)'], rows,
               'In the long-period tree the weights of the two models not defined beyond 4 s (Zafarani et al., 2018; Zhao et al., 2006) '
               'are redistributed in proportion to the remaining weights of the same tectonic region.'))

# ------------------------------------------------------------------ Table S11
ml = rd(EX, 'makran_longperiod.csv')
ml = ml[ml.return_period == 2475]
rows = []
for (tree, imt), x in ml.groupby(['tree', 'imt'], sort=False):
    a, b = x[x.grouping == 'representation'], x[x.grouping == 'branch']
    rows.append([{'main': 'Main', 'long period': 'Long period'}.get(tree, tree), imt, rng(a.factor), rng(b.factor),
                 dict(CITY)[b.loc[b.factor.idxmax(), 'city']]])
S11 = rows
S.append(table('Table S11 Effect of the Makran representation on the 2475-year long-period hazard: ratio of the highest to the lowest '
               'conditional mean hazard (range over the eight cities)',
               ['Logic tree', 'Period', 'Factor between the three representations', 'Factor between the nine Makran branches',
                'Largest at'], rows))

# ------------------------------------------------------------------ Tables S12, S13 (revised model only)
if V3:
    t = tor[tor.group == 'Dibba fault trace'].drop(columns='group').pivot_table(index='city', columns='branch')
    cols = ['PGA_2475', 'SA(0.2)_2475', 'SA(1.0)_2475', 'SA(3.0)_2475']
    rows = [[n] + ['%.3f / %.3f (%s)' % (t[c]['dibba_long'][k], t[c]['dibba_short'][k],
                                           sgn(pct(t[c]['dibba_short'][k] / t[c]['dibba_long'][k] - 1))) for c in cols] for k, n in CITY]
    S.append(table('Table S12 Effect of the trace of the Dibba fault on the 2475-year mean hazard (g): digitised trace of 293 km / '
                   'central part of 64 km, and the change in percent',
                   ['City', 'PGA', 'SA(0.2 s)', 'SA(1.0 s)', 'SA(3.0 s)'], rows,
                   'Conditional means of the two branches of the Dibba level of the logic tree, all other branches at their weights. '
                   'The two traces have the same slip rate (0.3 mm/yr) and M<sub>max</sub> (6.99), so the moment rate of the central '
                   'part is 22% of that of the digitised trace.'))
    sys.path.insert(0, SC)
    os.environ['GEM_FAULTS'] = 'nofile'
    import step2_sources_v2 as s2
    from shapely.geometry import Point
    from shapely.ops import unary_union
    zones = s2.read_zones()
    crust = {k: z for k, z in zones.items() if z['trt'] == 'Active Shallow Crust'}
    region = unary_union([z['poly'].buffer(0) for z in crust.values()])
    cells = s2.make_grid(region)
    cat = pd.read_csv(os.path.join(s2.DATA, 'catalogue_shallow.csv'))
    cat['t'] = cat.year + (cat.month - 1) / 12. + (cat.day - 1) / 365.
    cat['cell'] = s2.cell_index(cells, cat.longitude.values, cat.latitude.values)
    te = cat[(cat.mw >= 5) & (cat.t >= s2.T_TRAIN) & (cat.t < s2.T_END)]
    out = te[te.cell < 0]
    N_ALL, N_IN = len(te), int((te.cell >= 0).sum())
    rows = []
    for r in out.itertuples():
        p = Point(r.longitude, r.latitude)
        near = min(crust, key=lambda k: crust[k]['poly'].distance(p))
        rows.append(['%04d-%02d-%02d' % (r.year, r.month, r.day), '%.2f' % r.longitude, '%.2f' % r.latitude, '%.0f' % r.depth,
                     '%.1f' % r.mw, near, '%d' % (round(crust[near]['poly'].distance(p) * 111. / 5) * 5 or 5)])
    S.append(table('Table S13 The shallow earthquakes of M<sub>w</sub> ≥ 5.0 of the test period (2011.0–2019.36) that lie outside the '
                   'crustal source zones and are not part of the test',
                   ['Date', 'Longitude (°E)', 'Latitude (°N)', 'Depth (km)', 'M<sub>w</sub>', 'Nearest zone', 'Distance to it (km, approx.)'],
                   rows,
                   'The catalogue contains %d shallow mainshocks of M<sub>w</sub> ≥ 5.0 in the test period; %d lie in the cells of the '
                   'crustal zones and are tested. The models forecast no earthquakes outside the zones, so the %d events above cannot '
                   'be scored. The M<sub>w</sub> 7.8 Balochistan earthquake of 24 September 2013 is not represented by any source of the '
                   'hazard model; it lies about 900 km from the nearest of the eight cities, beyond the integration distance.'
                   % (N_ALL, N_IN, len(out))))

# ------------------------------------------------------------------ detailed methods
g = lambda case, col: sr[sr.case == case].set_index('city')[col]
up = lambda v: pct(v - 1)
cl, chh, mm_, rz, eh = (g('coupling_low', 'PGA_ratio'), g('coupling_high', 'PGA_ratio'), g('fault_mmax_minus', 'SA(0.2)_ratio'),
                        sr[sr.case == 'reestimated_rates'], g('elhussain_sh09', 'PGA_ratio'))
others = [c for c, _ in CITY if c not in ('AlAin', 'RasAlKhaimah')]
short = pd.concat([sr[sr.case.isin(['coupling_low', 'coupling_high', 'fault_mmax_minus', 'fault_mmax_plus'])].set_index('city')[c]
                   for c in ('PGA_ratio', 'SA(0.2)_ratio')])
oth_max = pct(abs(short[short.index.isin(others)] - 1).max())
mmx = sr[sr.case == 'fault_mmax_minus'].set_index('city')[['PGA_ratio', 'SA(0.2)_ratio']].max(axis=1)
chx = sr[sr.case == 'coupling_high'].set_index('city')
rz_min = pct(1 - rz[['PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio', 'SA(3.0)_ratio']].values.min())
ad200 = S6[0][1]
oth200 = max(int(r[1]) for r in S6[1:])
zc = lambda col: [int(MINUS(r[col]).replace('−', '-')) for r in S6]
ad_cut = (abs(zc(5)[0]), max(abs(zc(6)[0]), abs(zc(7)[0])))
oth_cut = (max(abs(v) for v in zc(5)[1:]), max(abs(v) for v in zc(6)[1:] + zc(7)[1:]))
r300 = max(int(r[4]) for r in S6)
r300_city = S6[int(np.argmax([int(r[4]) for r in S6]))][0]
n_sparse = (int(zr.n_final['Sh-06']), int(zr.n_final['Sh-09']))
dev = max(abs(zr.nu4_final[z] / zr.nu4_published[z] - 1) for z in ('Sh-02', 'Sh-03', 'Sh-04', 'Sh-05'))
sh2 = zr.loc['Sh-02']
term = 1 - 10 ** (-sh2.b * (sh2.mmax - 4))
rv = rd(EX, 'rtgm_verification.csv')
dibba = ('The trace of the Dibba fault as digitised is 293 km long, from the Strait of Hormuz (56.82°E, 26.30°N) to 55.30°E, '
         '24.05°N in the emirate of Abu Dhabi, well beyond the Dibba area after which the fault is named. Since the moment rate '
         'of a fault is proportional to its length, the length of this trace is a level of the logic tree: the digitised trace and '
         'its central part only (64 km, from the coast north of Dibba to the Dhaid area), with the same slip rate and '
         'M<sub>max</sub> and equal weights set by judgement (Online Resource 1, Table S12). ') if V3 else ''
S.append('<h2>Detailed methods</h2>')
S.append('''<h3>Completeness of the catalogue</h3>
<p>A catalogue is only "complete" above a certain magnitude for each period: small earthquakes were not recorded in the early 20th
century. The completeness periods (Table 2, Fig. 3a) follow Sawires et al. (2019, Table 1), checked against the annual number of
events in each magnitude class: the rate of M<sub>w</sub> 4.5–5.0 events triples after 2007, and M<sub>w</sub> ≥ 5.5 is complete from 1920.
For M<sub>w</sub> 5.0–5.5 the rate in 1945–1960 is half that of later decades, so this class is taken as complete from 1960 rather
than 1945. M<sub>w</sub> 4.0–4.5 is not used, because even after 2007 it contains fewer events than M<sub>w</sub> 4.5–5.0. The
historical events before 1920 are used to constrain the maximum magnitudes, not the rates. The resulting frequency–magnitude
distribution of the shallow crust (Fig. 3b) follows the Gutenberg–Richter law with b = 1.16.</p>
<h3>Activity rates of the area zones and conversion to the OpenQuake a-value</h3>
<p><b>Activity rates for the test.</b> For the test of Section 3.3 the models must be learnt from the data before 2011 only, so there
the activity rate of each shallow zone is re-estimated from the catalogue to 2010. For fixed b and M<sub>max</sub>, the
maximum-likelihood a-value over the completeness windows (Weichert, 1980) is</p>
<p class="eq">10<sup>a</sup> = N<sub>obs</sub> / Σ<sub>i</sub> T<sub>i</sub> [ g(m<sub>i</sub>) − g(m<sub>i+1</sub>) ],&nbsp;&nbsp; g(m) =
10<sup>−b·min(m, M<sub>max</sub>)</sup> − 10<sup>−b·M<sub>max</sub></sup></p>
<p>where N<sub>obs</sub> is the number of shallow events in the zone within the completeness windows [m<sub>i</sub>,
m<sub>i+1</sub>) × [year<sub>i</sub>, end] of Table 2 and T<sub>i</sub> the length of each window. The same estimate on the whole
catalogue (to 2019) checks the published rates (Table 3): the zones with most data (Sh-02 to Sh-05) reproduce them within %d%%,
while the rates of sparsely populated zones (Sh-06, Sh-09: %d and %d events) are lower and uncertain. The published Sawires et al.
(2019) rates were fitted by least squares with free b-values; the re-estimated rates serve as a sensitivity case (Section 4.4),
and for the Oman Mountains zone Sh-09 the much lower rate of the El-Hussain et al. (2018) zone model (0.24 instead of %.2f events
of M<sub>w</sub> ≥ 4.0 per year) is tested as well.</p>
<p><b>Conversion to the OpenQuake a-value.</b> A zone rate ν (M<sub>w</sub> ≥ 4.0 per year) corresponds to</p>
<p class="eq">a = log<sub>10</sub>[ ν / (1 − 10<sup>−b(M<sub>max</sub> − 4)</sup>) ] + 4b &nbsp;&nbsp;&nbsp; (S1)</p>
<p>For example, for zone Sh-02 (published ν = %.2f, b = %.2f, M<sub>max</sub> = %.2f): 1 − 10<sup>−%.2f×%.2f</sup> = %.4f, so a =
log<sub>10</sub>(%.2f / %.4f) + 4 × %.2f = %.3f. Entering ν directly as the a-value, as in some earlier implementations, changes the
rates by orders of magnitude.</p>''' % (pct(dev), n_sparse[0], n_sparse[1], zr.nu4_published['Sh-09'], sh2.nu4_published, sh2.b,
                                        sh2.mmax, sh2.b, sh2.mmax - 4, term, sh2.nu4_published, term, sh2.b, sh2.a_published))
S.append('''<h3>Fault sources</h3>
<p>Faults are modelled as planar sources with a known trace, dip and depth range (Online Resource 1, Table S1).</p>
<ol>
<li><b>Selection.</b> The EMME faults of the GEM Global Active Faults database (Styron and Pagani, 2020) whose mid-point lies inside
the crustal zones and outside the Makran interface: 40 fault traces (25 reverse, 10 strike-slip and 5 oblique). The selection
criteria (net slip rate and mechanism given, M<sub>w</sub> ≥ 6.6 possible) exclude none of them, so the model contains every EMME
fault of the source region; the faults of the Oman Mountains inside the UAE are not in the database and are added from Barakat et
al. (2024) below. The database stores some faults as several segments under one identifier; ME_IR30, for example, consists of two
adjacent traces of 72 and 109 km, which are kept as separate sources (ME_IR30 and ME_IR30_2).</li>
<li><b>Geometry.</b> Dip, upper and lower seismogenic depth are the database values; the down-dip width is W = (h<sub>lower</sub> −
h<sub>upper</sub>)/sin δ and the fault area A = L·W, with L the trace length. M<sub>max</sub> is the median magnitude of the Wells
and Coppersmith (1994) magnitude–area relation for the full fault area, with the relation of the fault mechanism (strike-slip: M =
3.98 + 1.02 log A; reverse: M = 4.33 + 0.90 log A; A in km²; oblique faults by their rake). A cap of 8.0 is applied as an upper
bound for crustal faults of the region, whose largest known earthquakes are below M<sub>w</sub> 8; it is not reached (the values
are M<sub>w</sub> 6.86–7.75). Each trace is treated as one segment that can rupture over its full length; adjacent traces are not
linked.</li>
<li><b>Recurrence.</b> The seismic moment rate is Ṁ<sub>0</sub> = χ μ A s (μ = 3 × 10<sup>10</sup> Pa, s the slip rate). It is
distributed over a truncated Gutenberg–Richter distribution between M<sub>w</sub> 6.5 and M<sub>max</sub>, with the b-value of the
host zone; with log<sub>10</sub>M<sub>0</sub> = 1.5M<sub>w</sub> + 9.05, the a-value follows in closed form from Ṁ<sub>0</sub> =
∫ M<sub>0</sub>(m) |dN/dm| dm. The rates are discretised in magnitude bins of 0.1.</li>
<li><b>Coupling.</b> Not all slip is released in earthquakes. A single regional coupling χ is chosen so that the faults together
reproduce the observed rate of M<sub>w</sub> ≥ 6.5 outside the Makran since 1920: %d events (Online Resource 1, Table S4), giving χ =
%.2f for the hazard model. χ is a calibration factor for the moment rate of the fault set as a whole, not a physically established
coupling of each fault. For the tests of Section 3.3 the same calibration uses only the events up to 2010 (also %d events, χ =
%.2f). A single value is a simplification, since the faults differ in setting and activity; its effect, and that of
M<sub>max</sub>, is quantified in Section 4.4 with χ at the bounds of the 95%% Poisson interval of the %d events (the upper bound
capped at full coupling, χ = 1) and with M<sub>max</sub> ± 0.3 for all faults.</li>
</ol>
<p><b>UAE faults from Barakat et al. (2024).</b> Barakat et al. (2024) characterised the line faults of the region (Table 4). Their
Dibba and Oman Range Frontal faults lie inside the UAE and are not in the GEM database; they are added to all four crustal models
with Barakat's slip rates, mechanism (strike-slip) and mean M<sub>max</sub> (Table 5), and with traces digitised from their
Fig. 2c, which are approximate. %sBarakat et al. (2024) modelled the faults with a characteristic magnitude distribution; here the
Youngs and Coppersmith (1985) characteristic distribution is used from M<sub>w</sub> 6.0, with the same coupling χ as the GEM/EMME
faults so that all faults are treated alike. Barakat et al. (2024) describe the 0.3 mm/yr of the Dibba fault as an uplift rate and
the 0.5 mm/yr of the Oman Range Frontal fault as a dip-slip rate, although both faults are listed as strike-slip; the rates are
used here as slip rates on vertical strike-slip faults. Between M<sub>w</sub> 6.0 and the maximum magnitude of the distributed
seismicity (6.2 in zone Sh-09, 6.5 in the smoothed models) these two faults add to the distributed seismicity of the crustal
models; the overlap is small because their moment is concentrated near the characteristic magnitude. The moment rate is computed
for the whole trace of each source, but an earthquake does not rupture the whole trace: the ruptures of each magnitude float along
the fault with the dimensions of the Wells and Coppersmith (1994) magnitude–area relation, a few tens of kilometres for the largest
magnitudes, of the same order as the rupture lengths of about 81 and 68 km that Barakat et al. (2024) give for M<sub>max</sub>.
The vertical dip, the seismogenic depth (0–20 km) and the minimum magnitude of 6.0 are assumptions of this study, not values of
Barakat et al. (2024). These two faults are the least constrained sources of the model, and the test of Section 3.3 does not
address them; their influence is bounded in Section 4.4 by removing them altogether. Because the traces are digitised from a
figure, the effect of their location was tested by shifting the traces 5 km to either side (Online Resource 1, Table S7). The
other faults of Table 4 lie in Iran, where the same structures are already represented by the GEM/EMME faults.</p>'''
         % (len(ce), chi, len(ce), chi_train, len(ce), dibba))
S.append('''<h3>Weighting rule and status of the test</h3>
<p>Eq. (1) is a deliberate tempering of the likelihood ratio, not the Bayesian posterior probability, which would be proportional to
exp(L<sub>k</sub>). The posterior treats the test period as a complete sample of the future; with 59 events it would give model C a
weight of %.2f, although the skill of earthquake forecasts is known to vary between periods and the log-likelihood differences are
dominated by a few cells. Dividing by N measures the average skill per earthquake, so that each further event of the test changes
the weights only in proportion to its information. The choice of N as divisor, rather than another measure of effective sample
size, is itself a judgement; Online Resource 1, Table S2 therefore gives the weights for the untempered likelihood, for the
rate-normalised forecasts, and for three alternative priors. The weights from Eq. (1) are relative weights among the four published
representations, not a validation of any of them.</p>
<p><b>Status of the test.</b> The test is pseudo-prospective for everything estimated from the catalogue. It is not fully
prospective: the zone geometry, b-values and M<sub>max</sub> of Sawires et al. (2019) were derived from a catalogue that extends to
2019, and the fault traces and slip rates are geological information compiled after 2010. Online Resource 1, Table S3 lists the
provenance of every parameter and whether post-2010 observations could have influenced it. These elements are common to the models
that use them and were not tuned to the test events, but the test cannot exclude that they carry some information from the test
period. The tested models use the zone rates re-estimated to 2010, whereas the hazard model uses the published rates; with the rates
re-estimated from the whole catalogue the 2475-year hazard changes by at most %d%% (Section 4.4), so the relative weights are
transferred to the hazard model.%s</p>''' % (tw.loc[tw.index[1], 'C'], rz_min,
                                             ' The test covers the earthquakes inside the crustal source zones; the seven events of the '
                                             'test period outside them are listed in Online Resource 1, Table S13.' if V3 else ''))
m1_dist = ('about 105 km (Fujairah) and 150 km (Ras Al Khaimah) from the western end of the 3-D interface M1, and about 115 and 190 km '
           'from the line fault M2,' if V3 else
           'about 40–50 km (Ras Al Khaimah and Fujairah, western end of the 3-D interface M1; about 100 km for the line fault M2)')
S.append('''<h3>Ground-motion models</h3>
<ol>
<li><b>Crustal earthquakes.</b> Zafarani et al. (2018) is derived from Iranian records and represents the source region directly,
but has no continuous site term: on its EC8 site classes, the reference rock of this study (V<sub>S30</sub> = 760 m/s) falls into
class B. Abrahamson et al. (2014) is a global NGA-West2 model with the California attenuation (no Middle East regional term
exists). Kotha et al. (2020) is a European–Middle Eastern backbone model, used here in the form adapted for the 2020 European
Seismic Hazard Model (Weatherill et al., 2020), with its site term for V<sub>S30</sub>; since its regional attenuation clusters
cover only Europe, the generic coefficient c<sub>3</sub> of the anelastic attenuation is used, with three branches at its 10th,
50th and 90th percentiles (c<sub>3</sub> ± 1.28 τ<sub>c3</sub>, weights 0.2/0.6/0.2). This discretisation is chosen here; it
represents about 80%% of the standard deviation τ<sub>c3</sub> and is narrower than the three-point scheme of the ESHM20 logic
tree. Attenuation matters for the UAE, which lies 100–300 km from the main Iranian sources. Crustal sources are integrated to
300 km, the limit of ASK14, but beyond the 200 km of Zafarani et al. (2018). OpenQuake evaluates every model beyond its stated
range without capping, so the distance terms of Zafarani et al. (2018) are extrapolated between 200 and 300 km. Sources beyond
200 km contribute %s%% of the 2475-year PGA hazard at Abu Dhabi but at most %d%% at the other cities (Online Resource 1, Table S6).
If the Zafarani et al. (2018) branches ignore them altogether, a lower bound, the 2475-year hazard at Abu Dhabi falls by %d%%
(PGA) to %d%% (1–3 s), and at the other cities by at most %d%% at short periods and %d%% at 1–3 s. ASK14 is used with its California
attenuation, the only regionalisation that applies; at 100–300 km the three crustal models differ most, which is the main reason
for the spread between the crustal branches at Abu Dhabi and Dubai (Section 4.4). The basin-depth terms of the models that have
them are left at their default for V<sub>S30</sub> = 760 m/s.</li>
<li><b>Makran interface and intraslab earthquakes.</b> The NGA-Sub models of Parker et al. (2020), Kuehn et al. (2020) and
Abrahamson and Gülerce (2020), developed specifically for subduction zones, are used with their global coefficients, because none
has a regional term for the Makran; the intraslab branch also includes Zhao et al. (2006). The NGA-Sub models were developed mainly
for forearc sites, whereas the UAE lies on the subducting-plate side of the Makran, %s to several hundred kilometres from the
interface ruptures. Interface sources are integrated to 500 km, within the distance range of all three NGA-Sub models (Table 10),
and sources beyond 300 km contribute at most %d%% of the long-period hazard (%s, Online Resource 1, Table S6). No backarc or
downgoing-plate adjustment is available for the interface models, and the additional epistemic uncertainty that the developers
recommend for regions without data is not included; the Makran ground motions are therefore an important source of unquantified
uncertainty at long periods, where the Makran contributes most (Sections 4.2 and 5.3).</li>
</ol>''' % (ad200, oth200, ad_cut[0], ad_cut[1], oth_cut[0], oth_cut[1], m1_dist, r300, r300_city))
levels = ('each of the %d source-model paths contains exactly the sources of its crustal model, of its Makran branch and of its '
          'Dibba trace' % n_paths) if V3 else ('each of the %d source-model paths contains exactly the sources of its crustal model '
                                               'and of its Makran branch' % n_paths)
groups = ('for each of the four crustal models its crustal sources and its intraslab zones, the nine Makran interface branches and '
          'the two traces of the Dibba fault' if V3 else
          'for each of the four crustal models its crustal sources and its intraslab zones, and the nine Makran interface branches')
S.append('''<h3>Verification of the OpenQuake calculations</h3>
<p>Three properties of OpenQuake 3.26.2 had to be taken into account for this model. (i) Jobs with more sites than the parameter
max_sites_disagg follow a "classical" calculation path that omitted source groups of this model; every calculation was therefore
run on the complete "classical_disagg" path, the UAE grid in ten blocks of 281 sites with max_sites_disagg = 400. (ii) A source
that is identical in several source-model files is attached to the first of them only when the logic tree also has a level that
extends the source model (here the Makran branches%s); every source therefore carries an identifier that is unique to its file.
(iii) With a site file the engine takes V<sub>S30</sub> and the basin depths from the reference values of the job file and not from
the site file; they are therefore given explicitly (V<sub>S30</sub> = 760 m/s, basin depths at the default of each ground-motion
model), because a missing value removes the contribution of the ground-motion models that need it without any message. Before the
runs it was checked that %s, that the recurrence of every source as read by the engine equals the tabulated one, and that every
ground-motion model returns finite values at the sites. For the city run and all ten grid blocks it was then checked that
(Table 12): all %d source groups are present (%s); the source-model and ground-motion logic trees are identical, branch by branch
and weight by weight; and the number of realisations is %s. The complete mean hazard curves of the grid site nearest to each city
(%s km away) reproduce the city calculation at annual exceedance rates of 10<sup>−2</sup> to 10<sup>−4</sup> within %.1f%% in ground
motion (mean absolute difference %.1f%%); the largest differences occur at the cities near the Dibba and Oman Range Frontal faults,
where the hazard changes over a few kilometres.</p>''' % (' and the traces of the Dibba fault' if V3 else '', levels, n_grp, groups,
                                                         format(n_rlz, ','), rng(ch.dist_km, '%.1f'), abs(ch.diff_pct).max(),
                                                         abs(ch.diff_pct).mean()))
S.append('''<h3>Numerical evaluation of the risk-targeted ground motion</h3>
<p>The quantities in Eq. (2) are defined as follows:</p>
<ol>
<li>λ(x) is the annual frequency of exceedance of x, obtained from the mean hazard curve of the logic tree as λ = −ln(1 −
P<sub>50</sub>)/50, where P<sub>50</sub> is the probability of exceedance in 50 years. It is interpolated log-linearly in both ln x
and ln λ between the 30 computed intensity levels, and λ is set to zero beyond the highest level (5 g at 0.2 s, 3 g at 1.0 s),
where it is negligible.</li>
<li>Φ is the standard normal distribution function: the collapse fragility is lognormal with dispersion β = 0.6 in
natural-logarithm space, and its median θ is set so that the collapse probability at the RTGM is 10%%: θ = RTGM · exp(1.2816 β).
This is the generic fragility of the ASCE 7-16 risk-targeting procedure, not a fragility derived for UAE building types; with β =
0.5 or 0.7 the RTGMs change by %s to %s%% (Online Resource 1, Table S8).</li>
<li>The integral is evaluated as a Stieltjes sum over 600 logarithmically spaced levels from the lowest computed level to e times
the highest, and the RTGM is the root of Eq. (2), found by bisection.</li>
<li>The RTGM is computed from the mean hazard curve, as for the national design maps, not as the average of the RTGMs of individual
branches.</li>
</ol>
<p>The implementation was verified independently by integrating the fragility density against λ(x) with adaptive quadrature and
solving Eq. (2) with a different root finder: the two RTGMs agree to within %.1f%% at all eight cities and both periods. Table 14
gives the worked example for Dubai. The RTGMs are multiplied by the maximum-direction factors of ASCE 7-16 (1.1 at 0.2 s, 1.3 at
1.0 s) to give the risk-targeted maximum considered earthquake (MCE<sub>R</sub>) parameters S<sub>S</sub> and S<sub>1</sub>, and
with the site coefficients the design parameters S<sub>DS</sub> and S<sub>D1</sub>. ASCE 7-16 is applied with Supplement 1 (2018);
its site coefficients F<sub>a</sub> and F<sub>v</sub> (Tables 11.4-1 and 11.4-2) are interpolated linearly, as shown for Dubai in
Online Resource 1, Table S9.</p>''' % (sgn(pct(b57.min() - 1)), sgn(pct(b57.max() - 1)), max(0.1, np.ceil(abs(rv.diff_pct).max() * 10) / 10)))
S.append('''<h3>Sensitivity to the model parameters and the Makran priors</h3>
<p>Table 20 gives the ratio of the 2475-year hazard at the eight cities to the reference model when the fault coupling is set to
the bounds of the 95%% Poisson interval of the calibrating events, when the fault M<sub>max</sub> is changed by ± 0.3 at constant
moment rate, and when the Makran and crustal weights are changed. The coupling and M<sub>max</sub> apply to all faults, including
the Dibba and Oman Range Frontal faults, so their effect is largest at Al Ain and Ras Al Khaimah; at the other cities they change
the short-period hazard by at most %d%%. A lower fault M<sub>max</sub> at constant moment rate means more frequent moderate
earthquakes, and lowering M<sub>max</sub> by 0.3 raises the short-period hazard at Al Ain by %d%% and at Ras Al Khaimah by %d%%; the
upper coupling bound raises it by up to %d%%, and by up to %d%% at 3 s. Replacing the published zone rates by those re-estimated from
the catalogue lowers the 2475-year hazard by at most %d%%, because with the completeness periods of Table 2 the catalogue reproduces
the published rates closely. The rate of the Oman Mountains zone Sh-09 is the most uncertain of the published parameters: with the
rate of El-Hussain et al. (2018), about one third of that of Sawires et al. (2019), the 2475-year PGA falls by %d%% at Al Ain, %d%%
at Fujairah and %d%% at Ras Al Khaimah. The Makran priors matter mainly at long periods, and the crustal weights hardly matter,
because the four crustal models give similar hazard. All these effects are smaller than that of the crustal ground-motion
model.</p>''' % (oth_max, up(mmx['AlAin']), up(mmx['RasAlKhaimah']), up(chx[['PGA_ratio', 'SA(0.2)_ratio']].values.max()),
                up(chx['SA(3.0)_ratio'].max()), rz_min, -up(eh['AlAin']), -up(eh['Fujairah']), -up(eh['RasAlKhaimah'])))

HEAD = '''<html><head><meta charset="utf-8"><style>
body { font-family: "Times New Roman"; font-size: 11pt; }
h1 { font-size: 14pt; } h2 { font-size: 12pt; margin-top: 14pt; } h3 { font-size: 11pt; font-style: italic; }
p { margin: 0 0 6pt 0; text-align: justify; line-height: 115%%; }
p.cap { margin-top: 10pt; text-align: left; } p.note { font-size: 9.5pt; } p.eq { text-align: center; margin: 6pt 0; }
table { border-collapse: collapse; width: 100%%; margin-bottom: 4pt; border-top: 1pt solid black; border-bottom: 1pt solid black; }
th { border-bottom: 0.75pt solid black; font-size: 9pt; text-align: left; padding: 2pt 3pt; vertical-align: bottom; }
td { font-size: 9pt; padding: 1.5pt 3pt; vertical-align: top; }
li { margin-bottom: 4pt; text-align: justify; line-height: 115%%; }
</style></head><body>
<h1>Online Resource 1</h1>
<p><b>Article:</b> %s</p>
<p><b>Journal:</b> Journal of Asian Earth Sciences</p>
<p><b>Author:</b> Abdul Manan, Structural Manager, Chawla Architectural &amp; Consulting Engineers, Dubai, United Arab Emirates;
e-mail: Manan@chawladxb.ae</p>
<p>Supporting tables: parameters of the fault sources (Table S1), supporting analyses (Tables S2–S%d) and detailed methods. Sections,
tables and figures without the prefix S refer to the article.</p>
''' % (TITLE, 13 if V3 else 11)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf8').write(HEAD + '\n'.join(S) + '\n</body></html>\n')
print('written', OUT)
