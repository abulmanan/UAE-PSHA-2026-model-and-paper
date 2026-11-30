"""
Build the UAE-PSHA-2026 hybrid model input files for the OpenQuake engine.

Run with the OpenQuake python, from this folder:
    "C:/Users/HP/AppData/Local/Programs/OpenQuake Engine/python3/python.exe" build_model.py

All assumptions are collected in the PARAMETERS block below so that they can
be changed and the model regenerated.
"""
import csv
import math
import os
import re

import numpy as np
from openquake.hazardlib.geo import Line, Point
from openquake.hazardlib.geo.surface import ComplexFaultSurface
from openquake.hazardlib.mfd import YoungsCoppersmith1985MFD
from openquake.hazardlib.site import calculate_z1pt0, calculate_z2pt5

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ----------------------------------------------------------------------------
# PARAMETERS
# ----------------------------------------------------------------------------

# Sawires et al. (2019) Table 2 (repeated in Sawires et al. 2020, Table 3):
# zone: (nu = annual rate of Mw>=4.0 [events/yr], b, Mmax, h50, h90) [km]
SAWIRES = {
    'Sh-01': (2.59, 0.87, 6.00, 17.2, 24.0),
    'Sh-02': (8.83, 0.86, 6.85, 17.7, 32.2),
    'Sh-03': (8.24, 0.73, 6.85, 20.0, 30.0),
    'Sh-04': (6.94, 1.00, 6.65, 18.0, 30.0),
    'Sh-05': (3.42, 0.82, 7.40, 14.0, 25.0),
    'Sh-06': (1.17, 0.82, 6.35, 19.1, 29.2),
    'Sh-07': (1.93, 0.83, 6.20, 17.4, 35.0),
    'Sh-08': (3.14, 0.76, 8.10, 24.0, 35.0),
    'Sh-09': (0.81, 0.84, 6.20, 15.1, 25.0),
    'Sh-10': (4.82, 1.11, 5.90, 16.9, 29.0),
    'IN-01': (12.00, 1.03, 6.80, 46.0, 58.0),
    'IN-02': (2.49, 0.86, 7.70, 49.4, 62.4),
}
MMIN = 4.0
# Above this magnitude Makran events are carried by the explicit interface
# source; the Sh-08 area zone is truncated here to avoid double counting.
M_INTERFACE_MIN = 6.5

# Makran subduction interface geometry: EMME14 / GEM ARB v2018.3.0
# (ssm/mie_cut/ssm01.xml, source "Makran Front - MKRN01"), lon lat depth.
MAKRAN_TOP = [(66.95, 25.9, 15.), (66.45, 24.9, 15.), (65.45, 24.4, 15.),
              (62.95, 24.4, 15.), (60.90884, 24.42356, 15.),
              (58.5139, 24.43599, 15.), (57.31258, 24.58269, 15.),
              (55.95, 26.4, 15.)]
MAKRAN_BOT = [(66.45, 27.4, 60.), (65.0, 27.04, 60.), (62.95, 26.9, 60.),
              (59.95, 26.9, 60.), (57.62, 27.05, 60.), (56.62, 27.35, 60.)]
# Boundary between western and eastern Makran (also the western edge of
# Sawires' Sh-08 zone).
LON_SPLIT = 60.7

# Moment-rate recurrence: Mo_rate = mu * A * v * coupling, distributed with
# a Youngs & Coppersmith (1985) characteristic MFD (char. box Mmax-0.5..Mmax)
MU = 3.0e10                     # shear modulus [Pa]
V_CONV = {'W': 0.020, 'E': 0.030}  # interface convergence rate [m/yr]
B_INTERFACE = 0.85              # b-value of the interface (EMME14)
# Segmentation alternatives: segments -> Mmax
SEGMENTATION = {
    'seg': {'W': 8.3, 'E': 8.3},     # independent W and E segments
    'full': {'WE': 8.9},             # full-margin rupture allowed
}
SEGMENTATION_WEIGHTS = {'seg': 0.6, 'full': 0.4}
# Seismic coupling of the interface. The central value is calibrated so that
# the eastern segment reproduces the rate of Mw>=6.5 implied by Sawires'
# Sh-08 catalogue recurrence (~1 event / 25 yr); the other two bracket it.
COUPLING = {'c005': 0.05, 'c015': 0.15, 'c030': 0.30}
COUPLING_WEIGHTS = {'c005': 0.3, 'c015': 0.4, 'c030': 0.3}

