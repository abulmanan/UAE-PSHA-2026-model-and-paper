"""
Builds Methodology_UAE_PSHA_2026.html (open in Word / converted to .docx).
Tables are generated from the model files so that every number matches the
model. Run with the OpenQuake python:  python make_paper_doc.py <work_dir>
"""
import json
import math
import re
import os
import sys

import numpy as np
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
WORK = sys.argv[1]
S = os.path.join(WORK, 'scripts')
WJ = json.load(open(os.path.join(S, 'weights.json')))
W, CPL = WJ['weights'], WJ['coupling']

# Sawires et al. (2019) Table 2: nu(M>=4), b, Mmax, h50, h90
SAWIRES = {
    'Sh-01': ('Arabian Gulf', 2.59, 0.87, 6.00, 17.2, 24.0),
    'Sh-02': ('Zagros Foredeep and Mountain Front', 8.83, 0.86, 6.85, 17.7, 32.2),
    'Sh-03': ('Zagros Simple Fold Belt', 8.24, 0.73, 6.85, 20.0, 30.0),
    'Sh-04': ('High Zagros Thrust Belt', 6.94, 1.00, 6.65, 18.0, 30.0),
    'Sh-05': ('Nayband–Gowk fault zone', 3.42, 0.82, 7.40, 14.0, 25.0),
    'Sh-06': ('Zagros–Makran Transition', 1.17, 0.82, 6.35, 19.1, 29.2),
    'Sh-07': ('Western Makran', 1.93, 0.83, 6.20, 17.4, 35.0),
    'Sh-08': ('Eastern Makran', 3.14, 0.76, 8.10, 24.0, 35.0),
    'Sh-09': ('Dibba fault and Oman Mountains', 0.81, 0.84, 6.20, 15.1, 25.0),
    'Sh-10': ('Owen–Murray Fracture Zone', 4.82, 1.11, 5.90, 16.9, 29.0),
    'IN-01': ('Zagros intermediate depth', 12.00, 1.03, 6.80, 46.0, 58.0),
    'IN-02': ('Makran intermediate depth', 2.49, 0.86, 7.70, 49.4, 62.4),
}
# Barakat et al. (2024) Table 2: Mmax min/mean/max, slip, mechanism
BARAKAT = [
    ('Borazjan', 6.69, 7.05, 7.31, 3.0, 'Strike-slip'),
    ('Dezful Embayment', 6.74, 7.04, 7.24, 2.5, 'Reverse'),
    ('Dibba', 6.64, 6.99, 7.24, 0.3, 'Strike-slip'),
    ('E-Neh', 6.82, 7.18, 7.45, 2.0, 'Strike-slip'),
    ('W-Neh', 6.82, 7.18, 7.45, 2.0, 'Strike-slip'),
    ('Gowk-Nayband', 6.94, 7.29, 7.54, 5.0, 'Strike-slip'),
    ('High Zagros Fault East', 7.39, 7.64, 7.79, 5.0, 'Reverse'),
    ('Kuh-Banan', 6.82, 7.13, 7.34, 2.0, 'Strike-slip'),
    ('Main Recent', 7.39, 7.64, 7.79, 14.0, 'Reverse'),
    ('Makran Interface', 8.30, 8.55, 8.80, 13.0, 'Subduction'),
    ('Nosratabad', 6.94, 7.29, 7.54, 13.0, 'Strike-slip'),
    ('Oman Range Frontal', 6.59, 6.85, 7.01, 0.5, 'Strike-slip'),
    ('Zagros Foredeep', 6.90, 7.22, 7.45, 0.5, 'Strike-slip'),
    ('Zagros Foredeep South', 6.98, 7.31, 7.56, 4.0, 'Reverse'),
    ('Zagros Mountain Front', 6.98, 7.30, 7.54, 2.5, 'Reverse'),
    ('Zendan-Minab', 7.04, 7.46, 7.79, 5.0, 'Strike-slip'),
]
USE = {'Dibba': 'Used directly (models B, D)',
       'Oman Range Frontal': 'Used directly (models B, D)',
       'Makran Interface': 'Used directly (Makran M2)'}


def table(df, cap, num, note=None):
    h = '<p class="cap"><b>Table %s.</b> %s</p>\n<table>\n<tr>' % (num, cap)
    h += ''.join('<th>%s</th>' % c for c in df.columns) + '</tr>\n'
    for _, r in df.iterrows():
        h += '<tr>' + ''.join('<td>%s</td>' % v for v in r.values) + '</tr>\n'
    h += '</table>\n'
    if note:
        h += '<p class="tnote">%s</p>\n' % note
    return h


def fig(f, num, cap):
    return ('<p class="figp"><img src="%s" style="width:100%%"></p>\n'
            '<p class="cap"><b>Fig. %s.</b> %s</p>\n' % (f, num, cap))



def a_value(nu, b, mmax):
    return math.log10(nu / (1 - 10 ** (-b * (mmax - 4)))) + 4 * b


# ------------------------------------------------------------------ tables
t_prev = pd.DataFrame([
    ['Aldama-Bustos et al. (2009)', 'Area zones with some fault sources', 'Interface source with a characteristic magnitude distribution', 'Expert judgement'],
    ['Sawires et al. (2020)', 'Sawires zones, Gaussian smoothed seismicity, El-Hussain et al. (2018) zones', 'Area zones Sh-07, Sh-08 (and IN-02)', 'Subjective 0.4 / 0.4 / 0.2'],
    ['Barakat et al. (2024)', 'Area-zone model; line-fault model', 'Area zones Zs-07, Zs-08, Zi-02 (area model); interface line fault, 13 mm/yr, M<sub>max</sub> 8.55 (line-fault model)', 'Two subjective scenarios: 0.8 / 0.2 and 0.6 / 0.4'],
    ['<b>This study</b>', '<b>All of the above as alternatives</b>', '<b>3-D interface, line fault and area zone as alternatives</b>', '<b>Tested against the catalogue</b>']],
    columns=['Study', 'Crustal sources', 'Makran subduction zone', 'Weighting'])

cat = pd.read_csv(os.path.join(S, 'data', 'catalogue_declustered.csv'))
sh = pd.read_csv(os.path.join(S, 'data', 'catalogue_shallow.csv'))
inst = cat[cat.year >= 1900]
src = cat.source.value_counts() if 'source' in cat.columns else {}
t_cat = pd.DataFrame([
    ['Source', 'Unified catalogue of Sawires et al. (2019): ISC, ISC-GEM, EHB, IIEES, EMME-SHM14, USGS and published compilations; no other data added'],
    ['Region / period', '47–66°E, 21–31°N; 658 to 12 May 2019 (decimal year 2019.36 in all rate calculations); instrumental part from 1900'],
    ['Magnitude homogenisation', 'M<sub>w</sub> as given by Sawires et al. (2019) (M<sub>S</sub>, m<sub>b</sub>, M<sub>L</sub>, M<sub>N</sub> converted with the relations of Shahvar et al. 2013)'],
    ['Declustering', 'Gardner and Knopoff (1974) windows'],
    ['Mainshocks, M<sub>w</sub> ≥ 4.0', '%d; shallow h ≤ 35 km: %d; 35–70 km: %d; > 70 km: %d' % (
        len(cat), len(sh), ((cat.depth > 35) & (cat.depth <= 70)).sum(), (cat.depth > 70).sum())],
    ['Larger events', 'M<sub>w</sub> ≥ 5: %d; M<sub>w</sub> ≥ 6: %d; M<sub>w</sub> ≥ 7: %d, incl. the 1945 Makran M<sub>w</sub> 8.1' % (
        (cat.mw >= 5).sum(), (cat.mw >= 6).sum(), (cat.mw >= 7).sum())],
    ['Completeness (M<sub>w</sub>: year)', '4.5: 2007; 5.0: 1960; 5.5: 1920; 6.0: 1920; 6.5: 1920']],
    columns=['Item', 'Value'])

COMPLETENESS = [(4.5, 2007), (5.0, 1960), (5.5, 1920), (6.0, 1920), (6.5, 1920)]
T_END = 2019.36
_ms = np.arange(5.0, 6.81, 0.1)
_rate = [((sh.mw >= m) & (sh.year >= max(y for mm, y in COMPLETENESS if mm <= m + 1e-9))).sum()
         / (T_END - max(y for mm, y in COMPLETENESS if mm <= m + 1e-9)) for m in _ms]
B_REGION = -np.polyfit(_ms, np.log10(_rate), 1)[0]
tests = pd.read_csv(os.path.join(S, 'model_test_results.csv'))
N_TEST, N_TEST_M6 = int(tests.N_obs[0]), int(tests.N_obs_M6[0])
CPL_TRAIN = float(tests.coupling_train[0])
# M_w >= 6.5 outside the Makran, as counted by step 2 (step2_v2_log.txt): the same
# 8 events in 1920-2010 (training) and in 1920-2019 (final model)
N65 = 8
zr = pd.read_csv(os.path.join(S, 'zone_rates_refit.csv')).set_index('zone')

rows = []
for z, (name, nu, b, mmax, h50, h90) in SAWIRES.items():
    m_used = '6.5<sup>a</sup>' if z == 'Sh-08' else '%.2f' % mmax
    if z in zr.index:
        r = zr.loc[z]
        nu_tr, nu_fin, n_fin = '%.2f' % r.nu4_train, '%.2f' % r.nu4_final, '%d' % r.n_final
        a_fin = '%.3f' % a_value(nu, b, mmax)
    else:                       # intermediate-depth zones: published rates
        nu_tr, nu_fin, n_fin, a_fin = '–', '–', '–', '%.3f' % a_value(nu, b, mmax)
    rows.append([z, name, '%.2f' % b, '%.2f' % mmax, m_used, '%.1f' % h50, '%.1f' % h90,
                 '%.2f' % nu, nu_tr, nu_fin, n_fin, a_fin])
t_saw = pd.DataFrame(rows, columns=[
    'Zone', 'Seismotectonic unit', 'b', 'M<sub>max</sub> (Sawires)', 'M<sub>max</sub> (crustal models)',
    'h<sub>50</sub> (km)', 'h<sub>90</sub> (km)', 'ν published (used)', 'ν to 2010 (test)', 'ν to 2019 (check)', 'N', 'a (Eq. 1)'])
# largest deviation of the re-estimated rate from the published one, Sh-02..Sh-05 (%)
ZDIFF = max(abs(zr.loc[z, 'nu4_final'] / SAWIRES[z][1] - 1) * 100 for z in ('Sh-02', 'Sh-03', 'Sh-04', 'Sh-05'))
# worked example of Eq. (1), zone Sh-02
_z = zr.loc['Sh-02']
EX = dict(nu=SAWIRES['Sh-02'][1], b=_z.b, mmax=_z.mmax, den=1 - 10 ** (-_z.b * (_z.mmax - 4)),
          a=a_value(SAWIRES['Sh-02'][1], _z.b, _z.mmax))

rows = [[n, '%.2f / %.2f / %.2f' % (m1, m2, m3), '%.1f' % s, mech,
         USE.get(n, 'Structure represented by GEM/EMME faults')]
        for n, m1, m2, m3, s, mech in BARAKAT]
t_bar = pd.DataFrame(rows, columns=['Fault', 'M<sub>max</sub> min / mean / max',
                                    'Slip rate (mm/yr)', 'Mechanism', 'Use in this study'])

bf = pd.read_csv(os.path.join(S, 'uae_faults_barakat.csv'))
t_uaef = pd.DataFrame([[r.fault.replace('OmanRangeFrontal', 'Oman Range Frontal'),
                        r.length_km, r.slip_mm_yr, r.Mmax, '0–20', 'Vertical, strike-slip',
                        'Youngs–Coppersmith, coupling %.2f' % CPL, r.RP_M65_yr]
                       for r in bf.itertuples()],
                      columns=['Fault', 'Trace length (km)', 'Slip rate (mm/yr)',
                               'M<sub>max</sub>', 'Depth (km)', 'Geometry', 'Recurrence',
                               'Return period of M<sub>w</sub> ≥ 6.5 (yr)'])

