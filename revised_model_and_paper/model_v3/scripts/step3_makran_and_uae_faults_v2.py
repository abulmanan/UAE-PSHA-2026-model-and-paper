"""
Step 3 - Makran modelled three ways + UAE faults of Barakat et al. (2024).

Makran subduction source, three mutually exclusive representations (one is
chosen per logic-tree path; extendModel on top of every crustal model):

  M1  3-D interface (complex fault, EMME14/GEM geometry, 15-60 km), moment
      balanced on GPS convergence (W 20 / E 30 mm/yr) x coupling;
      segmented (W/E, Mmax 8.3) or full-margin (Mmax 8.9)  [Aldama-Bustos et
      al. 2009 type, updated]                      -> makran_{seg,full}_c*.xml
  M2  Line fault as Barakat et al. (2024): planar fault along the deformation
      front, 13 mm/yr, Mmax 8.55, Youngs-Coppersmith    -> makran_line_c*.xml
  M3  Area zone as Sawires et al. (2019): zone Sh-08 (eastern Makran only),
      G-R with Sawires' rate and b, Mmax 8.1; only the Mw 6.5-8.1 part is added
      here because Mw 4-6.5 is already in the crustal models -> makran_area.xml

All three use the Subduction Interface GMPEs, so the alternatives differ only
in how the source is represented.

Weights: prior x likelihood of the observed Makran catalogue (mainshocks,
Mw >= 6.5, depth <= 60 km, 1920-2019.36, inside the footprint of the interface,
counted separately west and east of 60.7E), Poisson. Same principle as the
crustal-model weights (step 2).

Version 3 (2026-12-03), after the audit of the model:
  - the Youngs-Coppersmith recurrence is written as an incrementalMFD with the
    rates computed here (moment-balanced, from_total_moment_rate). Before, the
    XML carried a YoungsCoppersmithMFD node with totalMomentRate, which the
    engine expands differently: the Oman Range Frontal fault ran with 74.5 %
    of its moment rate and the M2 line fault with 117 %, so the return
    periods of the tables were not those of the calculation;
  - the west/east split of the M2 line fault puts the split point first
    (before, the western length was 461 km instead of 340 km);
  - the footprint polygon of the interface is a valid ring (TOP + reversed
    BOT). Before it was self-intersecting and hid events in its eastern part.
    The 24 September 2013 Mw 7.8 Balochistan earthquake now falls inside the
    footprint; it is a strike-slip event of the overriding wedge (Hoshab
    fault), not an interface event, and is excluded by NOT_INTERFACE; the
    weights with it counted are written as a sensitivity case;
  - every source id is unique to its file (crustal model letter or coupling
    case), see step2_sources_v2.py.

UAE faults (Barakat Table 2): Dibba and Oman Range Frontal. Traces digitised
from Barakat Fig. 2c (approximate - edit and rerun if better traces become
available). The Oman Range Frontal fault is added to all four crustal models
(A-D).

Version 4 (2026-12-04), model_v3:
  - the 3-D interface (M1) ends in the west at the Minab-Zendan fault zone
    (57.3-57.6 E), where the M2 line fault ends. Before, its edges followed
    the GEM geometry to 55.95 E, 26.40 N (Musandam), 38 km from Ras Al
    Khaimah, west of the accepted limit of the Makran subduction;
  - the trace of the Dibba fault is a logic-tree level of its own
    (extendModel, ssm/dibba_long.xml and ssm/dibba_short.xml, DIBBA_WEIGHT):
    the digitised trace of 293 km (Strait of Hormuz to 24.05 N), or its
    central part only (64 km, the coast north of Dibba to the Dhaid area),
    with the same slip rate and Mmax.

Usage (OpenQuake python):
    python step3_makran_and_uae_faults.py <model_dir> <catalogue_declustered.csv>
"""
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd
from shapely.geometry import Point as SPoint, Polygon as SPolygon
from openquake.hazardlib.geo import Line, Point
from openquake.hazardlib.geo.surface import ComplexFaultSurface
from openquake.hazardlib.mfd import YoungsCoppersmith1985MFD

MU = 3.0e10
LAT0 = 26.0
BIN = 0.1
T0, T1 = 1920, 2019.36        # complete for Mw >= 6.5 from 1920; Sawires catalogue to May 2019
LON_SPLIT = 60.7

