"""
Step 2 - Four competing crustal source models + statistical testing of them.

  A  Sawires et al. (2019) area zones (rates corrected)          [zones]
  B  Active faults (GEM/EMME, slip-rate based) + fixed-kernel
     smoothed background (Frankel 1995), background Mmax 6.5     [faults+smoothed]
  C  Adaptive-kernel smoothed seismicity (Helmstetter et al. 2007) [smoothed]
  D  Sawires zones truncated at Mw 6.5 + the same faults as B     [zones+faults]

All four share the Sawires intraslab zones (IN-01, IN-02) and are combined with
the explicit Makran interface (extendModel in ssmLT.xml).

Version 2 (2026-11-30), revised after peer review: no calibration data in the
test, one test with non-overlapping event populations.

Testing (CSEP-style, Schorlemmer et al. 2007; Zechar et al. 2010):
  Training period: catalogue up to the end of 2010. Every parameter that the
  catalogue determines is learnt from it, for all four models alike:
    - zone activity rates (A, D): maximum-likelihood a-value with the published
      b-value, Mmax and geometry, over the completeness windows (Weichert 1980
      with fixed b);
    - smoothed seismicity (B, C): Mw>=5.0 events 1975-2010;
    - kernel parameters: tuned on 1975-2000 -> 2001-2010;
    - fault coupling (B, D): Mw>=6.5 outside the Makran, 1920-2010.
  Test period: 2011.0 to the end of the Sawires et al. (2019) catalogue
  (12 May 2019, T_END = 2019.36), Mw>=5.0, joint Poisson log-likelihood over cells x
  magnitude bins (5.0-5.5, 5.5-6.0, 6.0-6.5, >=6.5). Each event enters the
  likelihood once.
  Weights: equal priors, w_k ~ exp(IG_k), IG_k = (L_k - L_A) / N, the
  information gain per earthquake relative to model A (Kagan & Knopoff 1987;
  Marzocchi et al. 2012).
  The test is pseudo-prospective for the rates and the coupling; the zone
  geometry, b-values and Mmax are those published by Sawires et al. (2019),
  whose catalogue overlaps the test period, and the fault traces and slip rates
  are geological. This residual retrospective element is stated in the paper.

Final source models: the zones with the published parameters of Sawires et
al. (2019); smoothed seismicity (1975-T_END) and fault coupling (1920-T_END)
from the whole catalogue. Catalogue: Sawires et al. (2019) only (no ComCat).

Version 3 (2026-12-03), after the audit of the model:
  - every source id carries the letter of its crustal model (Sh-01_A, IN-01_B,
    F_ME_IR122_D, ...). OpenQuake 3.26.2 attaches a source that is identical
    in several sourceModel files to the FIRST file only when the logic tree
    also has an extendModel level (hazardlib/source_reader.reduce_sources), so
    with shared ids models B, C and D were computed without the intraslab
    zones, the UAE faults and (D) most of their sources;
  - the smoothed rates are normalised with the truncation term of the
    Gutenberg-Richter relation, so that each cell carries the observed rate of
    Mw >= 5.0 (before: 3-11 % too low, depending on b and Mmax);
  - the 40 faults are read from data/faults_gem_emme.json when the GEM
    database file is not present;
  - the catalogue is the published one, not declustered a second time
    (make_catalogue_sawires.py);
  - the information gain is computed from the unrounded log-likelihoods.

Run with the OpenQuake python:  python step2_sources_v2.py
"""
import json
import math
import os
import re

import numpy as np
import pandas as pd
from shapely.geometry import Point as SPoint, Polygon as SPolygon, LineString
from shapely.ops import unary_union
from shapely.prepared import prep
from openquake.hazardlib.scalerel import WC1994

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, 'data')
SSM = os.path.join(HERE, 'ssm')
ZONES_XML = os.path.join(HERE, 'sawires_zones_revised.xml')
# GEM Global Active Faults database, next to the repository
FAULTS = os.environ.get('GEM_FAULTS', os.path.join(
    ROOT, '..', '..', 'gem-global-active-faults-master', 'geojson',
    'gem_active_faults_harmonized.geojson'))