t_models = pd.DataFrame([
    ['A', 'Area zones', 'Sawires zones Sh-01–Sh-10 (Table 3), Sh-08 capped at M<sub>w</sub> 6.5', 'Dibba and Oman Range Frontal', '%.3f' % W['A']],
    ['B', 'Faults + smoothed background', 'Gaussian kernel (c = 75 km), M<sub>max</sub> 6.5', '40 GEM/EMME faults carry M<sub>w</sub> ≥ 6.5; Dibba and Oman Range Frontal', '%.3f' % W['B']],
    ['C', 'Adaptive smoothed seismicity', 'Power-law kernel, bandwidth = distance to 3rd neighbour; M<sub>max</sub>, b, depth of host zone', 'Dibba and Oman Range Frontal', '%.3f' % W['C']],
    ['D', 'Area zones + faults', 'Sawires zones capped at M<sub>w</sub> 6.5', '40 GEM/EMME faults carry M<sub>w</sub> ≥ 6.5; Dibba and Oman Range Frontal', '%.3f' % W['D']]],
    columns=['Model', 'Type', 'Distributed seismicity', 'Faults', 'Weight'])

alt = pd.read_csv(os.path.join(S, 'makran_alternatives.csv')).rename(
    columns={'RP_M6.5plus_yr': 'RP_M65plus_yr'})
mw = pd.read_csv(os.path.join(S, 'makran_weights.csv'), index_col=0)
rows = []
for r in alt.itertuples():
    key = 'area' if r.model == 'area' else '%s_%s' % ('seg' if r.model == '3d_seg' else
                                                    'full' if r.model == '3d_full' else 'line',
                                                    r.coupling)
    w = mw.loc[key, 'weight'] if key in mw.index else 0
    label = {'3d_seg': 'M1 3-D, segmented', '3d_full': 'M1 3-D, full margin',
             'line': 'M2 line fault', 'area': 'M3 area zone'}[r.model]
    rows.append([label, r.segment, '' if r.model == 'area' else r.coupling_val,
                 r.Mmax, r.RP_M65plus_yr, r.RP_M8plus_yr,
                 '%.3f' % w if (r.segment in ('W', 'WE') or r.model == 'area')
                 else '(with W)'])
t_mak = pd.DataFrame(rows, columns=['Representation', 'Segment', 'Coupling', 'M<sub>max</sub>',
                                    'Return period M<sub>w</sub> ≥ 6.5 (yr)',
                                    'Return period M<sub>w</sub> ≥ 8.0 (yr)', 'Weight'])

CONS = pd.read_csv(os.path.join(WORK, 'results', 'test_consistency.csv')).set_index('model')
qf = lambda v: '&lt; 0.001' if v < 0.001 else '%.3f' % v if v < 0.01 else '%.2f' % v
from make_appendix_b import appendix_b
APPB, BN = appendix_b(WORK, table)
t_test = pd.DataFrame([[r.model, '%d / %.1f (%s)' % (r.N_obs, r.N_fc, qf(CONS.loc[r.model, 'N_delta1'])),
                        '%d / %.1f (%s)' % (r.N_obs_M6, r.N_fc_M6, qf(min(CONS.loc[r.model, 'N6_delta1'], CONS.loc[r.model, 'N6_delta2']))),
                        qf(CONS.loc[r.model, 'cL_gamma']), qf(CONS.loc[r.model, 'S_zeta']), qf(CONS.loc[r.model, 'M_kappa']),
                        '%.1f' % r.L, '%.3f' % r.IG_per_eq_vs_A, '<b>%.3f</b>' % r.weight]
                       for r in tests.itertuples()],
                      columns=['Model', 'Observed / forecast, M<sub>w</sub> ≥ 5.0 (N-test δ<sub>1</sub>)',
                               'Observed / forecast, M<sub>w</sub> ≥ 6.0 (N-test, min δ)', 'Conditional L-test γ',
                               'S-test ζ', 'M-test κ', 'Log-likelihood L',
                               'Information gain per event vs A', 'Weight'])

t_gmpe = pd.DataFrame([
    ['Active shallow crust', 'Zafarani et al. (2018)', 'Iran-specific', '0.33'],
    ['', 'Abrahamson et al. (2014)', 'NGA-West2, global', '0.33'],
    ['', 'Kotha et al. (2020), c<sub>3</sub> − 1.28τ<sub>c3</sub> / c<sub>3</sub> / c<sub>3</sub> + 1.28τ<sub>c3</sub>', 'Backbone with three attenuation branches', '0.068 / 0.204 / 0.068'],
    ['Subduction interface', 'Parker et al. (2020)', 'NGA-Sub', '0.34'],
    ['', 'Kuehn et al. (2020)', 'NGA-Sub', '0.33'],
    ['', 'Abrahamson and Gülerce (2020)', 'NGA-Sub', '0.33'],
    ['Subduction intraslab', 'Zhao et al. (2006); Parker et al. (2020); Kuehn et al. (2020); Abrahamson and Gülerce (2020)', 'Japan / NGA-Sub', '0.25 each']],
    columns=['Tectonic region', 'Model', 'Type', 'Weight'])

# applicability of the ground-motion models (OpenQuake 3.26.2 source code; PEER
# reports 2013/04, 2020/03, 2020/04, 2020/25; abstracts of the journal papers)
t_gapp = pd.DataFrame([
    ['Zafarani et al. (2018)', 'Iran; 1551 records, 200 shallow events', 'M<sub>w</sub> 4.0–7.3', 'R<sub>JB</sub> ≤ 200 km', 'PGA–4 s',
     'EC8 site classes; 760 m/s is class B (360–800 m/s)', 'Strike-slip, reverse', 'None'],
    ['Abrahamson et al. (2014)', 'NGA-West2, global; 15,750 records, 326 events (5 in the Middle East)', 'M 3.0–8.5', 'R<sub>rup</sub> 0–300 km', 'PGA–10 s',
     'V<sub>S30</sub> continuous (≥ 180 m/s); 760 m/s in range', 'All, with hanging-wall term', 'California (used), Japan, China, Taiwan'],
    ['Kotha et al. (2020)', 'Europe and Middle East (ESM data set)', 'M<sub>w</sub> 3.0–7.4', 'R<sub>JB</sub> ≤ 545 km', 'PGA–8 s',
     'V<sub>S30</sub> 90–3000 m/s; 760 m/s in range', 'No style-of-faulting term', 'Attenuation (c<sub>3</sub>) regions in Europe only; generic c<sub>3</sub> used'],
    ['Parker et al. (2020)', 'NGA-Sub, forearc sites; Pacific and Americas', 'Interface M 4.5–9.5; slab M 4.5–8.5', 'R<sub>rup</sub> 20/35–1000 km', 'PGA–10 s',
     'Reference V<sub>S30</sub> = 760 m/s', 'Interface, intraslab', 'Pacific and Americas regions; global model used'],
    ['Kuehn et al. (2020)', 'NGA-Sub; 16,045 records, 238 events', 'M ≥ 5.0; interface ≤ 9.5, slab ≤ 8.5', 'R<sub>rup</sub> 10–1000 km', 'PGA–10 s',
     'V<sub>S30</sub> 150–1500 m/s; 760 m/s in range', 'Interface, intraslab', 'Pacific and Americas regions; global model used'],
    ['Abrahamson and Gülerce (2020)', 'NGA-Sub; 113 interface and 89 intraslab events', 'Interface M 6–9.5; slab M 5–8', 'R<sub>rup</sub> ≤ 500 km (forearc)', 'PGA–10 s',
     'V<sub>S30</sub> continuous, reference 1000 m/s; 760 m/s in data range', 'Interface, intraslab', 'Pacific and Americas regions; global model used'],
    ['Zhao et al. (2006)', 'Japan, with records from Iran and the western USA; 4518 + 208 records', 'M<sub>w</sub> 5.0–8.3', 'R<sub>rup</sub> ≤ 300 km; depth ≤ 120 km', 'PGA–5 s',
     'Site classes; 760 m/s is class I (rock)', 'Crustal, interface, intraslab (slab used)', 'None']],
    columns=['Model', 'Data', 'Magnitude', 'Distance', 'Periods', 'Site condition at V<sub>S30</sub> = 760 m/s',
             'Mechanism', 'Regional terms'])

t_calc = pd.DataFrame([
    ['Software', 'OpenQuake engine 3.26.2, classical PSHA, full enumeration'],
    ['End branches', '4 crustal models × 9 Makran branches × 60 GMPE combinations = 2,160'],
    ['Intensity measures', 'PGA; SA at 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0 s; long-period run SA 3.0–8.0 s (Section 4.4)'],
    ['Return periods', '72, 224, 475, 975, 2475 yr (50, 20, 10, 5, 2 % in 50 yr)'],
    ['Integration distance', '300 km (crustal, intraslab); 500 km (interface)'],
    ['GMPE truncation', '3σ'],
    ['Discretisation', 'Rupture mesh 5 km; complex fault 10 km; area sources 10 km; MFD bin 0.1; point sources collapsed on a 25 km grid (ps_grid_spacing)'],
    ['Sites', '2,810-site UAE grid and 8 cities, all on reference rock (V<sub>S30</sub> = 760 m/s, ASCE 7-16 Site Class B)'],
    ['Outputs', 'Mean and 16/50/84 % hazard curves, maps, uniform hazard spectra; all branch curves at the 8 cities; source contributions and magnitude–distance–ε deaggregation (mean over all branches) at the 8 cities']],
    columns=['Parameter', 'Value'])

t_scen = pd.DataFrame([
    ['S1 This study', 'Test-based (Table 8)', 'Likelihood-based (Table 7)', 'Reference model of this study'],
    ['S2 Sawires-type', 'A 0.6, C 0.4', 'Area zone 1.0', 'Two zone models (0.4 + 0.2) + smoothed seismicity (0.4)'],
    ['S3 Barakat-type', 'A 0.8, D 0.2', 'Area zone 0.8, line fault 0.2', 'Area-zone and line-fault models, first scenario (approximation: model D also contains zones)'],
    ['S4 Aldama-Bustos-type', 'A 1.0', '3-D interface 1.0', 'Zones + interface'],
    ['S5 Equal weights', '0.25 each', '1/3 each', 'No preference'],
    ['S6 Fault-dominant', 'A 0.1, B 0.4, C 0.1, D 0.4', '3-D 0.5, line 0.3, area 0.2', 'Upper-bound fault influence']],
    columns=['Scenario', 'Crustal models', 'Makran', 'Represents'])
T_SCEN_NOTE = ('Only the weights of the crustal models and of the three Makran representations are changed; within each '
               'Makran representation the segmentation and coupling weights, and all ground-motion weights, are those of '
               'the reference model (S1).')

fu = pd.read_csv(os.path.join(S, 'faults_used.csv'))     # aValue with the final coupling
fu['width'] = (fu.lsd - fu.usd) / np.sin(np.radians(fu.dip))
# return period of Mw >= 6.5 as modelled by OpenQuake (TruncatedGR with 0.1 bins)
from openquake.hazardlib.mfd import TruncatedGRMFD
fu['RP'] = [round(1 / sum(r for _, r in TruncatedGRMFD(6.5, m, 0.1, a, b).get_annual_occurrence_rates()))
            for a, b, m in zip(fu.aValue, fu.b, fu.mmax)]
mech = {90.: 'Reverse', 180.: 'Dextral', 0.: 'Sinistral', 135.: 'Dextral-reverse',
        45.: 'Sinistral-reverse', -135.: 'Dextral-normal', -45.: 'Sinistral-normal'}
