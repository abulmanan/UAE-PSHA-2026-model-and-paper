"""
Supporting analyses for the revised manuscript (second review):

  rtgm_beta_sensitivity.csv    RTGM and C_R for fragility beta 0.5-0.8
  deagg_distance_shares.csv    share of the mean hazard beyond 200 and 300 km
                               (GMPE distance limits) and from Mw < 6
  fault_selection.csv          EMME faults in the region: selection steps
  coupling_events.csv          the Mw >= 6.5 events that calibrate the coupling
  makran_likelihood.csv        Poisson likelihood of the Makran branches
  gmpe_weights_main_lp.csv     GMPE weights of the main and long-period trees
  recent_rate_sensitivity.csv  hazard if the 2011-2026 rate of Mw 5-6 persists

Usage (OpenQuake python):  python review2_analyses.py <city calc> <deagg calc>
"""
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point as SPoint, Polygon as SPolygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import rtgm_check as rc            # noqa: E402
import step2_sources_v2 as s2      # noqa: E402
import postprocess as pp           # noqa: E402
from openquake.commonlib import datastore      # noqa: E402
from openquake.hazardlib.scalerel import WC1994    # noqa: E402

OUT = os.path.join(HERE, '..', 'results')
MODEL = os.path.join(HERE, '..', 'model')
MAKRAN = SPolygon([(66.95, 25.9), (66.45, 24.9), (65.45, 24.4), (62.95, 24.4), (60.9, 24.42),
                   (58.51, 24.44), (57.31, 24.58), (55.95, 26.4), (56.62, 27.35), (57.62, 27.05),
                   (59.95, 26.9), (62.95, 26.9), (65.0, 27.04), (66.45, 27.4)])


def rtgm_beta(calc):
    ds, hc, imts, levels, info, gname, trts = pp.load(calc)
    mc = pp.mean_curve(hc, info.weight.values / info.weight.values.sum())
    rows = []
    for beta in (0.5, 0.6, 0.7, 0.8):
        rc.BETA = beta
        for i, city in enumerate(pp.CITIES):
            for imt in ('SA(0.2)', 'SA(1.0)'):
                j = imts.index(imt)
                r = rc.rtgm_independent(levels[imt], mc[i, j])[0]
                u = pp.gm_at_rp(mc[i, j], levels[imt], 2475)
                rows.append(dict(beta=beta, city=city, imt=imt, UHGM=u, RTGM=r, C_R=r / u))
    rc.BETA = 0.6
    df = pd.DataFrame(rows)
    ref = df[df.beta == 0.6].set_index(['city', 'imt']).RTGM
    df['ratio_to_beta06'] = df.apply(lambda r: r.RTGM / ref[(r.city, r.imt)], axis=1)
    df.round(4).to_csv(os.path.join(OUT, 'rtgm_beta_sensitivity.csv'), index=False)
    print(df.groupby(['beta', 'imt'])[['C_R', 'ratio_to_beta06']].agg(['min', 'max']).round(3))


def deagg_shares(calc):
    ds = datastore.read(int(calc))
    d = ds['disagg-stats/Mag_Dist_Eps'][()][..., 0]          # site, mag, dist, eps, imt, poe
    de, me = ds['disagg-bins/Dist'][()], ds['disagg-bins/Mag'][()]
    dm, mm = (de[:-1] + de[1:]) / 2, (me[:-1] + me[1:]) / 2
    c = -np.log(1 - d)
    imts = list(ds['oqparam'].imtls)
    poes = list(ds['oqparam'].poes_disagg)
    rows = []
    for s, city in enumerate(pp.CITIES):
        for i, imt in enumerate(imts):
            for p, poe in enumerate(poes):
                x = c[s, :, :, :, i, p]
                tot = x.sum()
                rows.append(dict(city=city, imt=imt, return_period=round(-50 / math.log(1 - poe)),
                                 share_R_gt_200=x[:, dm > 200].sum() / tot,
                                 share_R_gt_300=x[:, dm > 300].sum() / tot,
                                 share_M_lt_6=x[mm < 6].sum() / tot))
    df = pd.DataFrame(rows)
    df.round(4).to_csv(os.path.join(OUT, 'deagg_distance_shares.csv'), index=False)
    print(df[df.return_period == 2475].round(2).to_string(index=False))


