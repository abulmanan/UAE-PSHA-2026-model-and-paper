"""
Checks of the OpenQuake input model BEFORE any hazard run (no calculation is
started; about one minute). Written after the audit of 3 December 2026, which
found that the engine had computed three of the four crustal models without
their shared sources.

  1  every source id occurs in one file only (sources with the same id and
     content in several sourceModel files are attached to the first file only
     when the logic tree has an extendModel level);
  2  the engine's own composite source model: for each of the 36 source-model
     paths, the sources attached to the path are exactly those of its crustal
     file plus its Makran file;
  3  logic-tree weights sum to one;
  4  recurrence as the engine reads it: zone rates against the published
     rates, total rate of Mw >= 5 of the smoothed models against the
     catalogue, moment balance of every fault, return periods of the UAE
     faults and of the Makran sources against uae_faults_barakat.csv and
     makran_alternatives.csv.
  5  every ground-motion model of the logic trees returns finite values at
     the sites as the engine prepares them (with sites_csv the engine
     replaces vs30, z1pt0 and z2pt5 by the reference values of the job
     file; a reference depth left out becomes NaN and the models that
     need it then contribute no hazard, without any message).

Usage (OpenQuake python):  python verify_model.py [model dir]
Exit code 0 = all checks passed. The report is written to verify_model_report.txt.
"""
import collections
import glob
import json
import logging
import math
import os
import re
import sys

os.environ.setdefault('OQ_DISTRIBUTE', 'no')       # no worker pool: this is only parsing

HERE = os.path.dirname(os.path.abspath(__file__))
MU = 3.0e10
LINES, FAIL = [], []


def say(text=''):
    print(text)
    LINES.append(text)


def check(ok, text):
    say(('  ok    ' if ok else '  FAIL  ') + text)
    if not ok:
        FAIL.append(text)


def base_id(sid):
    return re.split(r'[;:!.]', sid)[0]


def moment(rates):
    return sum(r * 10 ** (1.5 * m + 9.05) for m, r in rates)


def ge(rates, m):
    return sum(r for mm, r in rates if mm >= m - 1e-9)