t_app = pd.DataFrame([[r.id.replace('F_', ''), mech.get(r.rake, ''), '%.0f' % r.dip,
                       '%.0f–%.0f' % (r.usd, r.lsd), '%.0f' % r.length, '%.1f' % r.width,
                       '%.0f' % r.area, '%.1f' % r.slip, '%.2f' % r.mmax, '%.2f' % r.b, '%.3f' % r.aValue, r.RP]
                      for r in fu.itertuples()],
                     columns=['EMME ID', 'Mechanism', 'Dip (°)', 'Depth (km)', 'Length (km)',
                              'Width (km)', 'Area (km²)', 'Slip rate (mm/yr)', 'M<sub>max</sub>', 'b',
                              'a', 'RP M<sub>w</sub> ≥ 6.5 (yr)'])

RES = os.path.join(WORK, 'results')
_runs = pd.read_csv(os.path.join(RES, 'oq_runs_check.csv'))
_cmp = pd.read_csv(os.path.join(RES, 'oq_city_vs_grid_curves.csv'))
assert (_runs.n_groups == 14).all() and (_runs.n_rlzs == 2160).all()
assert _runs.same_smlt.all() and _runs.same_gmlt.all() and (_runs.path == 'classical_disagg').all()
_d = _cmp.groupby('site').dist_km.first()
VER = (_d.min(), _d.max(), _cmp.diff_pct.abs().max(), _cmp.diff_pct.abs().mean())
t_ver = pd.DataFrame([
    ['Runs checked', 'city run (8 sites) and 10 grid blocks (281 sites each)'],
    ['Calculation path', 'classical_disagg in all %d runs (max_sites_disagg ≥ number of sites)' % len(_runs)],
    ['Source groups', '14 in every run (crustal model, intraslab zones, Makran interface branches)'],
    ['Realisations', '2,160 in every run'],
    ['Logic trees', 'source-model and ground-motion branches and weights identical in all runs'],
    ['Site condition', 'V<sub>S30</sub> = %.0f m/s at every site' % _runs.vs30.str.strip('()').str.split(',').str[0].astype(float).min()],
    ['City run vs nearest grid site', 'full mean hazard curves of PGA, SA(0.2 s), SA(1.0 s); ground motion at annual rates 10<sup>−2</sup>–10<sup>−4</sup> within %.1f %% (mean absolute difference %.1f %%); distance %.1f–%.1f km' % (VER[2], VER[3], VER[0], VER[1])]],
    columns=['Check', 'Result'])
_rt = pd.read_csv(os.path.join(RES, 'rtgm_verification.csv'))
_rt = _rt[_rt.city == 'Dubai'].set_index('imt')
_ex = {imt: pd.read_csv(os.path.join(RES, 'rtgm_worked_example_Dubai_%s.csv' % imt)) for imt in ('SA(0.2)', 'SA(1.0)')}
def _rtrow(label, f):
    return [label] + [f(imt) for imt in ('SA(0.2)', 'SA(1.0)')]
_theta = lambda imt: _rt.loc[imt, 'RTGM_independent'] * math.exp(1.2816 * 0.6)
_lamc = lambda imt: -math.log(1 - 0.01) / 50
t_rtgm = pd.DataFrame([
    _rtrow('UHGM, 2 % in 50 yr (g)', lambda i: '%.4f' % _rt.loc[i, 'UHGM_2475']),
    _rtrow('RTGM (g), this study', lambda i: '%.4f' % _rt.loc[i, 'RTGM_production']),
    _rtrow('RTGM (g), independent check', lambda i: '%.4f' % _rt.loc[i, 'RTGM_independent']),
    _rtrow('Fragility median θ = RTGM·exp(1.2816·0.6) (g)', lambda i: '%.4f' % _theta(i)),
    _rtrow('λ<sub>c</sub> at the RTGM (1/yr)', lambda i: '%.3e' % _lamc(i)),
    _rtrow('P<sub>c</sub>(50 yr)', lambda i: '1.00 %'),
    _rtrow('C<sub>R</sub> = RTGM / UHGM', lambda i: '%.3f' % _rt.loc[i, 'C_R']),
    _rtrow('Maximum-direction factor', lambda i: '1.1' if i == 'SA(0.2)' else '1.3'),
    _rtrow('MCE<sub>R</sub>: S<sub>S</sub> (0.2 s), S<sub>1</sub> (1.0 s) (g)', lambda i: '%.3f' % _rt.loc[i, 'MCER'])],
    columns=['Quantity', 'SA(0.2 s)', 'SA(1.0 s)'])

# ------------------------------------------------------------------ text
H = []
H.append('''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>UAE PSHA: tested source models and design parameters</title>
<style>
body{font-family:"Times New Roman",serif;font-size:12pt;line-height:1.45;max-width:860px;margin:30px auto;color:#000;background:#fff}
h1{font-size:15pt} h2{font-size:13pt;margin-top:22px} h3{font-size:12pt;font-style:italic}
table{border-collapse:collapse;width:100%;margin:6px 0 2px;font-size:9.5pt}
th,td{border-top:1px solid #000;border-bottom:1px solid #000;padding:3px 5px;text-align:left;vertical-align:top}
th{font-weight:bold;background:#f2f2f2}
.cap{font-size:10pt;margin:14px 0 2px} .tnote{font-size:9pt;color:#333;margin:2px 0 10px}
.eq{text-align:center;margin:8px 0;font-style:italic}
.box{border-left:4px solid #2c6fbb;background:#eef4fb;padding:6px 10px;margin:8px 0;font-size:10.5pt}
.refs p{font-size:10pt;padding-left:2em;text-indent:-2em;margin:3px 0}
.figp{margin:12px 0 0}
</style></head><body>
<h1>3. Data and Methodology</h1>
''')

H.append('''<h2>3.1 Approach</h2>
<p>The earlier studies differ mainly in how the earthquake sources are drawn (area zones, faults or smoothed seismicity, and the representation of the Makran subduction zone) and in how much weight each alternative receives. In every one of them the weights were set by expert judgement (Table 1).</p>
<p>This study does not add one more source model. Instead it:
<ol>
  <li>collects the published representations as competing alternatives in one logic tree;</li>
  <li>tests each one against earthquakes that were not used to build it, and derives relative weights from the test;</li>
  <li>measures how much the hazard depends on the weighting;</li>
  <li>expresses the result as risk-targeted design ground motions.</li>
</ol>
The same principle of testing models against data underlies the recent hazard models of Italy (Meletti et al. 2021), Europe (Danciu et al. 2021) and New Zealand (Gerstenberger et al. 2024). The statistical tests follow the Collaboratory for the Study of Earthquake Predictability (CSEP; Schorlemmer et al. 2007; Zechar et al. 2010).</p>
''')
H.append(table(t_prev, 'Source representation and weighting in previous UAE studies and in this study.', 1))
H.append(fig('Fig1_sources.png', 1, '(a) Seismic sources used in this study: the shallow (Sh) and intermediate-depth (IN) zones of Sawires et al. (2019), redrawn from their published coordinates; 40 active faults of the GEM Global Active Faults database (EMME); and the Dibba and Oman Range Frontal faults of Barakat et al. (2024). (b) The three alternative representations of the Makran subduction zone and their weights.'))

H.append('''<h2>3.2 Earthquake catalogue</h2>
<p>The catalogue (Table 2) is built on the unified earthquake catalogue of Sawires et al. (2019). That catalogue merges the bulletins of several agencies (ISC, ISC-GEM, EHB, IIEES, EMME-SHM14, USGS) with published historical compilations, gives one homogeneous moment magnitude (M<sub>w</sub>) per event, and was also adopted by Barakat et al. (2024). Using it means that the logic-tree weights of Section 3.4 are tested against a multi-agency record, not against a single bulletin.</p>
<p>The Sawires catalogue covers 47–66°E, 21–31°N up to May 2019 and is used alone, without adding events from other bulletins, so that the source parameters (Section 3.3) and the catalogue come from the same published, tested data set. Aftershocks and foreshocks are removed (declustering), because PSHA assumes that mainshocks occur randomly in time. All rates and test periods end on 12 May 2019, the decimal year 2019.36.</p>
<p>A catalogue is only "complete" above a certain magnitude for each period: small earthquakes were not recorded in the early 20th century. The completeness periods (Table 2, Fig. 3a) are those of Sawires et al. (2019, Table 1), checked against the annual number of events in each magnitude class: the rate of M<sub>w</sub> 4.5–5.0 events triples after 2007, and M<sub>w</sub> ≥ 5.5 is complete from 1920. For M<sub>w</sub> 5.0–5.5 the rate in 1945–1960 is half that of later decades, so this class is taken as complete from 1960 rather than 1945. M<sub>w</sub> 4.0–4.5 is not used, because even after 2007 it contains fewer events than M<sub>w</sub> 4.5–5.0. The historical events before 1920 are used to constrain the maximum magnitudes, not the rates. The resulting frequency–magnitude distribution of the shallow crust (Fig. 3b) follows the Gutenberg–Richter law with b ≈ %.1f.</p>
''' % B_REGION)
H.append(table(t_cat, 'Summary of the earthquake catalogue.', 2))
H.append(fig('Fig2_seismicity.png', 2, 'Declustered seismicity of the Sawires et al. (2019) catalogue (M<sub>w</sub> ≥ 4.0, 658–2019) by focal depth, with the source zones of Sawires et al. (2019). Open circles: historical events before 1900; stars: M<sub>w</sub> ≥ 7.0.'))
H.append(fig('Fig3_completeness_GR.png', 3, '(a) Magnitude–time distribution of the shallow catalogue with the adopted completeness periods (black steps). (b) Completeness-corrected annual rates of earthquakes above each magnitude, shown at the magnitudes where the cumulative count changes, and the fitted Gutenberg–Richter relation.'))

H.append('''<h2>3.3 Seismic sources</h2>
<h3>3.3.1 Area zones and their recurrence parameters</h3>
<p>The area zones are those of Sawires et al. (2019) (Fig. 1a, Table 3): ten shallow zones (Sh-01 to Sh-10) and two intermediate-depth zones (IN-01, IN-02). Earthquakes in each zone follow a doubly truncated Gutenberg–Richter relation, log<sub>10</sub>N(M) = a − bM, between M<sub>w</sub> 4.0 and M<sub>max</sub>. The zone geometry, activity rates, b-values, M<sub>max</sub> and focal depths of the hazard model are those published by Sawires et al. (2019); the earthquakes are placed at the median focal depth h<sub>50</sub> of each zone and extend down to the depth h<sub>90</sub> above which 90 %% of its events occur.</p>
<p><b>Activity rates for the test.</b> For the test of Section 3.4 the models must be learnt from the data before 2011 only, so there the activity rate of each shallow zone is re-estimated from the catalogue to 2010. For fixed b and M<sub>max</sub>, the maximum-likelihood a-value over the completeness windows (Weichert 1980) is</p>
<p class="eq">10<sup>a</sup> = N<sub>obs</sub> / Σ<sub>i</sub> T<sub>i</sub> [ g(m<sub>i</sub>) − g(m<sub>i+1</sub>) ], &nbsp; g(m) = 10<sup>−b·min(m, M<sub>max</sub>)</sup> − 10<sup>−b·M<sub>max</sub></sup></p>
<p>where N<sub>obs</sub> is the number of shallow events in the zone within the completeness windows [m<sub>i</sub>, m<sub>i+1</sub>) × [year<sub>i</sub>, end] of Table 2 and T<sub>i</sub> the length of each window. The same estimate on the whole catalogue (to 2019) checks the published rates (Table 3): the zones with most data (Sh-02 to Sh-05) reproduce them within %.0f %%, while the rates of sparsely populated zones (Sh-06, Sh-09: %d and %d events) are lower and uncertain. The published Sawires et al. (2019) rates were fitted by least squares with free b-values; the re-estimated rates serve as a sensitivity case (Section 4.5), and for the Oman Mountains zone Sh-09 the much lower rate of the El-Hussain et al. (2018) zone model (0.24 instead of 0.81 events of M<sub>w</sub> ≥ 4.0 per year) is tested as well.</p>
<p><b>Conversion to the OpenQuake a-value.</b> A zone rate ν (M<sub>w</sub> ≥ 4.0 per year) corresponds to</p>
<p class="eq">a = log<sub>10</sub>[ ν / (1 − 10<sup>−b(M<sub>max</sub> − 4)</sup>) ] + 4b &nbsp;&nbsp;&nbsp;&nbsp;(1)</p>
<p>For example, for zone Sh-02 (published ν = %.2f, b = %.2f, M<sub>max</sub> = %.2f): 1 − 10<sup>−%.2f×%.2f</sup> = %.4f, so a = log<sub>10</sub>(%.2f / %.4f) + 4 × %.2f = %.3f. Entering ν directly as the a-value, as in some earlier implementations, changes the rates by orders of magnitude.</p>
''' % (ZDIFF, zr.loc['Sh-06', 'n_final'], zr.loc['Sh-09', 'n_final'],
       EX['nu'], EX['b'], EX['mmax'], EX['b'], EX['mmax'] - 4, EX['den'], EX['nu'], EX['den'], EX['b'], EX['a']))