def faults():
    if not os.path.exists(s2.FAULTS):
        # the table depends only on the GEM fault database, not on a hazard run
        print('GEM fault database not found: fault_selection.csv is left as it is')
        return
    zones = s2.read_zones()
    crust = {k: z for k, z in zones.items() if z['trt'] == 'Active Shallow Crust'}
    region = unary_union([z['poly'].buffer(0) for z in crust.values()])
    d = json.load(open(s2.FAULTS, encoding='utf8'))
    steps = dict(emme_traces_in_region=0, no_usable_slip_type=0, no_slip_rate=0,
                 mmax_below_6_6=0, selected=0, mmax_capped_at_8=0)
    mech = {}
    for f in d['features']:
        p, g = f['properties'], f['geometry']
        if p.get('catalog_name') != 'EMME':
            continue
        lines = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        for tr in lines:
            line = LineString([c[:2] for c in tr])
            mid = line.interpolate(0.5, normalized=True)
            if not region.contains(mid) or MAKRAN.contains(mid):
                continue
            steps['emme_traces_in_region'] += 1
            if p.get('slip_type') not in s2.RAKE:
                steps['no_usable_slip_type'] += 1
                continue
            if not p.get('net_slip_rate'):
                steps['no_slip_rate'] += 1
                continue
            dip, usd, lsd = s2.first(p['average_dip']), s2.first(p['upper_seis_depth']), s2.first(p['lower_seis_depth'])
            x, y = s2.xy_km(*np.array(line.coords).T)
            area = float(np.sum(np.hypot(np.diff(x), np.diff(y)))) * (lsd - usd) / math.sin(math.radians(dip))
            m = WC1994().get_median_mag(area, s2.RAKE[p['slip_type']])
            if min(m, s2.FAULT_MMAX_CAP) < s2.M_FAULT_MIN + 0.1:
                steps['mmax_below_6_6'] += 1
                continue
            steps['selected'] += 1
            steps['mmax_capped_at_8'] += int(m > s2.FAULT_MMAX_CAP)
            mech[p['slip_type']] = mech.get(p['slip_type'], 0) + 1
    out = pd.Series(steps)
    out = pd.concat([out, pd.Series(mech).add_prefix('mechanism_')])
    out.to_csv(os.path.join(OUT, 'fault_selection.csv'), header=['n'])
    print(out.to_string())


def coupling_events():
    cat = pd.read_csv(os.path.join(s2.DATA, 'catalogue_shallow.csv'))
    cat['t'] = cat.year + (cat.month - 1) / 12. + (cat.day - 1) / 365.
    zones = s2.read_zones()
    crust = {k: z for k, z in zones.items() if z['trt'] == 'Active Shallow Crust'}
    cells = s2.make_grid(unary_union([z['poly'].buffer(0) for z in crust.values()]))
    cat['cell'] = s2.cell_index(cells, cat.longitude.values, cat.latitude.values)
    cat = cat[cat.cell >= 0]
    out = ~np.array([MAKRAN.contains(SPoint(x, y)) for x, y in zip(cat.longitude, cat.latitude)])
    big = cat[(cat.mw >= s2.M_FAULT_MIN) & out & (cat.t >= s2.T_FAULT0)].copy()
    zone = []
    for x, y in zip(big.longitude, big.latitude):
        zone.append(next((k for k, z in crust.items() if z['poly'].contains(SPoint(x, y))), '-'))
    big['zone'] = zone
    big['in_training'] = big.t < s2.T_TRAIN
    big = big[['year', 'month', 'day', 'longitude', 'latitude', 'depth', 'mw', 'source', 'zone', 'in_training']]
    big.to_csv(os.path.join(OUT, 'coupling_events.csv'), index=False)
    print(big.to_string(index=False))


