"""
Conditional L-test and S-test of the pseudo-prospective test with the number of
events fixed (Zechar et al. 2010; Werner et al. 2011).

review2_tests.py draws the simulated catalogues of these two tests with a
Poisson number of events in every cell, so that their total number varies.
Here every simulated catalogue has exactly the observed number of events,
distributed over the cells (and magnitude bins) in proportion to the forecast,
as in the M-test of review2_tests.py. The forecasts, the observed
log-likelihoods and the N- and M-tests are those of review2_tests.py
(results/test_consistency.csv) and are not repeated.

Writes  results/test_consistency_fixedN.csv
Usage (OpenQuake python):  python review2_tests_fixedN.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review2_tests as rv  # noqa: E402

s2 = rv.s2
OUT = os.path.join(HERE, '..', 'results')
NSIM = 10000
rng = np.random.default_rng(20261204)


def main():
    cat, cells, fc = rv.build()
    t0, t1 = s2.T_TRAIN, s2.T_END
    dur = t1 - t0
    test = cat[(cat.mw >= s2.M_BINS[0]) & (cat.t >= t0) & (cat.t < t1)]
    nb = len(s2.M_BINS) - 1
    mbin = np.digitize(test.mw.values, s2.M_BINS) - 1
    ncell = len(cells)
    obs = np.zeros((ncell, nb))
    np.add.at(obs, (test.cell.values, mbin), 1)
    nobs = int(obs.sum())

    rows = []
    for k, f in fc.items():
        rate = [f(m) for m in s2.M_BINS[:-1]] + [np.zeros(ncell)]
        lam = np.stack([(rate[j] - rate[j + 1]) * dur for j in range(nb)], axis=1)   # cell x mbin
        # rate-normalised forecast (scaled to the observed number)
        lamn = lam * nobs / lam.sum()
        # conditional L-test: N_obs events over cells x magnitude bins
        L_obs = rv.ll_counts(lamn.ravel(), obs.ravel())
        sim = rng.multinomial(nobs, lamn.ravel() / lamn.sum(), size=NSIM).astype(float)
        L_sim = rv.ll_counts(lamn.ravel()[None, :], sim)
        # S-test: N_obs events over the cells (forecast summed over magnitudes)
        sp = lamn.sum(axis=1)
        S_obs = rv.ll_counts(sp, obs.sum(axis=1))
        sim_s = rng.multinomial(nobs, sp / sp.sum(), size=NSIM).astype(float)
        S_sim = rv.ll_counts(sp[None, :], sim_s)
        rows.append(dict(model=k, N_obs=nobs, cL_gamma=float((L_sim <= L_obs).mean()),
                         S_zeta=float((S_sim <= S_obs).mean()), L_norm=L_obs, S_ll=S_obs))
    res = pd.DataFrame(rows).set_index('model')
    res.round(4).to_csv(os.path.join(OUT, 'test_consistency_fixedN.csv'))
    print(res.round(3).to_string())


if __name__ == '__main__':
    main()