FAULTS_JSON = os.path.join(DATA, 'faults_gem_emme.json')   # the selected faults, kept in the repository

# ----------------------------------------------------------------------------
# PARAMETERS
# ----------------------------------------------------------------------------
GRID = 0.2                    # smoothed-seismicity cell size [deg]
M_TEST = 5.0                  # smoothing magnitude (complete since 1975)
T_END = 2019.36               # end of the Sawires et al. (2019) catalogue (12 May 2019)
T_TRAIN = 2011.0              # training data < T_TRAIN, test data >= T_TRAIN
M_BINS = [5.0, 5.5, 6.0, 6.5, 10.0]   # magnitude bins of the likelihood test
# completeness (Mw class lower edge -> first complete year): the periods of
# Sawires et al. (2019, Table 1), whose catalogue this is, checked against the
# rates of the merged catalogue: Mw 4.5-5.0 triples after 2007; Mw 5.0-5.5 is
# complete from 1960 (1945-1960 has half the later rate); Mw >= 5.5 from 1920.
# Mw 4.0-4.5 is not used: its rate rises again after 2019 (ComCat).
COMPLETENESS = [(4.5, 2007), (5.0, 1960), (5.5, 1920), (6.0, 1920), (6.5, 1920)]
T_FAULT0 = 1920               # start of the Mw >= 6.5 record (faults, Makran)
M_BACKGROUND_MAX = 6.5        # background Mmax in models B and D
M_FAULT_MIN = 6.5             # faults carry Mw >= 6.5
MU = 3.0e10                   # shear modulus [Pa]
FAULT_MMAX_CAP = 8.0
KERNEL_C = [10., 15., 25., 35., 50., 75., 100., 150.]  # Gaussian correlation distance [km]
KERNEL_N = [1, 2, 3, 5, 8, 12, 20]         # adaptive: n-th neighbour
D_MIN = 5.0                   # minimum adaptive bandwidth [km]
FLOOR = 0.01                  # share of rate spread uniformly (no empty cells)
LAT0 = 26.0                   # projection latitude for kernel distances
# EMME fault types used (folds and plate boundaries from Bird 2003 excluded)
RAKE = {'Reverse': 90., 'Dextral': 180., 'Sinistral': 0.,
        'Dextral-Reverse': 135., 'Sinistral-Reverse': 45.,
        'Dextral-Normal': -135., 'Sinistral-Normal': -45.}


# ----------------------------------------------------------------------------
# zones
# ----------------------------------------------------------------------------
def read_zones():
    txt = open(ZONES_XML, encoding='utf8').read()
    zones = {}
    for blk in re.findall(r'<areaSource.*?</areaSource>', txt, re.S):
        zid = re.search(r'id="([^"]+)"', blk).group(1)
        xy = np.array(re.search(r'<gml:posList>(.*?)</gml:posList>', blk,
                                re.S).group(1).split(), float).reshape(-1, 2)
        g = lambda tag: float(re.search(r'<%s>\s*([\d.]+)' % tag, blk).group(1))
        mfd = re.search(r'aValue="([\d.\-]+)" bValue="([\d.]+)" '
                        r'maxMag="([\d.]+)"', blk)
        npl = re.search(r'<nodalPlane dip="([\d.]+)" probability="1.0" '
                        r'rake="([\d.\-]+)"', blk)
        zones[zid] = dict(
            xml=blk, poly=SPolygon(xy), upper=g('upperSeismoDepth'),
            lower=g('lowerSeismoDepth'), a=float(mfd.group(1)),
            b=float(mfd.group(2)), mmax=float(mfd.group(3)),
            dip=float(npl.group(1)), rake=float(npl.group(2)),
            hypo=float(re.search(r'hypoDepth depth="([\d.]+)"', blk).group(1)),
            trt=re.search(r'tectonicRegion="([^"]+)"', blk).group(1))
    return zones


def rate_above(a, b, mmax, m):
    """annual rate of M >= m for a double-truncated G-R (minMag 4)"""
    if m >= mmax:
        return 0.
    return 10 ** (a - b * m) - 10 ** (a - b * mmax)


