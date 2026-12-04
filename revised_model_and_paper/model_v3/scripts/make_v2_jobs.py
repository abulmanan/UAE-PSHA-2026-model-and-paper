"""
Job files of the v2 runs (model_v2/model), written next to job.ini (cities):

  job_grid_XX.ini      rock grid, 10 chunks of 281 sites (as the published grid)
  job_longperiod.ini   cities, SA(3)-SA(8) with the GMPEs defined to 8 s
                       (Zafarani et al. 2018 and Zhao et al. 2006 removed,
                       their weight redistributed in proportion)
  job_srccontrib.ini   cities, contribution of every source to the mean hazard
                       (disagg_by_src)
  job_deagg.ini        cities, magnitude-distance-epsilon deaggregation at
                       2 % and 10 % in 50 yr, mean over all realisations
  sens/<case>/         coupling and fault-Mmax sensitivity copies of the model

Usage (OpenQuake python):  python make_v2_jobs.py
"""
import json
import math
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import step3_makran_and_uae_faults_v2 as s3      # noqa: E402  (recurrence of the UAE faults)


HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, '..', 'model')
REPO = os.path.join(HERE, '..', '..')
CITY = open(os.path.join(MODEL, 'job.ini'), encoding='utf8').read()


def job(text, **sub):
    for k, v in sub.items():
        text = re.sub(r'(?m)^%s = .*$' % k, '%s = %s' % (k, v), text)
    return text


def no_rlzs(text):
    return text.replace('individual_rlzs = true', 'individual_rlzs = false')


# ------------------------------------------------------------ grid chunks
with zipfile.ZipFile(os.path.join(REPO, 'build_scripts_and_data.zip')) as z:
    grid = z.read('job_chunk_00.ini').decode('utf8')
    # the template predates the reference basin depths of job.ini (without them the
    # engine sets z1pt0 and z2pt5 to NaN): take the site settings of the city job
    SITE = r'(?ms)^\[site_params\].*?(?=^\[)'
    site = re.search(SITE, CITY).group(0)
    grid, n = re.subn(SITE, lambda m: site, grid)
    assert n == 1
    os.makedirs(os.path.join(MODEL, 'chunks'), exist_ok=True)
    for i in range(10):
        open(os.path.join(MODEL, 'chunks', 'sites_%02d.csv' % i), 'wb').write(
            z.read('rock_grid_chunks/sites_%02d.csv' % i))
        open(os.path.join(MODEL, 'job_grid_%02d.ini' % i), 'w', encoding='utf8').write(
            grid.replace('chunk 00', 'chunk %02d (v2)' % i)
                .replace('sites_00', 'sites_%02d' % i))

# ------------------------------------------------------------ long periods
LP = '''{
    "SA(3.0)": logscale(0.0002, 1.5, 30),
    "SA(4.0)": logscale(0.0001, 1.0, 30),
    "SA(5.0)": logscale(0.0001, 1.0, 30),
    "SA(6.0)": logscale(0.0001, 1.0, 30),
    "SA(7.5)": logscale(0.0001, 0.8, 30),
    "SA(8.0)": logscale(0.0001, 0.8, 30)}'''
lp = re.sub(r'intensity_measure_types_and_levels = \{.*?\}',
            'intensity_measure_types_and_levels = ' + LP, CITY, flags=re.S)
lp = no_rlzs(job(lp, description='UAE-PSHA-2026 v2 long periods (GMPEs defined to 8 s) - 8 cities, rock',
                 gsim_logic_tree_file='gmmLT_longperiod.xml', export_dir='./out_longperiod'))
open(os.path.join(MODEL, 'job_longperiod.ini'), 'w', encoding='utf8').write(lp)
g = open(os.path.join(MODEL, 'gmmLT.xml'), encoding='utf8').read()
g = re.sub(r'\s*<logicTreeBranch branchID="asc_zaf">.*?</logicTreeBranch>', '', g, flags=re.S)
g = re.sub(r'\s*<logicTreeBranch branchID="slab_z06">.*?</logicTreeBranch>', '', g, flags=re.S)
asc = {'asc_ask': 0.33, 'asc_k20_lo': 0.068, 'asc_k20_ce': 0.204, 'asc_k20_hi': 0.068}
tot = sum(asc.values())
new = {k: round(v / tot, 4) for k, v in asc.items()}
new['asc_ask'] = round(1 - sum(v for k, v in new.items() if k != 'asc_ask'), 4)
for k, v in list(new.items()) + [('slab_p20', 0.3333), ('slab_k20', 0.3333), ('slab_ag20', 0.3334)]:
    g, n = re.subn(r'(branchID="%s">.*?<uncertaintyWeight>)[\d.]+' % k, r'\g<1>%s' % v, g, flags=re.S)
    assert n == 1, k
open(os.path.join(MODEL, 'gmmLT_longperiod.xml'), 'w', encoding='utf8').write(g)

# ------------------------------------------------------------ source contributions
DIS_IMT = '''{
    "PGA":     logscale(0.001, 3.0, 30),
    "SA(0.2)": logscale(0.001, 5.0, 30),
    "SA(1.0)": logscale(0.0005, 3.0, 30),
    "SA(2.0)": logscale(0.0002, 2.0, 30)}'''
sc = re.sub(r'intensity_measure_types_and_levels = \{.*?\}',
            'intensity_measure_types_and_levels = ' + DIS_IMT, CITY, flags=re.S)