# ---------------------------------------------------------------- UAE faults
BARAKAT_FAULTS = {
    'Dibba': dict(slip=0.3, mmax=6.99, rake=0.0, dip=90.0,
                  trace=[(56.82, 26.30), (56.38, 25.76), (56.00, 25.29),
                         (55.67, 24.65), (55.30, 24.05)]),
    # the central part of the same trace (second to third point)
    'DibbaShort': dict(slip=0.3, mmax=6.99, rake=0.0, dip=90.0,
                       trace=[(56.38, 25.76), (56.00, 25.29)]),
    'OmanRangeFrontal': dict(slip=0.5, mmax=6.85, rake=0.0, dip=90.0,
                             trace=[(56.07, 25.93), (56.01, 25.31),
                                    (55.92, 24.26), (56.08, 23.64),
                                    (56.81, 22.48)]),
}
FAULT_USD, FAULT_LSD = 0.0, 20.0
# faults that are part of every crustal model file / alternatives of the Dibba
# trace (branch id -> fault, file, weight)
IN_CRUSTAL = ('OmanRangeFrontal',)
DIBBA = {'dibba_long': ('Dibba', 'L', 0.5), 'dibba_short': ('DibbaShort', 'S', 0.5)}
B_FAULT = 0.83
M_MIN_FAULT = 6.0

# ---------------------------------------------------------------- Makran
TOP = [(66.95, 25.9, 15.), (66.45, 24.9, 15.), (65.45, 24.4, 15.),
       (62.95, 24.4, 15.), (60.90884, 24.42356, 15.), (58.5139, 24.43599, 15.),
       (57.31258, 24.58269, 15.)]
BOT = [(66.45, 27.4, 60.), (65.0, 27.04, 60.), (62.95, 26.9, 60.),
       (59.95, 26.9, 60.), (57.62, 27.05, 60.)]
B_INTERFACE = 0.85
M_INTERFACE_MIN = 6.5
COUPLING = {'c005': 0.05, 'c015': 0.15, 'c030': 0.30}
COUPLING_PRIOR = {'c005': 0.3, 'c015': 0.4, 'c030': 0.3}
# prior weights of the three representations (equal) and, within M1, of
# segmentation
TYPE_PRIOR = {'3d': 1 / 3., 'line': 1 / 3., 'area': 1 / 3.}
SEG_PRIOR = {'seg': 0.6, 'full': 0.4}
# M2 line (Barakat): deformation front from Strait of Hormuz to Pakistan,
# written east->west so that the fault dips north (to the right)
LINE_TRACE = [(66.45, 24.9), (65.45, 24.4), (62.95, 24.4), (60.90884, 24.42356),
              (58.5139, 24.43599), (57.31258, 24.58269)]
LINE_DIP, LINE_USD, LINE_LSD = 10.0, 15.0, 45.0
LINE_V, LINE_MMAX = 0.013, 8.55
# M3 area (Sawires Sh-08): nu(M>=4) = 3.14/yr, b = 0.76, Mmax 8.1, h50/h90
SH08 = dict(nu=3.14, b=0.76, mmax=8.1, h50=24.0, h90=35.0)

HEAD = ('<?xml version="1.0" encoding="utf-8"?>\n'
        '<nrml xmlns="http://openquake.org/xmlns/nrml/0.5"\n'
        '      xmlns:gml="http://www.opengis.net/gml">\n'
        '<sourceModel name="{name}">\n<!-- {cmt} -->\n'
        '<sourceGroup name="{trt}" tectonicRegion="{trt}">\n')
TAIL = '</sourceGroup>\n</sourceModel>\n</nrml>\n'
INC = ('<incrementalMFD minMag="{m0:.2f}" binWidth="0.1">\n'
       '            <occurRates>{rates}</occurRates>\n'
       '        </incrementalMFD>')