# ----------------------------------------------------------------------------
# grid and kernels
# ----------------------------------------------------------------------------
def xy_km(lon, lat):
    return (np.asarray(lon) * 111.32 * math.cos(math.radians(LAT0)),
            np.asarray(lat) * 110.57)


def make_grid(region):
    rp = prep(region)
    x0, y0, x1, y1 = region.bounds
    lons = np.arange(math.floor(x0 / GRID) * GRID + GRID / 2, x1, GRID)
    lats = np.arange(math.floor(y0 / GRID) * GRID + GRID / 2, y1, GRID)
    cells = [(lo, la) for la in lats for lo in lons
             if rp.contains(SPoint(lo, la))]
    return np.array(cells)


def cell_index(cells, lon, lat):
    """index of the grid cell containing each point (-1 if outside)"""
    key = {(round(lo / GRID - .5), round(la / GRID - .5)): i
           for i, (lo, la) in enumerate(cells)}
    return np.array([key.get((math.floor(x / GRID), math.floor(y / GRID)), -1)
                     for x, y in zip(lon, lat)])


def smooth(cells, ev_lon, ev_lat, kind, par):
    """spatial pdf over the cells; every event contributes unit mass"""
    cx, cy = xy_km(cells[:, 0], cells[:, 1])
    ex, ey = xy_km(ev_lon, ev_lat)
    if kind == 'adaptive':
        d2 = (ex[:, None] - ex[None, :]) ** 2 + (ey[:, None] - ey[None, :]) ** 2
        d2.sort(axis=1)
        n = min(par, len(ex) - 1)
        bw = np.maximum(np.sqrt(d2[:, n]), D_MIN)
    dens = np.zeros(len(cells))
    for i in range(len(ex)):
        r2 = (cx - ex[i]) ** 2 + (cy - ey[i]) ** 2
        if kind == 'gauss':
            k = np.exp(-r2 / par ** 2)
        else:
            k = 1. / (r2 + bw[i] ** 2) ** 1.5
        dens += k / k.sum()
    dens /= dens.sum()
    return (1 - FLOOR) * dens + FLOOR / len(cells)


# ----------------------------------------------------------------------------
# faults
# ----------------------------------------------------------------------------
def first(v):
    return float(str(v).strip('()').split(',')[0])


def read_faults(region, zones, makran_poly):
    if not os.path.exists(FAULTS):
        d = json.load(open(FAULTS_JSON, encoding='utf8'))
        print('GEM database file not found: %d faults read from data/faults_gem_emme.json'
              % len(d['faults']))
        return [dict(f, trace=[tuple(c) for c in f['trace']], mid=tuple(f['mid']))
                for f in d['faults']]
    d = json.load(open(FAULTS, encoding='utf8'))
    out = []
    for f in d['features']:
        p, g = f['properties'], f['geometry']
        if p.get('catalog_name') != 'EMME' or p.get('slip_type') not in RAKE:
            continue
        if not p.get('net_slip_rate'):
            continue
        lines = [g['coordinates']] if g['type'] == 'LineString' \
            else g['coordinates']
        for k, tr in enumerate(lines):
            line = LineString([c[:2] for c in tr])
            mid = line.interpolate(0.5, normalized=True)
            if not region.contains(mid) or makran_poly.contains(mid):
                continue
            dip = first(p['average_dip'])
            usd = first(p['upper_seis_depth'])
            lsd = first(p['lower_seis_depth'])
            x, y = xy_km(*np.array(line.coords).T)
            length = float(np.sum(np.hypot(np.diff(x), np.diff(y))))
            width = (lsd - usd) / math.sin(math.radians(dip))
            rake = RAKE[p['slip_type']]
            mmax = min(WC1994().get_median_mag(length * width, rake),
                       FAULT_MMAX_CAP)
            if mmax < M_FAULT_MIN + 0.1:
                continue
            zb = [z['b'] for z in zones.values()
                  if z['trt'] == 'Active Shallow Crust' and z['poly'].contains(mid)]
            out.append(dict(
                id='F_%s%s' % (p['catalog_id'], '_%d' % k if k else ''),
                trace=list(line.coords), dip=dip, usd=usd, lsd=lsd,
                rake=rake, slip=first(p['net_slip_rate']), length=length,
                area=length * width, mmax=round(mmax, 2),
                b=zb[0] if zb else 1.0, dip_dir=p.get('dip_dir'),
                mid=(mid.x, mid.y)))
    # the database holds separate segments under one catalog_id (e.g. two
    # adjacent ME_IR30 traces): keep both, with unique source ids
    seen = {}
    for f in out:
        seen[f['id']] = seen.get(f['id'], 0) + 1
        if seen[f['id']] > 1:
            f['id'] += '_%d' % seen[f['id']]
    # keep the selection in the repository (traces already oriented)
    json.dump(dict(note='faults selected from the GEM Global Active Faults database (EMME) by '
                        'step2_sources_v2.read_faults; traces ordered so that the fault dips to the right',
                   faults=[dict(f, trace=[list(c) for c in orient(f['trace'], f['dip_dir'])],
                                dip_dir=None, mid=list(f['mid'])) for f in out]),
              open(FAULTS_JSON, 'w', encoding='utf8'), indent=0)
    return out