H.append(table(t_saw, 'Recurrence parameters of the area zones: b, M<sub>max</sub>, median and 90th-percentile focal depths h<sub>50</sub> and h<sub>90</sub>, and the published rate ν (M<sub>w</sub> ≥ 4.0 per year) of Sawires et al. (2019, Table 2), which is used in the hazard model; ν re-estimated in this study from the catalogue to 2010 (used in the test, Section 3.4) and to 2019 (check and sensitivity case), with the number N of events in the completeness windows, and the a-value of the published rate from Eq. (1).', 3,
               '<sup>a</sup> In the crustal models Sh-08 stops at M<sub>w</sub> 6.5; larger Makran earthquakes are represented by the subduction source (Section 3.3.5). IN-01 and IN-02 keep the published rates and enter every branch of the logic tree.'))

H.append('''<h3>3.3.2 Smoothed seismicity</h3>
<p>Smoothed-seismicity models need no zone boundaries. Each recorded earthquake is "spread" over its surroundings with a kernel function, so that future earthquakes are expected where past ones occurred (Fig. 4). Two kernels are used:
<ul>
  <li><b>Fixed Gaussian kernel</b> (Frankel 1995): every event is spread over the same distance c.</li>
  <li><b>Adaptive kernel</b> (Helmstetter et al. 2007): the spreading distance of each event is the distance to its n-th nearest neighbour. Clustered seismicity stays sharp and isolated events are spread widely.</li>
</ul></p>
<p><b>Settings.</b>
<ul>
  <li><b>Input data:</b> the declustered shallow events with M<sub>w</sub> ≥ 5.0 since 1975, on a 0.2° grid.</li>
  <li><b>Parameter choice:</b> c and n were selected by forecasting the 2001–2010 events from the 1975–2000 events, which gave c = 75 km and n = 3. Both periods precede the test period of Section 3.4.</li>
  <li><b>Recurrence per cell:</b> the b-value, M<sub>max</sub> and depth of each cell are those of the Sawires zone in which it lies.</li>
</ul></p>
''')
H.append(fig('Fig4_smoothed_seismicity.png', 4, 'Annual rate of M<sub>w</sub> ≥ 5.0 earthquakes per 0.2° cell in (a) the fixed-kernel background of model B and (b) the adaptive-kernel model C.'))

H.append('''<h3>3.3.3 Fault (line) sources</h3>
<p>Faults are modelled as planar sources with a known trace, dip and depth range (Table A1).</p>
<ul>
  <li><b>Selection.</b> The EMME faults of the GEM Global Active Faults database (Styron and Pagani 2020) whose mid-point lies inside the crustal zones and outside the Makran interface: 40 fault traces (25 reverse, 10 strike-slip and 5 oblique). The selection criteria (net slip rate and mechanism given, M<sub>w</sub> ≥ 6.6 possible) exclude none of them, so the model contains every EMME fault of the source region; the faults of the Oman Mountains inside the UAE are not in the database and are added from Barakat et al. (2024) below. The database stores some faults as several segments under one identifier; ME_IR30, for example, consists of two adjacent traces of 72 and 109 km, which are kept as separate sources (ME_IR30 and ME_IR30_2).</li>
  <li><b>Geometry.</b> Dip, upper and lower seismogenic depth are the database values; the down-dip width is W = (h<sub>lower</sub> − h<sub>upper</sub>)/sin δ and the fault area A = L·W, with L the trace length. M<sub>max</sub> is the median magnitude of the Wells and Coppersmith (1994) magnitude–area relation for the full fault area, with the relation of the fault mechanism (strike-slip: M = 3.98 + 1.02 log A; reverse: M = 4.33 + 0.90 log A; A in km²; oblique faults by their rake). A cap of 8.0 is applied as an upper bound for crustal faults of the region, whose largest known earthquakes are below M<sub>w</sub> 8; it is not reached (the values are M<sub>w</sub> 6.86–7.75). Each trace is treated as one segment that can rupture over its full length; adjacent traces are not linked.</li>
  <li><b>Recurrence.</b> The seismic moment rate is Ṁ<sub>0</sub> = χ μ A s (μ = 3 × 10<sup>10</sup> Pa, s the slip rate). It is distributed over a truncated Gutenberg–Richter distribution between M<sub>w</sub> 6.5 and M<sub>max</sub>, with the b-value of the host zone; with log<sub>10</sub>M<sub>0</sub> = 1.5M<sub>w</sub> + 9.05, the a-value follows in closed form from Ṁ<sub>0</sub> = ∫ M<sub>0</sub>(m) |dN/dm| dm. The rates are discretised in magnitude bins of 0.1.</li>
  <li><b>Coupling.</b> Not all slip is released in earthquakes. A single regional coupling χ is chosen so that the faults together reproduce the observed rate of M<sub>w</sub> ≥ 6.5 outside the Makran since 1920: %d events (Table B3), giving χ = %.2f for the hazard model. χ is a calibration factor for the moment rate of the fault set as a whole, not a physically established coupling of each fault. For the tests of Section 3.4 the same calibration uses only the events up to 2010 (also %d events, χ = %.2f). A single value is a simplification, since the faults differ in setting and activity; its effect, and that of M<sub>max</sub>, is quantified in Section 4.5 with χ at the bounds of the 95 %% Poisson interval of the %d events (the upper bound capped at full coupling, χ = 1) and with M<sub>max</sub> ± 0.3 for all faults.</li>
</ul>
<p><b>UAE faults from Barakat et al. (2024).</b> Barakat et al. (2024) characterised the line faults of the region (Table 4). Their Dibba and Oman Range Frontal faults lie inside the UAE and are not in the GEM database; they are added to all four crustal models (so that every branch of the logic tree contains them) with Barakat's traces, slip rates, mechanism (strike-slip) and mean M<sub>max</sub> (Table 5). Barakat et al. (2024) modelled the faults with a characteristic magnitude distribution; here the Youngs and Coppersmith (1985) characteristic distribution is used from M<sub>w</sub> 6.0, with the same coupling χ as the GEM/EMME faults so that all faults are treated alike. Barakat et al. (2024) describe the 0.3 mm/yr of the Dibba fault as an uplift rate and the 0.5 mm/yr of the Oman Range Frontal fault as a dip-slip rate, although both faults are listed as strike-slip; the rates are used here as slip rates on vertical strike-slip faults. Between M<sub>w</sub> 6.0 and 6.5 these two faults add to the distributed background of models B and D; the overlap is small because their moment is concentrated near the characteristic magnitude. The moment rate is computed for the full mapped trace (293 and 403 km), but an earthquake does not rupture the whole trace: the ruptures of each magnitude float along the fault with the dimensions of the Wells and Coppersmith (1994) magnitude–area relation, a few tens of kilometres for the largest magnitudes, of the same order as the rupture lengths of about 81 and 68 km that Barakat et al. (2024) give for M<sub>max</sub>. The vertical dip, the seismogenic depth (0–20 km) and the minimum magnitude of 6.0 are assumptions of this study, not values of Barakat et al. (2024). These two faults are the least constrained sources of the model and are part of every branch, so the test of Section 3.4 does not address them; their influence is bounded in Section 4.5 by removing them altogether. Because the traces are digitised from a figure, the effect of their location was tested by shifting both traces 5 km to either side (Table B6). The other faults of Table 4 lie in Iran, where the same structures are already represented by the GEM/EMME faults.</p>
''' % (N65, CPL, N65, CPL_TRAIN, N65))
H.append(table(t_bar, 'Line-fault parameters of Barakat et al. (2024, Table 2) and their use in this study.', 4))
H.append(table(t_uaef, 'Parameters of the two UAE faults added from Barakat et al. (2024). Traces digitised from Barakat et al. (2024, Fig. 2c).', 5,
               'Slip rate, mechanism and M<sub>max</sub> from Barakat et al. (2024, Table 2); trace length, depth, dip and recurrence model are choices of this study.'))

H.append('''<h3>3.3.4 Four alternative crustal source models</h3>
<p>The zones, smoothed seismicity and faults are combined into four alternative models of the shallow crust (Table 6). Each represents a school of practice used in earlier studies. Only one of them is "true" in any branch of the logic tree.</p>
''')
H.append(table(t_models, 'The four alternative crustal source models. Weights from Section 3.4.', 6))

H.append('''<h3>3.3.5 Makran subduction zone</h3>
<p>The Makran megathrust can produce great earthquakes, such as the 1945 M<sub>w</sub> 8.1 event, and is the main source of long-period ground motion in the UAE. Earlier studies represented it in three different ways. All three are kept as alternatives (Fig. 1b, Table 7):</p>
<ul>
  <li><b>M1 – 3-D interface</b> (as Aldama-Bustos et al. 2009, updated).
    <ul>
      <li><b>Geometry:</b> the curved plate interface between 15 and 60 km depth (EMME14/GEM geometry).</li>
      <li><b>Recurrence:</b> from the plate convergence rate times a seismic coupling of 0.05, 0.15 or 0.30. The convergence is taken as 20 mm/yr west and 30 mm/yr east of 60.7°E (the boundary between zones Sh-07 and Sh-08), bracketing the roughly 20 mm/yr that GPS data attribute to the Makran (Vernant et al. 2004) and its eastward increase; the uncertainty of these values is represented by the coupling branches. The coupling values 0.05, 0.15 and 0.30 span the low seismic coupling suggested by the scarcity of great earthquakes and the evidence for aseismic slip on the Makran (Byrne et al. 1992) up to moderate coupling; they are modelling assumptions, not measured values.</li>
      <li><b>Segmentation:</b> the interface either breaks in separate western and eastern segments (M<sub>max</sub> 8.3) or along its full length (M<sub>max</sub> 8.9). The prior favours segmentation (0.6/0.4) because the western and eastern Makran differ in their seismicity and structure and only the eastern part has produced a great earthquake in the historical record (Byrne et al. 1992).</li>
    </ul></li>
  <li><b>M2 – line fault</b> (as Barakat et al. 2024): a planar fault along the deformation front, 13 mm/yr, M<sub>max</sub> 8.55, with the same coupling values. The slip rates of M1 and M2 are kept as published (20–30 and 13 mm/yr), so the two representations also differ in their moment budget; this difference is part of the epistemic range that the alternatives are meant to span.</li>
  <li><b>M3 – area zone</b> (as Sawires et al. 2019): zone Sh-08 with a Gutenberg–Richter relation up to M<sub>w</sub> 8.1 (published b and M<sub>max</sub>), whose activity rate is the one re-estimated from the catalogue for the crustal part of the zone (Section 3.3.1), so that the parts below and above M<sub>w</sub> 6.5 form one distribution.</li>
</ul>
<p>M1 and M2 use the characteristic-earthquake distribution of Youngs and Coppersmith (1985). All three use the same subduction ground-motion models, so they differ only in how the source is described. Fig. 5 compares their magnitude–frequency distributions with the single observed large event.</p>
''')
H.append(table(t_mak, 'Makran alternatives: recurrence and weights. Return periods are for the whole interface (W and E listed separately for the segmented case).', 7))
H.append(fig('Fig7_makran_MFD.png', 5, 'Annual rate of Makran earthquakes above each magnitude for the alternative representations and coupling values, compared with the observed rate (one M<sub>w</sub> ≥ 6.5 event in 1920–2019; bar: 95 % Poisson interval).'))
H.append('''<h3>3.3.6 Intermediate-depth sources</h3>
<p>The intermediate-depth zones IN-01 (Zagros) and IN-02 (Makran) of Sawires et al. (2019) (Table 3), with their published polygons and rates, are included in every branch. They describe different earthquakes from the shallow sources, not an alternative to them, so they are not weighted against them.</p>
''')

