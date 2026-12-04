"""
Step-by-step reconciliation of the 475-year PGA of this study with Sawires
et al. (2020, Table 5): the choices of Sawires et al. are introduced one at a
time by re-weighting the branches of the city run. The zones already carry
the published activity rates of Sawires et al. (2019).

  0  this study (mean of the logic tree)
  1  + source-model weights of Sawires et al.: zones 0.6 (Sawires 0.4 and
       El-Hussain 0.2, both area zones -> model A), smoothed seismicity 0.4 (C)
  2  + Makran as area zone only (M3)
  3  + ground-motion weights: Iranian model 2/3, ASK14 1/3; intraslab Zhao (2006)

Writes results/reconcile_sawires.csv
Usage (OpenQuake python):  python reconcile_sawires.py <city calc>
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import postprocess as pp           # noqa: E402

OUT = os.path.join(HERE, '..', 'results')
ASC, SLAB = 'Active Shallow Crust', 'Subduction IntraSlab'
SAWIRES20_475 = {'AbuDhabi': .05, 'Dubai': .09, 'Sharjah': .10, 'Ajman': .11, 'UmmAlQuwain': .12,
                 'RasAlKhaimah': .13, 'Fujairah': .13, 'AlAin': .07}
STEPS = ['0 This study', '1 Sawires source weights', '2 Makran as area zone', '3 Sawires ground-motion weights']


def weights(info, gname, crust=None, mak=None, asc=None, slab=None):
    w = info.weight.values.copy()
    for col, new in (('crust', crust), ('mak', mak)):
        if new is not None:
            old = info.groupby(col).weight.sum()
            w = w * info[col].map(lambda k: new.get(k, 0.) / old[k]).values
    for trt, fn in ((ASC, asc), (SLAB, slab)):
        if fn is not None:
            old = info.groupby(trt).weight.sum()
            w = w * info[trt].map(lambda g: fn(gname[g][1]) / old[g]).values
    return w / w.sum()


def pga475(hc, levels, w):
    mc = np.einsum('r,nrml->nml', w, hc)
    return [pp.gm_at_rp(mc[i, 0], levels['PGA'], 475) for i in range(mc.shape[0])]


def main(base):
    ds, hc, imts, levels, info, gname, trts = pp.load(base)
    assert imts[0] == 'PGA'
    src = {'A_zones': .6, 'C_adaptive': .4}
    area = {'mk_area': 1.}
    gm = lambda g: 2 / 3. if 'Zafarani' in g else 1 / 3. if 'Abrahamson' in g else 0.
    zhao = lambda g: 1. if 'Zhao' in g else 0.
    res = {STEPS[0]: pga475(hc, levels, info.weight.values / info.weight.sum()),
           STEPS[1]: pga475(hc, levels, weights(info, gname, src)),
           STEPS[2]: pga475(hc, levels, weights(info, gname, src, area)),
           STEPS[3]: pga475(hc, levels, weights(info, gname, src, area, gm, zhao))}
    df = pd.DataFrame(res, index=pp.CITIES)
    df['Sawires et al. (2020)'] = pd.Series(SAWIRES20_475)
    df.index.name = 'city'
    df.round(4).to_csv(os.path.join(OUT, 'reconcile_sawires.csv'))
    print(df.round(3).to_string())
    print(df.div(df['Sawires et al. (2020)'], axis=0).round(2).to_string())


if __name__ == '__main__':
    main(sys.argv[1])
