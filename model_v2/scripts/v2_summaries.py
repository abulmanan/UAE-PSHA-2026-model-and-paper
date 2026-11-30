"""
Summaries of the auxiliary v2 runs (results in model_v2/results):

  python v2_summaries.py lp   <longperiod calc> <city calc>
      mean UHS at 475 and 2475 yr, 3-8 s, with the long-period GMPE tree,
      and the main tree at 3 and 4 s for comparison   -> longperiod_uhs.csv
  python v2_summaries.py sens <base calc> <case=calc> ...
      2475-yr mean ground motion of each sensitivity run against the base
                                                     -> sensitivity_runs.csv
  python v2_summaries.py deagg <deaggregation calc>  -> deagg_summary.csv
  python v2_summaries.py src <base> <no UAE faults> <no faults>
      source-type shares (needs deagg_summary.csv)   -> source_contributions.csv
"""
import os
import sys

import numpy as np
import pandas as pd
from openquake.commonlib import datastore

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'results')
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import postprocess as pp                      # noqa: E402


def mean_gm(calc, rps=(475, 2475)):
    ds = datastore.read(int(calc))
    oq = ds['oqparam']
    hc = ds['hcurves-stats'][()][:, 0]          # mean
    rows = []
    for i, city in enumerate(pp.CITIES):
        for rp in rps:
            r = dict(city=city, return_period=rp)
            for j, imt in enumerate(oq.imtls):
                r[imt] = round(pp.gm_at_rp(hc[i, j], np.array(oq.imtls[imt]), rp), 5)
            rows.append(r)
    return pd.DataFrame(rows)


def lp(lp_calc, city_calc):
    a = mean_gm(lp_calc)
    b = mean_gm(city_calc)[['city', 'return_period', 'SA(3.0)', 'SA(4.0)']].rename(
        columns={'SA(3.0)': 'SA(3.0) main tree', 'SA(4.0)': 'SA(4.0) main tree'})
    d = a.merge(b, on=['city', 'return_period'])
    for t in ('3.0', '4.0'):
        d['ratio %s s (long-period / main)' % t] = (d['SA(%s)' % t] / d['SA(%s) main tree' % t]).round(3)
    d.to_csv(os.path.join(OUT, 'longperiod_uhs.csv'), index=False)
    print(d.to_string(index=False))


def sens(base, *cases):
    b = mean_gm(base, (2475,)).set_index('city')
    rows = []
    for c in cases:
        name, calc = c.split('=')
        s = mean_gm(calc, (2475,)).set_index('city')
        for city in s.index:
            r = dict(case=name, city=city)
            for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(3.0)'):
                r[imt] = s.loc[city, imt]
                r[imt + '_ratio'] = round(s.loc[city, imt] / b.loc[city, imt], 3)
            rows.append(r)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(OUT, 'sensitivity_runs.csv'), index=False)
    print(d.groupby('case')[[c for c in d.columns if c.endswith('_ratio')]].agg(['min', 'max']).to_string())


RP_POE = {2475: 0.02, 475: 0.10}