def zone_a(zone, cat, t_end):
    """maximum-likelihood a-value of a zone for fixed b and Mmax (Weichert
    1980 with fixed b): observed count / expected count per unit 10^a over
    the completeness windows [m_i, m_i+1) x [year_i, t_end)"""
    b, mmax = zone['b'], zone['mmax']
    g = lambda m: 10 ** (-b * min(m, mmax)) - 10 ** (-b * mmax)
    edges = [m for m, _ in COMPLETENESS] + [10.0]
    n_obs, unit = 0, 0.
    inside = cat[zone['in']]
    for (m0, y0), m1 in zip(COMPLETENESS, edges[1:]):
        if m0 >= mmax or y0 >= t_end:
            continue
        sel = inside[(inside.mw >= m0) & (inside.mw < m1) &
                     (inside.t >= y0) & (inside.t < t_end)]
        n_obs += len(sel)
        unit += (t_end - y0) * (g(m0) - g(m1))
    return math.log10(max(n_obs, 0.5) / unit), n_obs


def refit_zones(crust, cat, t_end):
    """copy of the crustal zones with a-values learnt from cat up to t_end"""
    out = {}
    for k, z in crust.items():
        a, n = zone_a(z, cat, t_end)
        out[k] = dict(z, a=a, n_fit=n,
                      xml=re.sub(r'aValue="[\d.\-]+"', 'aValue="%.4f"' % a, z['xml']))
    return out


def orient(trace, dip_dir):
    """OpenQuake: the fault dips to the right of the trace direction"""
    if not dip_dir or dip_dir in ('', 'None'):
        return trace
    az = {'N': 0, 'NE': 45, 'E': 90, 'SE': 135, 'S': 180, 'SW': 225,
          'W': 270, 'NW': 315}.get(str(dip_dir).upper())
    if az is None:
        return trace
    (x0, y0), (x1, y1) = trace[0], trace[-1]
    strike = math.degrees(math.atan2(x1 - x0, y1 - y0)) % 360
    if math.cos(math.radians(az - (strike + 90))) < 0:
        return trace[::-1]
    return trace


def fault_a(f, coupling):
    """aValue of a truncated G-R (M_FAULT_MIN..mmax) carrying coupling x
    the slip-rate moment rate mu*A*s (Hanks & Kanamori 1979)"""
    m0 = coupling * MU * f['area'] * 1e6 * f['slip'] * 1e-3      # N m / yr
    b, m1, m2 = f['b'], M_FAULT_MIN, f['mmax']
    beta = b * math.log(10)
    c, d = 9.05, 1.5          # log10 M0 = 1.5 Mw + 9.05 (Mw definition, N m)
    # moment rate of N(M) = 10^(a - bM) between m1 and m2, closed form
    k = beta * 10 ** c / (d * math.log(10) - beta)
    unit = k * (10 ** ((d - b) * m2) - 10 ** ((d - b) * m1))
    return math.log10(m0 / unit)


