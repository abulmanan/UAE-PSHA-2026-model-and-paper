"""
Builds the complete OpenQuake model of model_v2/model from the data in this
folder, in the order that the steps depend on each other:

  1  step2_sources_v2.py      crustal models A-D, test, weights
  2  copy ssm/sm_*.xml        -> ../model/ssm
  3  crustal weights          -> ../model/ssmLT.xml (from weights.json)
  4  step3_makran_and_uae_faults_v2.py   Makran branches and weights, UAE faults
  5  make_v2_jobs.py, make_review2_jobs.py   grid, long-period, deaggregation
                              and sensitivity jobs (../model/sens is rebuilt)
  6  verify_model.py          checks of the finished model (must pass)

The catalogue (data/catalogue_*.csv) is made separately by
make_catalogue_sawires.py from the published spreadsheet.

Usage (OpenQuake python):  python build_model.py
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.abspath(os.path.join(HERE, '..', 'model'))
BRANCH = {'A': 'A_zones', 'B': 'B_faults_smoothed', 'C': 'C_adaptive', 'D': 'D_zones_faults'}


def run(script, *args, log=None):
    print('---', script, *args)
    env = dict(os.environ, PYTHONIOENCODING='utf8')
    out = subprocess.run([sys.executable, os.path.join(HERE, script), *args], cwd=HERE, env=env,
                         capture_output=True, text=True, encoding='utf8', errors='replace')
    text = '\n'.join(l for l in (out.stdout + out.stderr).splitlines()
                     if 'Warning' not in l and 'warn(' not in l)
    if log:
        open(os.path.join(HERE, log), 'w', encoding='utf8').write(text + '\n')
    print(text if script == 'verify_model.py' else text[-2500:])
    if out.returncode:
        sys.exit('%s failed (exit code %d)' % (script, out.returncode))


def main():
    run('step2_sources_v2.py', log='step2_v2_log.txt')
    for fn in os.listdir(os.path.join(HERE, 'ssm')):
        if fn.startswith('sm_') and fn.endswith('.xml'):
            shutil.copy2(os.path.join(HERE, 'ssm', fn), os.path.join(MODEL, 'ssm', fn))
    w = json.load(open(os.path.join(HERE, 'weights.json')))['weights']
    w = {k: round(float(v), 3) for k, v in w.items()}
    big = max(w, key=w.get)
    w[big] = round(w[big] + 1 - sum(w.values()), 3)
    lt = os.path.join(MODEL, 'ssmLT.xml')
    s = open(lt, encoding='utf8').read()
    for k, v in w.items():
        s, n = re.subn(r'(branchID="%s">.*?<uncertaintyWeight>)[\d.]+' % BRANCH[k], r'\g<1>%s' % v, s, flags=re.S)
        assert n == 1, k
    open(lt, 'w', encoding='utf8').write(s)
    print('crustal weights written to ssmLT.xml:', w)
    run('step3_makran_and_uae_faults_v2.py', MODEL, os.path.join(HERE, 'data', 'catalogue_declustered.csv'),
        os.path.join(HERE, 'sawires_zones_revised.xml'), log='step3_v2_log.txt')
    run('make_v2_jobs.py')
    run('make_review2_jobs.py')
    run('verify_model.py', MODEL)


if __name__ == '__main__':
    main()
