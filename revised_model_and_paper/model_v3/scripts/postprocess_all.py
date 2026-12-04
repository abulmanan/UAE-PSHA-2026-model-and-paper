"""
All result tables of the paper from a finished run of model/run_all.bat.

The calculation ids are read from the engine log written by run_all.bat
(model/run_all_engine.txt; a job that was run again later, for example
model/run_deagg_engine.txt, can be given as a further log). For every job
the NEWEST calculation (highest id) that was stored completely is used.

Output (the folders the figure scripts read):
  model/postprocess_results        scenario spectra, ensemble range, branch table
  model/results_design_values      R1-R6 design values, cities and grid
  results/                         sensitivity, deaggregation, source shares, tests

Usage (OpenQuake python):  python postprocess_all.py [engine log ...]
Exit code 0 = every step ran and the branch check at the end passed.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MODEL = os.path.join(HERE, '..', 'model')
SENS = ('coupling_low', 'coupling_high', 'fault_mmax_minus', 'fault_mmax_plus', 'no_uae_faults',
        'no_faults', 'crust_cut200', 'trace_ne', 'trace_sw', 'reestimated_rates', 'elhussain_sh09')


def calc_ids(logs):
    """job name -> id of the newest calculation of that job that was stored"""
    job_of, ids = {}, {}
    for log in logs:
        if not os.path.exists(log):
            continue
        for line in open(log, encoding='utf8', errors='replace'):
            m = re.search(r'#(\d+) [\w ]+\] .* running (.+?\.ini)', line)
            if m:
                path = m.group(2).replace('\\', '/')
                name = path.split('/model/')[-1] if '/model/' in path else os.path.basename(path)
                job_of[int(m.group(1))] = name
            m = re.search(r'#(\d+) [\w ]+\] Stored .*calc_(\d+)\.hdf5', line)
            if m and int(m.group(1)) in job_of:
                ids[job_of[int(m.group(1))]] = max(int(m.group(1)), ids.get(job_of[int(m.group(1))], 0))
    return ids


def run(*args):
    print('\n##### ' + ' '.join(str(a) for a in args), flush=True)
    env = dict(os.environ, OQ_DISTRIBUTE='no', PYTHONIOENCODING='utf8')
    out = subprocess.run([sys.executable, *[str(a) for a in args]], cwd=REPO, env=env,
                         capture_output=True, text=True, encoding='utf8', errors='replace')
    text = '\n'.join(l for l in (out.stdout + out.stderr).splitlines()
                     if 'Warning' not in l and 'warn(' not in l and not l.startswith('  '))
    print(text[-1800:])
    if out.returncode:
        sys.exit('FAILED: %s (exit code %d)' % (args[0], out.returncode))


def branch_check():
    """the conditional means of the ground-motion branches must be of the same order"""
    import pandas as pd
    t = pd.read_csv(os.path.join(MODEL, 'postprocess_results', '3_tornado_branches.csv'))
    bad = []
    for (grp, city), d in t[t.group.str.startswith('GMPE')].groupby(['group', 'city']):
        r = d['PGA_2475'].min() / d['PGA_2475'].max()
        if r < 0.2:
            bad.append('%s, %s: branch values %.3f to %.3f g' % (grp, city, d['PGA_2475'].min(), d['PGA_2475'].max()))
    print('\nbranch check (2475-year PGA of each ground-motion branch, smallest / largest >= 0.2 at every city): '
          + ('passed' if not bad else 'FAILED'))
    for b in bad:
        print('   ' + b)
    return not bad


def main(logs):
    ids = calc_ids(logs)
    need = ['job.ini'] + ['job_grid_%02d.ini' % i for i in range(10)] + ['job_longperiod.ini', 'job_longperiod_rlzs.ini',
                                                                           'job_deagg.ini'] + ['sens/%s/job.ini' % s for s in SENS]
    missing = [j for j in need if j not in ids]
    print('calculations used:')
    for j in need:
        print('   %-34s %s' % (j, ids.get(j, 'MISSING')))
    if missing:
        sys.exit('no complete calculation for: ' + ', '.join(missing))
    city, deagg = ids['job.ini'], ids['job_deagg.ini']
    grid = ','.join(str(ids['job_grid_%02d.ini' % i]) for i in range(10))
    sens = {s: ids['sens/%s/job.ini' % s] for s in SENS}
    S = os.path.join('model_v3', 'scripts')
    M = os.path.join('model_v3', 'model')
    run('postprocess.py', city, os.path.join(M, 'postprocess_results'))
    run('make_design_values.py', city, os.path.join(M, 'results_design_values'))
    run('make_design_maps.py', grid, os.path.join(M, 'results_design_values'))
    run(os.path.join(S, 'weight_sensitivity.py'), city)
    run(os.path.join(S, 'rtgm_check.py'), city)
    run(os.path.join(S, 'oq_verification.py'), city, grid)
    run(os.path.join(S, 'v2_summaries.py'), 'lp', ids['job_longperiod.ini'], city)
    run(os.path.join(S, 'v2_summaries.py'), 'sens', city, *['%s=%d' % (k, sens[k]) for k in (
        'coupling_low', 'coupling_high', 'fault_mmax_minus', 'fault_mmax_plus', 'reestimated_rates', 'elhussain_sh09')])
    run(os.path.join(S, 'v2_summaries.py'), 'deagg', deagg)
    run(os.path.join(S, 'v2_summaries.py'), 'src', city, sens['no_uae_faults'], sens['no_faults'])
    run(os.path.join(S, 'review2_tests.py'))
    run(os.path.join(S, 'review2_tests_fixedN.py'))
    run(os.path.join(S, 'review2_analyses.py'), city, deagg)
    run(os.path.join(S, 'review2_runs.py'), city, sens['crust_cut200'], sens['trace_ne'], sens['trace_sw'],
        ids['job_longperiod_rlzs.ini'])
    run(os.path.join(S, 'reconcile_sawires.py'), city)
    run(os.path.join(S, 'review3_checks.py'), city, sens['no_uae_faults'], sens['no_faults'])
    with open(os.path.join(HERE, '..', 'results', 'calculations_used.csv'), 'w', encoding='utf8') as f:
        f.write('job,calc_id\n' + ''.join('%s,%d\n' % (j, ids[j]) for j in need))
    return 0 if branch_check() else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:] or [os.path.join(MODEL, 'run_all_engine.txt'), os.path.join(MODEL, 'run_deagg_engine.txt')]))
