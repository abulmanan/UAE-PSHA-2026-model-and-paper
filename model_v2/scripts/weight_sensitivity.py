"""
Sensitivity of the 2475-yr mean hazard at the 8 cities to the logic-tree
weights (peer review 3.4 and 1.1-1.2), from ONE run with individual
realisations (the city job), by re-weighting the realisations:

  Makran  M0  test-based (prior x Poisson likelihood of W = 0, E = 1)
          M1  equal prior for every branch, likelihood applied
          M2  uniform coupling prior (1/3 each), likelihood applied
          M3  segmentation prior 0.5 / 0.5, likelihood applied
          M4  1945 event excluded (W = 0, E = 0), published priors
          M5  priors only (no likelihood)
  Crust   C0  test-based v2 (pseudo-prospective, this model)
          C1  published v1 weights (test with overlapping data)
          C2  equal weights

Usage (OpenQuake python):  python weight_sensitivity.py <calc_id>
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import postprocess as pp                      # noqa: E402

DUR = 2019.36 - 1920          # Mw >= 6.5 record of the Makran likelihood (step 3)
TYPE_PRIOR = {'3d': 1 / 3., 'line': 1 / 3., 'area': 1 / 3.}
SEG_PRIOR = {'seg': 0.6, 'full': 0.4}
CPL_PRIOR = {'c005': 0.3, 'c015': 0.4, 'c030': 0.3}
V1_CRUST = {'A_zones': 0.205, 'B_faults_smoothed': 0.272, 'C_adaptive': 0.298,
            'D_zones_faults': 0.225}       # published merged-catalogue weights


def makran_post(mw, seg_prior=SEG_PRIOR, cpl_prior=CPL_PRIOR, equal=False,
                nw=0, ne=1, like=True):
    post = {}
    for k, r in mw.iterrows():
        if equal:
            p = 1.0
        elif k == 'area':
            p = TYPE_PRIOR['area']
        else:
            t, c = k.split('_')
            p = (TYPE_PRIOR['3d'] * seg_prior[t] if t in seg_prior else TYPE_PRIOR['line']) * cpl_prior[c]
        ll = 0.
        if like:
            for lam, n in ((r['rate_W_M6.5'] * DUR, nw), (r['rate_E_M6.5'] * DUR, ne)):
                ll += (-lam + n * math.log(lam) - math.lgamma(n + 1)) if lam > 0 else (0. if n == 0 else -np.inf)
        post[k] = p * math.exp(ll)
    s = sum(post.values())
    return {k: v / s for k, v in post.items()}


def main(calc):
    ds, hc, imts, levels, info, gname, trts = pp.load(calc)
    mw = pd.read_csv(os.path.join(HERE, 'makran_weights.csv'), index_col=0)
    wc0, wm0 = pp.tested_weights(info)
    variants = {
        'M0 test-based (published priors)': makran_post(mw),
        'M1 equal priors': makran_post(mw, equal=True),
        'M2 uniform coupling prior': makran_post(mw, cpl_prior={k: 1 / 3. for k in CPL_PRIOR}),
        'M3 segmentation prior 0.5/0.5': makran_post(mw, seg_prior={'seg': .5, 'full': .5}),
        'M4 1945 event excluded': makran_post(mw, ne=0),
        'M5 priors only': makran_post(mw, like=False),
    }
    crust = {'C0 test-based v2': None, 'C1 v1 weights (overlapping tests)': V1_CRUST,
             'C2 equal': {c: .25 for c in pp.CRUST}}
    rows, wrows = [], []
    for (cn, wc), (mn, wmk) in [((c, w), ('M0 test-based (published priors)', None)) for c, w in crust.items()] + \
            [(('C0 test-based v2', None), (m, w)) for m, w in variants.items() if not m.startswith('M0')]:
        w = info.weight.values.copy()
        if wc is not None:
            w *= np.array([wc[c] / wc0[c] for c in info.crust])
        if wmk is not None:
            # branches in the tree; seg_c030 (< 0.001) is not in the model
            tot = sum(v for k, v in wmk.items() if 'mk_' + k in wm0)
            w *= np.array([wmk[m.replace('mk_', '')] / tot / wm0[m] for m in info.mak])
        w /= w.sum()
        mc = pp.mean_curve(hc, w)
        wt = pd.Series(w, index=info.index).groupby(info.mtype).sum()
        wrows.append(dict(case='%s | %s' % (cn, mn), **{'w_' + t: round(wt.get(t, 0), 3) for t in pp.MTYPES}))
        for i, city in enumerate(pp.CITIES):
            r = dict(case='%s | %s' % (cn, mn), city=city)
            for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(3.0)'):
                if imt in imts:
                    j = imts.index(imt)
                    r[imt] = round(pp.gm_at_rp(mc[i, j], levels[imt], 2475), 4)
            rows.append(r)
    out = os.path.join(HERE, '..', 'results')
    os.makedirs(out, exist_ok=True)
    res = pd.DataFrame(rows)
    base = res[res.case == res.case.iloc[0]].set_index('city')
    for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(3.0)'):
        res[imt + '_ratio'] = [round(r[imt] / base.loc[r.city, imt], 3) for _, r in res.iterrows()]
    res.to_csv(os.path.join(out, 'weight_sensitivity_2475.csv'), index=False)
    pd.DataFrame(wrows).to_csv(os.path.join(out, 'weight_sensitivity_makran_types.csv'), index=False)
    pd.DataFrame({k: pd.Series(v) for k, v in variants.items()}).round(4).to_csv(
        os.path.join(out, 'makran_branch_weights_variants.csv'))
    print(pd.DataFrame(wrows).to_string(index=False))
    print(res.groupby('case')[[c for c in res.columns if c.endswith('_ratio')]].agg(['min', 'max']).to_string())


if __name__ == '__main__':
    main(sys.argv[1])