# Mw >= 6.5 events inside the footprint of the interface that are not interface
# earthquakes (year, month, day): 24 Sep 2013 Mw 7.7-7.8 Balochistan (Awaran),
# strike-slip rupture of the Hoshab fault in the overriding accretionary wedge
# (Avouac et al. 2014, Earth Planet. Sci. Lett. 391:128-134)
NOT_INTERFACE = [(2013, 9, 24)]
SIMPLE = '''    <simpleFaultSource id="{id}" name="{name}">
        <simpleFaultGeometry>
            <gml:LineString><gml:posList>{pos}</gml:posList></gml:LineString>
            <dip>{dip}</dip>
            <upperSeismoDepth>{usd}</upperSeismoDepth>
            <lowerSeismoDepth>{lsd}</lowerSeismoDepth>
        </simpleFaultGeometry>
        <magScaleRel>{msr}</magScaleRel>
        <ruptAspectRatio>2.0</ruptAspectRatio>
        {mfd}
        <rake>{rake}</rake>
    </simpleFaultSource>
'''


def km_length(trace):
    c = math.cos(math.radians(LAT0))
    return sum(math.hypot((x1 - x0) * 111.32 * c, (y1 - y0) * 110.57)
               for (x0, y0), (x1, y1) in zip(trace, trace[1:]))


def yc(mmin, b, mmax, mo):
    """Youngs-Coppersmith (1985) recurrence carrying the moment rate mo
    (characteristic box mmax-0.5..mmax), written as an incremental MFD so that
    the engine uses exactly these rates; returns (xml, [(Mw, rate), ...])"""
    mfd = YoungsCoppersmith1985MFD.from_total_moment_rate(
        mmin, b, mmax - 0.25, mo, BIN)
    rates = mfd.get_annual_occurrence_rates()
    return (INC.format(m0=rates[0][0], rates=' '.join('%.6e' % r for _, r in rates)),
            rates)


def moment(rates):
    """moment rate of a list of (Mw, rate) [N m / yr], log10 M0 = 1.5 Mw + 9.05"""
    return sum(r * 10 ** (1.5 * m + 9.05) for m, r in rates)


def rate_ge(rates, m):
    return sum(r for mag, r in rates if mag >= m)


# --------------------------------------------------------------- UAE faults
def uae_faults_xml(letter, names=IN_CRUSTAL):
    """the UAE faults `names` with ids ending in `letter` (unique per file)"""
    out, rows = '', []
    for name in names:
        f = BARAKAT_FAULTS[name]
        area = km_length(f['trace']) * (FAULT_LSD - FAULT_USD) / math.sin(
            math.radians(f['dip']))
        # v2: same seismic coupling as the GEM/EMME faults (weights.json of
        # step 2), instead of the full slip rate
        mo = CRUSTAL_COUPLING * MU * area * 1e6 * f['slip'] * 1e-3
        mfd, rates = yc(M_MIN_FAULT, B_FAULT, f['mmax'], mo)
        rows.append(dict(fault=name, length_km=round(km_length(f['trace'])),
                         slip_mm_yr=f['slip'], Mmax=f['mmax'],
                         Mo_rate='%.3e' % mo,
                         RP_M65_yr=round(1 / rate_ge(rates, 6.5)),
                         Mmax_bins=round(rates[-1][0] + BIN / 2, 2),
                         Mo_model_over_target=round(moment(rates) / mo, 4)))
        out += SIMPLE.format(
            id='F_BAR_%s_%s' % (name, letter), name='%s (Barakat 2024)' % name.replace('Short', ', central part'),
            pos=' '.join('%.4f %.4f' % p for p in f['trace']), dip=f['dip'],
            usd=FAULT_USD, lsd=FAULT_LSD, msr='WC1994', mfd=mfd,
            rake=f['rake'])
    return out, rows


def add_to_crustal(path, xml):
    s = open(path, encoding='utf8').read()
    if 'F_BAR_' in s:
        return
    tag = ('<sourceGroup name="Active Shallow Crust" '
           'tectonicRegion="Active Shallow Crust">\n')
    assert tag in s, path
    open(path, 'w', encoding='utf8').write(s.replace(tag, tag + xml, 1))


# --------------------------------------------------------------- Makran
def poslist(edge):
    return ' '.join('%.5f %.5f %.1f' % p for p in edge)


def split_edge(edge, lon):
    """split an edge (ordered east -> west) at a longitude: (east, west)"""
    for (x0, y0, z), (x1, y1, _) in zip(edge, edge[1:]):
        if x0 >= lon > x1:
            y = y0 + (y1 - y0) * (x0 - lon) / (x0 - x1)
            east = [p for p in edge if p[0] > lon and edge.index(p) <=
                    edge.index((x0, y0, z))] + [(lon, y, z)]
            west = [(lon, y, z)] + edge[edge.index((x1, y1, z)):]
            return east, west
    raise ValueError(lon)