# ----------------------------------------------------------------------------
# XML writers
# ----------------------------------------------------------------------------
HEAD = '''<?xml version="1.0" encoding="utf-8"?>
<nrml xmlns="http://openquake.org/xmlns/nrml/0.5"
      xmlns:gml="http://www.opengis.net/gml">
<sourceModel name="{name}">
'''
POINT = '''    <pointSource id="{sid}" name="{sid}">
        <pointGeometry>
            <gml:Point><gml:pos>{lon:.3f} {lat:.3f}</gml:pos></gml:Point>
            <upperSeismoDepth>{upper}</upperSeismoDepth>
            <lowerSeismoDepth>{lower}</lowerSeismoDepth>
        </pointGeometry>
        <magScaleRel>WC1994</magScaleRel>
        <ruptAspectRatio>1.0</ruptAspectRatio>
        <truncGutenbergRichterMFD aValue="{a:.4f}" bValue="{b}" maxMag="{mmax}" minMag="4.0"/>
        <nodalPlaneDist>
            <nodalPlane dip="{dip}" probability="1.0" rake="{rake}" strike="0.0"/>
        </nodalPlaneDist>
        <hypoDepthDist><hypoDepth depth="{hypo}" probability="1.0"/></hypoDepthDist>
    </pointSource>
'''
FAULT = '''    <simpleFaultSource id="{id}" name="{id}">
        <simpleFaultGeometry>
            <gml:LineString><gml:posList>{pos}</gml:posList></gml:LineString>
            <dip>{dip}</dip>
            <upperSeismoDepth>{usd}</upperSeismoDepth>
            <lowerSeismoDepth>{lsd}</lowerSeismoDepth>
        </simpleFaultGeometry>
        <magScaleRel>WC1994</magScaleRel>
        <ruptAspectRatio>2.0</ruptAspectRatio>
        <truncGutenbergRichterMFD aValue="{a:.4f}" bValue="{b}" maxMag="{mmax}" minMag="{mmin}"/>
        <rake>{rake}</rake>
    </simpleFaultSource>
'''


SRC_ID = re.compile(r'(<(?:areaSource|simpleFaultSource|complexFaultSource|'
                    r'characteristicFaultSource)\s+id=")([^"]+)(")')


def tag_ids(xml, letter):
    """source ids made unique to one crustal model: Sh-01 -> Sh-01_A (see the
    docstring: sources shared between sourceModel files are lost by the engine)"""
    return SRC_ID.sub(lambda m: '%s%s_%s%s' % (m.group(1), m.group(2), letter, m.group(3)), xml)


def a_from_rate(rate, b, mmax):
    """a-value of a doubly truncated G-R (up to the zone Mmax) whose annual rate
    of Mw >= M_TEST is `rate`"""
    return math.log10(rate / (1 - 10 ** (-b * (mmax - M_TEST)))) + M_TEST * b


def group(trt, body):
    return ('<sourceGroup name="{0}" tectonicRegion="{0}">\n'.format(trt)
            + body + '</sourceGroup>\n')


def write_model(fname, name, crust_body, zones, comment, letter):
    deep = ''.join(z['xml'] + '\n' for z in zones.values()
                   if z['trt'] != 'Active Shallow Crust')
    deep = tag_ids(deep.replace('\n        ', '\n    '), letter)
    crust_body = tag_ids(crust_body, letter)
    with open(os.path.join(SSM, fname), 'w', encoding='utf8') as f:
        f.write(HEAD.format(name=name))
        f.write('<!-- %s -->\n' % comment)
        f.write(group('Active Shallow Crust', crust_body))
        f.write(group('Subduction IntraSlab', deep))
        f.write('</sourceModel>\n</nrml>\n')


def point_sources(prefix, cells, rate45, zone_of, zones, mcap=None):
    out = []
    for i, (lo, la) in enumerate(cells):
        z = zones[zone_of[i]]
        if rate45[i] <= 0:
            continue
        mmax = z['mmax'] if mcap is None else min(z['mmax'], mcap)
        out.append(POINT.format(
            sid='%s%05d' % (prefix, i), lon=lo, lat=la, upper=z['upper'],
            lower=z['lower'], a=a_from_rate(rate45[i], z['b'], z['mmax']),
            b=z['b'], mmax=mmax, dip=z['dip'], rake=z['rake'], hypo=z['hypo']))
    return ''.join(out)


