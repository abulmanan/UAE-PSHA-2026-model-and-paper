"""
The tables of the manuscript that depend on the model, as lists of cell
values taken from the result tables of a model folder. Used by
build_manuscript.py; with the folder of the submitted model (model_v2) the
values are those of the submitted manuscript (python manuscript_tables.py
<docx> <model folder> lists every cell that differs).
"""
import math
import os

import pandas as pd

ORDER = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah']
PP = dict(zip(['AbuDhabi', 'AlAin', 'Dubai', 'Sharjah', 'Ajman', 'UmmAlQuwain', 'RasAlKhaimah', 'Fujairah'], ORDER))
KEY = {v: k for k, v in PP.items()}


def up3(v):
    """three decimals, halves rounded up (0.2405 -> 0.241)"""
    return '%.3f' % (math.floor(v * 1000 + 0.5 + 1e-9) / 1000)


def rng(v, f='%.2f'):
    return (f + '–' + f) % (min(v), max(v))


def tables(V):
    """caption start -> (first row, first column, rows of cell values)"""
    res, ppd, ex, sc = (os.path.join(V, 'model', 'results_design_values'), os.path.join(V, 'model', 'postprocess_results'),
                        os.path.join(V, 'results'), os.path.join(V, 'scripts'))
    rd = lambda d, f, **k: pd.read_csv(os.path.join(d, f), **k)
    T = {}
    # ---- Table 7 Makran alternatives
    ma, mw = rd(sc, 'makran_alternatives.csv'), rd(sc, 'makran_weights.csv', index_col=0).weight
    rows = []
    for r in ma.itertuples():
        kind = r.model.replace('3d_', '')
        name = {'seg': 'M1 3-D, segmented', 'full': 'M1 3-D, full margin', 'line': 'M2 line fault', 'area': 'M3 area zone'}[kind]
        wk = 'area' if kind == 'area' else '%s_%s' % (kind, r.coupling)
        wgt = '(with W)' if (kind == 'seg' and r.segment == 'E') else up3(mw[wk])
        rows.append([name, r.segment, '' if kind == 'area' else '%g' % r.coupling_val, '%g' % r.Mmax,
                     '%d' % r._9, '%d' % r.RP_M8plus_yr, wgt])
    T['Table 7 '] = (1, 0, rows)
    # ---- Table 8 test
    mt, tc = rd(sc, 'model_test_results.csv'), rd(ex, 'test_consistency.csv').set_index('model')
    fn = os.path.join(ex, 'test_consistency_fixedN.csv')
    fx = pd.read_csv(fn).set_index('model') if os.path.exists(fn) else tc
    p = lambda v: '< 0.001' if v < 0.001 else '%.3f' % v
    rows = []
    for r in mt.itertuples():
        c = tc.loc[r.model]
        rows.append([r.model, '%d / %.1f (%s)' % (r.N_obs, r.N_fc, p(c.N_delta1)),
                     '%d / %.1f (%.2f)' % (r.N_obs_M6, r.N_fc_M6, min(c.N6_delta1, c.N6_delta2)),
                     '%.2f' % fx.cL_gamma[r.model], '%.2f' % fx.S_zeta[r.model], '%.2f' % c.M_kappa, '%.1f' % r.L,
                     '%.3f' % r.IG_per_eq_vs_A, '%.3f' % r.weight])
    T['Table 8 '] = (1, 0, rows)
    # ---- Table 14 worked example, Dubai
    rv = rd(ex, 'rtgm_verification.csv')
    d = rv[rv.city == 'Dubai'].set_index('imt')
    a, b = d.loc['SA(0.2)'], d.loc['SA(1.0)']
    lam = -math.log(0.99) / 50
    T['Table 14 '] = (1, 1, [['%.4f' % a.UHGM_2475, '%.4f' % b.UHGM_2475], ['%.4f' % a.RTGM_production, '%.4f' % b.RTGM_production],
                             ['%.4f' % a.RTGM_independent, '%.4f' % b.RTGM_independent],
                             ['%.4f' % (a.RTGM_production * math.exp(1.2816 * 0.6)), '%.4f' % (b.RTGM_production * math.exp(1.2816 * 0.6))],
                             ['%.3e' % lam, '%.3e' % lam], ['1.00%', '1.00%'], ['%.3f' % a.C_R, '%.3f' % b.C_R], ['1.1', '1.3'],
                             ['%.3f' % a.MCER, '%.3f' % b.MCER]])
    # ---- Table 15 hazard
    r1 = rd(res, 'R1_hazard_10_5_2pct_in_50yr.csv')
    rows = []
    for c in ORDER:
        for k, lv in enumerate(['10% in 50 yr (475 yr)', '5% in 50 yr (975 yr)', '2% in 50 yr (2475 yr)']):
            r = r1[(r1.City == c) & (r1.Hazard_level == lv)].iloc[0]
            rows.append([c if k == 0 else None, None] + ['%.3f (%.3f–%.3f)' % (r[i + ' mean'], r[i + ' p16'], r[i + ' p84'])
                                                           for i in ('PGA', 'SA(0.2)', 'SA(1.0)')])
    T['Table 15 '] = (1, 0, rows)
    # ---- Table 16 emirates
    r6 = rd(res, 'R6_summary_by_emirate.csv').set_index('Emirate')
    em = ['Abu Dhabi', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah', 'Outside the UAE (Oman)',
          'Outside the UAE (Saudi Arabia)', 'Outside the UAE (sea)']
    T['Table 16 '] = (1, 0, [[e, '%d' % r6.n_sites[e]] + ['%.3f–%.3f' % (r6.loc[e, k + ' min'], r6.loc[e, k + ' max'])
                                                       for k in ('PGA_475', 'PGA_975', 'PGA_2475', 'S_S', 'S_1')] for e in em])
    # ---- Table 17 deaggregation
    dg = rd(ex, 'deagg_summary.csv')
    dg = dg[dg.return_period == 2475].set_index(['city', 'imt'])
    T['Table 17 '] = (1, 0, [[c] + ['%.1f / %.0f / %.1f' % tuple(dg.loc[(KEY[c], i), ['M_mean', 'R_mean', 'eps_mean']])
                                    for i in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(2.0)')] for c in ORDER])
    # ---- Table 18 long periods
    lp = rd(ex, 'longperiod_uhs.csv')
    lp = lp[lp.return_period == 2475].set_index('city')
    T['Table 18 '] = (1, 0, [[c] + ['%.4f' % lp.loc[KEY[c], 'SA(%s)' % t] for t in ('3.0', '4.0', '5.0', '6.0', '7.5', '8.0')]
                             + ['%.2f' % lp.loc[KEY[c], 'ratio 3.0 s (long-period / main)']] for c in ORDER])
    # ---- Table 19 scenarios
    sc_ = rd(ppd, '1_scenarios_UHS.csv')
    s = sc_[sc_.return_period == 2475].pivot_table(index='city', columns='scenario', values='PGA')
    en = rd(ppd, '2_ensemble_range.csv')
    en = en[(en.return_period == 2475) & (en.imt == 'PGA')].set_index('city')
    T['Table 19 '] = (1, 0, [[c] + ['%.3f' % s.loc[KEY[c], k] for k in sorted(s.columns)]
                             + ['%.3f–%.3f' % (en.p05[KEY[c]], en.p95[KEY[c]])] for c in ORDER])
    # ---- Table 20 sensitivity
    sr = pd.concat([rd(ex, 'sensitivity_runs.csv'), rd(ex, 'fault_removal_sensitivity.csv')])
    ws = rd(ex, 'weight_sensitivity_2475.csv')
    cols = ['PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio', 'SA(3.0)_ratio']
    row = lambda x: [rng(x[c]) for c in cols]
    rows = [row(sr[sr.case == k]) for k in ('coupling_low', 'coupling_high', 'fault_mmax_minus', 'fault_mmax_plus',
                                             'reestimated_rates', 'elhussain_sh09', 'no_uae_faults', 'no_faults')]
    rows += [row(ws[ws.case.str.contains(k, regex=False)]) for k in ('C2 equal', 'M1 equal priors', 'M2 uniform coupling',
                                                                      'M3 segmentation', 'M4 1945', 'M5 priors only')]
    T['Table 20 '] = (1, 1, rows)
    tor = rd(ppd, '3_tornado_branches.csv')
    if 'Dibba fault trace' in set(tor.group):
        ref = sc_[(sc_.return_period == 2475) & sc_.scenario.str.startswith('S1')].set_index('city')
        t = tor[tor.group == 'Dibba fault trace'].set_index(['branch', 'city'])
        T['dibba rows'] = [[rng([t.loc[(b, c), i + '_2475'] / ref.loc[c, i] for c in KEY.values()])
                            for i in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(3.0)')] for b in ('dibba_long', 'dibba_short')]
    # ---- Table 21 design parameters, Table 22 site classes
    r3 = rd(res, 'R3_ASCE7-16_Ss_S1_PGAM.csv').set_index('City')
    f3 = lambda v: '%.3f' % v
    T['Table 21 '] = (1, 0, [[c, r3.Emirate[c], f3(r3.loc[c, 'UHGM 2475 SA(0.2)']), f3(r3.loc[c, 'RTGM SA(0.2)']), '%.2f' % r3.C_RS[c],
                              f3(r3.S_S[c]), f3(r3.loc[c, 'UHGM 2475 SA(1.0)']), f3(r3.loc[c, 'RTGM SA(1.0)']), '%.2f' % r3.C_R1[c],
                              f3(r3.S_1[c]), f3(r3.PGA_M[c])] for c in ORDER])
    r4 = rd(res, 'R4_site_classes_SDS_SD1_SDC.csv')
    rows = []
    for c in ORDER:
        for k, scl in enumerate('BCD'):
            r = r4[(r4.City == c) & (r4.Site_class == scl)].iloc[0]
            rows.append([c if k == 0 else None, scl, '%.2f' % r.F_a, '%.2f' % r.F_v, f3(r.S_MS), f3(r.S_M1), f3(r.S_DS), f3(r.S_D1),
                         '%.2f' % r.T_S, r.SDC_RiskCat_I_II_III, r.SDC_RiskCat_IV])
    T['Table 22 '] = (1, 0, rows)
    # ---- Table 23 comparison, Table 24 reconciliation
    p = {k: r1[r1.Hazard_level.str.contains('\\(%s yr' % k)].set_index('City')['PGA mean'] for k in ('475', '2475')}
    T['Table 23 '] = (1, 0, [[c, f3(p['475'][c]), None, None, f3(p['2475'][c]), None] for c in ORDER])
    rc = rd(ex, 'reconcile_sawires.csv').set_index('city')
    cc = list(rc.columns)
    T['Table 24 '] = (1, 0, [[c] + ['%.3f (%d%%)' % (rc.loc[KEY[c], k], round(100 * rc.loc[KEY[c], k] / rc.loc[KEY[c], cc[4]]))
                                    for k in cc[:4]] + [None] for c in ORDER])
    return T


if __name__ == '__main__':
    import sys
    from docx_edit import Doc
    doc = Doc(sys.argv[1])
    n = 0
    for cap, val in tables(os.path.abspath(sys.argv[2])).items():
        if cap == 'dibba rows':
            continue
        r0, c0, rows = val
        have = doc.rows(cap)
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                if v is not None and have[r0 + i][c0 + j] != v:
                    n += 1
                    print('%s row %d col %d: document %r, results %r' % (cap, r0 + i, c0 + j, have[r0 + i][c0 + j], v))
    print(n, 'cells differ')