BIN = 0.1


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def a_from_rate(nu, b, mmax, mmin=MMIN):
    """OpenQuake truncGR aValue such that rate(M >= mmin) == nu exactly"""
    return math.log10(nu / (1. - 10 ** (-b * (mmax - mmin)))) + b * mmin


def clean_ring(pts):
    """
    Remove repeated vertices and zero-area spikes (a vertex where the
    perimeter reverses along the same line, e.g. IN-02 at 66E 29N in the
    digitised Sawires zones), which OpenQuake rejects as self-intersections
    """
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    changed = True
    while changed:
        changed = False
        pts = [p for k, p in enumerate(pts) if p != pts[k - 1]]
        for k, (x, y) in enumerate(pts):
            (x0, y0), (x1, y1) = pts[k - 1], pts[(k + 1) % len(pts)]
            cross = (x - x0) * (y1 - y) - (y - y0) * (x1 - x)
            dot = (x - x0) * (x1 - x) + (y - y0) * (y1 - y)
            if abs(cross) < 1e-9 and dot < 0:
                del pts[k]
                changed = True
                break
    return pts


def interp_lat(edge, lon):
    for (x1, y1, z1), (x2, y2, z2) in zip(edge[:-1], edge[1:]):
        if min(x1, x2) <= lon <= max(x1, x2) and x1 != x2:
            return y1 + (y2 - y1) * (lon - x1) / (x2 - x1), z1
    raise ValueError(lon)


def cut(edge, lon_min, lon_max):
    """Portion of an edge (ordered E->W) between two longitudes"""
    out = []
    if lon_max < max(p[0] for p in edge):
        lat, z = interp_lat(edge, lon_max)
        out.append((lon_max, lat, z))
    out += [p for p in edge if lon_min < p[0] < lon_max]
    if lon_min > min(p[0] for p in edge):
        lat, z = interp_lat(edge, lon_min)
        out.append((lon_min, lat, z))
    return out


def segment_edges(seg):
    if seg == 'W':
        return cut(MAKRAN_TOP, 0, LON_SPLIT), cut(MAKRAN_BOT, 0, LON_SPLIT)
    if seg == 'E':
        return (cut(MAKRAN_TOP, LON_SPLIT, 99), cut(MAKRAN_BOT, LON_SPLIT, 99))
    return MAKRAN_TOP, MAKRAN_BOT


def area_km2(top, bot):
    edges = [Line([Point(*p) for p in e]) for e in (top, bot)]
    return ComplexFaultSurface.from_fault_data(edges, 5.).get_area()


def poslist(edge):
    return ' '.join('%.5f %.5f %.1f' % p for p in edge)


# ----------------------------------------------------------------------------
# 1. revised Sawires area-source model
# ----------------------------------------------------------------------------