def fault_sources(faults, coupling):
    return ''.join(FAULT.format(
        id=f['id'], pos=' '.join('%.4f %.4f' % c for c in orient(
            f['trace'], f['dip_dir'])), dip=f['dip'], usd=f['usd'],
        lsd=f['lsd'], a=fault_a(f, coupling), b=f['b'], mmax=f['mmax'],
        mmin=M_FAULT_MIN, rake=f['rake']) for f in faults)


# ----------------------------------------------------------------------------
# forecasts on the grid (expected number of events per year per cell)
# ----------------------------------------------------------------------------
def zone_forecast(cells, zone_of, zones, m, mcap=None):
    r = np.zeros(len(cells))
    for zid, z in zones.items():
        idx = np.where(zone_of == zid)[0]
        if len(idx):
            mmax = z['mmax'] if mcap is None else min(z['mmax'], mcap)
            r[idx] = rate_above(z['a'], z['b'], mmax, m) / len(idx)
    return r


def smooth_forecast(pdf, total45, zone_of, zones, m, mcap=None):
    r = np.zeros(len(pdf))
    for i, zid in enumerate(zone_of):
        z = zones[zid]
        mmax = z['mmax'] if mcap is None else min(z['mmax'], mcap)
        a = a_from_rate(total45 * pdf[i], z['b'], z['mmax'])
        r[i] = rate_above(a, z['b'], mmax, m)
    return r


def fault_forecast(cells, faults, coupling, m):
    """fault rate of M >= m spread along the trace cells"""
    r = np.zeros(len(cells))
    for f in faults:
        a = fault_a(f, coupling)
        rate = rate_above(a, f['b'], f['mmax'], max(m, M_FAULT_MIN))
        line = LineString(f['trace'])
        pts = [line.interpolate(t, normalized=True)
               for t in np.linspace(0, 1, 50)]
        lon, lat = np.array([p.x for p in pts]), np.array([p.y for p in pts])
        idx = cell_index(cells, lon, lat)
        idx = idx[idx >= 0]
        if len(idx):
            np.add.at(r, idx, rate / len(idx))
    return r


def poisson_ll(lam, obs_idx):
    """joint Poisson log-likelihood of the observed counts per cell"""
    n = np.bincount(obs_idx, minlength=len(lam))
    lam = np.maximum(lam, 1e-12)
    return float(np.sum(-lam + n * np.log(lam) - [math.lgamma(k + 1) for k in n]))


def s_ll(lam, obs_idx):
    """spatial log-likelihood (forecast normalised to the observed number)"""
    p = np.maximum(lam / lam.sum(), 1e-15)
    return float(np.sum(np.log(p[obs_idx])))


