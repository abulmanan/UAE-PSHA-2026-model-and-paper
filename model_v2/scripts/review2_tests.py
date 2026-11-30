"""
Extended evaluation of the pseudo-prospective test (step2_sources_v2.py):

  - CSEP consistency tests of each crustal model (Zechar et al. 2010):
    N-test (two quantiles), and the rate-normalised conditional L-, S- and
    M-tests (forecast scaled to the observed number), by simulation
  - the shortfall of the forecast number: annual rate of Mw >= 5 in the test
    region by period and catalogue source
  - weights under alternative rules: tempered information gain (adopted),
    untempered likelihood ratio, rate-normalised (spatial + magnitude only),
    and three alternative priors

Writes  results/test_consistency.csv, results/test_rates_by_period.csv,
        results/test_weight_variants.csv
Usage (OpenQuake python):  python review2_tests.py
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import poisson
from shapely.geometry import Point as SPoint, Polygon as SPolygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import step2_sources_v2 as s2  # noqa: E402

OUT = os.path.join(HERE, '..', 'results')
NSIM = 10000
rng = np.random.default_rng(20261130)


def build():
    """the four models learnt before 2011, exactly as in step2_sources_v2.main"""
    zones = s2.read_zones()
    crust = {k: z for k, z in zones.items() if z['trt'] == 'Active Shallow Crust'}
    region = unary_union([z['poly'].buffer(0) for z in crust.values()])
    makran = SPolygon([(66.95, 25.9), (66.45, 24.9), (65.45, 24.4), (62.95, 24.4), (60.9, 24.42),
                       (58.51, 24.44), (57.31, 24.58), (55.95, 26.4), (56.62, 27.35), (57.62, 27.05),
                       (59.95, 26.9), (62.95, 26.9), (65.0, 27.04), (66.45, 27.4)])
    cells = s2.make_grid(region)
    pts = [SPoint(lo, la) for lo, la in cells]
    zone_of = np.array([next((k for k, z in crust.items() if z['poly'].contains(p)),
                             min(crust, key=lambda k: crust[k]['poly'].distance(p))) for p in pts])
    cat = pd.read_csv(os.path.join(s2.DATA, 'catalogue_shallow.csv'))
    cat['t'] = cat.year + (cat.month - 1) / 12. + (cat.day - 1) / 365.
    cat['cell'] = s2.cell_index(cells, cat.longitude.values, cat.latitude.values)
    cat = cat[cat.cell >= 0].reset_index(drop=True)
    from shapely.prepared import prep
    for z in crust.values():
        pz = prep(z['poly'])
        z['in'] = np.array([pz.contains(SPoint(x, y)) for x, y in zip(cat.longitude, cat.latitude)])
    sub = lambda m, t0, t1: cat[(cat.mw >= m) & (cat.t >= t0) & (cat.t < t1)]
    learn, target = sub(s2.M_TEST, 1975, 2001), sub(s2.M_TEST, 2001, 2011)
    tune = {}
    for kind, pars in (('gauss', s2.KERNEL_C), ('adaptive', s2.KERNEL_N)):
        lls = {p: s2.s_ll(s2.smooth(cells, learn.longitude.values, learn.latitude.values, kind, p),
                          target.cell.values) for p in pars}
        tune[kind] = max(lls, key=lls.get)
    faults = s2.read_faults(region, crust, makran)
    outside = ~np.array([makran.contains(SPoint(x, y)) for x, y in zip(cat.longitude, cat.latitude)])
    full = sum(s2.rate_above(s2.fault_a(f, 1.0), f['b'], f['mmax'], s2.M_FAULT_MIN) for f in faults)
    t_end = s2.T_TRAIN
    zr = s2.refit_zones(crust, cat, t_end)
    big = cat[(cat.mw >= s2.M_FAULT_MIN) & outside & (cat.t >= s2.T_FAULT0) & (cat.t < t_end)]
    coupling = min(len(big) / (t_end - s2.T_FAULT0) / full, 1.0)
    ev = sub(s2.M_TEST, 1975, t_end)
    tot45 = len(ev) / (t_end - 1975)
    pg = s2.smooth(cells, ev.longitude.values, ev.latitude.values, 'gauss', tune['gauss'])
    pa = s2.smooth(cells, ev.longitude.values, ev.latitude.values, 'adaptive', tune['adaptive'])
    mb = s2.M_BACKGROUND_MAX
    fc = {'A': lambda m: s2.zone_forecast(cells, zone_of, zr, m),
          'B': lambda m: s2.smooth_forecast(pg, tot45, zone_of, zr, m, mb) + s2.fault_forecast(cells, faults, coupling, m),
          'C': lambda m: s2.smooth_forecast(pa, tot45, zone_of, zr, m),
          'D': lambda m: s2.zone_forecast(cells, zone_of, zr, m, mb) + s2.fault_forecast(cells, faults, coupling, m)}
    return cat, cells, fc


def ll_counts(lam, n):
    lam = np.maximum(lam, 1e-12)
    from scipy.special import gammaln
    return np.sum(-lam + n * np.log(lam) - gammaln(n + 1), axis=-1)


def main():
    cat, cells, fc = build()
    t0, t1 = s2.T_TRAIN, s2.T_END
    dur = t1 - t0
    test = cat[(cat.mw >= s2.M_BINS[0]) & (cat.t >= t0) & (cat.t < t1)]
    nb = len(s2.M_BINS) - 1
    mbin = np.digitize(test.mw.values, s2.M_BINS) - 1
    ncell = len(cells)
    obs = np.zeros((ncell, nb))
    np.add.at(obs, (test.cell.values, mbin), 1)
    nobs = int(obs.sum())

    rows, lam_of = [], {}
    for k, f in fc.items():
        rate = [f(m) for m in s2.M_BINS[:-1]] + [np.zeros(ncell)]
        lam = np.stack([(rate[j] - rate[j + 1]) * dur for j in range(nb)], axis=1)   # cell x mbin
        lam_of[k] = lam
        nfc = lam.sum()
        # N-test (Zechar et al. 2010): delta1 = P(N >= Nobs), delta2 = P(N <= Nobs)
        d1, d2 = 1 - poisson.cdf(nobs - 1, nfc), poisson.cdf(nobs, nfc)
        n6 = int((test.mw >= 6.0).sum())
        f6 = lam[:, 2:].sum()
        # rate-normalised forecast (scaled to the observed number)
        lamn = lam * nobs / nfc
        L_obs = ll_counts(lamn.ravel(), obs.ravel())
        sim = rng.poisson(lamn.ravel(), size=(NSIM, lamn.size)).astype(float)
        L_sim = ll_counts(lamn.ravel()[None, :], sim)
        # S-test: spatial forecast (summed over magnitudes), normalised
        sp = lamn.sum(axis=1)
        S_obs = ll_counts(sp, obs.sum(axis=1))
        sim_s = rng.poisson(sp, size=(NSIM, ncell)).astype(float)
        S_sim = ll_counts(sp[None, :], sim_s)
        # M-test: magnitude forecast (summed over cells), normalised
        mg = lamn.sum(axis=0)
        M_obs = ll_counts(mg, obs.sum(axis=0))
        sim_m = rng.multinomial(nobs, mg / mg.sum(), size=NSIM).astype(float)
        M_sim = ll_counts(mg[None, :], sim_m)
        rows.append(dict(model=k, N_obs=nobs, N_fc=round(nfc, 1), N_delta1=d1, N_delta2=d2,
                         N_obs_M6=n6, N_fc_M6=round(f6, 1),
                         N6_delta1=1 - poisson.cdf(n6 - 1, f6), N6_delta2=poisson.cdf(n6, f6),
                         cL_gamma=float((L_sim <= L_obs).mean()),
                         S_zeta=float((S_sim <= S_obs).mean()),
                         M_kappa=float((M_sim <= M_obs).mean()),
                         L=ll_counts(lam.ravel(), obs.ravel()), L_norm=L_obs,
                         N_part=float(poisson.logpmf(nobs, nfc)), S_ll=S_obs, M_ll=M_obs))
    res = pd.DataFrame(rows).set_index('model')
    os.makedirs(OUT, exist_ok=True)
    res.round(4).to_csv(os.path.join(OUT, 'test_consistency.csv'))
    print(res.round(3).to_string())

    # ---- weights under alternative rules ----
    def soft(x):
        x = np.asarray(x, float)
        e = np.exp(x - x.max())
        return e / e.sum()
    L = res.L.values
    var = {'Tempered information gain, equal priors (adopted)': soft((L - L[0]) / nobs),
           'Untempered likelihood ratio, equal priors': soft(L - L[0]),
           'Rate-normalised (location and magnitude only), tempered': soft((res.L_norm.values - res.L_norm.values[0]) / nobs),
           'Number only (N-test likelihood), tempered': soft((res.N_part.values - res.N_part.values[0]) / nobs)}
    for name, pri in (('zones favoured (A, D 0.35; B, C 0.15)', [.35, .15, .15, .35]),
                      ('smoothed favoured (B, C 0.35; A, D 0.15)', [.15, .35, .35, .15]),
                      ('Sawires-type (A 0.6, C 0.4)', [.6, 1e-9, .4, 1e-9])):
        w = np.array(pri) * np.exp((L - L[0]) / nobs)
        var['Tempered, prior ' + name] = w / w.sum()
    wv = pd.DataFrame(var, index=res.index).T.round(3)
    wv.to_csv(os.path.join(OUT, 'test_weight_variants.csv'))
    print(wv.to_string())

    # ---- the shortfall: rate of Mw >= 5 by period and catalogue source ----
    per = [(1975, 1990), (1990, 2001), (2001, 2007), (2007, 2011), (2011, t1)]
    rr = []
    for a, b in per:
        e = cat[(cat.mw >= 5.0) & (cat.t >= a) & (cat.t < b)]
        rr.append(dict(period='%d–%d' % (a, b), years=round(b - a, 1), n=len(e),
                       rate=round(len(e) / (b - a), 2),
                       n_sawires=int((e.source == 'sawires').sum()), n_comcat=int((e.source == 'comcat').sum()),
                       rate_M55=round((e.mw >= 5.5).sum() / (b - a), 2), rate_M6=round((e.mw >= 6.0).sum() / (b - a), 2)))
    rp = pd.DataFrame(rr)
    rp.to_csv(os.path.join(OUT, 'test_rates_by_period.csv'), index=False)
    print(rp.to_string(index=False))


if __name__ == '__main__':
    main()
