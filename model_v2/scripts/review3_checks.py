"""
Two checks added for the submission review (results in model_v2/results):

  python review3_checks.py <base calc> <no UAE faults calc> <no faults calc>

  fault_removal_sensitivity.csv  2475-yr mean ground motion without the Dibba
      and Oman Range Frontal faults, and without any fault, as ratio to the base
  code_comparison.csv            return period at which the mean hazard curve of
      each city reaches the mapped values of the Dubai Building Code
      (S_S = 0.51 g, S_1 = 0.18 g, as geometric-mean motions S_S/1.1, S_1/1.3)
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
from v2_summaries import mean_gm              # noqa: E402

DBC = {'SA(0.2)': (0.51, 1.1), 'SA(1.0)': (0.18, 1.3)}   # mapped value, max-direction factor


def fault_removal(base, no_uae, no_faults):
    b = mean_gm(base, (2475,)).set_index('city')
    rows = []
    for name, calc in (('no_uae_faults', no_uae), ('no_faults', no_faults)):
        s = mean_gm(calc, (2475,)).set_index('city')
        for city in s.index:
            r = dict(case=name, city=city)
            for imt in ('PGA', 'SA(0.2)', 'SA(1.0)', 'SA(3.0)'):
                r[imt] = s.loc[city, imt]
                r[imt + '_ratio'] = round(s.loc[city, imt] / b.loc[city, imt], 3)
            rows.append(r)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(OUT, 'fault_removal_sensitivity.csv'), index=False)
    print(d.to_string(index=False))


def code_comparison(base):
    ds = datastore.read(int(base))
    oq = ds['oqparam']
    stats = list(oq.hazard_stats())
    hs = ds['hcurves-stats'][()]
    rows = []
    for i, city in enumerate(pp.CITIES):
        r = dict(city=city)
        for j, imt in enumerate(oq.imtls):
            if imt not in DBC:
                continue
            lev = np.array(oq.imtls[imt])
            x = DBC[imt][0] / DBC[imt][1]
            for k, st in enumerate(stats):
                lam = -np.log(1 - np.clip(hs[i, k, j], 0, 1 - 1e-15)) / 50
                ok = lam > 0
                l = np.exp(np.interp(np.log(x), np.log(lev[ok]), np.log(lam[ok])))
                r['%s %s: return period of code value (yr)' % (imt, st)] = round(1 / l)
        rows.append(r)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(OUT, 'code_comparison.csv'), index=False)
    print(d.T.to_string())


if __name__ == '__main__':
    fault_removal(*sys.argv[1:4])
    code_comparison(sys.argv[1])