def complex_area(top, bot):
    return ComplexFaultSurface.from_fault_data(
        [Line([Point(*p) for p in top]), Line([Point(*p) for p in bot])],
        mesh_spacing=10.).get_area()


COMPLEX = '''    <complexFaultSource id="{sid}" name="{name}">
        <complexFaultGeometry>
            <faultTopEdge><gml:LineString><gml:posList>{top}</gml:posList></gml:LineString></faultTopEdge>
            <faultBottomEdge><gml:LineString><gml:posList>{bot}</gml:posList></gml:LineString></faultBottomEdge>
        </complexFaultGeometry>
        <magScaleRel>StrasserInterface</magScaleRel>
        <ruptAspectRatio>2.0</ruptAspectRatio>
        {mfd}
        <rake>90.0</rake>
    </complexFaultSource>
'''


def makran_3d(ssm):
    """M1. Same parameters as the earlier model (seg / full)."""
    top_e, top_w = split_edge(TOP, LON_SPLIT)
    bot_e, bot_w = split_edge(BOT, LON_SPLIT)
    segs = {'W': (top_w, bot_w, 0.020, 8.3), 'E': (top_e, bot_e, 0.030, 8.3)}
    rows, rates_we = [], {}
    a_w = complex_area(segs['W'][0], segs['W'][1])
    a_e = complex_area(segs['E'][0], segs['E'][1])
    a_full = complex_area(TOP, BOT)
    for cid, chi in COUPLING.items():
        # segmented
        body, rw, re_ = '', 0., 0.
        for s in ('W', 'E'):
            top, bot, v, mmax = segs[s]
            mo = MU * (a_w if s == 'W' else a_e) * 1e6 * v * chi
            mfd, rates = yc(M_INTERFACE_MIN, B_INTERFACE, mmax, mo)
            body += COMPLEX.format(sid='MKRN_%s_%s' % (s, cid),
                                   name='Makran 3-D interface %s' % s,
                                   top=poslist(top), bot=poslist(bot), mfd=mfd)
            r = rate_ge(rates, 6.5)
            rw, re_ = (rw + r, re_) if s == 'W' else (rw, re_ + r)
            rows.append(('3d_seg', cid, s, round(a_w if s == 'W' else a_e),
                         v, chi, mmax, '%.3e' % mo, round(1 / r),
                         round(1 / rate_ge(rates, 8.0))))
        write(ssm, 'makran_seg_%s.xml' % cid, 'Makran 3-D segmented ' + cid,
              'M1 3-D interface, segments W/E', body)
        rates_we['seg_' + cid] = (rw, re_)
        # full margin
        v = (a_w * 0.020 + a_e * 0.030) / (a_w + a_e)
        mo = MU * a_full * 1e6 * v * chi
        mfd, rates = yc(M_INTERFACE_MIN, B_INTERFACE, 8.9, mo)
        write(ssm, 'makran_full_%s.xml' % cid, 'Makran 3-D full ' + cid,
              'M1 3-D interface, full-margin rupture',
              COMPLEX.format(sid='MKRN_WE_%s' % cid, name='Makran 3-D interface W+E',
                             top=poslist(TOP), bot=poslist(BOT), mfd=mfd))
        r = rate_ge(rates, 6.5)
        rates_we['full_' + cid] = (r * a_w / a_full, r * a_e / a_full)
        rows.append(('3d_full', cid, 'WE', round(a_full), round(v, 4), chi,
                     8.9, '%.3e' % mo, round(1 / r),
                     round(1 / rate_ge(rates, 8.0))))
    return rows, rates_we