sc = no_rlzs(job(sc, description='UAE-PSHA-2026 v2 source contributions - 8 cities, rock',
                 export_dir='./out_srccontrib', quantile_hazard_curves=''))
sc = sc.replace('[output]', '[disaggregation]\ndisagg_by_src = true\n\n[output]')
open(os.path.join(MODEL, 'job_srccontrib.ini'), 'w', encoding='utf8').write(sc)

# ------------------------------------------------------------ deaggregation
de = job(sc, description='UAE-PSHA-2026 v2 deaggregation M-R-eps - 8 cities, rock',
         calculation_mode='disaggregation', export_dir='./out_deagg')
de = de.replace('disagg_by_src = true\n',
                'poes_disagg = 0.02 0.10\nmag_bin_width = 0.5\ndistance_bin_width = 25\n'
                '# one lon-lat bin: only Mag_Dist_Eps and TRT are used, and with all\n'
                '# 4,320 realisations kept, 1-degree bins would need ~185 GB\n'
                'coordinate_bin_width = 40.0\n'
                'num_epsilon_bins = 6\ndisagg_outputs = Mag_Dist_Eps TRT\n'
                'num_rlzs_disagg = 0\n')
de = re.sub(r'(?m)^poes = .*$', 'poes = 0.02 0.10', de)
open(os.path.join(MODEL, 'job_deagg.ini'), 'w', encoding='utf8').write(de)

# ------------------------------------------------------------ sensitivity models
# fault coupling: 95 % Poisson interval of the 8 calibrating events (1920-2019)
w = json.load(open(os.path.join(HERE, 'weights.json')))
c0 = w['coupling']
lo8, hi8 = 3.454, 15.763        # 95 % Poisson interval for n = 8
cases = {'coupling_low': dict(cpl=c0 * lo8 / 8), 'coupling_high': dict(cpl=min(1.0, c0 * hi8 / 8)),
         'fault_mmax_minus': dict(dm=-0.3), 'fault_mmax_plus': dict(dm=+0.3)}
MU, MMIN = 3.0e10, 6.5


def uae_mfd(fid, cpl, dm):
    """incremental Youngs-Coppersmith MFD of a UAE fault (id F_BAR_<name>_<model>)
    for a coupling cpl, with the whole distribution shifted by dm magnitude
    units at constant moment rate"""
    f = s3.BARAKAT_FAULTS[fid.split('_')[2]]
    area = s3.km_length(f['trace']) * (s3.FAULT_LSD - s3.FAULT_USD) / math.sin(math.radians(f['dip']))
    mo = cpl * MU * area * 1e6 * f['slip'] * 1e-3
    return s3.yc(s3.M_MIN_FAULT + dm, s3.B_FAULT, f['mmax'] + dm, mo)[0]




for name, p in cases.items():
    d = os.path.join(MODEL, 'sens', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(MODEL, d, ignore=shutil.ignore_patterns('sens', 'chunks', 'out_*', 'job_*', '*.hdf5'))
    for fn in ('sm_A_zones.xml', 'sm_B_faults_smoothed.xml', 'sm_C_adaptive_smoothed.xml', 'sm_D_zones_faults.xml', 'dibba_long.xml', 'dibba_short.xml'):
        path = os.path.join(d, 'ssm', fn)
        s = open(path, encoding='utf8').read()

        def repl(m):
            blk, fid = m.group(0), m.group(1)
            if fid.startswith('F_BAR_'):
                # Youngs-Coppersmith MFD of the two UAE faults: scale the moment
                # rate with the coupling, or shift the whole distribution (minimum
                # and characteristic magnitude, Mmax = characteristic + 0.25) at
                # constant moment rate
                new, n = re.subn(r'<incrementalMFD.*?</incrementalMFD>',
                                 lambda r: uae_mfd(fid, p.get('cpl', c0), p.get('dm', 0.)), blk, flags=re.S)
                assert n == 1, fid
                return new
            mf = re.search(r'aValue="([\d.\-]+)" bValue="([\d.]+)" maxMag="([\d.]+)"', blk)
            a, b, mmax = float(mf.group(1)), float(mf.group(2)), float(mf.group(3))
            if 'cpl' in p:
                a2, mmax2 = a + math.log10(p['cpl'] / c0), mmax
            else:
                # Mmax shifted with the moment rate conserved: a from the moment balance
                mmax2 = round(max(mmax + p['dm'], MMIN + 0.2), 2)
                k = b * math.log(10) * 10 ** 9.05 / (1.5 * math.log(10) - b * math.log(10))
                unit = lambda mm: k * (10 ** ((1.5 - b) * mm) - 10 ** ((1.5 - b) * MMIN))
                a2 = a + math.log10(unit(mmax) / unit(mmax2))
            return blk.replace(mf.group(0), 'aValue="%.4f" bValue="%s" maxMag="%.2f"' % (a2, mf.group(2), mmax2))
        s2 = re.sub(r'<simpleFaultSource id="([^"]+)".*?</simpleFaultSource>', repl, s, flags=re.S)
        open(path, 'w', encoding='utf8').write(s2)
    jt = no_rlzs(job(CITY, description='UAE-PSHA-2026 v2 sensitivity %s - 8 cities, rock' % name,
                     export_dir='./out'))
    open(os.path.join(d, 'job.ini'), 'w', encoding='utf8').write(jt)
    print(name, p)
print('coupling', c0)