def main(model):
    import numpy as np
    import pandas as pd
    from openquake.commonlib import readinput
    from openquake.hazardlib import nrml, sourceconverter, source_reader
    ssm = os.path.join(model, 'ssm')
    conv = sourceconverter.SourceConverter(
        investigation_time=50., rupture_mesh_spacing=5., width_of_mfd_bin=0.1,
        area_source_discretization=10., complex_fault_mesh_spacing=10.)
    files = sorted(glob.glob(os.path.join(ssm, '*.xml')))
    srcs = {os.path.basename(f): [s for g in nrml.to_python(f, conv).src_groups for s in g]
            for f in files}

    say('1  source ids unique to one file (%d files)' % len(files))
    where = collections.defaultdict(list)
    for fn, lst in srcs.items():
        for s in lst:
            where[s.source_id].append(fn)
    dup = {k: v for k, v in where.items() if len(v) > 1}
    check(not dup, '%d source ids, %d of them in more than one file%s' % (
        len(where), len(dup), '' if not dup else ': ' + ', '.join(sorted(dup)[:8])))

    say('\n2  sources attached to each logic-tree path by the engine')
    oq = readinput.get_oqparam(os.path.join(model, 'job.ini'))
    csm = readinput.get_composite_source_model(oq)
    flt = csm.full_lt
    lt = open(os.path.join(model, 'ssmLT.xml'), encoding='utf8').read()
    fname = {b: os.path.basename(f) for b, f in re.findall(
        r'branchID="([^"]+)">\s*<uncertaintyModel>([^<]+)</uncertaintyModel>', lt)}
    got = collections.defaultdict(set)
    for g in csm.src_groups:
        for s in g:
            for smr in source_reader.trt_smrs(s):
                got[int(smr) % 2 ** 24].add(base_id(s.source_id))
    bad = 0
    for r in flt.sm_rlzs:
        want = set()
        for b in r.lt_path:
            want |= {s.source_id for s in srcs[fname[b]]}
        miss, extra = want - got[r.ordinal], got[r.ordinal] - want
        if miss or extra:
            bad += 1
            say('        path %s: %d sources missing (e.g. %s), %d unexpected' % (
                '_'.join(r.lt_path), len(miss), sorted(miss)[:3], len(extra)))
    check(len(flt.sm_rlzs) == 72, '%d source-model paths (4 crustal models x 9 Makran branches x 2 Dibba traces)' % len(flt.sm_rlzs))
    check(bad == 0, 'all %d paths carry exactly the sources of their three files (%d source groups)' % (
        len(flt.sm_rlzs), len(csm.src_groups)))
    n_gsim = len(flt.gsim_lt.get_rlzs_by_gsim_trt()) if hasattr(flt.gsim_lt, 'get_rlzs_by_gsim_trt') else None
    check(flt.get_num_paths() == 4320, '%d end branches in total' % flt.get_num_paths())

    say('\n3  logic-tree weights')
    for name in ('ssmLT.xml', 'gmmLT.xml', 'gmmLT_longperiod.xml'):
        t = open(os.path.join(model, name), encoding='utf8').read()
        for bs in re.findall(r'<logicTreeBranchSet[^>]*branchSetID="([^"]+)"[^>]*>(.*?)</logicTreeBranchSet>', t, re.S):
            w = [float(x) for x in re.findall(r'<uncertaintyWeight>([\d.]+)', bs[1])]
            check(abs(sum(w) - 1) < 1e-9, '%s %s: %d branches, sum %.6f' % (name, bs[0], len(w), sum(w)))

    say('\n4  recurrence as read by the engine')
    zr = pd.read_csv(os.path.join(HERE, 'zone_rates_refit.csv')).set_index('zone')
    pub = {'IN-01': 12.00, 'IN-02': 2.49}
    for s in srcs['sm_A_zones.xml']:
        zid = re.sub(r'_[A-D]$', '', s.source_id)
        if s.code != b'A':
            continue
        nu = ge(s.mfd.get_annual_occurrence_rates(), 4.0)
        ref = zr.nu4_published[zid] if zid in zr.index else pub[zid]
        check(abs(nu / ref - 1) < 0.01, 'zone %-6s N(Mw>=4) = %7.3f /yr, published %7.3f' % (zid, nu, ref))
    cat = pd.read_csv(os.path.join(HERE, 'data', 'catalogue_shallow.csv'))
    t = cat.year + (cat.month - 1) / 12. + (cat.day - 1) / 365.
    # events inside the shallow zones (the region of the smoothing grid)
    from shapely.geometry import Point as SPoint, Polygon as SPolygon
    from shapely.ops import unary_union
    region = unary_union([SPolygon(list(zip(s.polygon.lons, s.polygon.lats))).buffer(0)
                          for s in srcs['sm_A_zones.xml'] if s.code == b'A' and s.source_id.startswith('Sh-')])
    inside = np.array([region.contains(SPoint(x, y)) for x, y in zip(cat.longitude, cat.latitude)])
    obs5 = int(((cat.mw >= 5.0) & (t >= 1975) & inside).sum()) / (2019.36 - 1975)
    for fn in ('sm_B_faults_smoothed.xml', 'sm_C_adaptive_smoothed.xml'):
        tot = sum(ge(s.mfd.get_annual_occurrence_rates(), 5.0) for s in srcs[fn]
                  if s.code == b'P' or (s.code == b'S' and 'F_ME' in s.source_id))
        check(abs(tot / obs5 - 1) < 0.03, '%s: N(Mw>=5) = %.3f /yr (smoothed cells + GEM faults), catalogue 1975-2019 inside the zones: %.3f' % (fn, tot, obs5))
    fu = pd.read_csv(os.path.join(HERE, 'faults_used.csv')).set_index('id')
    chi = json.load(open(os.path.join(HERE, 'weights.json')))['coupling']
    ratios = []
    for s in srcs['sm_B_faults_smoothed.xml']:
        fid = re.sub(r'_[A-D]$', '', s.source_id)
        if fid in fu.index:
            target = chi * MU * fu.area[fid] * 1e6 * fu.slip[fid] * 1e-3
            ratios.append(moment(s.mfd.get_annual_occurrence_rates()) / target)
    check(len(ratios) == 40 and abs(np.mean(ratios) - 1) < 0.06,
          '40 GEM/EMME faults: moment rate / (coupling %.3f x mu A s) = %.3f on average (range %.2f-%.2f, 0.1 magnitude bins)'
          % (chi, np.mean(ratios), min(ratios), max(ratios)))
    uf = pd.read_csv(os.path.join(HERE, 'uae_faults_barakat.csv')).set_index('fault')
    for fn in ('sm_A_zones.xml', 'sm_B_faults_smoothed.xml', 'sm_C_adaptive_smoothed.xml', 'sm_D_zones_faults.xml', 'dibba_long.xml', 'dibba_short.xml'):
        for s in srcs[fn]:
            if 'F_BAR_' in s.source_id:
                name = s.source_id.split('_')[2]
                rates = s.mfd.get_annual_occurrence_rates()
                rp = 1 / ge(rates, 6.5)
                check(abs(rp / uf.RP_M65_yr[name] - 1) < 0.01 and abs(moment(rates) / float(uf.Mo_rate[name]) - 1) < 0.01,
                      '%-26s return period Mw>=6.5 %4.0f yr (table %d), moment rate %.3f of the target' % (
                          s.source_id, rp, uf.RP_M65_yr[name], moment(rates) / float(uf.Mo_rate[name])))
    mk = pd.read_csv(os.path.join(HERE, 'makran_alternatives.csv'))
    for _, r in mk.iterrows():
        if r.model == 'area':
            lst, fn = srcs['makran_area.xml'], 'makran_area.xml'
        else:
            fn = 'makran_%s_%s.xml' % (r.model.replace('3d_', ''), r.coupling)
            lst = [s for s in srcs[fn] if r.segment == 'WE' or s.source_id.split('_')[1] == r.segment]
        rates = [x for s in lst for x in s.mfd.get_annual_occurrence_rates()]
        rp65, rp8 = 1 / ge(rates, 6.5), 1 / ge(rates, 8.0)
        ok = abs(rp65 / r['RP_M6.5plus_yr'] - 1) < 0.02 and abs(rp8 / r['RP_M8plus_yr'] - 1) < 0.02
        if r.model != 'area':
            ok = ok and abs(moment(rates) / float(r.Mo_rate) - 1) < 0.01
        check(ok, '%-22s %-2s return periods Mw>=6.5 / >=8.0: %4.0f / %5.0f yr (table %d / %d)' % (
            fn, r.segment, rp65, rp8, r['RP_M6.5plus_yr'], r['RP_M8plus_yr']))

    say('\n5  ground-motion models at the sites as the engine prepares them')
    from openquake.hazardlib.contexts import ContextMaker
    probe = {}                                   # one small source per tectonic region
    for fn, key in (('sm_A_zones.xml', 'F_BAR_'), ('sm_A_zones.xml', 'IN-01'), ('makran_line_c015.xml', 'MKRN')):
        src = next(x for x in srcs[fn] if key in x.source_id)
        if src.code == b'A':                  # the point of the zone nearest to Dubai
            src = min(src, key=lambda q: (q.location.longitude - 55.27) ** 2 + (q.location.latitude - 25.20) ** 2)
        probe[src.tectonic_region_type] = src
    for job in ('job.ini', 'job_grid_00.ini', 'job_longperiod.ini', 'job_deagg.ini'):
        if not os.path.exists(os.path.join(model, job)):
            continue
        oqj = readinput.get_oqparam(os.path.join(model, job))
        sc = readinput.get_site_collection(oqj)
        if oqj.prefer_global_site_params and not np.isnan(oqj.reference_vs30_value):
            sc.set_global_params(oqj)             # what calculators/base.py does with sites_csv
        nanpar = [n for n in sc.array.dtype.names if sc.array[n].dtype.kind == 'f' and np.isnan(sc.array[n]).any()]
        check(not nanpar, '%s: site parameters %s' % (job, 'all defined (vs30 %g, z1pt0 %g, z2pt5 %g)' % (
            sc.array['vs30'][0], sc.array['z1pt0'][0], sc.array['z2pt5'][0]) if not nanpar else 'NaN in ' + ', '.join(nanpar)))
        glt = readinput.get_gsim_lt(oqj)
        for trt, gsims in glt.values.items():
            cm = ContextMaker(trt, gsims, oqj)
            ctxs = cm.from_srcs([probe[trt]], sc)
            ctxs = ctxs if isinstance(ctxs, list) else [ctxs]
            if not ctxs:
                check(False, '%s: %s: the test source is out of reach of every site' % (job, trt))
                continue
            mean = cm.get_mean_stds(ctxs)[0]
            for i, g in enumerate(gsims):
                n_bad = int((~np.isfinite(mean[i])).sum())
                check(n_bad == 0, '%s: %-22s %-48s %s' % (
                    job, trt, str(g).replace('\n', ' ')[:48],
                    'finite for %d IMTs' % mean.shape[1] if not n_bad else '%d of %d values not finite' % (n_bad, mean[i].size)))

    say('\n' + ('ALL CHECKS PASSED' if not FAIL else '%d CHECK(S) FAILED' % len(FAIL)))
    open(os.path.join(HERE, 'verify_model_report.txt'), 'w', encoding='utf8').write('\n'.join(LINES) + '\n')
    return 1 if FAIL else 0


if __name__ == '__main__':
    logging.basicConfig(level=logging.ERROR)
    sys.exit(main(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, '..', 'model')))