def main():
    os.makedirs(SSM, exist_ok=True)
    zones = read_zones()
    crust = {k: z for k, z in zones.items() if z['trt'] == 'Active Shallow Crust'}
    region = unary_union([z['poly'].buffer(0) for z in crust.values()])
    makran = SPolygon([(66.95, 25.9), (66.45, 24.9), (65.45, 24.4),
                       (62.95, 24.4), (60.9, 24.42), (58.51, 24.44),
                       (57.31, 24.58), (55.95, 26.4), (56.62, 27.35),
                       (57.62, 27.05), (59.95, 26.9), (62.95, 26.9),
                       (65.0, 27.04), (66.45, 27.4)])
    cells = make_grid(region)
    pts = [SPoint(lo, la) for lo, la in cells]
    zone_of = np.array([next((k for k, z in crust.items() if z['poly'].contains(p)),
                             min(crust, key=lambda k: crust[k]['poly'].distance(p)))
                        for p in pts])
    print('cells: %d' % len(cells))

    cat = pd.read_csv(os.path.join(DATA, 'catalogue_shallow.csv'))
    cat['t'] = cat.year + (cat.month - 1) / 12. + (cat.day - 1) / 365.
    cat['cell'] = cell_index(cells, cat.longitude.values, cat.latitude.values)
    cat = cat[cat.cell >= 0].reset_index(drop=True)
    for z in crust.values():
        pz = prep(z['poly'])
        z['in'] = np.array([pz.contains(SPoint(x, y))
                            for x, y in zip(cat.longitude, cat.latitude)])

    def sub(m, t0, t1):
        s = cat[(cat.mw >= m) & (cat.t >= t0) & (cat.t < t1)]
        return s

    # ---- kernel tuning on 1975-2000 -> 2001-2010 (never sees T1 data) ----
    learn, target = sub(M_TEST, 1975, 2001), sub(M_TEST, 2001, 2011)
    tune = {}
    for kind, pars in (('gauss', KERNEL_C), ('adaptive', KERNEL_N)):
        lls = {p: s_ll(smooth(cells, learn.longitude.values,
                              learn.latitude.values, kind, p),
                       target.cell.values) for p in pars}
        tune[kind] = max(lls, key=lls.get)
        print(kind, {k: round(v, 1) for k, v in lls.items()}, '->', tune[kind])

    # ---- faults and coupling calibrated to the catalogue (Mw>=6.5) ----
    faults = read_faults(region, crust, makran)
    outside = ~np.array([makran.contains(SPoint(x, y)) for x, y in
                         zip(cat.longitude, cat.latitude)])
    full = sum(rate_above(fault_a(f, 1.0), f['b'], f['mmax'], M_FAULT_MIN)
               for f in faults)

    def coupling_until(t_end):
        big = cat[(cat.mw >= M_FAULT_MIN) & outside & (cat.t >= T_FAULT0) & (cat.t < t_end)]
        rate = len(big) / (t_end - T_FAULT0)
        c = min(rate / full, 1.0)
        print('faults: %d, Mw>=6.5 outside Makran 1920-%.1f: %d events (%.4f /yr), '
              'full-coupling fault rate %.3f /yr -> coupling %.3f'
              % (len(faults), t_end, len(big), rate, full, c))
        return c, len(big)

    def models(t_end):
        """the four models learnt from the catalogue before t_end"""
        zones = refit_zones(crust, cat, t_end)
        coupling, _ = coupling_until(t_end)
        ev = sub(M_TEST, 1975, t_end)
        tot45 = len(ev) / (t_end - 1975)
        pg = smooth(cells, ev.longitude.values, ev.latitude.values,
                    'gauss', tune['gauss'])
        pa = smooth(cells, ev.longitude.values, ev.latitude.values,
                    'adaptive', tune['adaptive'])
        fc = {
            'A': lambda m: zone_forecast(cells, zone_of, zones, m),
            'B': lambda m: smooth_forecast(pg, tot45, zone_of, zones, m,
                                           M_BACKGROUND_MAX)
            + fault_forecast(cells, faults, coupling, m),
            'C': lambda m: smooth_forecast(pa, tot45, zone_of, zones, m),
            'D': lambda m: zone_forecast(cells, zone_of, zones, m,
                                         M_BACKGROUND_MAX)
            + fault_forecast(cells, faults, coupling, m),
        }
        return fc, dict(zones=zones, coupling=coupling, pg=pg, pa=pa, tot45=tot45)

    # ---- pseudo-prospective test: learnt < T_TRAIN, tested T_TRAIN..T_END ----
    from scipy.stats import poisson
    fc, train = models(T_TRAIN)
    test = sub(M_BINS[0], T_TRAIN, T_END)
    dur = T_END - T_TRAIN
    mbin = np.digitize(test.mw.values, M_BINS) - 1
    rows, l_raw = [], {}
    for k, f in fc.items():
        rate = [f(m) for m in M_BINS[:-1]] + [np.zeros(len(cells))]
        L = 0.
        for j in range(len(M_BINS) - 1):
            lam = (rate[j] - rate[j + 1]) * dur
            L += poisson_ll(lam, test.cell.values[mbin == j])
        lam_all = rate[0] * dur
        l_raw[k] = L
        rows.append(dict(model=k, N_obs=len(test), N_fc=round(lam_all.sum(), 1),
                         N_quantile=round(float(poisson.cdf(len(test), lam_all.sum())), 3),
                         N_obs_M6=int((test.mw >= 6.0).sum()),
                         N_fc_M6=round(float(rate[2].sum() * dur), 1),
                         L=round(L, 1),
                         S=round(s_ll(lam_all, test.cell.values), 1)))
    res = pd.DataFrame(rows).set_index('model')
    ig = (pd.Series(l_raw) - l_raw['A']) / len(test)     # from the unrounded log-likelihoods
    w = np.exp(ig) / np.exp(ig).sum()
    res['IG_per_eq_vs_A'] = ig.round(3)
    res['weight'] = w.round(3)
    res['coupling_train'] = round(train['coupling'], 3)
    print(res.to_string())
    res.to_csv(os.path.join(HERE, 'model_test_results.csv'))
    print('test events by magnitude bin:', np.bincount(mbin, minlength=4))

    # ---- final models: the published zone parameters of Sawires et al. (2019)
    # (rates, b, Mmax), the smoothed seismicity and the fault coupling of the
    # whole catalogue; the rates re-estimated with Eq. (1) are kept for
    # comparison (zone_rates_refit.csv, sensitivity run reestimated_rates) ----
    fc2, fin = models(T_END)
    zones_fit, coupling = fin['zones'], fin['coupling']
    zones_fin = {k: dict(z, n_fit=zones_fit[k]['n_fit']) for k, z in crust.items()}
    pg, pa, tot45 = fin['pg'], fin['pa'], fin['tot45']
    zrows = [dict(zone=k, b=z['b'], mmax=z['mmax'],
                  nu4_published=round(rate_above(crust[k]['a'], z['b'], z['mmax'], 4.0), 3),
                  nu4_train=round(rate_above(train['zones'][k]['a'], z['b'], z['mmax'], 4.0), 3),
                  n_train=train['zones'][k]['n_fit'],
                  nu4_final=round(rate_above(z['a'], z['b'], z['mmax'], 4.0), 3),
                  n_final=z['n_fit'], a_final=round(z['a'], 4),
                  a_published=round(crust[k]['a'], 4))
             for k, z in zones_fit.items()]
    pd.DataFrame(zrows).to_csv(os.path.join(HERE, 'zone_rates_refit.csv'), index=False)
    print(pd.DataFrame(zrows).to_string(index=False))

    # ---- write final source models (learnt from the full catalogue) ----
    cmt = ('kernel: %s; Mw>=5.0 1975-2019, %.2f events/yr in region'
           % ('{}', tot45))
    write_model('sm_A_zones.xml', 'A: Sawires zones',
                ''.join(z['xml'] + '\n' for z in zones_fin.values()), zones,
                'Sawires et al. (2019) zones with their published geometry, '
                'activity rates, b and Mmax (Sh-08 Mmax 6.5)', 'A')
    write_model('sm_B_faults_smoothed.xml', 'B: faults + smoothed background',
                fault_sources(faults, coupling)
                + point_sources('BG', cells, tot45 * pg, zone_of, zones_fin,
                                M_BACKGROUND_MAX), zones,
                'EMME faults (coupling %.3f) + ' % coupling
                + cmt.format('Gaussian c=%g km' % tune['gauss']), 'B')
    write_model('sm_C_adaptive_smoothed.xml', 'C: adaptive smoothed seismicity',
                point_sources('AS', cells, tot45 * pa, zone_of, zones_fin), zones,
                cmt.format('adaptive n=%d' % tune['adaptive']), 'C')
    zd = ''.join(re.sub(r'maxMag="([\d.]+)"', lambda mm: 'maxMag="%.2f"' % min(
        float(mm.group(1)), M_BACKGROUND_MAX), z['xml']) + '\n'
        for z in zones_fin.values())
    write_model('sm_D_zones_faults.xml', 'D: Sawires zones + faults',
                zd + fault_sources(faults, coupling), zones,
                'zones truncated at Mw %.1f + EMME faults (coupling %.3f)'
                % (M_BACKGROUND_MAX, coupling), 'D')
    pd.DataFrame([{k: v for k, v in f.items() if k != 'trace'} for f in faults]
                 ).assign(aValue=[round(fault_a(f, coupling), 4) for f in faults]
                          ).to_csv(os.path.join(HERE, 'faults_used.csv'),
                                   index=False)
    json.dump(dict(weights=w.round(3).to_dict(), coupling=coupling, tune=tune),
              open(os.path.join(HERE, 'weights.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