def build_area_model(truncate_sh08=True):
    t = open(os.path.join(ROOT, 'UAE PSHA',
                          'source_model_UAE_shallow_crust_ORIGINAL_backup.xml')
             ).read()

    def fix(m):
        s = m.group(0)
        sid = re.search(r'id="([^"]+)"', s).group(1)
        nu, b, mmax, h50, h90 = SAWIRES[sid]
        a = a_from_rate(nu, b, mmax)
        mx = M_INTERFACE_MIN if sid == 'Sh-08' and truncate_sh08 else mmax
        c = list(map(float, re.search(r'<gml:posList>(.*?)</gml:posList>',
                                      s, re.S).group(1).split()))
        ring = clean_ring(list(zip(c[0::2], c[1::2])))
        s = re.sub(r'(<gml:posList>).*?(</gml:posList>)',
                   lambda m: '%s\n%s\n%s' % (m.group(1), ' '.join(
                       '%.8g %.8g' % p for p in ring), m.group(2)),
                   s, flags=re.S)
        s = re.sub(r'<truncGutenbergRichterMFD[^>]*/>',
                   '<truncGutenbergRichterMFD aValue="%.4f" bValue="%.2f" '
                   'maxMag="%.2f" minMag="%.1f"/>' % (a, b, mx, MMIN), s)
        up = 35.0 if sid.startswith('IN') else 0.0
        s = re.sub(r'(<upperSeismoDepth>\s*)[\d.]+', r'\g<1>%.1f' % up, s)
        s = re.sub(r'(<lowerSeismoDepth>\s*)[\d.]+', r'\g<1>%.1f' % h90, s)
        s = re.sub(r'hypoDepth depth="[^"]+"', 'hypoDepth depth="%.1f"' % h50,
                   s)
        return s

    t = re.sub(r'<areaSource.*?</areaSource>', fix, t, flags=re.S)
    if not truncate_sh08:
        t = t.replace('name="UAE shallow crust area source model"',
                      'name="Sawires et al. (2019) zones - baseline"')
        t = t.replace(
            '<sourceModel',
            '<!-- Sawires et al. (2019) Table 2 as published (rates converted\n'
            '     to OpenQuake aValue). Baseline for comparison only. -->\n'
            '    <sourceModel', 1)
        open(os.path.join(HERE, 'ssm', 'sawires_zones_baseline.xml'),
             'w').write(t)
        return
    t = t.replace('name="UAE shallow crust area source model"',
                  'name="Sawires et al. (2019) zones - revised"')
    t = t.replace(
        '<sourceModel',
        '<!-- Sawires et al. (2019) Table 2. aValue from nu(Mw>=4.0):\n'
        '     aValue = log10(nu/(1-10^(-b(Mmax-4)))) + 4b\n'
        '     lowerSeismoDepth = h90, hypoDepth = h50.\n'
        '     Sh-08 truncated at Mw %.1f: larger Makran events are modelled\n'
        '     by the explicit interface source (makran_*.xml) -->\n'
        '    <sourceModel' % M_INTERFACE_MIN, 1)
    open(os.path.join(HERE, 'ssm', 'sawires_zones_revised.xml'), 'w').write(t)


# ----------------------------------------------------------------------------
# 2. Makran interface: moment-balanced recurrence
# ----------------------------------------------------------------------------

FAULT = '''        <complexFaultSource id="{sid}" name="{name}">
            <complexFaultGeometry>
                <faultTopEdge><gml:LineString><gml:posList>
                    {top}
                </gml:posList></gml:LineString></faultTopEdge>
                <faultBottomEdge><gml:LineString><gml:posList>
                    {bot}
                </gml:posList></gml:LineString></faultBottomEdge>
            </complexFaultGeometry>
            <magScaleRel>StrasserInterface</magScaleRel>
            <ruptAspectRatio>2.0</ruptAspectRatio>
            <YoungsCoppersmithMFD minMag="{mmin:.2f}" bValue="{b:.2f}" characteristicMag="{mc:.2f}" totalMomentRate="{mo:.4e}" binWidth="{bin:.1f}"/>
            <rake>90.0</rake>
        </complexFaultSource>
'''


