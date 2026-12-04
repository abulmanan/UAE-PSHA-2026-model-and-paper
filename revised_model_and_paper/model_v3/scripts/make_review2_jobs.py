"""
Additional runs requested in the second review (model_v2/model):

  sens/crust_cut200/   cities, crustal sources truncated at 200 km (the
                       distance limit of Zafarani et al. 2018); all branches
                       kept, so that the cut can be applied to the Zafarani
                       branches only (review2_analyses.py)
  sens/trace_ne/       Dibba and Oman Range Frontal traces shifted 5 km
  sens/trace_sw/       perpendicular to their strike (NE and SW)
  job_longperiod_rlzs.ini   long-period tree with all branches kept (Makran
                       effect at 2-5 s)
  sens/no_uae_faults/, sens/no_faults/   source split (faults removed)
  sens/reestimated_rates/   zone rates re-estimated from the catalogue
  sens/elhussain_sh09/      Sh-09 with the rate of El-Hussain et al. (2018)

Usage (OpenQuake python):  python make_review2_jobs.py
"""
import math
import os
import re
import shutil

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, '..', 'model')
CITY = open(os.path.join(MODEL, 'job.ini'), encoding='utf8').read()
IGNORE = shutil.ignore_patterns('sens', 'chunks', 'out_*', 'job*', '*.txt', '*.bat', 'results*', 'postprocess*')
SHIFT_KM = 5.0


