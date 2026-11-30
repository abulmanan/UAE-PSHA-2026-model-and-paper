"""
Appendix B of the manuscript (supporting tables for the test, the source
parameters, the ground-motion models and the design values) and the numbers
quoted from it in the main text.

    html, n = appendix_b(work_dir, table)
"""
import os

import pandas as pd

CITY = {'AbuDhabi': 'Abu Dhabi', 'AlAin': 'Al Ain', 'Dubai': 'Dubai', 'Sharjah': 'Sharjah',
        'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain', 'RasAlKhaimah': 'Ras Al Khaimah',
        'Fujairah': 'Fujairah'}
ORDER = ['AbuDhabi', 'Dubai', 'Sharjah', 'Ajman', 'UmmAlQuwain', 'RasAlKhaimah', 'Fujairah', 'AlAin']
GMPE_NAME = {'ZafaraniEtAl2018': 'Zafarani et al. (2018)', 'AbrahamsonEtAl2014': 'Abrahamson et al. (2014)',
             '[KothaEtAl2020ESHM20] c3_epsilon = -1.2816': 'Kotha et al. (2020), c<sub>3</sub> − 1.28τ<sub>c3</sub>',
             '[KothaEtAl2020ESHM20] c3_epsilon = 0.0': 'Kotha et al. (2020), c<sub>3</sub>',
             '[KothaEtAl2020ESHM20] c3_epsilon = 1.2816': 'Kotha et al. (2020), c<sub>3</sub> + 1.28τ<sub>c3</sub>',
             'ParkerEtAl2020SInter': 'Parker et al. (2020)', 'KuehnEtAl2020SInter': 'Kuehn et al. (2020)',
             'AbrahamsonGulerce2020SInter': 'Abrahamson and Gülerce (2020)', 'ZhaoEtAl2006SSlab': 'Zhao et al. (2006)',
             'ParkerEtAl2020SSlab': 'Parker et al. (2020)', 'KuehnEtAl2020SSlab': 'Kuehn et al. (2020)',
             'AbrahamsonGulerce2020SSlab': 'Abrahamson and Gülerce (2020)'}
pc = lambda r: ('%+.0f' % (100 * (r - 1))).replace('-', '−') if abs(r - 1) >= 0.005 else '0'