def makran_likelihood():
    w = pd.read_csv(os.path.join(HERE, 'makran_weights.csv'), index_col=0)
    T = s2.T_END - s2.T_FAULT0
    nw, ne = 0, 1                       # 1945 Mw 8.1 east of 60.7E
    lw, le = w['rate_W_M6.5'] * T, w['rate_E_M6.5'] * T
    w['expected_W'] = lw
    w['expected_E'] = le
    w['lnL'] = -lw - le + ne * np.log(np.maximum(le, 1e-30)) + nw * np.log(np.maximum(lw, 1e-30))
    w['likelihood_rel'] = np.exp(w.lnL - w.lnL.max())
    w.round(5).to_csv(os.path.join(OUT, 'makran_likelihood.csv'))
    print(w[['prior', 'expected_W', 'expected_E', 'lnL', 'likelihood_rel', 'posterior']].round(4))


def gmpe_weights():
    rows = []
    for name, fn in (('main', 'gmmLT.xml'), ('long period', 'gmmLT_longperiod.xml')):
        s = open(os.path.join(MODEL, fn), encoding='utf8').read()
        for bs in re.finditer(r'branchSetID="(\w+)".*?applyToTectonicRegionType="([^"]+)"(.*?)</logicTreeBranchSet>', s, re.S):
            for b in re.finditer(r'<uncertaintyModel>(.*?)</uncertaintyModel>\s*<uncertaintyWeight>([\d.]+)', bs.group(3), re.S):
                rows.append(dict(tree=name, trt=bs.group(2), gmpe=' '.join(b.group(1).split()), weight=float(b.group(2))))
    df = pd.DataFrame(rows).pivot_table(index=['trt', 'gmpe'], columns='tree', values='weight', sort=False)
    df.to_csv(os.path.join(OUT, 'gmpe_weights_main_lp.csv'))
    print(df.to_string())


def recent_rate(calc):
    """2475-yr hazard if the 2011-2026 rate of Mw 5-6 persists: the Mw < 6
    contribution (deaggregation) is scaled by the ratio of the recent to the
    long-term rate"""
    import review2_tests as r2
    cat = r2.build()[0]
    m56 = lambda a, b: ((cat.mw >= 5) & (cat.mw < 6) & (cat.t >= a) & (cat.t < b)).sum() / (b - a)
    f = m56(s2.T_TRAIN, s2.T_END) / m56(1975, s2.T_END)
    ds, hc, imts, levels, info, gname, trts = pp.load(calc)
    mc = pp.mean_curve(hc, info.weight.values / info.weight.values.sum())
    sh = pd.read_csv(os.path.join(OUT, 'deagg_distance_shares.csv'))
    rows = []
    for i, city in enumerate(pp.CITIES):
        for imt in ('PGA', 'SA(0.2)', 'SA(1.0)'):
            j = imts.index(imt)
            s = sh[(sh.city == city) & (sh.imt == imt) & (sh.return_period == 2475)].share_M_lt_6.iloc[0]
            lam = -np.log(1 - mc[i, j]) / 50 * (1 + (f - 1) * s)
            g0 = pp.gm_at_rp(mc[i, j], levels[imt], 2475)
            g1 = pp.gm_at_rp(1 - np.exp(-50 * lam), levels[imt], 2475)
            rows.append(dict(city=city, imt=imt, share_M_lt_6=s, gm_2475=g0, gm_2475_recent_rate=g1,
                             ratio=g1 / g0, rate_factor_M5_6=f))
    df = pd.DataFrame(rows)
    df.round(4).to_csv(os.path.join(OUT, 'recent_rate_sensitivity.csv'), index=False)
    print('rate factor %.2f' % f, df.ratio.min().round(3), df.ratio.max().round(3))


if __name__ == '__main__':
    city, deagg = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    for f in (lambda: rtgm_beta(city), lambda: deagg_shares(deagg), faults, coupling_events,
              makran_likelihood, gmpe_weights, lambda: recent_rate(city)):
        f()