def makran_line(ssm):
    """M2. Barakat et al. (2024): line fault, 13 mm/yr, Mmax 8.55."""
    length = km_length(LINE_TRACE)
    width = (LINE_LSD - LINE_USD) / math.sin(math.radians(LINE_DIP))
    # western part: from the split point (interpolated on the trace) westwards
    (x0, y0), (x1, y1) = next((a, b_) for a, b_ in zip(LINE_TRACE, LINE_TRACE[1:])
                              if a[0] >= LON_SPLIT > b_[0])
    y_split = y0 + (y1 - y0) * (x0 - LON_SPLIT) / (x0 - x1)
    lw = km_length([(LON_SPLIT, y_split)] + [p for p in LINE_TRACE if p[0] < LON_SPLIT])
    rows, rates_we = [], {}
    for cid, chi in COUPLING.items():
        mo = MU * length * width * 1e6 * LINE_V * chi
        mfd, rates = yc(M_INTERFACE_MIN, B_INTERFACE, LINE_MMAX, mo)
        write(ssm, 'makran_line_%s.xml' % cid, 'Makran line fault ' + cid,
              'M2 line fault as Barakat et al. (2024): 13 mm/yr, Mmax 8.55',
              SIMPLE.format(id='MKRN_LINE_%s' % cid, name='Makran line fault (Barakat)',
                            pos=' '.join('%.5f %.5f' % p for p in LINE_TRACE),
                            dip=LINE_DIP, usd=LINE_USD, lsd=LINE_LSD,
                            msr='StrasserInterface', mfd=mfd, rake=90.0))
        r = rate_ge(rates, 6.5)
        rates_we['line_' + cid] = (r * lw / length, r * (1 - lw / length))
        rows.append(('line', cid, 'WE', round(length * width), LINE_V, chi,
                     LINE_MMAX, '%.3e' % mo, round(1 / r),
                     round(1 / rate_ge(rates, 8.0))))
    return rows, rates_we


def makran_area(ssm, zones_xml):
    """M3. Sawires et al. (2019) Sh-08, Mw 6.5-8.1 part."""
    blk = re.search(r'<areaSource\s+id="Sh-08".*?</areaSource>',
                    open(zones_xml, encoding='utf8').read(), re.S).group(0)
    pos = re.search(r'<gml:posList>(.*?)</gml:posList>', blk, re.S).group(1)
    b, mmax = SH08['b'], SH08['mmax']
    # the published activity rate of Sh-08, as used for the crustal part of
    # the zone in model A (sm_A_zones.xml), so that the crustal part
    # (Mw 4-6.5) and this part (Mw 6.5-8.1) form one Gutenberg-Richter
    # distribution with one rate
    sm_a = open(os.path.join(ssm, 'sm_A_zones.xml'), encoding='utf8').read()
    a = float(re.search(r'<areaSource\s+id="Sh-08[^"]*".*?aValue="([\d.\-]+)"', sm_a, re.S).group(1))
    xml = '''    <areaSource id="MKRN_AREA" name="Makran area zone Sh-08 (Sawires)">
        <areaGeometry>
            <gml:Polygon><gml:exterior><gml:LinearRing><gml:posList>{pos}</gml:posList></gml:LinearRing></gml:exterior></gml:Polygon>
            <upperSeismoDepth>0.0</upperSeismoDepth>
            <lowerSeismoDepth>{h90}</lowerSeismoDepth>
        </areaGeometry>
        <magScaleRel>StrasserInterface</magScaleRel>
        <ruptAspectRatio>2.0</ruptAspectRatio>
        <truncGutenbergRichterMFD aValue="{a:.4f}" bValue="{b}" maxMag="{mmax}" minMag="{mmin}"/>
        <nodalPlaneDist><nodalPlane dip="10.0" probability="1.0" rake="90.0" strike="270.0"/></nodalPlaneDist>
        <hypoDepthDist><hypoDepth depth="{h50}" probability="1.0"/></hypoDepthDist>
    </areaSource>
'''.format(pos=' '.join(pos.split()), h90=SH08['h90'], h50=SH08['h50'], a=a,
           b=b, mmax=mmax, mmin=M_INTERFACE_MIN)
    write(ssm, 'makran_area.xml', 'Makran area zone (Sawires Sh-08)',
          'M3 area zone as Sawires et al. (2019): Sh-08, Mw 6.5-8.1', xml)
    r = 10 ** (a - b * 6.5) - 10 ** (a - b * mmax)
    r8 = 10 ** (a - b * 8.0) - 10 ** (a - b * mmax)
    return [('area', '-', 'E', '', '', '', mmax, '', round(1 / r),
             round(1 / r8))], {'area': (0., r)}


