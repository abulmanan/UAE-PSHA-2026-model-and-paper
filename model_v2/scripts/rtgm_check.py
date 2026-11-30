"""
Risk-targeted ground motion (ASCE 7-16 Sect. 21.2.1.1, Method 2; Luco et al.
2007): independent recomputation and worked example (peer review 2.5).

Definitions used in both implementations
  hazard   mean hazard curve of the logic tree (weighted mean of the PoE in
           50 yr of all realisations), converted to annual frequency of
           exceedance lambda(x) = -ln(1 - PoE_50) / 50; log-log interpolation
           between the computed intensity levels, extrapolated beyond the last
           level with the slope of the last two levels.
  fragility lognormal in natural-log space, beta = 0.6, median theta such
           that P(collapse | x = RTGM) = 10 %: theta = RTGM exp(1.2816 beta)
  risk     annual collapse frequency  lambda_c = int lambda(x) f(x) dx
           (f = fragility density), P_c(50 yr) = 1 - exp(-50 lambda_c)
  RTGM     the x for which P_c(50 yr) = 1 % (root found with brentq)
  The RTGM is computed from the MEAN hazard curve, as in the USGS design maps,
  not as the mean of branch RTGMs.

The production code (postprocess.rtgm) integrates Phi(ln(x/theta)/beta) d lambda
by a 600-point Stieltjes sum and finds the root by bisection; this script uses
adaptive quadrature of the density form instead.

Usage (OpenQuake python):  python rtgm_check.py <city calc_id>
"""
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import integrate, optimize
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import postprocess as pp                      # noqa: E402

BETA, P10, T50 = 0.6, 0.10, 50.0
Z10 = norm.ppf(P10)                           # -1.2816


def annual(curve):
    return -np.log(np.maximum(1 - curve, 1e-15)) / T50


def lam_fun(levels, lam):
    lx, ll = np.log(levels), np.log(np.maximum(lam, 1e-30))
    slope = (ll[-1] - ll[-2]) / (lx[-1] - lx[-2])

    def f(x):
        u = math.log(x)
        if u <= lx[-1]:
            return math.exp(np.interp(u, lx, ll))
        return math.exp(ll[-1] + slope * (u - lx[-1]))
    return f


def pc50(rtgm, lamf, lo, hi):
    theta = rtgm * math.exp(-Z10 * BETA)
    dens = lambda u: lamf(math.exp(u)) * norm.pdf((u - math.log(theta)) / BETA) / BETA
    lc, _ = integrate.quad(dens, math.log(lo), math.log(hi), limit=400)
    return 1 - math.exp(-T50 * lc), lc, theta


def rtgm_independent(levels, curve):
    lamf = lam_fun(levels, annual(curve))
    lo, hi = levels[0] * 1e-2, levels[-1] * 30
    g = lambda r: pc50(r, lamf, lo, hi)[0] - 0.01
    return optimize.brentq(g, levels[0], levels[-1] * 3, xtol=1e-7), lamf, lo, hi


def main(calc):
    ds, hc, imts, levels, info, gname, trts = pp.load(calc)
    w = info.weight.values / info.weight.values.sum()
    mc = pp.mean_curve(hc, w)
    out = os.path.join(HERE, '..', 'results')
    os.makedirs(out, exist_ok=True)
    rows = []
    for i, city in enumerate(pp.CITIES):
        for imt in ('SA(0.2)', 'SA(1.0)'):
            j = imts.index(imt)
            lev, c = levels[imt], mc[i, j]
            r_prod = pp.rtgm(c, lev)
            r_ind, lamf, lo, hi = rtgm_independent(lev, c)
            uhgm = pp.gm_at_rp(c, lev, 2475)
            rows.append(dict(city=city, imt=imt, UHGM_2475=round(uhgm, 4),
                             RTGM_production=round(r_prod, 4), RTGM_independent=round(r_ind, 4),
                             diff_pct=round((r_prod / r_ind - 1) * 100, 2),
                             C_R=round(r_ind / uhgm, 3),
                             MCER=round(r_ind * pp.maxdir(pp.period(imt)), 4)))
            if city == 'Dubai':
                pc, lc, theta = pc50(r_ind, lamf, lo, hi)
                ex = pd.DataFrame({'x_g': lev, 'PoE_50yr': c, 'lambda_per_yr': annual(c)})
                xm = np.sqrt(lev[1:] * lev[:-1])
                ex['fragility_P_collapse'] = norm.cdf(np.log(lev / theta) / BETA)
                contrib = np.r_[np.nan, norm.cdf(np.log(xm / theta) / BETA) * -np.diff(annual(c))]
                ex['collapse_rate_contribution'] = contrib
                ex.to_csv(os.path.join(out, 'rtgm_worked_example_Dubai_%s.csv' % imt), index=False)
                print('Dubai %s: UHGM2475 %.4f g, RTGM %.4f g, theta %.4f g, '
                      'lambda_c %.3e /yr, Pc50 %.4f, MCER %.4f g'
                      % (imt, uhgm, r_ind, theta, lc, pc, r_ind * pp.maxdir(pp.period(imt))))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(out, 'rtgm_verification.csv'), index=False)
    print(df.to_string(index=False))


if __name__ == '__main__':
    main(sys.argv[1])
