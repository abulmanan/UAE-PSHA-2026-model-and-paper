"""
Verification of the OpenQuake runs (peer review 2.4):
  1. the 14 source groups of the model and their presence in every run;
  2. identical source-model and GMPE logic trees (branches, weights) in the
     city run and in every grid chunk, and 2,160 realisations;
  3. full mean hazard curves of the city run against the nearest grid site
     (PGA, SA(0.2), SA(1.0)), annual exceedance rates 1e-2 to 1e-4.

Usage (OpenQuake python):  python oq_verification.py <city calc> <grid calc,...>
"""
import os
import sys

import numpy as np
import pandas as pd
from openquake.commonlib import datastore

HERE = os.path.dirname(os.path.abspath(__file__))


def describe(calc):
    ds = datastore.read(int(calc))
    oq = ds['oqparam']
    si = ds['source_info'][()]
    grp = sorted(set(int(g) for g in si['grp_id']))
    csm = ds['full_lt']
    rl = csm.get_realizations()
    # identical realisations (source-model path, GMPE path, weight) <=> identical trees
    smw = tuple(sorted((tuple(r.sm_lt_path), round(float(r.weight[0]), 8)) for r in rl))
    gmw = tuple(sorted((tuple(r.sm_lt_path), tuple(r.gsim_lt_path)) for r in rl))
    path = 'classical_disagg' if oq.max_sites_disagg >= len(ds['sitecol']) else 'classical'
    trt_of = {}
    for g, trt in zip(si['grp_id'], si['trti'] if 'trti' in si.dtype.names else [0] * len(si)):
        trt_of[int(g)] = int(trt)
    return dict(calc=int(calc), description=oq.description[:60], sites=len(ds['sitecol']),
                vs30=(float(ds['sitecol'].vs30.min()), float(ds['sitecol'].vs30.max())),
                n_groups=len(grp), n_sources=len(si), n_rlzs=len(rl), path=path,
                smlt=tuple(smw), gmlt=tuple(gmw)), ds


def mean_curves(ds):
    hc = ds['hcurves-stats'][()]          # (N, S, M, L): stat 0 = mean
    oq = ds['oqparam']
    return hc[:, 0], list(oq.imtls), {k: np.array(v) for k, v in oq.imtls.items()}


def main(city, grids):
    rows, dss = [], {}
    for c in [city] + grids.split(','):
        d, ds = describe(c)
        rows.append(d)
        dss[int(c)] = ds
    t = pd.DataFrame(rows)
    ref = t.iloc[0]
    t['same_smlt'] = [r.smlt == ref.smlt for r in t.itertuples()]
    t['same_gmlt'] = [r.gmlt == ref.gmlt for r in t.itertuples()]
    out = os.path.join(HERE, '..', 'results')
    os.makedirs(out, exist_ok=True)
    t.drop(columns=['smlt', 'gmlt']).to_csv(os.path.join(out, 'oq_runs_check.csv'), index=False)
    print(t.drop(columns=['smlt', 'gmlt']).to_string(index=False))

    # source groups of the city run
    ds = dss[int(city)]
    si = pd.DataFrame(ds['source_info'][()])
    si['source_id'] = si.source_id.str.decode('utf8') if si.source_id.dtype == object else si.source_id
    grp = si.groupby('grp_id').agg(n_sources=('source_id', 'size'),
                                   example=('source_id', 'first')).reset_index()
    grp.to_csv(os.path.join(out, 'oq_source_groups.csv'), index=False)
    print(grp.to_string(index=False))

    # full hazard curves: city run vs nearest grid site
    hc_c, imts, lev = mean_curves(ds)
    sc = ds['sitecol']
    comp = []
    for g in grids.split(','):
        dg = dss[int(g)]
        hc_g, _, levg = mean_curves(dg)
        sg = dg['sitecol']
        for i in range(len(sc)):
            d = np.hypot((sg.lons - sc.lons[i]) * np.cos(np.radians(sc.lats[i])), sg.lats - sc.lats[i]) * 111.
            k = int(np.argmin(d))
            if d[k] > 5:
                continue
            for imt in ('PGA', 'SA(0.2)', 'SA(1.0)'):
                if imt not in levg:
                    continue
                lam_c = -np.log(1 - np.clip(hc_c[i, imts.index(imt)], 0, 1 - 1e-15)) / 50
                lam_g = -np.log(1 - np.clip(hc_g[k, list(levg).index(imt)], 0, 1 - 1e-15)) / 50
                # compare the ground motion at fixed annual rates (curves have different levels)
                for rate in (1e-2, 2.1e-3, 1e-3, 4.04e-4, 1e-4):
                    x_c = np.exp(np.interp(np.log(rate), np.log(lam_c[::-1] + 1e-30), np.log(lev[imt][::-1])))
                    x_g = np.exp(np.interp(np.log(rate), np.log(lam_g[::-1] + 1e-30), np.log(levg[imt][::-1])))
                    comp.append(dict(site=i, grid_calc=int(g), dist_km=round(d[k], 2), imt=imt,
                                     annual_rate=rate, gm_city=x_c, gm_grid=x_g,
                                     diff_pct=(x_g / x_c - 1) * 100))
    comp = pd.DataFrame(comp)
    comp.to_csv(os.path.join(out, 'oq_city_vs_grid_curves.csv'), index=False)
    print(comp.groupby('imt').diff_pct.agg(['min', 'max', lambda x: np.abs(x).mean()]).round(2))
    print('distance to nearest grid site (km):', comp.groupby('site').dist_km.first().round(1).tolist())


if __name__ == '__main__':
    main(*sys.argv[1:3])