def copy_model(name):
    d = os.path.join(MODEL, 'sens', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(MODEL, d, ignore=IGNORE)
    return d


def write_job(d, text, desc):
    text = re.sub(r'(?m)^description = .*$', 'description = UAE-PSHA-2026 v2 %s - 8 cities, rock' % desc, text)
    text = re.sub(r'(?m)^export_dir = .*$', 'export_dir = ./out', text)
    open(os.path.join(d, 'job.ini'), 'w', encoding='utf8').write(text)


# ------------------------------------------------------------ crust cut at 200 km
d = copy_model('crust_cut200')
write_job(d, CITY.replace("{'Active Shallow Crust': 300.", "{'Active Shallow Crust': 200."),
          'crustal sources cut at 200 km')


# ------------------------------------------------------------ UAE fault traces shifted
def shift_trace(pos, az):
    """shift a lon/lat posList by SHIFT_KM towards azimuth az (deg)"""
    v = [float(x) for x in pos.split()]
    out = []
    for lon, lat in zip(v[::2], v[1::2]):
        dlat = SHIFT_KM * math.cos(math.radians(az)) / 111.195
        dlon = SHIFT_KM * math.sin(math.radians(az)) / (111.195 * math.cos(math.radians(lat)))
        out += ['%.4f' % (lon + dlon), '%.4f' % (lat + dlat)]
    return ' '.join(out)


for name, az in (('trace_ne', 60.), ('trace_sw', 240.)):      # strike ~150 deg
    d = copy_model(name)
    for fn in ('sm_A_zones.xml', 'sm_B_faults_smoothed.xml', 'sm_C_adaptive_smoothed.xml', 'sm_D_zones_faults.xml', 'dibba_long.xml', 'dibba_short.xml'):
        p = os.path.join(d, 'ssm', fn)
        s = open(p, encoding='utf8').read()

        def f(m):
            return re.sub(r'<gml:posList>([^<]+)</gml:posList>',
                          lambda r: '<gml:posList>%s</gml:posList>' % shift_trace(r.group(1), az), m.group(0))
        s, n = re.subn(r'<simpleFaultSource id="F_BAR_[^"]*".*?</simpleFaultSource>', f, s, flags=re.S)
        assert n == 1, (p, n)
        open(p, 'w', encoding='utf8').write(s)
    write_job(d, CITY.replace('individual_rlzs = true', 'individual_rlzs = false'),
              'Dibba and Oman Range Frontal traces shifted 5 km %s' % name[-2:].upper())

# ------------------------------------------------------------ source split
CR4 = ('sm_A_zones.xml', 'sm_B_faults_smoothed.xml', 'sm_C_adaptive_smoothed.xml', 'sm_D_zones_faults.xml')
NO_RLZ = CITY.replace('individual_rlzs = true', 'individual_rlzs = false')
for name, pat in (('no_uae_faults', 'F_BAR_'), ('no_faults', 'F_')):
    d = copy_model(name)
    for fn in CR4:
        p = os.path.join(d, 'ssm', fn)
        s = open(p, encoding='utf8').read()
        s = re.sub(r'\s*<simpleFaultSource id="%s[^"]*".*?</simpleFaultSource>' % pat, '', s, flags=re.S)
        open(p, 'w', encoding='utf8').write(s)
    # without the UAE faults there is no Dibba level in the logic tree
    for fn in ('dibba_long.xml', 'dibba_short.xml'):
        os.remove(os.path.join(d, 'ssm', fn))
    p = os.path.join(d, 'ssmLT.xml')
    s, n = re.subn(r'\n    <!-- Dibba fault[^\n]*-->\n    <logicTreeBranchSet uncertaintyType="extendModel" '
                   r'branchSetID="bs_dibba">.*?</logicTreeBranchSet>', '', open(p, encoding='utf8').read(), flags=re.S)
    assert n == 1, p
    open(p, 'w', encoding='utf8').write(s)
    write_job(d, NO_RLZ, 'source split: %s' % name)


# ------------------------------------------------------------ zone rates
def set_a(d, a_new):
    """replace the aValue of the zones in a_new (zone id -> a) in models A and D,
    and of Sh-08 in the Makran area source M3"""
    for fn in ('sm_A_zones.xml', 'sm_D_zones_faults.xml'):
        p = os.path.join(d, 'ssm', fn)
        s = open(p, encoding='utf8').read()
        zid = lambda m: re.sub(r'_[A-D]$', '', m.group(1))      # Sh-09_A -> Sh-09
        f = lambda m: (re.sub(r'aValue="[\d.\-]+"', 'aValue="%.4f"' % a_new[zid(m)], m.group(0))
                       if zid(m) in a_new else m.group(0))
        s = re.sub(r'<areaSource\s+id="([^"]+)".*?</areaSource>', f, s, flags=re.S)
        open(p, 'w', encoding='utf8').write(s)
    if 'Sh-08' in a_new:
        p = os.path.join(d, 'ssm', 'makran_area.xml')
        s = open(p, encoding='utf8').read()
        open(p, 'w', encoding='utf8').write(re.sub(r'aValue="[\d.\-]+"', 'aValue="%.4f"' % a_new['Sh-08'], s))


# (i) activity rates re-estimated from the catalogue with Eq. (1) (step 2)
zr = pd.read_csv(os.path.join(HERE, 'zone_rates_refit.csv')).set_index('zone')
d = copy_model('reestimated_rates')
set_a(d, zr.a_final.to_dict())
write_job(d, NO_RLZ, 'zone rates re-estimated from the catalogue')
# (ii) Oman Mountains zone Sh-09 with the rate of El-Hussain et al. (2018), zone
# Z-56: nu(Mw >= 4.0) = 0.243 /yr (b and Mmax of Sh-09 kept)
b9, m9 = zr.loc['Sh-09', 'b'], zr.loc['Sh-09', 'mmax']
d = copy_model('elhussain_sh09')
set_a(d, {'Sh-09': math.log10(0.243 / (1 - 10 ** (-b9 * (m9 - 4.0)))) + 4.0 * b9})
write_job(d, NO_RLZ, 'Sh-09 rate of El-Hussain et al. (2018)')

# ------------------------------------------------------------ long periods, all branches
lp = open(os.path.join(MODEL, 'job_longperiod.ini'), encoding='utf8').read()
lp = lp.replace('individual_rlzs = false', 'individual_rlzs = true')
lp = re.sub(r'(?m)^export_dir = .*$', 'export_dir = ./out_longperiod_rlzs', lp)
lp = re.sub(r'(?m)^description = .*$', 'description = UAE-PSHA-2026 v2 long periods, all branches kept - 8 cities, rock', lp)
open(os.path.join(MODEL, 'job_longperiod_rlzs.ini'), 'w', encoding='utf8').write(lp)
print('written')