H.append('''<h2>3.4 Logic-tree weights from the earthquake record</h2>
<h3>3.4.1 Crustal source models</h3>
<p>Each crustal model forecasts the number of earthquakes in each 0.2° cell and magnitude bin. The weights come from a single pseudo-prospective test in which no observation is used both to build and to test a model:</p>
<ul>
  <li><b>Training period (to the end of 2010).</b> Every quantity that the catalogue determines is learnt from these data, for all four models alike: the zone activity rates of models A and D (Section 3.3.1), the smoothed seismicity of models B and C (M<sub>w</sub> ≥ 5.0, 1975–2010), the kernel parameters (tuned on 1975–2000 → 2001–2010) and the fault coupling (M<sub>w</sub> ≥ 6.5, 1920–2010).</li>
  <li><b>Test period (2011.0–2019.36).</b> The %d earthquakes with M<sub>w</sub> ≥ 5.0 (%d of them M<sub>w</sub> ≥ 6.0) are compared with the forecasts by the joint Poisson log-likelihood L over all cells and the magnitude bins 5.0–5.5, 5.5–6.0, 6.0–6.5 and ≥ 6.5. Each earthquake enters L once.</li>
</ul>
<p><b>Consistency tests.</b> Before the models are compared, each is tested on its own with the likelihood-based tests of Zechar et al. (2010): the N-test of the total number of events, and the conditional L-, S- and M-tests, which scale the forecast to the observed number and then test the joint, spatial and magnitude distributions separately. A model that passes the conditional tests forecasts where and with which magnitudes the events occur correctly, even if it fails the N-test.</p>
<p><b>Weights.</b> The four models receive equal prior weights. The scores are converted into weights through the information gain per earthquake relative to model A (Kagan and Knopoff 1987; Marzocchi et al. 2012):</p>
<p class="eq">IG<sub>k</sub> = (L<sub>k</sub> − L<sub>A</sub>) / N; &nbsp;&nbsp; w<sub>k</sub> = exp(IG<sub>k</sub>) / Σ<sub>j</sub> exp(IG<sub>j</sub>) &nbsp;&nbsp;&nbsp;&nbsp;(2)</p>
<p>Eq. (2) is a deliberate tempering of the likelihood ratio, not the Bayesian posterior probability, which would be proportional to exp(L<sub>k</sub>). The posterior treats the test period as a complete sample of the future; with %d events it would give model C a weight of %.3f, although the skill of earthquake forecasts is known to vary between periods and the log-likelihood differences are dominated by a few cells. Dividing by N measures the average skill per earthquake, so that each further event of the test changes the weights only in proportion to its information. The choice of N as divisor, rather than another measure of effective sample size, is itself a judgement; Table B1 therefore gives the weights for the untempered likelihood, for the rate-normalised forecasts, and for three alternative priors. The weights from Eq. (2) are relative weights among the four published representations, not a validation of any of them.</p>
<p><b>Status of the test.</b> The test is pseudo-prospective for everything estimated from the catalogue. It is not fully prospective: the zone geometry, b-values and M<sub>max</sub> of Sawires et al. (2019) were derived from a catalogue that extends to 2019, and the fault traces and slip rates are geological information compiled after 2010. Table B2 lists the provenance of every parameter and whether post-2010 observations could have influenced it. These elements are common to the models that use them and were not tuned to the test events, but the test cannot exclude that they carry some information from the test period. The tested models use the zone rates re-estimated to 2010, whereas the hazard model uses the published rates; the two sets give the same 2475-year hazard within 2 %% (Section 4.5), so the relative weights are transferred to the hazard model.</p>
<p><b>Result.</b> All four models fail the N-test for M<sub>w</sub> ≥ 5.0: they forecast about %.0f–%.0f events against %d observed (δ<sub>1</sub> ≤ %.3f). The shortfall is confined to M<sub>w</sub> 5.0–6.0; for M<sub>w</sub> ≥ 6.0 all models forecast the observed number, and all four pass the conditional L-, S- and M-tests (Table 8). As absolute forecasts of the rate of moderate earthquakes the models are therefore inadequate for this period, whereas their spatial and magnitude distributions are consistent with the observations; the causes of the shortfall and its effect on the hazard are discussed in Section 5.1. Between the models the differences are small (Table 8, Fig. 6). Model %s scores best and model %s least, but the information gains relative to model A lie between %.2f and +%.2f per earthquake, so the weights stay close to equal (%.3f–%.3f). Weights computed from the rate-normalised forecasts, which exclude the number of events, are almost the same (%.3f–%.3f; Table B1), so the common under-forecast does not drive the weights.</p>
''' % (N_TEST, N_TEST_M6, N_TEST, BN['w_untempered_C'], tests.N_fc.min(), tests.N_fc.max(), N_TEST,
       max(CONS.N_delta1.max(), 0.001), tests.set_index('model').L.idxmax(), tests.set_index('model').L.idxmin(),
       tests.IG_per_eq_vs_A.min(), tests.IG_per_eq_vs_A.max(), tests.weight.min(), tests.weight.max(),
       BN['w_ratenorm'][0], BN['w_ratenorm'][1]))
H.append(table(t_test, 'Pseudo-prospective test of the crustal models (learnt from data to 2010, tested on 2011.0–2019.36): consistency tests and the resulting relative weights.', 8,
               'Quantile scores of Zechar et al. (2010) from 10,000 simulated catalogues; a model is rejected when the score is below 0.025 (one-sided; 5 % two-sided for the N-test). '
               'δ<sub>1</sub> = P(N ≥ N<sub>obs</sub>). The conditional L-, S- and M-tests use the forecast scaled to the observed number of events.'))
H.append(fig('Fig6_model_tests.png', 6, 'Pseudo-prospective test of the crustal models: (a) observed (dashed lines) and forecast (bars) numbers of earthquakes with M<sub>w</sub> ≥ 5.0 and ≥ 6.0 in 2011.0–2019.36; (b) information gain per earthquake relative to model A; (c) resulting weights compared with equal weights. A–D: crustal source models of Table 6.'))
H.append('''<h3>3.4.2 Makran representations</h3>
<p>The three Makran representations start with equal prior weights. Within M1, the segmentation priors are 0.6/0.4 (segmented/full) and the coupling priors are 0.3/0.4/0.3. Each branch's weight is then multiplied by the Poisson probability of the observed number of M<sub>w</sub> ≥ 6.5 interface earthquakes since 1920, counted separately west and east of 60.7°E. Branches below 0.1 % are removed (Table 7); the likelihood of every branch is given in Table B4.</p>
<p>Only one such earthquake (1945) is on record, and the historical part of the catalogue reaches only 60.5°E, so it says nothing about great earthquakes of the eastern Makran before 1920 and little about the western Makran. One event cannot constrain the recurrence of a segment: the likelihood only penalises branches that predict many events (Table B4). The Makran weights are therefore prior-dependent, illustrative weights, and the preference for the line-fault representation is not evidence that this representation is physically superior. Section 4.5 gives the hazard for equal priors, alternative coupling and segmentation priors, priors without the likelihood, and with the 1945 event excluded.</p>
''')

H.append('''<h2>3.5 Ground-motion models</h2>
<p>Ground-motion prediction equations (GMPEs) estimate the shaking at a site for a given earthquake. A different set is used for each type of earthquake (Table 9), and Table 10 summarises their range of applicability.</p>
<ul>
  <li><b>Crustal earthquakes.</b> Zafarani et al. (2018) is derived from Iranian records and represents the source region directly, but has no continuous site term: on its EC8 site classes, the reference rock of this study (V<sub>S30</sub> = 760 m/s) falls into class B. Abrahamson et al. (2014) is a global NGA-West2 model with the California attenuation (no Middle East regional term exists). Kotha et al. (2020) is a European–Middle Eastern backbone model; since its regional attenuation clusters cover only Europe, the generic coefficient c<sub>3</sub> of the anelastic attenuation is used, with three branches at its 10th, 50th and 90th percentiles (c<sub>3</sub> ± 1.28 τ<sub>c3</sub>, weights 0.2/0.6/0.2). This discretisation is chosen here; it represents about 80 % of the standard deviation τ<sub>c3</sub> and is narrower than the three-point scheme of the ESHM20 logic tree. Attenuation matters for the UAE, which lies 100–300 km from the main Iranian sources. Crustal sources are integrated to 300 km, the limit of ASK14, but beyond the 200 km of Zafarani et al. (2018). OpenQuake evaluates every model beyond its stated range without capping, so the distance terms of Zafarani et al. (2018) are extrapolated between 200 and 300 km. Sources beyond 200 km contribute @@r200ad@@ % of the 2475-year PGA hazard at Abu Dhabi but at most @@r200oth@@ % at the other cities (Table B5). If the Zafarani et al. (2018) branches ignore them altogether, a lower bound, the 2475-year hazard at Abu Dhabi falls by @@zad1@@ % (PGA) to @@zad2@@ % (1–3 s), and at the other cities by less than 1 % at short periods and at most @@zoth@@ % at 1–3 s. ASK14 is used with its California attenuation, the only regionalisation that applies; Californian attenuation is lower than that of the Iranian model at 100–300 km, so ASK14 predicts lower motions there, which is the main reason for the large spread between the crustal models (Section 4.5).</li>
  <li><b>Makran interface and intraslab earthquakes.</b> The NGA-Sub models of Parker et al. (2020), Kuehn et al. (2020) and Abrahamson and Gülerce (2020), developed specifically for subduction zones, are used with their global coefficients, because none has a regional term for the Makran; the intraslab branch also includes Zhao et al. (2006). The NGA-Sub models were developed mainly for forearc sites, whereas the UAE lies on the subducting-plate side of the Makran, about 100 km (Fujairah) to several hundred kilometres from the interface ruptures. Interface sources are integrated to 500 km, within the distance range of all three NGA-Sub models (Table 10), and sources beyond 300 km contribute at most 20 % of the long-period hazard (Abu Dhabi, Table B5). No backarc or downgoing-plate adjustment is available for the interface models, and the additional epistemic uncertainty that the developers recommend for regions without data is not included; the Makran ground motions are therefore an important source of unquantified uncertainty at long periods, where the Makran controls the hazard (Sections 4.3, 5.4).</li>
</ul>
<p>The weights of the ground-motion models are set by judgement, because no strong-motion records from the UAE were available to test them.</p>
''')
H.append(table(t_gmpe, 'Ground-motion logic tree.', 9))
H.append(table(t_gapp, 'Applicability of the ground-motion models (development data and recommended ranges).', 10,
               'Sources: the original publications and PEER reports 2013/04, 2020/03, 2020/04 and 2020/25, and the OpenQuake 3.26.2 implementation (period ranges).'))