def deagg(calc):
    """mean M, R, epsilon and the share of each tectonic region type from the
    mean deaggregation over all realisations (job_deagg.ini)"""
    ds = datastore.read(int(calc))
    oq = ds['oqparam']
    mde = ds['disagg-stats/Mag_Dist_Eps'][()][..., 0]     # (N, Ma, D, E, M, P)
    trt = ds['disagg-stats/TRT'][()][..., 0]              # (N, T, M, P)
    bins = {k: ds['disagg-bins/' + k][()] for k in ('Mag', 'Dist', 'Eps')}
    mid = {k: (v[1:] + v[:-1]) / 2 for k, v in bins.items()}
    names = [t.decode() for t in ds['disagg-bins/TRT'][()]]
    rows, cells = [], []
    for i, city in enumerate(pp.CITIES):
        for j, imt in enumerate(oq.imtls):
            for p, poe in enumerate(oq.poes_disagg):
                w = mde[i, :, :, :, j, p]
                w = w / w.sum()
                rp = int(round(-50 / np.log(1 - poe)))
                # full M-R-epsilon matrix (share of the hazard) for the 3-D charts
                for a, b, e in zip(*np.nonzero(w > 1e-6)):
                    cells.append(dict(city=city, imt=imt, return_period=rp,
                                      M_lo=bins['Mag'][a], M_hi=bins['Mag'][a + 1],
                                      R_lo=bins['Dist'][b], R_hi=bins['Dist'][b + 1],
                                      eps_lo=bins['Eps'][e], eps_hi=bins['Eps'][e + 1],
                                      share=float(w[a, b, e])))
                r = dict(city=city, imt=imt, return_period=rp,
                         M_mean=round(float((w.sum(axis=(1, 2)) * mid['Mag']).sum()), 2),
                         R_mean=round(float((w.sum(axis=(0, 2)) * mid['Dist']).sum()), 1),
                         eps_mean=round(float((w.sum(axis=(0, 1)) * mid['Eps']).sum()), 2))
                t = trt[i, :, j, p] / trt[i, :, j, p].sum()
                for k, n in enumerate(names):
                    r['share ' + n] = round(float(t[k]), 4)
                rows.append(r)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(OUT, 'deagg_summary.csv'), index=False)
    pd.DataFrame(cells).round(6).to_csv(os.path.join(OUT, 'deagg_M_R_eps.csv'), index=False)
    print(d[d.return_period == 2475].to_string(index=False))


def src(base, no_uae, no_faults):
    """share of each source type in the annual rate of exceeding the mean
    ground motion of the return period. Crust / interface / intraslab from the
    mean deaggregation (deagg_summary.csv); within the crust, the faults from
    runs without the Dibba and Oman Range Frontal faults (no_uae) and without
    any fault (no_faults): lambda_base - lambda_no_uae = UAE faults,
    lambda_no_uae - lambda_no_faults = faults in Iran."""
    dg = pd.read_csv(os.path.join(OUT, 'deagg_summary.csv'))

    def curves(calc):
        ds = datastore.read(int(calc))
        oq = ds['oqparam']
        hc = ds['hcurves-stats'][()][:, 0]
        return {imt: (np.array(oq.imtls[imt]), -np.log(1 - np.clip(hc[:, j], 0, 1 - 1e-15)) / 50)
                for j, imt in enumerate(oq.imtls)}
    cb, cu, cf = curves(base), curves(no_uae), curves(no_faults)
    rows = []
    for i, city in enumerate(pp.CITIES):
        for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(2.0)'):
            lev, lb = cb[imt]
            for rp in RP_POE:
                x = np.exp(np.interp(np.log(1 / rp), np.log(lb[i][::-1] + 1e-30), np.log(lev[::-1])))
                lam = lambda c: float(np.exp(np.interp(np.log(x), np.log(c[imt][0]), np.log(c[imt][1][i] + 1e-30))))
                l0, l1, l2 = lam(cb), lam(cu), lam(cf)
                d = dg[(dg.city == city) & (dg.imt == imt) & (dg.return_period == rp)].iloc[0]
                uae, iran = (l0 - l1) / l0, (l1 - l2) / l0
                crust = d['share Active Shallow Crust']
                parts = {'UAE faults (Dibba, Oman Range Frontal)': uae,
                         'Iranian faults (GEM/EMME)': iran,
                         'Crustal distributed seismicity': max(crust - uae - iran, 0.),
                         'Makran interface': d['share Subduction Interface'],
                         'Intraslab zones': d['share Subduction IntraSlab']}
                for c, f in parts.items():
                    rows.append(dict(city=city, imt=imt, return_period=rp, gm=round(x, 5),
                                     category=c, fraction=round(f, 4)))
                rows.append(dict(city=city, imt=imt, return_period=rp, gm=round(x, 5),
                                 category='check: crust share minus fault shares', fraction=round(crust - uae - iran, 4)))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, 'source_contributions.csv'), index=False)
    print(df[df.return_period == 2475].pivot_table(index=['city', 'imt'], columns='category',
                                                   values='fraction').round(3).to_string())


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    {'lp': lp, 'sens': sens, 'src': src, 'deagg': deagg}[sys.argv[1]](*sys.argv[2:])