def write(ssm, fname, name, cmt, body, trt='Subduction Interface'):
    with open(os.path.join(ssm, fname), 'w', encoding='utf8') as f:
        f.write(HEAD.format(name=name, cmt=cmt, trt=trt))
        f.write(body + TAIL)


def dibba_branchset():
    br = ''.join('''            <logicTreeBranch branchID="{k}">
                <uncertaintyModel>ssm/{k}.xml</uncertaintyModel>
                <uncertaintyWeight>{w}</uncertaintyWeight>
            </logicTreeBranch>
'''.format(k=k, w=v[2]) for k, v in DIBBA.items())
    return ('    <!-- Dibba fault: digitised trace of 293 km, or its central part '
            'only (64 km). Equal weights (judgement) -->\n'
            '    <logicTreeBranchSet uncertaintyType="extendModel" '
            'branchSetID="bs_dibba">\n' + br + '    </logicTreeBranchSet>')


def observed(catalogue):
    cat = pd.read_csv(catalogue)
    # footprint of the interface: top edge, then the bottom edge reversed
    poly = SPolygon([p[:2] for p in TOP] + [p[:2] for p in BOT[::-1]])
    assert poly.is_valid, 'footprint polygon of the interface is not a valid ring'
    m = cat[(cat.mw >= 6.5) & (cat.depth <= 60.) & (cat.year >= T0)]
    m = m[[poly.contains(SPoint(x, y)) for x, y in zip(m.longitude, m.latitude)]]
    crustal = pd.Series([(int(y), int(mo), int(d)) in NOT_INTERFACE
                         for y, mo, d in zip(m.year, m.month, m.day)], index=m.index, dtype=bool)
    exc, m = m[crustal], m[~crustal]

    def count(d):
        return int((d.longitude < LON_SPLIT).sum()), int((d.longitude >= LON_SPLIT).sum())
    return m, count(m), exc, count(exc)


def weights(rates_we, nw, ne):
    dur = T1 - T0
    prior = {}
    for cid, pc in COUPLING_PRIOR.items():
        for seg, ps in SEG_PRIOR.items():
            prior['%s_%s' % (seg, cid)] = TYPE_PRIOR['3d'] * ps * pc
        prior['line_' + cid] = TYPE_PRIOR['line'] * pc
    prior['area'] = TYPE_PRIOR['area']
    post = {}
    for k, p in prior.items():
        lw, le = (r * dur for r in rates_we[k])
        ll = 0.
        for lam, n in ((lw, nw), (le, ne)):
            ll += (-lam + n * math.log(lam) - math.lgamma(n + 1)
                   if lam > 0 else (0. if n == 0 else -np.inf))
        post[k] = p * math.exp(ll)
    tot = sum(post.values())
    post = {k: v / tot for k, v in post.items()}
    return prior, post


def round_weights(w, wmin=0.001):
    """drop branches the data rule out (< wmin), renormalise, round to 4 d.p.
    (OpenQuake needs weights > 0 summing to 1)"""
    w = {k: v for k, v in w.items() if v >= wmin}
    tot = sum(w.values())
    w = {k: v / tot for k, v in w.items()}
    keys = list(w)
    r = {k: round(w[k], 4) for k in keys}
    big = max(keys, key=lambda k: r[k])
    r[big] = round(r[big] + 1 - sum(r.values()), 4)
    return r


def branchset(w):
    files = {k: ('makran_area.xml' if k == 'area' else 'makran_%s.xml' % k)
             for k in w}
    br = ''.join('''            <logicTreeBranch branchID="mk_{k}">
                <uncertaintyModel>ssm/{f}</uncertaintyModel>
                <uncertaintyWeight>{w}</uncertaintyWeight>
            </logicTreeBranch>
'''.format(k=k, f=files[k], w=v) for k, v in w.items())
    return ('    <!-- Makran: 3-D interface / line fault (Barakat) / area zone '
            '(Sawires). Weights = prior x likelihood of the observed Makran '
            'Mw>=6.5 catalogue (step3) -->\n'
            '    <logicTreeBranchSet uncertaintyType="extendModel" '
            'branchSetID="bs_makran">\n' + br + '    </logicTreeBranchSet>')