H.append('''<h2>3.6 Logic tree and hazard calculation</h2>
<p>Fig. 7 shows the complete logic tree. Every path through it is one complete hazard model; there are 2,160 paths in total. All paths are calculated with the OpenQuake engine (Pagani et al. 2014) using the settings of Table 11. Hazard is computed on reference rock (V<sub>S30</sub> = 760 m/s, the site condition of the ASCE 7-16 maps; site effects enter through the site coefficients of Section 4.6):
<ul>
  <li>on a 2,810-site grid over the UAE, for hazard maps;</li>
  <li>for eight cities: Abu Dhabi, Dubai, Sharjah, Ajman, Umm Al Quwain, Ras Al Khaimah, Fujairah and Al Ain. For these the hazard curve of every path is stored for the analyses below.</li>
</ul></p>
<p><b>Verification of the calculations.</b> In OpenQuake 3.26.2, jobs with more sites than the parameter max_sites_disagg follow a "classical" calculation path that, for this model, omitted three of the 14 source groups (the issue was reported to the developers). Every calculation was therefore run on the complete "classical_disagg" path: the UAE grid in ten blocks of 281 sites with max_sites_disagg = 400. For the city run and all ten grid blocks it was checked that (Table 12): all 14 source groups are present (the crustal source group of each of the four models, the intraslab zones, and the Makran interface groups of the nine retained branches); the source-model and ground-motion logic trees are identical, branch by branch and weight by weight; and the number of realisations is 2,160. The complete mean hazard curves of the grid site nearest to each city (%.1f–%.1f km away) reproduce the city calculation at annual exceedance rates of 10<sup>−2</sup> to 10<sup>−4</sup> within %.1f %% in ground motion (mean absolute difference %.1f %%).</p>
''' % VER + '''
''')
H.append(fig('Fig5_logic_tree.png', 7, 'Complete logic tree of the study: (a) crustal source model and Makran subduction source; (b) ground-motion models of the three tectonic regions, which follow every branch of (a) and apply to each source according to its tectonic region. Every branch of each level is shown; only the top branch is expanded, and every branch repeats the branching to its right. Makran: M1 3-D interface (segmented, M<sub>max</sub> 8.3, or full margin, M<sub>max</sub> 8.9), M2 line fault and M3 area zone; c is the seismic coupling coefficient. The intermediate-depth zones IN-01 and IN-02 are part of every branch. Weights of the crustal models come from the tests of Section 3.4.1; weights of the Makran branches from the likelihood of the observed large earthquakes (Section 3.4.2). Total: 4 crustal models × 9 Makran branches × 5 × 3 × 4 ground-motion models = 2,160 end branches.'))
H.append(table(t_calc, 'Hazard calculation settings.', 11))
H.append(table(t_ver, 'Verification of the OpenQuake calculations (city run and the ten grid blocks).', 12))

H.append('''<h2>3.7 How much do the weights matter?</h2>
<p>The weights do not change the hazard of each path; they only decide how the paths are averaged. Different weightings can therefore be compared from the same calculation, without re-running the model. Three analyses are made:</p>
<ol>
  <li><b>Weighting scenarios.</b> The same paths are averaged with the weights implied by earlier studies (Table 13). The differences then come from the weighting alone, not from different catalogues, software or ground-motion models.</li>
  <li><b>Ensemble of weights.</b> 5,000 random weight sets are drawn around the tested weights (Dirichlet distribution with concentration parameter 10 times the tested weights; Marzocchi et al. 2015). The 5–95 % range of the resulting hazard measures the robustness of the result to the weights; it does not measure the uncertainty of the model components themselves, which is addressed by the logic-tree branches and the sensitivity analyses of Section 4.5.</li>
  <li><b>Sensitivity (tornado) analysis.</b> Each choice (crustal model, Makran representation, ground-motion model) is varied on its own to rank which decision affects the hazard most.</li>
</ol>
''')
H.append(table(t_scen, 'Weighting scenarios applied to the same logic-tree paths.', 13, T_SCEN_NOTE))

H.append('''<h2>3.8 Risk-targeted design ground motions</h2>
<p>Design codes traditionally use the ground motion with a fixed return period: the 2475-year uniform-hazard ground motion (UHGM; 2 % probability of exceedance in 50 years), which for PGA is the maximum considered earthquake geometric-mean ground motion MCE<sub>G</sub>. Two sites with the same UHGM can, however, have different probabilities of building collapse, because their hazard curves have different slopes. ASCE 7-16, which the Dubai Building Code follows for seismic loads, therefore uses risk-targeted ground motions (RTGM; Luco et al. 2007), which give every site the same collapse probability of 1 % in 50 years (ASCE 7-16 Section 21.2.1.1, Method 2):</p>
<p class="eq">P<sub>c</sub>(50 yr) = 1 − exp[ −50 ∫<sub>0</sub><sup>∞</sup> Φ( ln(x/θ) / β ) |dλ(x)/dx| dx ] = 1 % &nbsp;&nbsp;&nbsp;&nbsp;(3)</p>
<p>The quantities in Eq. (3) are defined as follows:</p>
<ul>
  <li>λ(x) is the annual frequency of exceedance of x, obtained from the mean hazard curve of the logic tree as λ = −ln(1 − P<sub>50</sub>)/50, where P<sub>50</sub> is the probability of exceedance in 50 years. It is interpolated log-linearly in both ln x and ln λ between the 30 computed intensity levels, and λ is set to zero beyond the highest level (5 g at 0.2 s, 3 g at 1.0 s), where it is negligible.</li>
  <li>Φ is the standard normal distribution function: the collapse fragility is lognormal with dispersion β = 0.6 in natural-logarithm space, and its median θ is set so that the collapse probability at the RTGM is 10 %: θ = RTGM · exp(1.2816 β). This is the generic fragility of the ASCE 7-16 risk-targeting procedure, not a fragility derived for UAE building types; with β = 0.5 or 0.7 the RTGMs change by @@b1@@ to +@@b2@@ % (Table B7).</li>
  <li>The integral is evaluated as a Stieltjes sum over 600 logarithmically spaced levels from the lowest computed level to e times the highest, and the RTGM is the root of Eq. (3), found by bisection.</li>
  <li>The RTGM is computed from the mean hazard curve, as for the national design maps, not as the average of the RTGMs of individual branches.</li>
</ul>
<p>The implementation was verified independently by integrating the fragility density against λ(x) with adaptive quadrature and solving Eq. (3) with a different root finder: the two RTGMs agree to within 0.01 % at all eight cities and both periods. Table 14 gives the worked example for Dubai. The RTGMs are multiplied by the maximum-direction factors of ASCE 7-16 (1.1 at 0.2 s, 1.3 at 1.0 s) to give the risk-targeted maximum considered earthquake (MCE<sub>R</sub>) parameters S<sub>S</sub> and S<sub>1</sub>, and with the site coefficients the design parameters S<sub>DS</sub> and S<sub>D1</sub>. ASCE 7-16 is applied with Supplement 1 (2018); its site coefficients F<sub>a</sub> and F<sub>v</sub> (Tables 11.4-1 and 11.4-2) are interpolated linearly, as shown for Dubai in Table B8.</p>
''')
H.append(table(t_rtgm, 'Worked example of the risk-targeted ground motion for Dubai (reference rock).', 14,
               'λ<sub>c</sub>: annual frequency of collapse from Eq. (3); C<sub>R</sub> = RTGM/UHGM. The full hazard curves, fragility and integrand are in the supplementary file rtgm_worked_example_Dubai_*.csv.'))



H.append('''<h2>3.9 Use of artificial intelligence tools</h2>
<p>A large language model (Claude, Anthropic) was used to assist with writing the processing and plotting scripts, preparing the figures, and drafting and editing the text. All input data, model choices, calculations, results and statements were checked by the author, who takes full responsibility for the content of the article.</p>
''')

from make_results_section import results_html
_res, _F, _T = results_html(os.path.join(WORK, 'model', 'results_design_values'),
                            os.path.join(WORK, 'model', 'postprocess_results'), 8, 15,
                            os.path.join(WORK, 'results'))
H.append(_res)