def build_makran():
    rows = []
    for segm, segs in SEGMENTATION.items():
        for cid, chi in COUPLING.items():
            body = ''
            for seg, mmax in segs.items():
                if seg == 'WE':
                    top, bot = MAKRAN_TOP, MAKRAN_BOT
                    aw, ae = (area_km2(*segment_edges('W')),
                              area_km2(*segment_edges('E')))
                    v = (aw * V_CONV['W'] + ae * V_CONV['E']) / (aw + ae)
                else:
                    top, bot = segment_edges(seg)
                    v = V_CONV[seg]
                area = area_km2(top, bot)
                mo_rate = MU * area * 1e6 * v * chi
                mfd = YoungsCoppersmith1985MFD.from_total_moment_rate(
                    M_INTERFACE_MIN, B_INTERFACE, mmax - 0.25, mo_rate, BIN)
                rate = sum(r for _, r in mfd.get_annual_occurrence_rates())
                rate_m8 = sum(r for m, r in mfd.get_annual_occurrence_rates()
                              if m >= 8.0)
                body += FAULT.format(
                    sid='MKRN_%s' % seg, name='Makran interface %s' % seg,
                    top=poslist(top), bot=poslist(bot), b=B_INTERFACE,
                    mc=mmax - 0.25, mo=mo_rate, bin=BIN, mmin=M_INTERFACE_MIN)
                rows.append((segm, cid, seg, round(area), round(v, 4), chi,
                             mmax, '%.3e' % mo_rate, '%.4f' % rate,
                             round(1 / rate),
                             round(1 / rate_m8) if rate_m8 else '-'))
            xml = ('<?xml version="1.0" encoding="utf-8"?>\n'
                   '<nrml xmlns="http://openquake.org/xmlns/nrml/0.5"\n'
                   '      xmlns:gml="http://www.opengis.net/gml">\n'
                   '<sourceModel name="Makran interface %s %s">\n'
                   '    <sourceGroup tectonicRegion="Subduction Interface">\n'
                   '%s    </sourceGroup>\n</sourceModel>\n</nrml>\n'
                   % (segm, cid, body))
            open(os.path.join(HERE, 'ssm', 'makran_%s_%s.xml' % (segm, cid)),
                 'w').write(xml)
    with open(os.path.join(HERE, 'ssm', 'makran_recurrence_summary.csv'),
              'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['segmentation', 'coupling_id', 'segment', 'area_km2',
                    'conv_rate_m_yr', 'coupling', 'Mmax', 'Mo_rate_Nm_yr',
                    'rate_M6.5plus_per_yr', 'RP_M6.5plus_yr', 'RP_M8plus_yr'])
        w.writerows(rows)
        # catalogue check: Sh-08 (eastern Makran) GR extrapolated to M>=6.5
        nu, b = SAWIRES['Sh-08'][:2]
        r = nu * 10 ** (-b * (M_INTERFACE_MIN - MMIN))
        w.writerow(['Sawires Sh-08 catalogue', '', 'E', '', '', '', '', '',
                    '%.4f' % r, round(1 / r), ''])
    return rows


# ----------------------------------------------------------------------------
# 3. sites (GEM ARB 2026 site model clipped to UAE) with z1pt0 / z2pt5
# ----------------------------------------------------------------------------

def build_sites():
    src = os.path.join(ROOT, 'UAE PSHA GEM 2026', 'sites_UAE.csv')
    rows = list(csv.DictReader(open(src)))
    vs = np.array([float(r['vs30']) for r in rows])
    for name, vs30 in (('sites_UAE_site.csv', vs),
                       ('sites_UAE_rock.csv', np.full_like(vs, 760.))):
        cc = np.array(['global'] * len(vs30))
        z1 = calculate_z1pt0(vs30, cc)
        z25 = calculate_z2pt5(vs30, cc)
        with open(os.path.join(HERE, name), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['lon', 'lat', 'vs30', 'z1pt0', 'z2pt5',
                        'vs30measured', 'region'])
            for r, v, a, b in zip(rows, vs30, z1, z25):
                w.writerow([r['lon'], r['lat'], '%.1f' % v, '%.2f' % a,
                            '%.4f' % b, 1 if v == 760. else 0, 0])


if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'ssm'), exist_ok=True)
    build_area_model()
    build_area_model(truncate_sh08=False)
    for r in build_makran():
        print(r)
    build_sites()