def main(model_dir, catalogue, zones_xml):
    global CRUSTAL_COUPLING
    CRUSTAL_COUPLING = json.load(open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'weights.json')))['coupling']
    ssm = os.path.join(model_dir, 'ssm')
    for f in os.listdir(ssm):
        if f.startswith('makran_') or f.startswith('dibba_'):
            os.remove(os.path.join(ssm, f))
    for fn in ('sm_A_zones.xml', 'sm_B_faults_smoothed.xml', 'sm_C_adaptive_smoothed.xml', 'sm_D_zones_faults.xml'):
        xml, frows = uae_faults_xml(fn[3])           # letter of the crustal model
        add_to_crustal(os.path.join(ssm, fn), xml)
    for k, (name, letter, _) in DIBBA.items():
        xml, r = uae_faults_xml(letter, (name,))
        write(ssm, k + '.xml', 'Dibba fault, %s' % k, 'Dibba fault of Barakat et al. (2024): %s'
              % ('digitised trace' if name == 'Dibba' else 'central part of the digitised trace'),
              xml, trt='Active Shallow Crust')
        frows = r + frows if name == 'Dibba' else frows + r
    rows, rates = makran_3d(ssm)
    r2, w2 = makran_line(ssm)
    r3, w3 = makran_area(ssm, zones_xml)
    rows += r2 + r3
    rates.update(w2)
    rates.update(w3)
    ev, (nw, ne), exc, (xw, xe) = observed(catalogue)
    prior, post = weights(rates, nw, ne)
    w = round_weights(post)
    # sensitivity: the events of NOT_INTERFACE counted as interface events
    _, post_x = weights(rates, nw + xw, ne + xe)
    w_x = round_weights(post_x)
    lt = os.path.join(model_dir, 'ssmLT.xml')
    s = open(lt, encoding='utf8').read()
    s = re.sub(r'(    <!-- Makran[^\n]*-->\n)?    <logicTreeBranchSet '
               r'uncertaintyType="extendModel" branchSetID="bs_makran">.*?'
               r'</logicTreeBranchSet>', lambda m: branchset(w), s, flags=re.S)
    s = re.sub(r'\n    <!-- Dibba fault[^\n]*-->\n    <logicTreeBranchSet uncertaintyType="extendModel" '
               r'branchSetID="bs_dibba">.*?</logicTreeBranchSet>', '', s, flags=re.S)
    s = s.replace('\n</logicTree>', '\n' + dibba_branchset() + '\n</logicTree>')
    assert s.count('bs_dibba') == 1
    open(lt, 'w', encoding='utf8').write(s)

    out = os.path.dirname(os.path.abspath(catalogue))
    pd.DataFrame(frows).to_csv(os.path.join(out, '..', 'uae_faults_barakat.csv'),
                               index=False)
    pd.DataFrame(rows, columns=[
        'model', 'coupling', 'segment', 'area_km2', 'v_m_yr', 'coupling_val',
        'Mmax', 'Mo_rate', 'RP_M6.5plus_yr', 'RP_M8plus_yr']).to_csv(
        os.path.join(out, '..', 'makran_alternatives.csv'), index=False)
    tab = pd.DataFrame({'prior': prior, 'posterior': post,
                        'weight': {k: w.get(k, 0.) for k in prior},
                        'weight_if_2013_counted': {k: w_x.get(k, 0.) for k in prior},
                        'rate_W_M6.5': {k: rates[k][0] for k in prior},
                        'rate_E_M6.5': {k: rates[k][1] for k in prior}})
    tab['type'] = ['area' if k == 'area' else k.split('_')[0] for k in tab.index]
    tab.to_csv(os.path.join(out, '..', 'makran_weights.csv'))
    print('UAE faults:', *frows, sep='\n  ')
    print('Makran interface events Mw>=6.5 (%d-%.2f): W=%d E=%d' % (T0, T1, nw, ne))
    print(ev[['year', 'month', 'day', 'longitude', 'latitude', 'depth', 'mw']].to_string())
    print('inside the footprint but not interface events (NOT_INTERFACE): W=%d E=%d' % (xw, xe))
    if len(exc):
        print(exc[['year', 'month', 'day', 'longitude', 'latitude', 'depth', 'mw']].to_string())
    print(tab.round(4).to_string())
    print(tab.groupby('type')[['prior', 'posterior', 'weight', 'weight_if_2013_counted']].sum().round(3))


if __name__ == '__main__':
    main(*sys.argv[1:4])