# APA 7; authors, volumes, pages and DOIs checked against the Crossref / DataCite
# records of each DOI (2026-11-30). Youngs and Coppersmith (1985), Luco et al.
# (2007) have no DOI. Dubai Municipality (2021): edition and values as given by the author.
REFS = '''Abdalla, J. A., &amp; Al-Homoud, A. S. (2004). Seismic hazard assessment of United Arab Emirates and its surroundings. <i>Journal of Earthquake Engineering, 8</i>(6), 817–837. https://doi.org/10.1080/13632460409350510
Abrahamson, N. A., &amp; Gülerce, Z. (2020). <i>Regionalized ground-motion models for subduction earthquakes based on the NGA-SUB database</i> (PEER Report 2020/25). PEER_. https://doi.org/10.55461/ssxe9861
Abrahamson, N. A., Silva, W. J., &amp; Kamai, R. (2014). Summary of the ASK14 ground motion relation for active crustal regions. <i>Earthquake Spectra, 30</i>(3), 1025–1055. https://doi.org/10.1193/070913EQS198M
Aldama-Bustos, G., Bommer, J. J., Fenton, C. H., &amp; Stafford, P. J. (2009). Probabilistic seismic hazard analysis for rock sites in the cities of Abu Dhabi, Dubai and Ra’s Al Khaymah, United Arab Emirates. <i>Georisk: Assessment and Management of Risk for Engineered Systems and Geohazards, 3</i>(1), 1–29. https://doi.org/10.1080/17499510802331363
American Society of Civil Engineers. (2017). <i>Minimum design loads and associated criteria for buildings and other structures</i> (ASCE/SEI 7-16). https://doi.org/10.1061/9780784414248
Barakat, S. A., Arab, M. G., Awad, R. A., Husein Malkawi, D. A., Metawa, A., &amp; Omar, M. (2024). Probabilistic seismic hazard assessment for the United Arab Emirates using integrated seismic source model. <i>Journal of Asian Earth Sciences: X, 11</i>, Article 100173. https://doi.org/10.1016/j.jaesx.2024.100173
Byrne, D. E., Sykes, L. R., &amp; Davis, D. M. (1992). Great thrust earthquakes and aseismic slip along the plate boundary of the Makran subduction zone. <i>Journal of Geophysical Research: Solid Earth, 97</i>(B1), 449–478. https://doi.org/10.1029/91JB02165
Danciu, L., Nandan, S., Reyes, C., Basili, R., Weatherill, G., Beauval, C., Rovida, A., Vilanova, S., Sesetyan, K., Bard, P.-Y., Cotton, F., Wiemer, S., &amp; Giardini, D. (2021). <i>The 2020 update of the European Seismic Hazard Model – ESHM20: Model overview</i> (EFEHR Technical Report 001). EFEHR European Facilities of Earthquake Hazard and Risk. https://doi.org/10.12686/a15
Dubai Municipality. (2021). <i>Dubai Building Code</i> (2021 edition). Government of Dubai.
Dubai Municipality. (2008). <i>Seismic hazard assessment for Dubai</i>. https://www.dm.gov.ae/seismic-hazard-assessment-for-dubai-2008/
El-Hussain, I., Al-Shijbi, Y., Deif, A., Mohamed, A. M. E., &amp; Ezzelarab, M. (2018). Developing a seismic source model for the Arabian Plate. <i>Arabian Journal of Geosciences, 11</i>(15), Article 435. https://doi.org/10.1007/s12517-018-3797-7
Farajpour, Z., Pezeshk, S., &amp; Zare, M. (2019). A new empirical ground-motion model for Iran. BSSA_, <i>109</i>(2), 732–744. https://doi.org/10.1785/0120180139
Frankel, A. (1995). Mapping seismic hazard in the central and eastern United States. SRL_, <i>66</i>(4), 8–21. https://doi.org/10.1785/gssrl.66.4.8
Gardner, J. K., &amp; Knopoff, L. (1974). Is the sequence of earthquakes in Southern California, with aftershocks removed, Poissonian? BSSA_, <i>64</i>(5), 1363–1367. https://doi.org/10.1785/BSSA0640051363
Gerstenberger, M. C., Bora, S., Bradley, B. A., DiCaprio, C., Kaiser, A., Manea, E. F., Nicol, A., Rollins, C., Stirling, M. W., Thingbaijam, K. K. S., Van Dissen, R. J., Abbott, E. R., Atkinson, G. M., Chamberlain, C., Christophersen, A., Clark, K., Coffey, G. L., de la Torre, C. A., Ellis, S. M., . . . Wotherspoon, L. M. (2024). The 2022 Aotearoa New Zealand National Seismic Hazard Model: Process, overview, and results. BSSA_, <i>114</i>(1), 7–36. https://doi.org/10.1785/0120230182
Helmstetter, A., Kagan, Y. Y., &amp; Jackson, D. D. (2007). High-resolution time-independent grid-based forecast for M ≥ 5 earthquakes in California. SRL_, <i>78</i>(1), 78–86. https://doi.org/10.1785/gssrl.78.1.78
Kagan, Y. Y., &amp; Knopoff, L. (1987). Statistical short-term earthquake prediction. <i>Science, 236</i>(4808), 1563–1567. https://doi.org/10.1126/science.236.4808.1563
Kotha, S. R., Weatherill, G., Bindi, D., &amp; Cotton, F. (2020). A regionally-adaptable ground-motion model for shallow crustal earthquakes in Europe. <i>Bulletin of Earthquake Engineering, 18</i>(9), 4091–4125. https://doi.org/10.1007/s10518-020-00869-1
Kuehn, N., Bozorgnia, Y., Campbell, K. W., &amp; Gregor, N. (2020). <i>Partially non-ergodic ground-motion model for subduction regions using the NGA Subduction database</i> (PEER Report 2020/04). PEER_. https://doi.org/10.55461/nzzw1930
Luco, N., Ellingwood, B. R., Hamburger, R. O., Hooper, J. D., Kimball, J. K., &amp; Kircher, C. A. (2007). Risk-targeted versus current seismic design maps for the conterminous United States. In <i>Proceedings of the 2007 Convention of the Structural Engineers Association of California (SEAOC)</i>. Structural Engineers Association of California.
Marzocchi, W., Taroni, M., &amp; Selva, J. (2015). Accounting for epistemic uncertainty in PSHA: Logic tree and ensemble modeling. BSSA_, <i>105</i>(4), 2151–2159. https://doi.org/10.1785/0120140131
Marzocchi, W., Zechar, J. D., &amp; Jordan, T. H. (2012). Bayesian forecast evaluation and ensemble earthquake forecasting. BSSA_, <i>102</i>(6), 2574–2584. https://doi.org/10.1785/0120110327
Meletti, C., Marzocchi, W., D’Amico, V., Lanzano, G., Luzi, L., Martinelli, F., Pace, B., Rovida, A., Taroni, M., Visini, F., Akinci, A., &amp; MPS Working Group. (2021). The new Italian seismic hazard model (MPS19). <i>Annals of Geophysics, 64</i>(1), Article SE112. https://doi.org/10.4401/ag-8579
Pagani, M., Monelli, D., Weatherill, G., Danciu, L., Crowley, H., Silva, V., Henshaw, P., Butler, L., Nastasi, M., Panzeri, L., Simionato, M., &amp; Vigano, D. (2014). OpenQuake engine: An open hazard (and risk) software for the Global Earthquake Model. SRL_, <i>85</i>(3), 692–702. https://doi.org/10.1785/0220130087
Parker, G. A., Stewart, J. P., Boore, D. M., Atkinson, G. M., &amp; Hassani, B. (2020). <i>NGA-Subduction global ground-motion models with regional adjustment factors</i> (PEER Report 2020/03). PEER_. https://doi.org/10.55461/inke2546
Sawires, R., Peláez, J. A., AlHamaydeh, M., &amp; Henares, J. (2019). A state-of-the-art seismic source model for the United Arab Emirates. <i>Journal of Asian Earth Sciences, 186</i>, Article 104063. https://doi.org/10.1016/j.jseaes.2019.104063
Sawires, R., Peláez, J. A., &amp; Hamdache, M. (2020). Probabilistic seismic hazard assessment for United Arab Emirates, Qatar and Bahrain. <i>Applied Sciences, 10</i>(21), Article 7901. https://doi.org/10.3390/app10217901
Schorlemmer, D., Gerstenberger, M. C., Wiemer, S., Jackson, D. D., &amp; Rhoades, D. A. (2007). Earthquake likelihood model testing. SRL_, <i>78</i>(1), 17–29. https://doi.org/10.1785/gssrl.78.1.17
Shahvar, M. P., Zare, M., &amp; Castellaro, S. (2013). A unified seismic catalog for the Iranian plateau (1900–2011). SRL_, <i>84</i>(2), 233–249. https://doi.org/10.1785/0220120144
Sigbjörnsson, R., &amp; Elnashai, A. S. (2006). Hazard assessment of Dubai, United Arab Emirates, for close and distant earthquakes. <i>Journal of Earthquake Engineering, 10</i>(5), 749–773. https://doi.org/10.1080/13632460609350617
Styron, R., &amp; Pagani, M. (2020). The GEM Global Active Faults Database. <i>Earthquake Spectra, 36</i>(1_suppl), 160–180. https://doi.org/10.1177/8755293020944182
Vernant, P., Nilforoushan, F., Hatzfeld, D., Abbassi, M. R., Vigny, C., Masson, F., Nankali, H., Martinod, J., Ashtiani, A., Bayer, R., Tavakoli, F., &amp; Chéry, J. (2004). Present-day crustal deformation and plate kinematics in the Middle East constrained by GPS measurements in Iran and northern Oman. <i>Geophysical Journal International, 157</i>(1), 381–398. https://doi.org/10.1111/j.1365-246X.2004.02222.x
Weichert, D. H. (1980). Estimation of the earthquake recurrence parameters for unequal observation periods for different magnitudes. <i>Bulletin of the Seismological Society of America, 70</i>(4), 1337–1346. https://doi.org/10.1785/BSSA0700041337
Wells, D. L., &amp; Coppersmith, K. J. (1994). New empirical relationships among magnitude, rupture length, rupture width, rupture area, and surface displacement. BSSA_, <i>84</i>(4), 974–1002. https://doi.org/10.1785/BSSA0840040974
Youngs, R. R., &amp; Coppersmith, K. J. (1985). Implications of fault slip rates and earthquake recurrence models to probabilistic seismic hazard estimates. BSSA_, <i>75</i>(4), 939–964.
Zafarani, H., Luzi, L., Lanzano, G., &amp; Soghrat, M. R. (2018). Empirical equations for the prediction of PGA and pseudo spectral accelerations using Iranian strong-motion data. <i>Journal of Seismology, 22</i>(1), 263–285. https://doi.org/10.1007/s10950-017-9704-y
Zechar, J. D., Gerstenberger, M. C., &amp; Rhoades, D. A. (2010). Likelihood-based tests for evaluating space–rate–magnitude earthquake forecasts. BSSA_, <i>100</i>(3), 1184–1195. https://doi.org/10.1785/0120090192
Zhao, J. X., Zhang, J., Asano, A., Ohno, Y., Oouchi, T., Takahashi, T., Ogawa, H., Irikura, K., Thio, H. K., Somerville, P. G., Fukushima, Y., &amp; Fukushima, Y. (2006). Attenuation relations of strong ground motion in Japan using site classification based on predominant period. BSSA_, <i>96</i>(3), 898–913. https://doi.org/10.1785/0120050122'''
REFS = REFS.replace('BSSA_, ', '<i>Bulletin of the Seismological Society of America,</i> ').replace(
    'SRL_, ', '<i>Seismological Research Letters,</i> ').replace(
    'PEER_.', 'Pacific Earthquake Engineering Research Center, University of California, Berkeley.')
H.append('<div class="refs"><h1>References</h1>' + ''.join(
    '<p class="ref">%s</p>' % r for r in REFS.split('\n')) + '</div>')
H.append('<h1>Appendix A. GEM/EMME Faults Used in Models B and D</h1>')
H.append(table(t_app, 'Parameters of the 40 GEM/EMME faults (truncated Gutenberg–Richter, M<sub>w</sub> 6.5–M<sub>max</sub>, seismic coupling %.2f).' % CPL, 'A1'))
H.append(APPB)
H.append('</body></html>')
from make_front_back import front, back
_doc = ''.join(H)
for _k, _v in {'r200ad': 100 * BN['r200_ad'], 'r200oth': 100 * BN['r200_oth'], 'zad1': 100 * (1 - BN['zcut_ad'][0]),
               'zad2': 100 * (1 - BN['zcut_ad'][2]), 'zoth': 100 * (1 - BN['zcut_oth_long']),
               'b1': 100 * (BN['beta57'][0] - 1), 'b2': 100 * (BN['beta57'][1] - 1)}.items():
    _doc = _doc.replace('@@%s@@' % _k, ('%.0f' % _v).replace('-', '−'))
_doc = _doc.replace('<h1>3. Data and Methodology</h1>', front(WORK) + '<h1>3. Data and Methodology</h1>', 1)
_doc = _doc.replace('<div class="refs">', back(WORK) + '<div class="refs">', 1)


# ------------------------------------------------------------- journal style
# APA 7 in-text citations, Title Case headings, no space before "%"
SMALL = {'a', 'an', 'the', 'and', 'or', 'of', 'in', 'on', 'for', 'to', 'from', 'with',
         'by', 'at', 'as', 'vs', 'per'}
NAME = r"[A-Z][A-Za-zÀ-ÿ'’\-]+"


def apa_paren(m):
    t = m.group(0)
    if not re.search(NAME + r"(?: et al\.)?,? \d{4}[a-z]?\b", t):
        return t
    t = re.sub(r'\(e\.g\. ', '(e.g., ', t)
    t = re.sub('(' + NAME + r') and (' + NAME + r' \d{4})', r'\1 &amp; \2', t)
    t = re.sub(r'(' + NAME + r'|et al\.) (\d{4}[a-z]?)\b', r'\1, \2', t)
    # several works in one parenthesis: alphabetical order (APA 7, 8.12)
    cite = re.compile('^(?:e\\.g\\., )?' + NAME + r"(?: (?:&|et al\.) ?" + NAME + r')?(?: et al\.)?, \d{4}[a-z]?$')
    seg = t[1:-1].replace('&amp;', '&').split('; ')
    idx = [i for i, x in enumerate(seg) if cite.match(x)]
    if len(idx) > 1:
        pre = 'e.g., ' if seg[idx[0]].startswith('e.g., ') else ''
        srt = sorted((seg[i][len('e.g., '):] if seg[i].startswith('e.g., ') else seg[i]) for i in idx)
        for k, i in enumerate(idx):
            seg[i] = (pre if k == 0 else '') + srt[k]
        t = '(' + '; '.join(seg).replace('&', '&amp;') + ')'
    return t


def title_case(m):
    tag, inner = m.group(1), m.group(2)
    words = inner.split(' ')
    out = []
    cap = lambda p: p[:1].upper() + p[1:] if p[:1].islower() else p
    for i, w in enumerate(words):
        lead = '(' if w.startswith('(') else ''
        core = w[len(lead):]
        if core.startswith('<') or not core[:1].isalpha() or (i > 1 and core in SMALL):
            out.append(w)
            continue
        # every part of a hyphenated compound is capitalised (Logic-Tree)
        out.append(lead + '-'.join(cap(p) for p in core.split('-')))
    return '<%s>%s</%s>' % (tag, ' '.join(out), tag)


# ---- Arabian Journal of Geosciences (Springer Nature, "basic" style) --------
# citations stay "(Name et al. 2020)"; references in Springer style; captions
# "Fig. 1 text" without closing full stop; appendices become Online Resource 1
ABBR = {'Journal of Earthquake Engineering': 'J Earthq Eng', 'Earthquake Spectra': 'Earthq Spectra',
        'Georisk: Assessment and Management of Risk for Engineered Systems and Geohazards': 'Georisk',
        'Journal of Asian Earth Sciences: X': 'J Asian Earth Sci X',
        'Journal of Geophysical Research: Solid Earth': 'J Geophys Res Solid Earth',
        'Arabian Journal of Geosciences': 'Arab J Geosci',
        'Bulletin of the Seismological Society of America': 'Bull Seismol Soc Am',
        'Seismological Research Letters': 'Seismol Res Lett', 'Science': 'Science',
        'Bulletin of Earthquake Engineering': 'Bull Earthq Eng', 'Annals of Geophysics': 'Ann Geophys',
        'Journal of Asian Earth Sciences': 'J Asian Earth Sci', 'Applied Sciences': 'Appl Sci',
        'Journal of Seismology': 'J Seismol', 'Geophysical Journal International': 'Geophys J Int'}