def appendix_b(work, table):
    R = os.path.join(work, 'results')
    S = os.path.join(work, 'scripts')
    rd = lambda f, **k: pd.read_csv(os.path.join(R, f), **k)
    n, H = {}, ['<h1>Appendix B. Supporting Analyses</h1>']

    # ---------------------------------------------------------------- B1 weights
    wv = rd('test_weight_variants.csv', index_col=0)
    t = wv.reset_index().rename(columns={'index': 'Weighting rule'})
    for c in 'ABCD':
        t[c] = t[c].map('%.3f'.__mod__)
    H.append(table(t, 'Weights of the crustal models A–D under alternative weighting rules (test of Section 3.4.1).', 'B1',
                   'Tempered: information gain per earthquake, Eq. (2). Untempered: likelihood ratio exp(L<sub>k</sub> − L<sub>A</sub>). '
                   'Rate-normalised: forecasts scaled to the observed number of events before the likelihood is computed, so that '
                   'only the location and magnitude of the events are scored. Alternative priors are combined with the tempered likelihood.'))
    n['w_untempered_C'] = wv.loc['Untempered likelihood ratio, equal priors', 'C']
    n['w_untempered'] = wv.loc['Untempered likelihood ratio, equal priors'].to_dict()
    rn = wv.loc['Rate-normalised (location and magnitude only), tempered']
    n['w_ratenorm'] = (rn.min(), rn.max())

    # ---------------------------------------------------------------- B2 provenance
    prov = pd.DataFrame([
        ['Zone geometry, activity rate, b-value, M<sub>max</sub>, depths (A, D; M3; IN-01, IN-02)', 'Sawires et al. (2019)', 'Catalogue to 2019', 'Yes (2011–2019)', 'Hazard model only; not used in the test'],
        ['Zone activity rates in the test (A, D)', 'This study, Eq. (1)', 'Catalogue before 2011', 'No', 'Learnt'],
        ['Smoothed seismicity (B, C)', 'This study', 'M<sub>w</sub> ≥ 5.0, 1975–2010 (test)', 'No', 'Learnt'],
        ['Kernel parameters c, n', 'This study', '1975–2000 → 2001–2010', 'No', 'Learnt'],
        ['Completeness table', 'Sawires et al. (2019), checked in this study', 'Whole catalogue to 2019', 'Yes (estimated from the whole catalogue)', 'Not re-estimated'],
        ['Declustering', 'Gardner and Knopoff (1974) window', 'Whole catalogue', 'Indirectly (aftershock removal)', 'Fixed method'],
        ['Fault traces, dip, depths, slip rates (GEM/EMME)', 'Styron and Pagani (2020)', 'Geological and geodetic studies compiled for the EMME project and the GEM database (published 2020)', 'Possibly (compilation after 2010)', 'Not re-estimated'],
        ['Fault M<sub>max</sub>', 'Wells and Coppersmith (1994), from fault area', 'Geometry', 'No (no catalogue input)', 'Derived'],
        ['Fault coupling χ (B, D)', 'This study', 'M<sub>w</sub> ≥ 6.5, 1900–2010 (test)', 'No', 'Learnt'],
        ['Dibba and Oman Range Frontal faults', 'Barakat et al. (2024)', 'Published 2024', 'Possibly', 'Not re-estimated'],
        ['Makran convergence, geometry', 'Vernant et al. (2004); EMME14/GEM', 'GPS and slab model', 'No (not seismicity-based)', 'Fixed']],
        columns=['Parameter (models)', 'Source', 'Data and period', 'Could post-2010 events have influenced it?', 'Role in the test'])
    H.append(table(prov, 'Data provenance of the model parameters with respect to the test period 2011.0–2019.36.', 'B2',
                   'Only the rows marked "Learnt" are estimated from the training catalogue; the others are common to the models that use them and were not adjusted to the test events.'))

    # ---------------------------------------------------------------- B3 coupling events
    ce = rd('coupling_events.csv')
    t = pd.DataFrame({'Date': ['%d-%02d-%02d' % (r.year, r.month, r.day) for r in ce.itertuples()],
                      'Longitude (°E)': ce.longitude.map('%.2f'.__mod__), 'Latitude (°N)': ce.latitude.map('%.2f'.__mod__),
                      'Depth (km)': ce.depth.map('%.0f'.__mod__), 'M<sub>w</sub>': ce.mw.map('%.1f'.__mod__),
                      'Zone': ce.zone})
    n['n_cpl'] = len(ce)
    import json
    c_fin = json.load(open(os.path.join(S, 'weights.json')))['coupling']
    c_tr = pd.read_csv(os.path.join(S, 'model_test_results.csv')).coupling_train.iloc[0]
    t0, t_tr, t_fin = 1920., 2011.0, 2019.36
    full = len(ce) / (t_fin - t0) / c_fin
    H.append(table(t, 'The earthquakes of M<sub>w</sub> ≥ 6.5 outside the Makran (1920–2019) that calibrate the fault coupling χ.', 'B3',
                   'All %d events precede the test period. χ = observed rate / rate of the 40 GEM/EMME faults at full coupling: '
                   '%d/%.1f yr ÷ %.3f yr<sup>−1</sup> = %.3f (test, to 2010) and %d/%.1f yr ÷ %.3f yr<sup>−1</sup> = %.3f (hazard model, to 2019.36).'
                   % (len(ce), len(ce), t_tr - t0, full, c_tr, len(ce), t_fin - t0, full, c_fin)))

    # ---------------------------------------------------------------- B4 Makran likelihood
    ml = rd('makran_likelihood.csv', index_col=0)
    lab = {'seg': 'M1 segmented', 'full': 'M1 full margin', 'line': 'M2 line fault'}
    t = pd.DataFrame({'Branch': [('M3 area zone' if k == 'area' else '%s, χ = %s' % (lab[k.split('_')[0]], {'c005': '0.05', 'c015': '0.15', 'c030': '0.30'}[k.split('_')[1]])) for k in ml.index],
                      'Prior': ml.prior.map('%.3f'.__mod__),
                      'Expected W / E, 1920–2019': ['%.2f / %.2f' % (a, b) for a, b in zip(ml.expected_W, ml.expected_E)],
                      'ln L': ml.lnL.map(lambda v: ('%.2f' % v).replace('-', '−')),
                      'Relative likelihood': ml.likelihood_rel.map('%.3f'.__mod__),
                      'Posterior weight': ml.posterior.map('%.3f'.__mod__)})
    H.append(table(t, 'Poisson likelihood of the Makran branches: expected number of interface earthquakes of M<sub>w</sub> ≥ 6.5 west and east of 60.7°E in 1920–2019 (observed: 0 west, 1 east, the 1945 M<sub>w</sub> 8.1 event).', 'B4',
                   'ln L = −λ<sub>W</sub> − λ<sub>E</sub> + n<sub>E</sub> ln λ<sub>E</sub> + n<sub>W</sub> ln λ<sub>W</sub> (constant terms omitted). The area zone carries its rate east of 60.7°E only. Posterior ∝ prior × likelihood; branches below 0.1 % are removed.'))

    # ---------------------------------------------------------------- B5 distance limits
    sh = rd('deagg_distance_shares.csv')
    cut = rd('gmpe_distance_cut.csv')
    s = sh[sh.return_period == 2475].set_index(['city', 'imt'])
    c = cut[cut.return_period == 2475].set_index(['city', 'imt'])
    rows = []
    for k in ORDER:
        rows.append([CITY[k]] + ['%.0f' % (100 * s.loc[(k, i), 'share_R_gt_200']) for i in ('PGA', 'SA(1.0)', 'SA(2.0)')]
                    + ['%.0f' % (100 * s.loc[(k, i), 'share_R_gt_300']) for i in ('SA(2.0)',)]
                    + [pc(c.loc[(k, i), 'ratio_zafarani_cut200']) for i in ('PGA', 'SA(1.0)', 'SA(3.0)')])
    t = pd.DataFrame(rows, columns=['City', 'R > 200 km: PGA (%)', 'R > 200 km: SA(1.0 s) (%)', 'R > 200 km: SA(2.0 s) (%)',
                                    'R > 300 km: SA(2.0 s) (%)', 'Zafarani cut at 200 km: PGA (%)',
                                    'Zafarani cut at 200 km: SA(1.0 s) (%)', 'Zafarani cut at 200 km: SA(3.0 s) (%)'])
    H.append(table(t, 'Distance range of the controlling earthquakes and the ground-motion models (2475-year mean hazard): share of the hazard from sources beyond 200 km (limit of Zafarani et al., 2018) and 300 km, and the change of the hazard when the Zafarani et al. (2018) branches ignore crustal sources beyond 200 km.', 'B5',
                   'Shares from the M–R–ε deaggregation (all branches). Crustal and intraslab sources are integrated to 300 km (the limit of ASK14 and of the NGA-Sub slab models) and interface sources to 500 km (the limit of Abrahamson and Gülerce, 2020), so beyond 300 km only the Makran interface contributes. The cut is a bound: it removes the distant contribution of the Zafarani et al. (2018) branches entirely rather than correcting it.'))
    zc = c['ratio_zafarani_cut200']
    oth = [k for k in ORDER if k != 'AbuDhabi']
    n['zcut_ad'] = (zc.loc[('AbuDhabi', 'PGA')], zc.loc[('AbuDhabi', 'SA(0.2)')], min(zc.loc[('AbuDhabi', i)] for i in ('SA(1.0)', 'SA(2.0)', 'SA(3.0)')))
    n['zcut_oth_short'] = min(zc.loc[(k, i)] for k in oth for i in ('PGA', 'SA(0.2)'))
    n['zcut_oth_long'] = min(zc.loc[(k, i)] for k in oth for i in ('SA(1.0)', 'SA(2.0)', 'SA(3.0)'))
    n['r200_ad'] = s.loc[('AbuDhabi', 'PGA'), 'share_R_gt_200']
    n['r200_oth'] = max(s.loc[(k, 'PGA'), 'share_R_gt_200'] for k in oth)
    n['mlt6'] = (s.xs('PGA', level=1).share_M_lt_6.min(), s.xs('PGA', level=1).share_M_lt_6.max())

    # ---------------------------------------------------------------- B6 sensitivities
    rr = rd('recent_rate_sensitivity.csv').set_index(['city', 'imt'])
    tr = rd('trace_shift.csv')
    tr = tr[tr.return_period == 2475].set_index(['case', 'city', 'imt']).ratio
    rows = []
    for k in ORDER:
        rows.append([CITY[k]] + [pc(rr.loc[(k, i), 'ratio']) for i in ('PGA', 'SA(1.0)')]
                    + ['%s / %s' % (pc(tr.loc[('trace_ne', k, i)]), pc(tr.loc[('trace_sw', k, i)])) for i in ('PGA', 'SA(1.0)')])
    t = pd.DataFrame(rows, columns=['City', 'Recent M<sub>w</sub> 5–6 rate: PGA (%)', 'Recent M<sub>w</sub> 5–6 rate: SA(1.0 s) (%)',
                                    'UAE fault traces 5 km NE / SW: PGA (%)', 'UAE fault traces 5 km NE / SW: SA(1.0 s) (%)'])
    f = rr.rate_factor_M5_6.iloc[0]
    H.append(table(t, 'Further sensitivities of the 2475-year mean hazard: (i) the rate of M<sub>w</sub> 5–6 earthquakes of the test period instead of the long-term rate; (ii) the traces of the Dibba and Oman Range Frontal faults shifted 5 km perpendicular to their strike.', 'B6',
                   '(i) The 2011–2019 rate of M<sub>w</sub> 5.0–6.0 events is %.2f times the 1975–2019 rate; the contribution of M<sub>w</sub> &lt; 6 (from the deaggregation) is scaled by this factor. (ii) Separate OpenQuake runs.' % f))
    n['rate_f'] = f
    n['rate_short'] = (min(rr.xs(i, level=1).ratio.min() for i in ('PGA', 'SA(0.2)')), max(rr.xs(i, level=1).ratio.max() for i in ('PGA', 'SA(0.2)')))
    n['rate_1s'] = (rr.xs('SA(1.0)', level=1).ratio.min(), rr.xs('SA(1.0)', level=1).ratio.max())
    n['trace'] = (tr.min(), tr.max())
    n['trace_city'] = tr.groupby(level=1).apply(lambda x: (x - 1).abs().max()).idxmax()

    # ---------------------------------------------------------------- B7 RTGM beta
    rb = rd('rtgm_beta_sensitivity.csv')
    t = rb.groupby(['beta', 'imt']).agg(cr_min=('C_R', 'min'), cr_max=('C_R', 'max'),
                                         r_min=('ratio_to_beta06', 'min'), r_max=('ratio_to_beta06', 'max')).reset_index()
    t = pd.DataFrame({'β': t.beta.map('%.1f'.__mod__), 'Period': t.imt.str.replace('SA(', 'SA(', regex=False),
                      'C<sub>R</sub> = RTGM/UHGM': ['%.2f–%.2f' % (a, b) for a, b in zip(t.cr_min, t.cr_max)],
                      'RTGM / RTGM(β = 0.6)': ['%.3f–%.3f' % (a, b) for a, b in zip(t.r_min, t.r_max)]})
    H.append(table(t, 'Sensitivity of the risk-targeted ground motion to the dispersion β of the generic collapse fragility (range over the eight cities).', 'B7'))
    b57 = rb[rb.beta.isin([0.5, 0.7])].ratio_to_beta06
    n['beta57'] = (b57.min(), b57.max())

    # ---------------------------------------------------------------- B8 worked ASCE example
    r4 = pd.read_csv(os.path.join(work, 'model', 'results_design_values', 'R4_site_classes_SDS_SD1_SDC.csv'))
    d = r4[(r4.City == 'Dubai') & r4.Site_class.isin(['B', 'C', 'D'])]
    rows = []
    for r in d.itertuples():
        rows.append([r.Site_class, '%.3f' % r.S_S, '%.3f' % r.S_1, '%.2f' % r.F_a, '%.2f' % r.F_v,
                     '%.2f × %.3f = %.3f' % (r.F_a, r.S_S, r.S_MS), '%.2f × %.3f = %.3f' % (r.F_v, r.S_1, r.S_M1),
                     '⅔ × %.3f = %.3f' % (r.S_MS, r.S_DS), '⅔ × %.3f = %.3f' % (r.S_M1, r.S_D1),
                     r.SDC_RiskCat_I_II_III, r.SDC_RiskCat_IV])
    t = pd.DataFrame(rows, columns=['Site class', 'S<sub>S</sub> (g)', 'S<sub>1</sub> (g)', 'F<sub>a</sub>', 'F<sub>v</sub>',
                                    'S<sub>MS</sub> = F<sub>a</sub>S<sub>S</sub>', 'S<sub>M1</sub> = F<sub>v</sub>S<sub>1</sub>',
                                    'S<sub>DS</sub>', 'S<sub>D1</sub>', 'SDC (RC I–III)', 'SDC (RC IV)'])
    H.append(table(t, 'Worked example of the ASCE 7-16 design parameters for Dubai on Site Classes B, C and D.', 'B8',
                   'F<sub>a</sub> and F<sub>v</sub> from ASCE 7-16 Tables 11.4-1 and 11.4-2 (unchanged by Supplement 1), linear interpolation between the tabulated S<sub>S</sub> and S<sub>1</sub>. '
                   'The SDC is the more severe of the categories from S<sub>DS</sub> (Table 11.6-1: A &lt; 0.167 g ≤ B &lt; 0.33 g ≤ C &lt; 0.50 g ≤ D) and from S<sub>D1</sub> '
                   '(Table 11.6-2: A &lt; 0.067 g ≤ B &lt; 0.133 g ≤ C &lt; 0.20 g ≤ D), with the Risk Category IV column of each table for RC IV. '
                   'The interpolation for all cities and site classes is in supplementary file R4.'))

    # ---------------------------------------------------------------- B9 long periods
    gw = rd('gmpe_weights_main_lp.csv')
    gw = gw.fillna('—')
    t = pd.DataFrame({'Tectonic region': gw.trt.where(gw.trt != gw.trt.shift(), ''),
                      'Model': gw.gmpe.map(GMPE_NAME),
                      'Main tree (PGA–4 s)': gw['main'], 'Long-period tree (3–8 s)': gw['long period']})
    H.append(table(t, 'Ground-motion weights of the main and the long-period logic trees.', 'B9',
                   'In the long-period tree the weights of the two models not defined beyond 4 s (Zafarani et al., 2018; Zhao et al., 2006) are redistributed in proportion to the remaining weights of the same tectonic region.'))
    mk = rd('makran_longperiod.csv') if os.path.exists(os.path.join(R, 'makran_longperiod.csv')) else None
    if mk is not None:
        m = mk[(mk.return_period == 2475)]
        rows = []
        for (tree, imt), g in m[m.grouping == 'branch'].groupby(['tree', 'imt'], sort=False):
            rep = m[(m.grouping == 'representation') & (m.tree == tree) & (m.imt == imt)]
            rows.append([tree.capitalize(), imt, '%.2f–%.2f' % (rep.factor.min(), rep.factor.max()),
                         '%.2f–%.2f' % (g.factor.min(), g.factor.max()),
                         CITY[g.set_index('city').factor.idxmax()]])
        t = pd.DataFrame(rows, columns=['Logic tree', 'Period', 'Factor between the three representations',
                                        'Factor between the nine Makran branches', 'Largest at'])
        H.append(table(t, 'Effect of the Makran representation on the 2475-year long-period hazard: ratio of the highest to the lowest conditional mean hazard (range over the eight cities).', 'B10'))
        br = m[m.grouping == 'branch']
        n['mak_lp'] = (br.factor.min(), br.factor.max())
        n['mak_lp_rep'] = (m[m.grouping == 'representation'].factor.min(), m[m.grouping == 'representation'].factor.max())
    return ''.join(H), n
