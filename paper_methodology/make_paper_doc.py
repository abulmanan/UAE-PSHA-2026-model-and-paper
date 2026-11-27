"""
Builds Methodology_UAE_PSHA_2026.html (open in Word / converted to .docx).
Tables are generated from the model files so that every number matches the
model. Run with the OpenQuake python:  python make_paper_doc.py <work_dir>
"""
import math
import os
import sys

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
WORK = sys.argv[1]
S = os.path.join(WORK, 'scripts')

# Sawires et al. (2019) Table 2: nu(M>=4), b, Mmax, h50, h90
SAWIRES = {
    'Sh-01': ('Arabian Gulf', 2.59, 0.87, 6.00, 17.2, 24.0),
    'Sh-02': ('Zagros Foredeep and Mountain Front', 8.83, 0.86, 6.85, 17.7, 32.2),
    'Sh-03': ('Zagros Simple Fold Belt', 8.24, 0.73, 6.85, 20.0, 30.0),
    'Sh-04': ('High Zagros Thrust Belt', 6.94, 1.00, 6.65, 18.0, 30.0),
    'Sh-05': ('Zagros–Makran Transition', 3.42, 0.82, 7.40, 14.0, 25.0),
    'Sh-06': ('Nayband–Gowk fault zone', 1.17, 0.82, 6.35, 19.1, 29.2),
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


def box(text):
    return '<div class="box"><b>In simple terms:</b> %s</div>\n' % text


def a_value(nu, b, mmax):
    return math.log10(nu / (1 - 10 ** (-b * (mmax - 4)))) + 4 * b


# ------------------------------------------------------------------ tables
t_prev = pd.DataFrame([
    ['Aldama-Bustos et al. (2009)', 'Area zones', 'Interface source; full or segmented rupture; characteristic MFD', 'Expert judgement'],
    ['Sawires et al. (2020)', 'Two area-zone models + smoothed seismicity', 'Area zone Sh-08', 'Subjective 0.4 / 0.4 / 0.2'],
    ['Barakat et al. (2024)', 'Area zones + line faults', 'Line fault, 13 mm/yr, Mmax 8.55', 'Subjective 0.6 / 0.4'],
    ['<b>This study</b>', '<b>All of the above as alternatives</b>', '<b>3-D interface, line fault and area zone as alternatives</b>', '<b>Tested against the catalogue</b>']],
    columns=['Study', 'Crustal sources', 'Makran subduction zone', 'Weighting'])

cat = pd.read_csv(os.path.join(S, 'data', 'catalogue_declustered.csv'))
sh = pd.read_csv(os.path.join(S, 'data', 'catalogue_shallow.csv'))
t_cat = pd.DataFrame([
    ['Source', 'USGS ComCat, including the ISC-GEM supplement'],
    ['Region / period', '46–68°E, 18–34°N; 1900–2026'],
    ['Magnitude homogenisation', 'm<sub>b</sub> → M<sub>w</sub>: Shahvar et al. (2013); M<sub>S</sub> → M<sub>w</sub>: Scordilis (2006)'],
    ['Declustering', 'Gardner and Knopoff (1974) windows'],
    ['Mainshocks, M<sub>w</sub> ≥ 4.0', '%d (shallow h ≤ 35 km: %d; 35–70 km: %d; > 70 km: %d)' % (
        len(cat), len(sh), ((cat.depth > 35) & (cat.depth <= 70)).sum(), (cat.depth > 70).sum())],
    ['Largest events', '%d events with M<sub>w</sub> ≥ 7.0, incl. the 1945 Makran M<sub>w</sub> 8.1' % (cat.mw >= 7).sum()],
    ['Completeness (M<sub>w</sub>: year)', '4.5: 1995; 5.0: 1975; 5.5: 1960; 6.0: 1920; 6.5: 1900']],
    columns=['Item', 'Value'])

rows = []
for z, (name, nu, b, mmax, h50, h90) in SAWIRES.items():
    a = a_value(nu, b, mmax)
    m_used = '6.5*' if z == 'Sh-08' else '%.2f' % mmax
    rows.append([z, name, '%.2f' % nu, '%.2f' % b, '%.2f' % mmax, m_used,
                 '%.1f' % h50, '%.1f' % h90, '%.3f' % a])
t_saw = pd.DataFrame(rows, columns=[
    'Zone', 'Seismotectonic unit', 'ν (M<sub>w</sub> ≥ 4)/yr', 'b',
    'M<sub>max</sub> (Sawires)', 'M<sub>max</sub> (crustal models)',
    'h<sub>50</sub> (km)', 'h<sub>90</sub> (km)', 'a (Eq. 1)'])

rows = [[n, '%.2f / %.2f / %.2f' % (m1, m2, m3), '%.1f' % s, mech,
         USE.get(n, 'Structure represented by GEM/EMME faults')]
        for n, m1, m2, m3, s, mech in BARAKAT]
t_bar = pd.DataFrame(rows, columns=['Fault', 'M<sub>max</sub> min / mean / max',
                                    'Slip rate (mm/yr)', 'Mechanism', 'Use in this study'])

bf = pd.read_csv(os.path.join(S, 'uae_faults_barakat.csv'))
t_uaef = pd.DataFrame([[r.fault.replace('OmanRangeFrontal', 'Oman Range Frontal'),
                        r.length_km, r.slip_mm_yr, r.Mmax, '0–20', 'Vertical, strike-slip',
                        'Youngs–Coppersmith, full slip rate', r.RP_M65_yr]
                       for r in bf.itertuples()],
                      columns=['Fault', 'Trace length (km)', 'Slip rate (mm/yr)',
                               'M<sub>max</sub>', 'Depth (km)', 'Geometry', 'Recurrence',
                               'Return period of M<sub>w</sub> ≥ 6.5 (yr)'])

t_models = pd.DataFrame([
    ['A', 'Area zones', 'Sawires zones Sh-01–Sh-10 (Table 3), Sh-08 capped at M<sub>w</sub> 6.5', '–', '0.199'],
    ['B', 'Faults + smoothed background', 'Gaussian kernel (c = 75 km), M<sub>max</sub> 6.5', '42 faults carry M<sub>w</sub> ≥ 6.5', '0.266'],
    ['C', 'Adaptive smoothed seismicity', 'Power-law kernel, bandwidth = distance to 3rd neighbour; M<sub>max</sub>, b, depth of host zone', '–', '0.318'],
    ['D', 'Area zones + faults', 'Sawires zones capped at M<sub>w</sub> 6.5', '42 faults carry M<sub>w</sub> ≥ 6.5', '0.217']],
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

tests = pd.read_csv(os.path.join(S, 'model_test_results.csv'))
t_test = pd.DataFrame([[r.model, '%d / %.1f' % (r.T1_N_obs, r.T1_N_fc), '%.1f' % r.T1_L,
                        '%d / %.1f' % (r.T2_N_obs, r.T2_N_fc), '%.1f' % r.T2_L,
                        '%.3f' % r.IG_per_eq_vs_A, '<b>%.3f</b>' % r.weight]
                       for r in tests.itertuples()],
                      columns=['Model', 'T1 observed / forecast', 'T1 log-likelihood',
                               'T2 observed / forecast', 'T2 log-likelihood',
                               'Information gain per event vs A', 'Weight'])

t_gmpe = pd.DataFrame([
    ['Active shallow crust', 'Zafarani et al. (2018)', 'Iran-specific', '0.33'],
    ['', 'Abrahamson et al. (2014)', 'NGA-West2, global', '0.33'],
    ['', 'Kotha et al. (2020), c<sub>3</sub> −1.28σ / 0 / +1.28σ', 'Backbone with three attenuation branches', '0.068 / 0.204 / 0.068'],
    ['Subduction interface', 'Parker et al. (2020)', 'NGA-Sub', '0.34'],
    ['', 'Kuehn et al. (2020)', 'NGA-Sub', '0.33'],
    ['', 'Abrahamson and Gülerce (2020)', 'NGA-Sub', '0.33'],
    ['Subduction intraslab', 'Zhao et al. (2006); Parker et al. (2020); Kuehn et al. (2020); Abrahamson and Gülerce (2020)', 'Japan / NGA-Sub', '0.25 each']],
    columns=['Tectonic region', 'Model', 'Type', 'Weight'])

t_calc = pd.DataFrame([
    ['Software', 'OpenQuake engine 3.26.2, classical PSHA, full enumeration'],
    ['End branches', '4 crustal models × 9 Makran branches × 60 GMPE combinations = 2,160'],
    ['Intensity measures', 'PGA; SA at 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0 s'],
    ['Return periods', '72, 224, 475, 975, 2475 yr (50, 20, 10, 5, 2 % in 50 yr)'],
    ['Integration distance', '300 km (crustal, intraslab); 500 km (interface)'],
    ['GMPE truncation', '3σ'],
    ['Discretisation', 'Rupture mesh 5 km; complex fault 10 km; area sources 10 km; MFD bin 0.1'],
    ['Sites', '2,810-site UAE grid with V<sub>S30</sub> of the GEM 2026 site model; 8 cities on rock (V<sub>S30</sub> 760 m/s)'],
    ['Outputs', 'Mean and 16/50/84 % hazard curves, maps, uniform hazard spectra; all branch curves at the 8 cities']],
    columns=['Parameter', 'Value'])

t_scen = pd.DataFrame([
    ['S1 This study', 'Test-based (Table 8)', 'Likelihood-based (Table 7)', 'Data-driven reference'],
    ['S2 Sawires-type', 'A 0.5, C 0.5', 'Area zone 1.0', 'Zones + smoothed seismicity'],
    ['S3 Barakat-type', 'A 0.6, D 0.4', 'Line fault 1.0', 'Area + line faults'],
    ['S4 Aldama-Bustos-type', 'A 1.0', '3-D interface 1.0', 'Zones + interface'],
    ['S5 Equal weights', '0.25 each', '1/3 each', 'No preference'],
    ['S6 Fault-dominant', 'A 0.1, B 0.4, C 0.1, D 0.4', '3-D 0.5, line 0.3, area 0.2', 'Upper-bound fault influence']],
    columns=['Scenario', 'Crustal models', 'Makran', 'Represents'])

fu = pd.read_csv(os.path.join(S, 'faults_used.csv'))
fu['RP'] = [round(1 / (10 ** (a - b * 6.5) - 10 ** (a - b * m))) for a, b, m in zip(fu.aValue, fu.b, fu.mmax)]
mech = {90.: 'Reverse', 180.: 'Dextral', 0.: 'Sinistral', 135.: 'Dextral-reverse',
        45.: 'Sinistral-reverse', -135.: 'Dextral-normal', -45.: 'Sinistral-normal'}
t_app = pd.DataFrame([[r.id.replace('F_', ''), mech.get(r.rake, ''), '%.0f' % r.dip,
                       '%.0f' % r.length, '%.1f' % r.slip, '%.2f' % r.mmax, '%.2f' % r.b, r.RP]
                      for r in fu.itertuples()],
                     columns=['EMME ID', 'Mechanism', 'Dip (°)', 'Length (km)', 'Slip rate (mm/yr)',
                              'M<sub>max</sub>', 'b', 'RP M<sub>w</sub> ≥ 6.5 (yr)'])

# ------------------------------------------------------------------ text
H = []
H.append('''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>UAE PSHA 2026 - Methodology and Results</title>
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

H.append('''<h2>3.1 The idea of the study</h2>
<p>Several probabilistic seismic hazard assessments (PSHA) have been published for the United Arab Emirates (UAE), and they give different ground-motion values for the same cities. Most of the difference comes from two choices:
<ul>
  <li>how the earthquake sources are drawn (area zones, faults or smoothed seismicity, and how the Makran subduction zone is represented);</li>
  <li>how much weight each alternative receives in the logic tree.</li>
</ul>
In every earlier study these weights were set by expert judgement (Table 1).</p>
<p>This study does not add one more source model. Instead it:
<ol>
  <li>collects the published representations as competing alternatives in one logic tree;</li>
  <li>assigns their weights by testing each one against the observed earthquakes;</li>
  <li>measures how much the hazard depends on the weighting;</li>
  <li>expresses the result as risk-targeted design ground motions.</li>
</ol>
The same principle of testing models against data underlies the recent hazard models of Italy (Meletti et al. 2021), Europe (Danciu et al. 2021) and New Zealand (Gerstenberger et al. 2024). The statistical tests follow the Collaboratory for the Study of Earthquake Predictability (CSEP; Schorlemmer et al. 2007; Zechar et al. 2010).</p>
''')
H.append(box('Earlier studies each chose one way of describing the earthquake sources and decided by opinion how much to trust it. Here all the published ways are kept side by side, and the earthquake record decides how much each one counts.'))
H.append(table(t_prev, 'Source representation and weighting in previous UAE studies and in this study.', 1))
H.append(fig('Fig1_sources.png', 1, '(a) Seismic sources used in this study: the shallow (Sh) and intermediate-depth (IN) zones of Sawires et al. (2019), redrawn from their published coordinates; 40 active faults of the GEM Global Active Faults database (EMME); and the Dibba and Oman Range Frontal faults of Barakat et al. (2024). (b) The three alternative representations of the Makran subduction zone and their weights.'))

H.append('''<h2>3.2 Earthquake catalogue</h2>
<p>The earthquake catalogue (Table 2) was compiled from the USGS ComCat database. Magnitudes were converted to moment magnitude (M<sub>w</sub>) with relations derived for the Iranian plateau. Aftershocks and foreshocks were removed (declustering), because PSHA assumes that mainshocks occur randomly in time.</p>
<p>A catalogue is only "complete" above a certain magnitude for each period: small earthquakes were not recorded in the early 20th century. The completeness periods (Table 2, Fig. 3a) were estimated with the method of Stepp (1971) and checked against the number of events per decade. The resulting frequency–magnitude distribution of the shallow crust (Fig. 3b) follows the Gutenberg–Richter law with b ≈ 1.0.</p>
''')
H.append(table(t_cat, 'Summary of the earthquake catalogue.', 2))
H.append(fig('Fig2_seismicity.png', 2, 'Declustered seismicity (M<sub>w</sub> ≥ 4.0, 1900–2026) by focal depth, with the source zones of Sawires et al. (2019).'))
H.append(fig('Fig3_completeness_GR.png', 3, '(a) Magnitude–time distribution of the shallow catalogue with the adopted completeness periods (red steps). (b) Completeness-corrected annual rates of earthquakes above each magnitude and the fitted Gutenberg–Richter relation.'))

H.append('''<h2>3.3 Seismic sources</h2>
<h3>3.3.1 Area zones and their recurrence parameters</h3>
<p>The area zones are those of Sawires et al. (2019) (Fig. 1a, Table 3):
<ul>
  <li>ten shallow zones (Sh-01 to Sh-10);</li>
  <li>two intermediate-depth zones (IN-01, IN-02).</li>
</ul>
Earthquakes in each zone follow a Gutenberg–Richter relation, log<sub>10</sub>N(M) = a − bM, between M<sub>w</sub> 4.0 and M<sub>max</sub>.</p>
<p>Sawires et al. (2019) give the activity of each zone as ν, the number of earthquakes with M<sub>w</sub> ≥ 4.0 per year. The OpenQuake engine instead needs the a-value, log<sub>10</sub> of the number of events with M ≥ 0. Entering ν directly as a, as in some earlier implementations, changes the rates by orders of magnitude. The a-values used here are therefore computed so that the model reproduces ν exactly:</p>
<p class="eq">a = log<sub>10</sub>[ ν / (1 − 10<sup>−b(M<sub>max</sub> − 4)</sup>) ] + 4b &nbsp;&nbsp;&nbsp;&nbsp;(1)</p>
<p>The earthquakes are placed at the median focal depth (h<sub>50</sub>) and extend down to h<sub>90</sub> (Table 3).</p>
''')
H.append(box('Table 3 lists the published Gutenberg–Richter parameters of each zone and the a-value that OpenQuake needs to reproduce them.'))
H.append(table(t_saw, 'Recurrence parameters of the area zones (ν, b, M<sub>max</sub>, h<sub>50</sub>, h<sub>90</sub> from Sawires et al. 2019, Table 2) and the a-values used in this study.', 3,
               '* In the crustal models Sh-08 stops at M<sub>w</sub> 6.5; larger Makran earthquakes are represented by the subduction source (Section 3.3.5). IN-01 and IN-02 enter every branch of the logic tree.'))

H.append('''<h3>3.3.2 Smoothed seismicity</h3>
<p>Smoothed-seismicity models need no zone boundaries. Each recorded earthquake is "spread" over its surroundings with a kernel function, so that future earthquakes are expected where past ones occurred (Fig. 4). Two kernels are used:
<ul>
  <li><b>Fixed Gaussian kernel</b> (Frankel 1995): every event is spread over the same distance c.</li>
  <li><b>Adaptive kernel</b> (Helmstetter et al. 2007): the spreading distance of each event is the distance to its n-th nearest neighbour. Clustered seismicity stays sharp and isolated events are spread widely.</li>
</ul></p>
<p><b>Settings.</b>
<ul>
  <li><b>Input data:</b> the declustered shallow events with M<sub>w</sub> ≥ 5.0 since 1975, on a 0.2° grid.</li>
  <li><b>Parameter choice:</b> c and n were selected by forecasting the 2001–2010 events from the 1975–2000 events, which gave c = 75 km and n = 3. The test period of Section 3.4 was therefore not used for this choice.</li>
  <li><b>Recurrence per cell:</b> the b-value, M<sub>max</sub> and depth of each cell are those of the Sawires zone in which it lies.</li>
</ul></p>
''')
H.append(fig('Fig4_smoothed_seismicity.png', 4, 'Annual rate of M<sub>w</sub> ≥ 5.0 earthquakes per 0.2° cell in (a) the fixed-kernel background of model B and (b) the adaptive-kernel model C.'))

H.append('''<h3>3.3.3 Fault (line) sources</h3>
<p>Faults are modelled as planes with a known trace, dip and depth range.
<ul>
  <li><b>Selection.</b> Forty faults of the GEM Global Active Faults database (EMME traces and slip rates; Styron and Pagani 2020) lie within the study region and are long enough to produce M<sub>w</sub> ≥ 6.6. They are listed in Appendix A.</li>
  <li><b>Recurrence.</b> The yearly earthquake activity of each fault is calculated from its slip rate. The seismic moment released per year is Ṁ<sub>0</sub> = χ μ A s, where μ = 3×10<sup>10</sup> Pa, A is the fault area and s the slip rate. This moment is distributed over M<sub>w</sub> 6.5 to M<sub>max</sub>.</li>
  <li><b>Coupling.</b> Not all slip is released in earthquakes. The seismic coupling χ was therefore chosen so that the faults together reproduce the observed rate of M<sub>w</sub> ≥ 6.5 outside the Makran (9 events in 1900–2026), which gives χ = 0.58.</li>
</ul></p>
<p><b>UAE faults from Barakat et al. (2024).</b> Barakat et al. (2024) characterised the line faults of the region (Table 4). Their Dibba and Oman Range Frontal faults lie inside the UAE and are not in the GEM database. They are therefore added with Barakat's parameters (Table 5). The other faults of Table 4 lie in Iran, where the same structures are already represented by the GEM/EMME faults.</p>
''')
H.append(box('A fault source says "earthquakes happen on this fault, as often as its slip rate allows". Slip rates are measured geologically, so faults add information about large earthquakes that the short catalogue may have missed.'))
H.append(table(t_bar, 'Line-fault parameters of Barakat et al. (2024, Table 2) and their use in this study.', 4))
H.append(table(t_uaef, 'Parameters of the two UAE faults added from Barakat et al. (2024). Traces digitised from Barakat et al. (2024, Fig. 2c).', 5))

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
      <li><b>Recurrence:</b> from the GPS convergence rate (20 mm/yr west and 30 mm/yr east of 60.7°E) times a seismic coupling of 0.05, 0.15 or 0.30.</li>
      <li><b>Segmentation:</b> the interface either breaks in separate western and eastern segments (M<sub>max</sub> 8.3) or along its full length (M<sub>max</sub> 8.9).</li>
    </ul></li>
  <li><b>M2 – line fault</b> (as Barakat et al. 2024): a planar fault along the deformation front, 13 mm/yr, M<sub>max</sub> 8.55, with the same coupling values.</li>
  <li><b>M3 – area zone</b> (as Sawires et al. 2019): zone Sh-08 with its catalogue-based Gutenberg–Richter relation up to M<sub>w</sub> 8.1.</li>
</ul>
<p>M1 and M2 use the characteristic-earthquake distribution of Youngs and Coppersmith (1985). All three use the same subduction ground-motion models, so they differ only in how the source is described. Fig. 5 compares their magnitude–frequency distributions with the single observed large event.</p>
''')
H.append(table(t_mak, 'Makran alternatives: recurrence and weights. Return periods are for the whole interface (W and E listed separately for the segmented case).', 7))
H.append(fig('Fig7_makran_MFD.png', 5, 'Annual rate of Makran earthquakes above each magnitude for the alternative representations and coupling values, compared with the observed rate (one M<sub>w</sub> ≥ 6.5 event in 1900–2026; bar: 95 % Poisson interval).'))
H.append('''<h3>3.3.6 Intermediate-depth sources</h3>
<p>The intermediate-depth zones IN-01 (Zagros) and IN-02 (Makran) of Sawires et al. (2019) (Table 3) are included in every branch. They describe different earthquakes from the shallow sources, not an alternative to them, so they are not weighted against them.</p>
''')

H.append('''<h2>3.4 Logic-tree weights from the earthquake record</h2>
<h3>3.4.1 Crustal source models</h3>
<p>Each crustal model forecasts how many earthquakes should occur in each 0.2° cell. Two tests compare these forecasts with what actually happened:</p>
<ul>
  <li><b>T1 – forecast of the recent past.</b> The models are built with data up to 2010 only and must forecast the 2011–2026 earthquakes with M<sub>w</sub> ≥ 5.0 (108 events).</li>
  <li><b>T2 – large earthquakes.</b> The models must explain where and how often the 41 earthquakes with M<sub>w</sub> ≥ 6.0 of 1920–2026 occurred. These large events are independent of the smoothing data.</li>
</ul>
<p>The score of each test is the Poisson log-likelihood L: the probability that the model gives to the observed earthquakes. The higher it is, the better. The scores are converted into weights through the information gain per earthquake relative to model A (Kagan and Knopoff 1987; Marzocchi et al. 2012):</p>
<p class="eq">IG<sub>k</sub> = (L<sub>k</sub><sup>T1</sup> − L<sub>A</sub><sup>T1</sup>)/N<sub>T1</sub> + (L<sub>k</sub><sup>T2</sup> − L<sub>A</sub><sup>T2</sup>)/N<sub>T2</sub>; &nbsp;&nbsp; w<sub>k</sub> = exp(IG<sub>k</sub>) / Σ<sub>j</sub> exp(IG<sub>j</sub>) &nbsp;&nbsp;&nbsp;&nbsp;(2)</p>
''')
H.append(box('Each model is asked to "predict" earthquakes it has not seen. The model that predicts them better gets a larger weight. Because the gain is averaged per earthquake, no model is given all the weight on limited data.'))
H.append(table(t_test, 'Results of the statistical tests and resulting weights of the crustal models.', 8))
H.append(fig('Fig6_model_tests.png', 6, '(a) Observed and forecast numbers of earthquakes in tests T1 and T2; (b) information gain per earthquake relative to model A; (c) resulting weights compared with equal weights.'))
H.append('''<h3>3.4.2 Makran representations</h3>
<p>The three Makran representations start with equal prior weights. Within M1, the segmentation priors are 0.6/0.4 (segmented/full) and the coupling priors are 0.3/0.4/0.3. Each branch's weight is then multiplied by the Poisson probability of the observed number of M<sub>w</sub> ≥ 6.5 interface earthquakes since 1900, counted separately west and east of 60.7°E. Branches below 0.1 % are removed (Table 7).</p>
<p>Only one such earthquake (1945) is on record, so these weights are indicative. Their effect on the hazard is checked explicitly in Section 3.7.</p>
''')

H.append('''<h2>3.5 Ground-motion models</h2>
<p>Ground-motion prediction equations (GMPEs) estimate the shaking at a site for a given earthquake. A different set is used for each type of earthquake (Table 9):
<ul>
  <li><b>Crustal earthquakes:</b> three models.
    <ul>
      <li>Zafarani et al. (2018), derived from Iranian records.</li>
      <li>Abrahamson et al. (2014), a global NGA-West2 model.</li>
      <li>Kotha et al. (2020), with three branches for the decay of shaking over long distances. This decay matters for the UAE, which lies 100–300 km from the main Iranian sources.</li>
    </ul></li>
  <li><b>Makran interface and intraslab earthquakes:</b> the recent NGA-Sub models, developed specifically for subduction zones. Earlier UAE studies used older or crustal models for these earthquakes.</li>
</ul></p>
''')
H.append(table(t_gmpe, 'Ground-motion logic tree.', 9))

H.append('''<h2>3.6 Logic tree and hazard calculation</h2>
<p>Fig. 7 shows the complete logic tree. Every path through it is one complete hazard model; there are 2,160 paths in total. All paths are calculated with the OpenQuake engine (Pagani et al. 2014) using the settings of Table 10. Hazard is computed:
<ul>
  <li>on a 2,810-site grid over the UAE, using the site conditions (V<sub>S30</sub>) of the GEM 2026 site model, for hazard maps;</li>
  <li>for eight cities on rock: Abu Dhabi, Dubai, Sharjah, Ajman, Umm Al Quwain, Ras Al Khaimah, Fujairah and Al Ain. For these the hazard curve of every path is stored for the analyses below.</li>
</ul></p>
<p>All calculations were checked to include every source group of the logic tree. In OpenQuake 3.26.2, jobs with many sites otherwise follow a calculation path that omitted three of the 14 source groups of this model. The UAE grid was therefore computed in ten blocks of 281 sites with the complete path. Grid values at the city locations reproduce the city calculation to within 1 %.</p>
''')
H.append(fig('Fig5_logic_tree.png', 7, 'Logic tree of the study. Weights of the crustal models come from the tests of Section 3.4.1; weights of the Makran representations from the likelihood of the observed large earthquakes (Section 3.4.2).'))
H.append(table(t_calc, 'Hazard calculation settings.', 10))

H.append('''<h2>3.7 How much do the weights matter?</h2>
<p>The weights do not change the hazard of each path; they only decide how the paths are averaged. Different weightings can therefore be compared from the same calculation, without re-running the model. Three analyses are planned:</p>
<ol>
  <li><b>Weighting scenarios.</b> The same paths are averaged with the weights implied by earlier studies (Table 11). The differences then come from the weighting alone, not from different catalogues, software or ground-motion models.</li>
  <li><b>Ensemble of weights.</b> 5,000 random weight sets are drawn around the tested weights (Dirichlet distribution; Marzocchi et al. 2015). The 5–95 % range of the resulting hazard shows how robust the result is.</li>
  <li><b>Sensitivity (tornado) analysis.</b> Each choice (crustal model, Makran representation, ground-motion model) is varied on its own to rank which decision affects the hazard most.</li>
</ol>
''')
H.append(table(t_scen, 'Weighting scenarios applied to the same logic-tree paths.', 11))

H.append('''<h2>3.8 Risk-targeted design ground motions</h2>
<p>Design codes traditionally use the ground motion with a fixed return period (e.g. 2475 years). Two sites with the same 2475-year value can, however, have different probabilities of building collapse, because their hazard curves have different slopes. ASCE 7-16, which the Dubai Building Code follows for seismic loads, therefore uses risk-targeted ground motions (Luco et al. 2007). These are the ground motions that give every site the same collapse probability of 1 % in 50 years:</p>
<p class="eq">P<sub>c</sub>(50 yr) = 1 − exp[ −50 ∫ Φ( ln(x/θ) / β ) |dλ(x)/dx| dx ] = 1 % &nbsp;&nbsp;&nbsp;&nbsp;(3)</p>
<p>In Eq. (3):
<ul>
  <li>λ(x) is the yearly rate at which ground motion x is exceeded (the hazard curve);</li>
  <li>Φ(·) is a generic building fragility with dispersion β = 0.6;</li>
  <li>θ is set so that the collapse probability at the design motion is 10 %.</li>
</ul>
The risk-targeted motions (RTGM) are multiplied by the maximum-direction factors of ASCE 7-16 (1.1 at short periods, 1.3 at 1 s) to give the risk-targeted maximum considered earthquake (MCE<sub>R</sub>) and the design parameters S<sub>S</sub>, S<sub>1</sub>, S<sub>DS</sub> and S<sub>D1</sub> for the eight cities.</p>
''')
H.append(box('Instead of "the shaking expected once in 2475 years", the design value becomes "the shaking that gives a standard building a 1 % chance of collapse in 50 years". This is the basis of the current US code and of the Dubai Building Code.'))

H.append('''<h2>3.9 Expected contribution</h2>
<p>The study is designed to answer three questions that earlier UAE assessments, each relying on a single weighting judgement, could not:</p>
<ol>
  <li>Which of the published ways of describing the earthquake sources agrees best with the observed earthquakes?</li>
  <li>How much of the disagreement between published UAE hazard values comes from the choice of source description and its weight?</li>
  <li>Which design ground motions follow when hazard is expressed as a uniform collapse risk rather than a uniform return period?</li>
</ol>
''')

from make_results_section import results_html
_res, _F, _T = results_html(os.path.join(WORK, 'model', 'results_design_values'),
                            os.path.join(WORK, 'model', 'postprocess_results'), 8, 12)
H.append(_res)

REFS = '''Abrahamson NA, Gülerce Z (2020) Regionalized ground-motion models for subduction earthquakes based on the NGA-SUB database. PEER Report 2020/25.
Abdalla JA, Al-Homoud AS (2004) Seismic hazard assessment of United Arab Emirates and its surroundings. Journal of Earthquake Engineering 8(6):817–837.
Abrahamson NA, Silva WJ, Kamai R (2014) Summary of the ASK14 ground motion relation for active crustal regions. Earthquake Spectra 30(3):1025–1055.
Aldama-Bustos G, Bommer JJ, Fenton CH, Stafford PJ (2009) Probabilistic seismic hazard analysis for rock sites in the cities of Abu Dhabi, Dubai and Ra's Al Khaymah, United Arab Emirates. Georisk 3(1):1–29.
ASCE (2017) Minimum design loads and associated criteria for buildings and other structures, ASCE/SEI 7-16. American Society of Civil Engineers, Reston.
Barakat SA, Arab MG, Awad RA, Husein Malkawi DA, Metawa A, Omar M (2024) Probabilistic seismic hazard assessment for the United Arab Emirates using integrated seismic source model. Journal of Asian Earth Sciences: X 11:100173.
Danciu L, Nandan S, Reyes C, et al. (2021) The 2020 update of the European Seismic Hazard Model: model overview. EFEHR Technical Report 001.
Frankel A (1995) Mapping seismic hazard in the central and eastern United States. Seismological Research Letters 66(4):8–21.
Farajpour Z, Pezeshk S, Zare M (2019) A new empirical ground-motion model for Iran. Bulletin of the Seismological Society of America 109(2):732–744.
Gardner JK, Knopoff L (1974) Is the sequence of earthquakes in Southern California, with aftershocks removed, Poissonian? Bulletin of the Seismological Society of America 64(5):1363–1367.
Gerstenberger MC, Bora S, Bradley BA, et al. (2024) The 2022 New Zealand National Seismic Hazard Model: process, overview, and results. Bulletin of the Seismological Society of America 114(1):7–36.
Helmstetter A, Kagan YY, Jackson DD (2007) High-resolution time-independent grid-based forecast for M ≥ 5 earthquakes in California. Seismological Research Letters 78(1):78–86.
Kagan YY, Knopoff L (1987) Statistical short-term earthquake prediction. Science 236:1563–1567.
Kotha SR, Weatherill G, Bindi D, Cotton F (2020) A regionally-adaptable ground-motion model for shallow crustal earthquakes in Europe. Bulletin of Earthquake Engineering 18:4091–4125.
Kuehn N, Bozorgnia Y, Campbell KW, Gregor N (2020) Partially non-ergodic ground-motion model for subduction regions using the NGA-Subduction database. PEER Report 2020/04.
Luco N, Ellingwood BR, Hamburger RO, Hooper JD, Kimball JK, Kircher CA (2007) Risk-targeted versus current seismic design maps for the conterminous United States. SEAOC 2007 Convention Proceedings.
Marzocchi W, Zechar JD, Jordan TH (2012) Bayesian forecast evaluation and ensemble earthquake forecasting. Bulletin of the Seismological Society of America 102(6):2574–2584.
Marzocchi W, Taroni M, Selva J (2015) Accounting for epistemic uncertainty in PSHA: logic tree and ensemble modeling. Bulletin of the Seismological Society of America 105(4):2151–2159.
Meletti C, Marzocchi W, D'Amico V, et al. (2021) The new Italian seismic hazard model (MPS19). Annals of Geophysics 64(1):SE112.
Pagani M, Monelli D, Weatherill G, et al. (2014) OpenQuake engine: an open hazard (and risk) software for the Global Earthquake Model. Seismological Research Letters 85(3):692–702.
Parker GA, Stewart JP, Boore DM, Atkinson GM, Hassani B (2020) NGA-Subduction global ground-motion models with regional adjustment factors. PEER Report 2020/03.
Sawires R, Peláez JA, AlHamaydeh M, Henares J (2019) A state-of-the-art seismic source model for the United Arab Emirates. Journal of Asian Earth Sciences 186:104063.
Sawires R, Peláez JA, Hamdache M (2020) Probabilistic seismic hazard assessment for United Arab Emirates, Qatar and Bahrain. Applied Sciences 10(21):7901.
Schorlemmer D, Gerstenberger MC, Wiemer S, Jackson DD, Rhoades DA (2007) Earthquake likelihood model testing. Seismological Research Letters 78(1):17–29.
Scordilis EM (2006) Empirical global relations converting M<sub>S</sub> and m<sub>b</sub> to moment magnitude. Journal of Seismology 10:225–236.
Shahvar MP, Zare M, Castellaro S (2013) A unified seismic catalog for the Iranian plateau (1900–2011). Seismological Research Letters 84(2):233–249.
Sigbjornsson R, Elnashai AS (2006) Hazard assessment of Dubai, United Arab Emirates, for close and distant earthquakes. Journal of Earthquake Engineering 10(5):749–773.
Stepp JC (1971) An investigation of earthquake risk in the Puget Sound area by the use of the type I distribution of largest extremes. PhD thesis, Pennsylvania State University.
Styron R, Pagani M (2020) The GEM Global Active Faults Database. Earthquake Spectra 36(1_suppl):160–180.
Vernant P, Nilforoushan F, Hatzfeld D, et al. (2004) Present-day crustal deformation and plate kinematics in the Middle East constrained by GPS measurements in Iran and northern Oman. Geophysical Journal International 157(1):381–398.
Wells DL, Coppersmith KJ (1994) New empirical relationships among magnitude, rupture length, rupture width, rupture area, and surface displacement. Bulletin of the Seismological Society of America 84(4):974–1002.
Youngs RR, Coppersmith KJ (1985) Implications of fault slip rates and earthquake recurrence models to probabilistic seismic hazard estimates. Bulletin of the Seismological Society of America 75(4):939–964.
Zafarani H, Luzi L, Lanzano G, Soghrat MR (2018) Empirical equations for the prediction of PGA and pseudo spectral accelerations using Iranian strong-motion data. Journal of Seismology 22:263–285.
Zechar JD, Gerstenberger MC, Rhoades DA (2010) Likelihood-based tests for evaluating space–rate–magnitude earthquake forecasts. Bulletin of the Seismological Society of America 100(3):1184–1195.
Zhao JX, Zhang J, Asano A, et al. (2006) Attenuation relations of strong ground motion in Japan using site classification based on predominant period. Bulletin of the Seismological Society of America 96(3):898–913.'''
H.append('<div class="refs"><h2>References</h2>' + ''.join(
    '<p>%s</p>' % r for r in REFS.split('\n')) + '</div>')
H.append('<h2>Appendix A. GEM/EMME faults used in models B and D</h2>')
H.append(table(t_app, 'Parameters of the 40 GEM/EMME faults (truncated Gutenberg–Richter, M<sub>w</sub> 6.5–M<sub>max</sub>, seismic coupling 0.58).', 'A1'))
H.append('</body></html>')
from make_front_back import front, back
_doc = ''.join(H)
_doc = _doc.replace('<h1>3. Data and Methodology</h1>', front(WORK) + '<h1>3. Data and Methodology</h1>', 1)
_doc = _doc.replace('<div class="refs">', back(WORK) + '<div class="refs">', 1)
open(os.path.join(OUT, 'Methodology_UAE_PSHA_2026.html'), 'w', encoding='utf8').write(_doc)
print('written')
