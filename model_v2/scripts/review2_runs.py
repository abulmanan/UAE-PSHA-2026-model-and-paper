"""
Results of the additional runs (make_review2_jobs.py):

  gmpe_distance_cut.csv   2475/475-yr mean hazard when the crustal sources
                          beyond 200 km are removed (a) for the Zafarani et al.
                          (2018) branches only, (b) for all crustal GMPEs
  trace_shift.csv         Dibba and Oman Range Frontal traces moved 5 km NE/SW
  makran_longperiod.csv   effect of the Makran representation and branches on
                          SA(1-5 s): max/min of the conditional mean hazard

Usage (OpenQuake python):
  python review2_runs.py <city calc> <cut200 calc> <trace_ne calc> <trace_sw calc> <longperiod_rlzs calc>
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import postprocess as pp           # noqa: E402
from openquake.commonlib import datastore      # noqa: E402

OUT = os.path.join(HERE, '..', 'results')
RPS = (475, 2475)


def mean_of(hc, w):
    return np.einsum('r,nrml->nml', w / w.sum(), hc)


def gm(curves, levels, imts, rp):
    return {imt: [pp.gm_at_rp(curves[i, j], levels[imt], rp) for i in range(curves.shape[0])]
            for j, imt in enumerate(imts)}


def stats_mean(calc):
    ds = datastore.read(int(calc))
    oq = ds['oqparam']
    imts = list(oq.imtls)
    return ds['hcurves-stats'][()][:, 0], imts, {k: np.array(oq.imtls[k]) for k in imts}


def zafarani_cut(base, cut):
    ds0, hc0, imts, levels, info, gname, trts = pp.load(base)
    hc1 = pp.load(cut)[1]
    asc = 'Active Shallow Crust'
    zaf = info[asc].map(lambda g: 'Zafarani' in gname[g][1]).values
    w = info.weight.values
    ref = mean_of(hc0, w)
    mix = mean_of(np.where(zaf[None, :, None, None], hc1, hc0), w)
    allcut = mean_of(hc1, w)
    rows = []
    for rp in RPS:
        g0, g1, g2 = gm(ref, levels, imts, rp), gm(mix, levels, imts, rp), gm(allcut, levels, imts, rp)
        for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(2.0)', 'SA(3.0)'):
            for i, city in enumerate(pp.CITIES):
                rows.append(dict(city=city, imt=imt, return_period=rp, gm=g0[imt][i],
                                 ratio_zafarani_cut200=g1[imt][i] / g0[imt][i],
                                 ratio_all_crust_cut200=g2[imt][i] / g0[imt][i]))
    df = pd.DataFrame(rows)
    df.round(4).to_csv(os.path.join(OUT, 'gmpe_distance_cut.csv'), index=False)
    print(df[df.return_period == 2475].round(3).to_string(index=False))


def traces(base, ne, sw):
    m0, imts, levels = stats_mean(base)
    rows = []
    for name, c in (('trace_ne', ne), ('trace_sw', sw)):
        m1 = stats_mean(c)[0]
        for rp in RPS:
            g0, g1 = gm(m0, levels, imts, rp), gm(m1, levels, imts, rp)
            for imt in ('PGA', 'SA(0.2)', 'SA(1.0)'):
                for i, city in enumerate(pp.CITIES):
                    rows.append(dict(case=name, city=city, imt=imt, return_period=rp, ratio=g1[imt][i] / g0[imt][i]))
    df = pd.DataFrame(rows)
    df.round(4).to_csv(os.path.join(OUT, 'trace_shift.csv'), index=False)
    print(df[df.return_period == 2475].pivot_table(index='city', columns=['case', 'imt'], values='ratio').round(3))


def makran_lp(city_calc, lp_calc):
    rows = []
    for calc, imts_use in ((city_calc, ('SA(1.0)', 'SA(2.0)', 'SA(3.0)', 'SA(4.0)')),
                           (lp_calc, ('SA(3.0)', 'SA(4.0)', 'SA(5.0)'))):
        ds, hc, imts, levels, info, gname, trts = pp.load(calc)
        tree = 'main' if calc == city_calc else 'long period'
        for key in ('mtype', 'mak'):
            for imt in imts_use:
                j = imts.index(imt)
                for rp in RPS:
                    vals = {}
                    for k, g in info.groupby(key):
                        idx = g.index.values
                        c = mean_of(hc[:, idx], info.weight.values[idx])
                        vals[k] = [pp.gm_at_rp(c[i, j], levels[imt], rp) for i in range(c.shape[0])]
                    v = pd.DataFrame(vals, index=pp.CITIES)
                    for city in pp.CITIES:
                        rows.append(dict(tree=tree, grouping='representation' if key == 'mtype' else 'branch',
                                         imt=imt, return_period=rp, city=city,
                                         factor=v.loc[city].max() / v.loc[city].min(),
                                         highest=v.loc[city].idxmax(), lowest=v.loc[city].idxmin()))
    df = pd.DataFrame(rows)
    df.round(3).to_csv(os.path.join(OUT, 'makran_longperiod.csv'), index=False)
    print(df[df.return_period == 2475].groupby(['tree', 'grouping', 'imt']).factor.agg(['min', 'max']).round(2))


if __name__ == '__main__':
    city, cut, ne, sw = sys.argv[1:5]
    zafarani_cut(city, cut)
    traces(city, ne, sw)
    if len(sys.argv) > 5:
        makran_lp(city, sys.argv[5])
