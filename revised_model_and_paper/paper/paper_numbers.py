"""
Every number of the text of the paper that depends on the hazard run, computed
from the result tables of a model folder (model_v3 by default). The output is
the list used to update the manuscript; run on model_v2 it reproduces the
numbers of the submitted manuscript.

Usage (OpenQuake python):  python paper_numbers.py [model folder]
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, '..', 'model_v3')
RES, PPD, EX = (os.path.join(V, 'model', 'results_design_values'), os.path.join(V, 'model', 'postprocess_results'),
                os.path.join(V, 'results'))
ORDER = ['AbuDhabi', 'AlAin', 'Dubai', 'Sharjah', 'Ajman', 'UmmAlQuwain', 'RasAlKhaimah', 'Fujairah']
rd = lambda d, f: pd.read_csv(os.path.join(d, f))
pct = lambda x: int(round(100 * x))


def rng(v, f='%.2f'):
    return (f + '–' + f) % (min(v), max(v))


def say(k, v):
    print('%-58s %s' % (k, v))


r1, r3, r4, r6 = rd(RES, 'R1_hazard_10_5_2pct_in_50yr.csv'), rd(RES, 'R3_ASCE7-16_Ss_S1_PGAM.csv'), \
    rd(RES, 'R4_site_classes_SDS_SD1_SDC.csv'), rd(RES, 'R6_summary_by_emirate.csv')
g = rd(RES, 'R5_grid_values_rock.csv')
sc, en, tor = rd(PPD, '1_scenarios_UHS.csv'), rd(PPD, '2_ensemble_range.csv'), rd(PPD, '3_tornado_branches.csv')
dg, src = rd(EX, 'deagg_summary.csv'), rd(EX, 'source_contributions.csv')
mre = rd(EX, 'deagg_M_R_eps.csv')

print('== hazard levels')
p = {lv[-9:-1].strip('( '): r1[r1.Hazard_level == lv].set_index('City')['PGA mean'] for lv in r1.Hazard_level.unique()}
p475, p975, p2475 = p['475 yr'], p['975 yr'], p['2475 yr']
say('PGA 475: min, max', '%.3f (%s), %.3f (%s)' % (p475.min(), p475.idxmin(), p475.max(), p475.idxmax()))
say('PGA 2475 by city', p2475.round(3).to_dict())
say('ratio PGA 2475/475', (p2475 / p475).round(2).to_dict())
r3i = r3.set_index('City')
say('S_S range, S_1 range', '%.3f–%.3f, %.3f–%.3f' % (r3.S_S.min(), r3.S_S.max(), r3.S_1.min(), r3.S_1.max()))
say('C_R range (both periods)', rng(list(r3.C_RS) + list(r3.C_R1)))
say('Dubai S_S, S_1, PGA_M', (r3i.loc['Dubai', 'S_S'], r3i.loc['Dubai', 'S_1'], r3i.loc['Dubai', 'PGA_M']))
d = r3i.loc['Dubai']
say('Dubai / code 2% (0.33, 0.11, 0.13) %', (pct(d.S_S / 0.33), pct(d.S_1 / 0.11), pct(d.PGA_M / 0.13)))
say('Dubai / code enhanced (0.51, 0.18) %', (pct(d.S_S / 0.51), pct(d.S_1 / 0.18)))
say('code enhanced / Dubai (margin)', (round(0.51 / d.S_S, 2), round(0.18 / d.S_1, 2)))
say('Dubai PGA 475/975/2475 over code-basis 0.05/0.06/0.08', [round(a / b, 2) for a, b in zip(
    (p475['Dubai'], p975['Dubai'], p2475['Dubai']), (0.05, 0.06, 0.08))])
cc = rd(EX, 'code_comparison.csv').set_index('city')
say('return period of the enhanced code values, Dubai mean', cc.loc['Dubai'][[c for c in cc.columns if 'mean' in c]].tolist())

print('== grid')
uae = g[~g.Emirate.str.startswith('Outside')]
say('grid sites total / in UAE', (len(g), len(uae)))
say('max PGA_2475 in UAE, max S_S, max S_1 (all grid)', (round(uae.PGA_2475.max(), 3), round(g.S_S.max(), 3), round(g.S_1.max(), 3)))
say('max S_S, S_1 in UAE', (round(uae.S_S.max(), 3), round(uae.S_1.max(), 3)))
s1 = uae[uae.S_1.round(3) >= 0.2]
say('UAE sites with S_1 >= 0.2', '%d of %d (%.0f%%), max %.2f, emirates %s' % (
    len(s1), len(uae), 100 * len(s1) / len(uae), uae.S_1.max(), s1.Emirate.value_counts().to_dict()))
r6i = r6.set_index('Emirate')
say('Dubai emirate max S_S, S_1', (r6i.loc['Dubai', 'S_S max'], r6i.loc['Dubai', 'S_1 max']))
say('Abu Dhabi emirate S_S min, max', (r6i.loc['Abu Dhabi', 'S_S min'], r6i.loc['Abu Dhabi', 'S_S max']))

print('== deaggregation, 2475 yr')
d24 = dg[dg.return_period == 2475]
for imt in ('PGA', 'SA(1.0)', 'SA(2.0)'):
    x = d24[d24.imt == imt].set_index('city')
    say(imt + ' mean M range, R range', '%s; %s' % (rng(x.M_mean.round(1), '%.1f'), rng(x.R_mean.round(0), '%.0f')))
    say(imt + ' crust / interface / slab share %', '%s / %s / %s' % tuple(
        rng([pct(v) for v in x[c]], '%d') for c in ('share Active Shallow Crust', 'share Subduction Interface',
                                                    'share Subduction IntraSlab')))
    say(imt + ' interface share % by city', {c: pct(v) for c, v in x['share Subduction Interface'].items()})
x = d24[d24.imt == 'PGA'].set_index('city')
say('PGA R_mean by city', x.R_mean.round(0).astype(int).to_dict())
say('PGA eps by city', x.eps_mean.round(1).to_dict())
say('slab share max over cities and periods %', pct(d24['share Subduction IntraSlab'].max()))
s24 = src[(src.return_period == 2475) & ~src.category.str.startswith('check')]
for imt in ('PGA', 'SA(1.0)'):
    t = s24[s24.imt == imt].pivot_table(index='city', columns='category', values='fraction')
    t = t.div(t.sum(axis=1), axis=0)
    for c in t.columns:
        say('%s share %% %s' % (imt, c[:30]), {k: pct(v) for k, v in t[c].loc[ORDER].items()})
m24 = mre[mre.return_period == 2475]


def share(city, imt, cond):
    q = m24[(m24.city == city) & (m24.imt == imt)]
    return pct(q[cond(q)].share.sum() / q.share.sum())


say('PGA within 50 km: RAK, Fujairah', (share('RasAlKhaimah', 'PGA', lambda q: q.R_hi <= 50), share('Fujairah', 'PGA', lambda q: q.R_hi <= 50)))
say('PGA Dubai within 150 km; Abu Dhabi beyond 100 km', (share('Dubai', 'PGA', lambda q: q.R_hi <= 150), share('AbuDhabi', 'PGA', lambda q: q.R_lo >= 100)))
say('SA(1.0) share of Mw >= 7.5: AD, Dubai, RAK, Fuj', [share(c, 'SA(1.0)', lambda q: q.M_lo >= 7.5) for c in ('AbuDhabi', 'Dubai', 'RasAlKhaimah', 'Fujairah')])
for c in ('RasAlKhaimah', 'Fujairah', 'Dubai', 'AbuDhabi'):
    q = m24[(m24.city == c) & (m24.imt == 'SA(1.0)') & (m24.M_lo >= 7.5)]
    w = q.groupby('R_lo').share.sum()
    say('SA(1.0) Mw>=7.5 at %s: distance bins with 90%% of it' % c, '%d–%d km' % (
        w.index[(w.cumsum() / w.sum() >= 0.05).argmax()], w.index[(w.cumsum() / w.sum() >= 0.95).argmax()] + 25))
ds = rd(EX, 'deagg_distance_shares.csv')
x = ds[(ds.return_period == 2475) & (ds.imt == 'PGA')]
say('share of Mw < 6 in the 2475-yr PGA %', rng([pct(v) for v in x.share_M_lt_6], '%d'))

print('== weights: scenarios, ensemble, tornado')
s24 = sc[sc.return_period == 2475].pivot_table(index='city', columns='scenario', values='PGA').loc[ORDER]
say('scenario max/min - 1, % (range over cities)', rng([pct(v) for v in s24.max(axis=1) / s24.min(axis=1) - 1], '%d'))
say('highest scenario by city', s24.round(4).idxmax(axis=1).str[:2].to_dict())
say('lowest scenario by city', s24.round(4).idxmin(axis=1).str[:2].to_dict())
say('scenario spread by city %', (100 * (s24.max(axis=1) / s24.min(axis=1) - 1)).round(0).to_dict())
e = en[(en.return_period == 2475) & (en.imt == 'PGA')].set_index('city')
dev = pd.concat([(e.p95 / e.tested - 1), (1 - e.p05 / e.tested)], axis=1).max(axis=1) * 100
say('ensemble 5-95 % half range of PGA 2475, %', '%s (max %.1f)' % (dev.round(1).to_dict(), dev.max()))
for col in ('PGA_2475', 'SA(1.0)_2475'):
    for grp in tor.group.unique():
        t = tor[tor.group == grp].groupby('city')[col].agg(['min', 'max']).loc[ORDER]
        f = (t['max'] / t['min']).round(2)
        say('tornado %s %s factor' % (col[:-5], grp[:26]), '%s  %s' % (rng(f), f.to_dict()))
    big = tor.groupby(['city', 'group'])[col].agg(lambda v: v.max() / v.min()).unstack().loc[ORDER]
    say('largest decision, ' + col[:-5], big.idxmax(axis=1).to_dict())
t = tor[tor.group == 'GMPE Active Shallow Crust']
say('lowest crustal GMPE branch by city (PGA)', t.loc[t.groupby('city').PGA_2475.idxmin()].set_index('city').branch.str[1:12].to_dict())
if 'Dibba fault trace' in set(tor.group):
    t = tor[tor.group == 'Dibba fault trace'].drop(columns='group').pivot_table(index='city', columns='branch').loc[ORDER]
    for col in ('PGA_2475', 'SA(0.2)_2475', 'SA(1.0)_2475', 'SA(3.0)_2475'):
        say('Dibba short / long, ' + col, (t[col]['dibba_short'] / t[col]['dibba_long']).round(3).to_dict())

print('== sensitivity runs (ratio to the reference, range over cities)')
sr = pd.concat([rd(EX, 'sensitivity_runs.csv'), rd(EX, 'fault_removal_sensitivity.csv')])
for case, x in sr.groupby('case', sort=False):
    say(case, '  '.join(rng(x[c]) for c in ('PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio', 'SA(3.0)_ratio')))
    if case in ('no_uae_faults', 'coupling_low', 'coupling_high', 'fault_mmax_minus', 'elhussain_sh09', 'reestimated_rates'):
        say('   by city PGA', x.set_index('city').PGA_ratio.to_dict())
        say('   by city SA(1.0)', x.set_index('city')['SA(1.0)_ratio'].to_dict())
ws = rd(EX, 'weight_sensitivity_2475.csv')
for case, x in ws.groupby('case', sort=False):
    say(case[:56], '  '.join(rng(x[c]) for c in ('PGA_ratio', 'SA(0.2)_ratio', 'SA(1.0)_ratio', 'SA(3.0)_ratio')))
ts = rd(EX, 'trace_shift.csv')
x = ts[ts.return_period == 2475]
say('trace shift 5 km: max |change| % Al Ain / other cities', (
    round(100 * abs(x[x.city == 'AlAin'].ratio - 1).max(), 1), round(100 * abs(x[x.city != 'AlAin'].ratio - 1).max(), 1)))
for imt in ('PGA', 'SA(1.0)'):
    y = x[x.imt == imt].pivot_table(index='city', columns='case', values='ratio').loc[ORDER]
    say('trace shift NE / SW %, ' + imt, {c: '%+d / %+d' % (pct(r.trace_ne - 1), pct(r.trace_sw - 1)) for c, r in y.iterrows()})
rr = rd(EX, 'recent_rate_sensitivity.csv')
for imt in ('PGA', 'SA(0.2)', 'SA(1.0)'):
    say('recent Mw 5-6 rate, %s: change %%' % imt, {c: pct(v - 1) for c, v in rr[rr.imt == imt].set_index('city').ratio.items()})
say('rate factor', rr.rate_factor_M5_6.iloc[0])
lp = rd(EX, 'longperiod_uhs.csv')
for rp in (2475, 475):
    x = lp[lp.return_period == rp]
    say('long-period / main tree ratio at 3 s and 4 s, %d yr' % rp, rng(list(x.iloc[:, -2]) + list(x.iloc[:, -1])))
x = lp[lp.return_period == 2475]
say('inverse of the 4-s ratio', rng(1 / x.iloc[:, -1]))
ml = rd(EX, 'makran_longperiod.csv')
x = ml[ml.return_period == 2475]
for (tree, grp, imt), y in x.groupby(['tree', 'grouping', 'imt'], sort=False):
    say('Makran factor %s %s %s' % (tree, grp, imt), '%s largest at %s' % (rng(y.factor), y.loc[y.factor.idxmax(), 'city']))
y = x[(x.tree == 'main') & (x.imt == 'SA(1.0)') & (x.city == 'Dubai')]
say('Makran factor Dubai 1 s', y[['grouping', 'factor']].values.tolist())
gc = rd(EX, 'gmpe_distance_cut.csv')
x = gc[gc.return_period == 2475]
say('Zafarani cut at 200 km: change % by imt (AD; max others)', {i: (pct(y[y.city == 'AbuDhabi'].ratio_zafarani_cut200.iloc[0] - 1),
                                                                  pct(y[y.city != 'AbuDhabi'].ratio_zafarani_cut200.min() - 1))
                                                              for i, y in x.groupby('imt', sort=False)})

print('== comparison with earlier studies (475 and 2475 yr PGA)')
SAW = dict(AbuDhabi=.05, AlAin=.07, Dubai=.09, Sharjah=.10, Ajman=.11, UmmAlQuwain=.12, RasAlKhaimah=.13, Fujairah=.13)
B475 = dict(AbuDhabi=.020, AlAin=.076, Dubai=.062, Sharjah=.077, Ajman=.087, UmmAlQuwain=.110, RasAlKhaimah=.103, Fujairah=.083)
B2475 = dict(AbuDhabi=.039, AlAin=.200, Dubai=.117, Sharjah=.150, Ajman=.170, UmmAlQuwain=.210, RasAlKhaimah=.215, Fujairah=.175)
name = dict(zip(ORDER, ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah']))
for lab, ref, mine in (('vs Sawires 475', SAW, p475), ('vs Barakat 475', B475, p475), ('vs Barakat 2475', B2475, p2475)):
    say(lab + ' %', {c: pct(mine[name[c]] / ref[c] - 1) for c in ORDER})
rc = rd(EX, 'reconcile_sawires.csv').set_index('city').loc[ORDER]
cols = list(rc.columns)
for a, b in zip(cols[:3], cols[1:4]):
    say('step %s -> %s %%' % (a[:1], b[:1]), rng([pct(v) for v in rc[b] / rc[a] - 1], '%+d'))
say('step 0 and step 3 as % of Sawires', '%s ; %s' % (rng([pct(v) for v in rc[cols[0]] / rc[cols[4]]], '%d'),
                                                      rng([pct(v) for v in rc[cols[3]] / rc[cols[4]]], '%d')))
say('step 3 as % of Sawires by city', {c: pct(v) for c, v in (rc[cols[3]] / rc[cols[4]]).items()})

print('== design categories')
for scl in ('B', 'C', 'D'):
    x = r4[r4.Site_class == scl].set_index('City')
    say('Site Class %s: SDC RC I-III / RC IV' % scl, '%s / %s' % (x.SDC_RiskCat_I_II_III.to_dict(), x.SDC_RiskCat_IV.to_dict()))
ch = rd(EX, 'oq_city_vs_grid_curves.csv')
say('city vs grid: max |diff| %, mean |diff| %, distances', (round(abs(ch.diff_pct).max(), 1), round(abs(ch.diff_pct).mean(), 1),
                                                            rng(ch.dist_km, '%.1f')))
rv = rd(EX, 'rtgm_verification.csv')
say('RTGM production vs independent, max |diff| %', abs(rv.diff_pct).max())
rb = rd(EX, 'rtgm_beta_sensitivity.csv')
for (b, imt), x in rb.groupby(['beta', 'imt']):
    say('beta %.1f %s: C_R, ratio to beta 0.6' % (b, imt), '%s  %s' % (rng(x.C_R), rng(x.ratio_to_beta06, '%.3f')))