def springer_ref(ref):
    ref = ref.replace('&amp; ', '').replace(',</i> <i>', ', ')
    m = re.match(r'(.*?)\.? \((\d{4})\)\. (.*)$', ref)
    au, year, rest = m.groups()
    people = re.findall(r"([^,]+?), ((?:[A-Z]\.[ \-]?)+)(?:,|$)", au + '.')
    if people:
        names = ['%s %s' % (n.strip(), i.replace('.', '').replace(' ', '')) for n, i in people]
        if '. . .' in au:
            names = names[:3] + ['et al']
        elif not au.rstrip().endswith('.') and not re.search(r'[A-Z]$', au.rstrip()):
            names.append(au.split(', ')[-1])                    # group author
        au = ', '.join(names).replace(', et al', ' et al')
    else:
        au = {'American Society of Civil Engineers': 'ASCE'}.get(au, au)
    j = re.match(r'(.*?[.?]) <i>(.*?), (\d+)</i>(?:\(([^)]*)\))?, (?:Article )?([^.]+)\.(?: (https\S+))?$', rest)
    if j:
        title, jn, vol, iss, pages, doi = j.groups()
        vol += '(%s)' % iss if iss and not iss.isdigit() and not re.match(r'^B?\d+$', iss) else ''
        out = '%s (%s) %s %s %s:%s' % (au, year, title, ABBR[jn], vol, pages)
        return out + ('. ' + doi if doi else '')
    rest = re.sub(r'</i> \(([^)]*)\)\.', r'. \1.', rest).replace('In <i>', 'In: ')
    rest = re.sub(r'</?i>', '', rest)
    if au == 'ASCE':
        rest = rest.replace('. https', '. American Society of Civil Engineers, Reston. https')
    return ('%s (%s) %s' % (au, year, rest)).rstrip('.') if 'https' not in rest else '%s (%s) %s' % (au, year, rest)


def _ref_key(r):
    m = re.match(r'(.*?) \((\d{4})\)', re.sub(r'<[^>]+>', '', r))
    first = m.group(1).split(',')[0]
    n = len(m.group(1).split(','))
    many = n > 2 or ' et al' in m.group(1)
    return (first.lower(), many, '' if many else m.group(1).lower(), m.group(2))


body, refs_part = _doc.split('<div class="refs">', 1)
_i0, _i1 = refs_part.index('<h1>References</h1>'), refs_part.index('</div>')
_refs = sorted((springer_ref(r) for r in re.findall(r'<p class="ref">(.*?)</p>', refs_part[_i0:_i1])), key=_ref_key)
refs_part = ('<h1>References</h1>' + ''.join('<p class="ref">%s</p>' % r for r in _refs) + refs_part[_i1:])
body = body.replace('Sigbjornsson', 'Sigbjörnsson')
_doc = body + '<div class="refs">' + refs_part

# appendices -> Online Resource 1 (tables S1 ...); other supplementary files
_smap = {'A1': 1}
_smap.update({'B%d' % k: k + 1 for k in range(1, 11)})
_ia = _doc.index('<h1>Appendix A.')
_main, _esm = _doc[:_ia], _doc[_ia:].replace('</body></html>', '')
_tab = lambda pre: (lambda m: '%sTable S%d' % (pre, _smap[m.group(1)]))
_main = re.sub(r'Table ([AB]\d+)', _tab('Online Resource 1, '), _main)
_esm = re.sub(r'Table ([AB]\d+)', _tab(''), _esm)
for _a, _b in (('(supplementary file R5)', '(Online Resource 2)'),
               ('Fig. 9 and supplementary file R5', 'Fig. 9 and Online Resource 2'),
               (' Supplementary file reconcile_sawires.csv.', ''),
               ('are in the supplementary file rtgm_worked_example_Dubai_*.csv.', 'are available from the author on request.')):
    assert _a in _main, _a
    _main = _main.replace(_a, _b)
assert 'upplementary' not in _main, re.findall(r'.{40}upplementary.{30}', _main)
_esm = _esm.replace('is in supplementary file R4.', 'is available from the author on request.')
assert 'upplementary' not in _esm
# technical tables of the article are moved to Online Resource 1 (after Tables S1-S11);
# the remaining tables of the article and every reference to them are renumbered
import shorten
_main, _notes = shorten.apply(_main)      # detailed derivations -> Online Resource 1
MOVE = shorten.MOVE_TABLES               # tables that leave the article (none)
_blocks = []
for _n in MOVE:
    _m = re.search(r'<p class="cap"><b>Table %d\.</b>.*?</table>\n(?:<p class="tnote">.*?</p>\n)?' % _n, _main, re.S)
    assert _m, 'table %d not found' % _n
    _blocks.append(_m.group(0))
    _main = _main[:_m.start()] + _main[_m.end():]
_ntab = len(re.findall(r'<p class="cap"><b>Table \d+\.</b>', _main)) + len(MOVE)
_tmap = {n: str(i + 1) for i, n in enumerate(n for n in range(1, _ntab + 1) if n not in MOVE)}
_tmap.update({n: 'S%d' % (12 + i) for i, n in enumerate(MOVE)})
# not the tables of other publications ("2020, Table 2") or of ASCE 7-16 ("Tables 11.4-1")
_tpat = r'(?<!\d{4}, )Table (\d+)(?![\d.\-]\d)'


def _renum(pre):
    def f(m):
        new = _tmap[int(m.group(1))]
        return (pre if new.startswith('S') else '') + 'Table ' + new
    return f


_main = re.sub(_tpat, _renum('Online Resource 1, '), _main)
_esm = re.sub(_tpat, _renum(''), _esm)
if _blocks:
    _esm += ('<h2>Further tables of the model and the results</h2>'
             + ''.join(re.sub(_tpat, _renum(''), _b) for _b in _blocks))
_esm += '<h2>Detailed methods</h2>' + _notes


# the first numbered equation is now in Online Resource 1: Eq. (1) -> (S1), (2) -> (1), (3) -> (2)
def _eqs(doc, pre):
    for old, new in (('1', 'S1'), ('2', '1'), ('3', '2')):
        doc = re.sub(r'Eq\. (\(?)%s(\)?)' % old,
                     lambda m: (pre if new == 'S1' else '') + 'Eq. %s%s%s' % (m.group(1), new, m.group(2)), doc)
        doc = re.sub(r'(<p class="eq">(?:(?!</p>).)*)\(%s\)</p>' % old,
                     lambda m: m.group(1) + '(%s)</p>' % new, doc, flags=re.S)
    return doc


_main = _eqs(_main, 'Online Resource 1, ')
_esm = _eqs(_esm, '')
print('tables in the article: %d, moved to Online Resource 1: %s' % (
    _ntab - len(MOVE), ', '.join('%d -> %s' % (n, _tmap[n]) for n in MOVE)))
from make_front_back import TITLE, AUTHOR, AFFIL, EMAIL
_esm = re.sub(r'<h1>Appendix A\. (.*?)</h1>', lambda m: (
    '<h1>Online Resource 1</h1>'
    '<p><b>Article:</b> %s</p><p><b>Journal:</b> Arabian Journal of Geosciences</p>'
    '<p><b>Author:</b> %s, %s; e-mail: %s</p>'
    '<p>Supporting tables: parameters of the fault sources (Table S1) supporting analyses (Tables S2–S11) and detailed methods. '
    'Sections, tables and figures without the prefix S refer to the article.</p>'
    '<h2>%s</h2>' % (TITLE, AUTHOR, AFFIL, EMAIL, m.group(1))), _esm)
_esm = re.sub(r'<h1>Appendix B\. (.*?)</h1>', r'<h2>\1</h2>', _esm)
_head = _doc[:_doc.index('<body>') + len('<body>')] if '<body>' in _doc else ''
_main += '</div></body></html>' if _main.count('<div class="refs">') > _main.count('</div>') else '</body></html>'
_esm = _head + _esm + '</body></html>'


# headings without numbers, in sentence case; "Section 4.5" becomes the section name
RENAME = {'2': 'Seismotectonic setting', '3': 'Data and methodology', '3.3.1': 'Area zones',
          '4.1': 'Seismic hazard', '4.5': 'Sensitivity analysis', '4.6': 'Design parameters',
          '4.3': 'Deaggregation and source contributions', '4.4': 'Long-period hazard',
          '4.8': 'Summary of the design values'}
SEC = {_n: RENAME.get(_n, _t) for _g, _n, _t in re.findall(r'<(h[123])>(\d+(?:\.\d+)*)\.? (.*?)</\1>', _main)}
assert len(SEC) == len(set(SEC.values())), 'two sections with the same name'
_secrefs = []


def unnumber(doc):
    def ref(m):
        nums = re.split(r', | and |–', m.group(1))
        if not any(n in SEC for n in nums):
            return m.group(0)                      # a section of ASCE 7-16, not of this article
        assert all(n in SEC for n in nums), m.group(0)
        names = ['“%s”' % SEC[n] for n in nums]
        if len(names) == 1:
            body = 'section ' + names[0]
        elif '–' in m.group(1):
            body = 'sections %s to %s' % (names[0], names[-1])
        else:
            body = 'sections ' + ', '.join(names[:-1]) + ' and ' + names[-1]
        before = doc[max(0, m.start() - 2):m.start()]
        out = body if before.endswith('(') else ('The ' if before in ('. ', '> ') or before.endswith('>') else 'the ') + body
        _secrefs.append((m.group(0), out))
        return out
    doc = re.sub(r'Sections? (\d+(?:\.\d+)*(?:(?:, | and |–)\d+(?:\.\d+)*)*)', ref, doc)
    return re.sub(r'<(h[123])>(\d+(?:\.\d+)*)\.? (.*?)</\1>',
                  lambda m: '<%s>%s</%s>' % (m.group(1), SEC[m.group(2)], m.group(1)), doc)


def _journal(doc):
    doc = re.sub(r'<p class="cap"><b>(Fig\.|Table) (S?\d+)\.</b> (.*?)\.?</p>', r'<p class="cap"><b>\1 \2</b> \3</p>', doc)
    doc = unnumber(doc)
    doc = doc.replace('<h2>GEM/EMME Faults Used in Models B and D</h2>', '<h2>GEM/EMME faults used in models B and D</h2>')
    doc = doc.replace('<h2>Supporting Analyses</h2>', '<h2>Supporting analyses</h2>')
    # 'Figure' at the beginning of a sentence, 'Fig.' elsewhere
    doc = re.sub(r'(<p>|<li>|[.] )Fig\. (\d+)', r'\1Figure \2', doc)
    doc = doc.replace('Statements And Declarations', 'Statements and Declarations')
    # citations by name and year without comma (Springer): 'Zhao et al. 2006', 'Gülerce 2020'
    doc = re.sub(r'(et al\.|\b[A-Z][A-Za-zÀ-ÿ\-]+), ((?:19|20)\d{2}[a-z]?)(?=[;)])', r'\1 \2', doc)
    return re.sub(r'(\d) %', r'\1%', doc)


_doc = _journal(_main)
_esm = _journal(_esm)
_abs = re.sub(r'<[^>]+>', '', re.search(r'<p class="abstract">(.*?)</p>', _doc, re.S).group(1))
assert 150 <= len(_abs.split()) <= 250, 'abstract has %d words' % len(_abs.split())
print('abstract words:', len(_abs.split()))
print('section references rewritten:', len(_secrefs))
open(os.path.join(OUT, 'ESM_1.html'), 'w', encoding='utf8').write(_esm)
open(os.path.join(OUT, 'Methodology_UAE_PSHA_2026.html'), 'w', encoding='utf8').write(_doc)
print('written')
