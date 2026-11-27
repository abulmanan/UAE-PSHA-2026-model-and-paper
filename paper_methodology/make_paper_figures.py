"""
Figures for the methodology section of the UAE-PSHA-2026 paper.

Run with the OpenQuake python:
    python make_paper_figures.py <work_dir>
<work_dir> holds scripts/ (catalogue, zones, csv) and model/ (ssm/*.xml),
i.e. the content of build_scripts_and_data.zip and of a model zip.
"""
import math
import os
import re
import sys

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import Polygon, LineString, box

OUT = os.path.dirname(os.path.abspath(__file__))
WORLD = r'C:/Program Files/QGIS 4.2.2/apps/qgis/resources/data/world_map.gpkg'
EXTENT = (46, 68, 19, 34)
CITIES = {'Abu Dhabi': (54.377, 24.454), 'Dubai': (55.271, 25.205),
          'Sharjah': (55.403, 25.346), 'Ajman': (55.479, 25.405),
          'Umm Al Quwain': (55.555, 25.565), 'Ras Al Khaimah': (55.943, 25.790),
          'Fujairah': (56.327, 25.129), 'Al Ain': (55.760, 24.208)}
plt.rcParams.update({'font.family': 'serif', 'font.size': 9})


def zones(work):
    txt = open(os.path.join(work, 'scripts', 'sawires_zones_revised.xml'),
               encoding='utf8').read()
    out = {}
    for blk in re.findall(r'<areaSource.*?</areaSource>', txt, re.S):
        zid = re.search(r'id="([^"]+)"', blk).group(1)
        xy = np.array(re.search(r'<gml:posList>(.*?)</gml:posList>', blk,
                                re.S).group(1).split(), float).reshape(-1, 2)
        out[zid] = Polygon(xy)
    return out


def basemap(ax, extent=EXTENT, labels=True):
    w = gpd.read_file(WORLD, layer='countries')
    w = w.clip(box(extent[0] - 2, extent[2] - 2, extent[1] + 2, extent[3] + 2))
    ax.set_facecolor('#dbe9f6')
    w.plot(ax=ax, color='#f4f1ea', edgecolor='#8c8c8c', lw=0.5, zorder=0)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect(1 / math.cos(math.radians((extent[2] + extent[3]) / 2)))
    ax.set_xlabel('Longitude (°E)')
    ax.set_ylabel('Latitude (°N)')
    if labels:
        for n, (x, y) in {'IRAN': (55.5, 31.5), 'SAUDI ARABIA': (48.5, 22),
                          'OMAN': (57.3, 21.0), 'UAE': (53.9, 23.4),
                          'PAKISTAN': (65.5, 28.5),
                          'Gulf of Oman': (58.6, 24.2)}.items():
            if extent[0] < x < extent[1] and extent[2] < y < extent[3]:
                ax.text(x, y, n, fontsize=7, color='#555', ha='center',
                        style='italic' if n.startswith('Gulf') else 'normal')


def cities(ax, label=True):
    for n, (x, y) in CITIES.items():
        ax.plot(x, y, 'k^', ms=3.5, zorder=6)
    if label:
        for n in ('Abu Dhabi', 'Dubai', 'Fujairah', 'Ras Al Khaimah', 'Al Ain'):
            x, y = CITIES[n]
            ax.annotate(n, (x, y), xytext=(-3, -9), textcoords='offset points',
                        fontsize=6, ha='right', zorder=6)


# --------------------------------------------------------------------- Fig. 1
def fig_sources(work):
    Z = zones(work)
    F = gpd.read_file(os.path.join(OUT, '..', 'faults_shapefile',
                                   'UAE2026_faults_all.shp'))
    mk = {m: gpd.read_file(os.path.join(OUT, '..', 'faults_shapefile',
                                        'UAE2026_makran_%s.shp' % m))
          for m in ('3d', 'line', 'area')}
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.6))
    # (a) crustal and deep zones + faults
    ax = axs[0]
    basemap(ax)
    for zid, p in Z.items():
        deep = zid.startswith('IN')
        x, y = p.exterior.xy
        ax.plot(x, y, color='#1f4e9c' if not deep else '#b5651d',
                lw=0.9, ls='-' if not deep else '--', zorder=2)
        c = p.representative_point()
        ax.text(c.x, c.y, zid, fontsize=6.5, ha='center', zorder=3,
                color='#1f4e9c' if not deep else '#b5651d', weight='bold')
    bar = F[F.source_id.str.startswith('F_BAR')]
    F[~F.source_id.str.startswith('F_BAR')].plot(ax=ax, color='#c0392b',
                                                  lw=0.9, zorder=4)
    bar.plot(ax=ax, color='#8e44ad', lw=1.8, zorder=5)
    for _, r in bar.iterrows():
        dibba = 'Dibba' in r.source_id
        xy = r.geometry.coords[0] if dibba else r.geometry.coords[-1]
        ax.annotate('Dibba fault' if dibba else 'Oman Range Frontal fault', xy,
                    xytext=(58.6, 26.9) if dibba else (57.6, 21.9),
                    fontsize=6.5, color='#8e44ad', zorder=6,
                    arrowprops=dict(arrowstyle='-', color='#8e44ad', lw=0.6))
    cities(ax, label=False)
    ax.legend(handles=[
        Line2D([], [], color='#1f4e9c', lw=1, label='Shallow zones Sh-01–Sh-10'),
        Line2D([], [], color='#b5651d', lw=1, ls='--',
               label='Intermediate-depth zones IN-01, IN-02'),
        Line2D([], [], color='#c0392b', lw=1, label='Active faults (GEM/EMME, n = 40)'),
        Line2D([], [], color='#8e44ad', lw=1.8, label='Dibba, Oman Range Frontal (Barakat 2024)'),
        Line2D([], [], marker='^', color='k', lw=0, ms=4, label='UAE cities')],
        loc='lower left', fontsize=6.5, framealpha=0.9)
    ax.set_title('(a) Area zones (Sawires et al. 2019) and fault sources',
                 fontsize=9)
    # (b) Makran representations
    ax = axs[1]
    basemap(ax, (54, 68, 21.5, 30))
    mk['3d'].plot(ax=ax, color='#f39c12', alpha=0.35, edgecolor='#d35400',
                  lw=1, zorder=2)
    mk['area'].plot(ax=ax, facecolor='none', edgecolor='#16a085', lw=1.5,
                    hatch='///', zorder=3)
    mk['line'].plot(ax=ax, color='#2c3e50', lw=2.5, zorder=4)
    ax.axvline(60.7, color='#7f8c8d', ls=':', lw=1)
    ax.text(60.8, 29.6, 'W/E segment\nboundary 60.7°E', fontsize=6.5, color='#555')
    ax.plot(63.675, 24.978, '*', color='#e74c3c', ms=13, mec='k', zorder=6)
    ax.annotate('1945 Mw 8.1', (63.675, 24.978), xytext=(5, -12),
                textcoords='offset points', fontsize=7)
    cities(ax, label=False)
    ax.legend(handles=[
        Patch(fc='#f39c12', alpha=0.35, ec='#d35400',
              label='M1 3-D interface, 15–60 km (w = 0.29)'),
        Line2D([], [], color='#2c3e50', lw=2.5,
               label='M2 line fault, Barakat-type (w = 0.56)'),
        Patch(fc='none', ec='#16a085', hatch='///',
              label='M3 area zone Sh-08, Sawires-type (w = 0.16)')],
        loc='lower left', fontsize=6.5, framealpha=0.9)
    ax.set_title('(b) Three alternative representations of the Makran '
                 'subduction zone', fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'Fig1_sources.png'), dpi=250)
    plt.close(fig)


# --------------------------------------------------------------------- Fig. 2
def fig_seismicity(work):
    Z = zones(work)
    cat = pd.read_csv(os.path.join(work, 'scripts', 'data',
                                   'catalogue_declustered.csv'))
    fig, ax = plt.subplots(figsize=(9.5, 6.4))
    basemap(ax)
    for zid, p in Z.items():
        x, y = p.exterior.xy
        ax.plot(x, y, color='#555', lw=0.6, ls='-' if zid.startswith('Sh')
                else '--', zorder=2)
    classes = [(0, 35, '#2980b9', 'h ≤ 35 km'), (35, 70, '#e67e22', '35 < h ≤ 70 km'),
               (70, 999, '#c0392b', 'h > 70 km')]
    for lo, hi, col, lab in classes:
        s = cat[(cat.depth > lo) & (cat.depth <= hi)] if lo else cat[cat.depth <= hi]
        ax.scatter(s.longitude, s.latitude, s=1.2 * 3 ** (s.mw - 4), c=col,
                   alpha=0.55, edgecolors='none', label=lab, zorder=3)
    big = cat[cat.mw >= 7.0]
    ax.scatter(big.longitude, big.latitude, s=60, marker='*', c='yellow',
               edgecolors='k', lw=0.6, zorder=5, label='Mw ≥ 7.0')
    cities(ax)
    leg1 = ax.legend(handles=[
        Line2D([], [], marker='o', lw=0, color=c, ms=5, label=lab)
        for _, _, c, lab in classes] + [
        Line2D([], [], marker='*', lw=0, mfc='yellow', mec='k', ms=9,
               label='Mw ≥ 7.0')],
        loc='lower left', fontsize=7, title='Focal depth', title_fontsize=7,
        framealpha=0.9)
    ax.add_artist(leg1)
    ax.legend(handles=[plt.scatter([], [], s=1.2 * 3 ** (m - 4), c='grey')
                       for m in (4, 5, 6, 7)], labels=['Mw 4', '5', '6', '7'],
              loc='lower right', fontsize=7, framealpha=0.9, title='Magnitude',
              title_fontsize=7)
    ax.set_title('Declustered seismicity, Mw ≥ 4.0, 1900–2026 (n = %d), with '
                 'the zones of Sawires et al. (2019)' % len(cat), fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'Fig2_seismicity.png'), dpi=250)
    plt.close(fig)


# --------------------------------------------------------------------- Fig. 3
COMPLETENESS = [(4.5, 1995), (5.0, 1975), (5.5, 1960), (6.0, 1920), (6.5, 1900)]


def fig_completeness(work):
    cat = pd.read_csv(os.path.join(work, 'scripts', 'data', 'catalogue_shallow.csv'))
    t = cat.year + (cat.month - 1) / 12.
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    ax = axs[0]
    ax.scatter(t, cat.mw, s=4, c='#2980b9', alpha=0.5)
    xs, ys = [2027], []
    steps = sorted(COMPLETENESS, key=lambda c: -c[1])
    for m, y in steps:
        ax.plot([y, 2027], [m, m], color='#c0392b', lw=1.5)
        ax.plot([y, y], [m, m + 0.5], color='#c0392b', lw=1.5)
    ax.set_xlabel('Year')
    ax.set_ylabel('Mw')
    ax.set_title('(a) Magnitude–time distribution and completeness', fontsize=9)
    ax.grid(alpha=0.3)
    # (b) annual cumulative rates with completeness
    ax = axs[1]
    ms = np.arange(4.5, 8.01, 0.1)
    rate = []
    for m in ms:
        yc = [y for mm, y in COMPLETENESS if mm <= m + 1e-9]
        y0 = min(yc) if m >= 6.5 else max(y for mm, y in COMPLETENESS if mm <= m + 1e-9)
        n = ((cat.mw >= m) & (cat.year >= y0)).sum()
        rate.append(n / (2026.9 - y0))
    rate = np.array(rate)
    ok = rate > 0
    ax.semilogy(ms[ok], rate[ok], 'o', ms=3.5, color='#2c3e50',
                label='Observed (completeness-corrected)')
    sel = (ms >= 5.0) & (ms <= 6.8) & ok
    b, a = np.polyfit(ms[sel], np.log10(rate[sel]), 1)
    ax.semilogy(ms, 10 ** (a + b * ms), 'r-',
                label='log N = %.2f − %.2f M' % (a, -b))
    ax.set_xlabel('Mw')
    ax.set_ylabel('Annual rate of events ≥ Mw')
    ax.set_title('(b) Frequency–magnitude distribution, shallow crust', fontsize=9)
    ax.legend(fontsize=7.5)
    ax.grid(alpha=0.3, which='both')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'Fig3_completeness_GR.png'), dpi=250)
    plt.close(fig)
    return a, -b


# --------------------------------------------------------------------- Fig. 4
def point_rates(path, prefix):
    txt = open(path, encoding='utf8').read()
    rows = re.findall(r'<pointSource id="%s\d+".*?<gml:pos>([\d.]+) ([\d.]+)'
                      r'</gml:pos>.*?aValue="([\d.\-]+)" bValue="([\d.]+)"' % prefix,
                      txt, re.S)
    a = np.array(rows, float)
    return a[:, 0], a[:, 1], 10 ** (a[:, 2] - a[:, 3] * 5.0)


def fig_smoothed(work):
    Z = zones(work)
    ssm = os.path.join(work, 'model', 'ssm')
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.9))
    data = [point_rates(os.path.join(ssm, 'sm_B_faults_smoothed.xml'), 'BG'),
            point_rates(os.path.join(ssm, 'sm_C_adaptive_smoothed.xml'), 'AS')]
    vmax = max(np.log10(d[2]).max() for d in data)
    vmin = vmax - 3.5
    titles = ['(a) Model B background: fixed Gaussian kernel, c = 75 km',
              '(b) Model C: adaptive kernel, n = 3']
    for ax, (x, y, r), ttl in zip(axs, data, titles):
        basemap(ax, labels=False)
        sc = ax.scatter(x, y, c=np.log10(r), s=9, marker='s', cmap='magma_r',
                        vmin=vmin, vmax=vmax, edgecolors='none', zorder=2)
        for zid, p in Z.items():
            if zid.startswith('Sh'):
                xx, yy = p.exterior.xy
                ax.plot(xx, yy, color='#555', lw=0.5, zorder=3)
        cities(ax, label=False)
        ax.set_title(ttl, fontsize=9)
    cb = fig.colorbar(sc, ax=axs, shrink=0.85, pad=0.01)
    cb.set_label('log$_{10}$ annual rate of Mw ≥ 5.0 per 0.2° cell')
    fig.savefig(os.path.join(OUT, 'Fig4_smoothed_seismicity.png'), dpi=250,
                bbox_inches='tight')
    plt.close(fig)


# --------------------------------------------------------------------- Fig. 5
def fig_logic_tree():
    """conventional logic tree: bracket connectors, the top branch of each
    level is expanded to the next level"""
    levels = [
        ('Crustal source\nmodel', [('A  Area zones', 0.199),
                                   ('B  Faults + smoothed', 0.266),
                                   ('C  Adaptive smoothed', 0.318),
                                   ('D  Zones + faults', 0.217)]),
        ('Makran\nrepresentation', [('M1  3-D interface', 0.286),
                                    ('M2  Line fault', 0.558),
                                    ('M3  Area zone', 0.156)]),
        ('Makran\nsegmentation (M1)', [('Segmented, Mmax 8.3', 0.35),
                                       ('Full margin, Mmax 8.9', 0.65)]),
        ('Seismic\ncoupling (M1, M2)', [('0.05', 0.67), ('0.15', 0.29),
                                        ('0.30', 0.04)]),
        ('GMPE\nshallow crust', [('Zafarani et al. 2018', 0.33),
                                 ('Abrahamson et al. 2014', 0.33),
                                 ('Kotha 2020, c3 −1.28σ', 0.068),
                                 ('Kotha 2020, c3 0', 0.204),
                                 ('Kotha 2020, c3 +1.28σ', 0.068)]),
        ('GMPE\ninterface', [('Parker et al. 2020', 0.34),
                             ('Kuehn et al. 2020', 0.33),
                             ('Abrahamson & Gülerce 2020', 0.33)]),
        ('GMPE\nintraslab', [('Zhao et al. 2006', 0.25),
                             ('Parker et al. 2020', 0.25),
                             ('Kuehn et al. 2020', 0.25),
                             ('Abrahamson & Gülerce 2020', 0.25)]),
    ]
    W, H = 2.35, 1.0           # column width, branch spacing
    fig, ax = plt.subplots(figsize=(16, 6.2))
    ax.axis('off')
    col = '#2c3e50'
    py = 0.0                   # y of the expanded parent
    px = 0.0
    ax.plot(px, py, 's', color=col, ms=7)
    ymin = ymax = 0
    for i, (title, br) in enumerate(levels):
        x0 = 0.25 + W * i      # bracket x
        n = len(br)
        ys = [py + (n - 1) / 2 * H - k * H for k in range(n)]
        ys = [y - (ys[0] - py) for y in ys]        # top branch continues at py
        ax.plot([px, x0], [py, py], color=col, lw=1)
        ax.plot([x0, x0], [ys[-1], ys[0]], color=col, lw=1)
        for k, ((lab, w), y) in enumerate(zip(br, ys)):
            ax.plot([x0, x0 + 0.18], [y, y], color=col, lw=1)
            ax.text(x0 + 0.24, y + 0.06, lab, fontsize=8, va='bottom')
            ax.text(x0 + 0.24, y - 0.06, 'w = %.3g' % w, fontsize=7.5,
                    va='top', color='#c0392b')
            if k:
                ax.plot(x0 + 0.18, y, 'o', color=col, ms=3)
        ax.text(x0 + 0.95, 1.05, title, ha='center', va='bottom',
                fontsize=9.5, weight='bold')
        px, py = x0 + 0.18, ys[0]
        ymin = min(ymin, ys[-1])
    ax.set_xlim(-0.3, 0.25 + W * len(levels) + 0.3)
    ax.set_ylim(ymin - 1.3, 1.9)
    ax.text(-0.2, ymin - 0.75,
            'Only the top branch of each level is expanded; every branch repeats '
            'the branching to its right. Segmentation applies to M1 and coupling to '
            'M1 and M2 (weights shown for M1, from the catalogue likelihood). '
            'M3 has no sub-branches.\nThe intermediate-depth zones IN-01 and IN-02 '
            'are part of every branch (weight 1). Total: 4 crustal models × 9 Makran '
            'branches × 60 GMPE combinations = 2,160 end branches.',
            fontsize=8, va='top')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'Fig5_logic_tree.png'), dpi=250)
    plt.close(fig)


# --------------------------------------------------------------------- Fig. 6
def fig_tests(work):
    t = pd.read_csv(os.path.join(work, 'scripts', 'model_test_results.csv'))
    lab = ['A\nZones', 'B\nFaults+smooth.', 'C\nAdaptive', 'D\nZones+faults']
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.6))
    x = np.arange(4)
    ax = axs[0]
    ax.bar(x - 0.2, t.T1_N_fc, 0.4, label='T1 forecast (2011–2026, Mw ≥ 5)')
    ax.axhline(t.T1_N_obs[0], color='#2980b9', ls='--', label='T1 observed (%d)' % t.T1_N_obs[0])
    ax.bar(x + 0.2, t.T2_N_fc, 0.4, label='T2 forecast (1920–2026, Mw ≥ 6)')
    ax.axhline(t.T2_N_obs[0], color='#e67e22', ls='--', label='T2 observed (%d)' % t.T2_N_obs[0])
    ax.set_xticks(x, lab, fontsize=7.5)
    ax.set_ylabel('Number of earthquakes')
    ax.set_title('(a) Number test', fontsize=9)
    ax.legend(fontsize=6.5)
    ax = axs[1]
    ax.bar(x, t.IG_per_eq_vs_A, color='#16a085')
    ax.set_xticks(x, lab, fontsize=7.5)
    ax.set_ylabel('Information gain per earthquake vs model A')
    ax.set_title('(b) Likelihood score (T1 + T2)', fontsize=9)
    ax = axs[2]
    ax.bar(x, t.weight, color='#8e44ad', label='Test-based weight')
    ax.plot(x, [0.25] * 4, 'k_', ms=25, mew=2, label='Equal weight')
    ax.set_xticks(x, lab, fontsize=7.5)
    ax.set_ylabel('Logic-tree weight')
    ax.set_title('(c) Resulting weights', fontsize=9)
    ax.legend(fontsize=7)
    for a in axs:
        a.grid(alpha=0.3, axis='y')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'Fig6_model_tests.png'), dpi=250)
    plt.close(fig)


# --------------------------------------------------------------------- Fig. 7
def fig_makran_mfd(work):
    from openquake.hazardlib.mfd import YoungsCoppersmith1985MFD
    alt = pd.read_csv(os.path.join(work, 'scripts', 'makran_alternatives.csv'))
    ms = np.arange(6.5, 9.0, 0.05)
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    styles = {'3d_seg': ('#d35400', '-'), '3d_full': ('#f39c12', '-'),
              'line': ('#2c3e50', '--')}
    for (model, cid), g in alt[alt.model != 'area'].groupby(['model', 'coupling'], sort=False):
        tot = np.zeros_like(ms)
        for _, r in g.iterrows():
            mfd = YoungsCoppersmith1985MFD.from_total_moment_rate(
                6.5, 0.85, r.Mmax - 0.25, float(r.Mo_rate), 0.1)
            rr = mfd.get_annual_occurrence_rates()
            tot += np.array([sum(v for m, v in rr if m >= x - 1e-6) for x in ms])
        col, ls = styles[model]
        lw = {'c005': 0.8, 'c015': 1.6, 'c030': 2.4}[cid]
        ax.semilogy(ms, np.where(tot > 0, tot, np.nan), color=col, ls=ls, lw=lw)
    a = math.log10(3.14 / (1 - 10 ** (-0.76 * 4.1))) + 4 * 0.76
    area = 10 ** (a - 0.76 * ms) - 10 ** (a - 0.76 * 8.1)
    ax.semilogy(ms, np.where(area > 0, area, np.nan), color='#16a085', lw=2,
                ls='-.')
    ax.errorbar([6.5], [1 / 126.9], yerr=[[1 / 126.9 * 0.83], [1 / 126.9 * 4.6]],
                fmt='*', color='#e74c3c', ms=12, mec='k', capsize=3)
    ax.annotate('Observed: 1 event Mw ≥ 6.5\n(1945 Mw 8.1) in 1900–2026\n'
                '(95 % Poisson interval)', (6.5, 1 / 126.9), xytext=(6.62, 2.2e-4),
                fontsize=7)
    ax.legend(handles=[
        Line2D([], [], color='#d35400', label='M1 3-D, segmented W+E'),
        Line2D([], [], color='#f39c12', label='M1 3-D, full margin'),
        Line2D([], [], color='#2c3e50', ls='--', label='M2 line fault (Barakat-type)'),
        Line2D([], [], color='#16a085', ls='-.', lw=2,
               label='M3 area zone Sh-08 (Sawires-type)'),
        Line2D([], [], color='grey', lw=0.8, label='coupling 0.05'),
        Line2D([], [], color='grey', lw=1.6, label='coupling 0.15'),
        Line2D([], [], color='grey', lw=2.4, label='coupling 0.30')],
        fontsize=7, loc='upper right')
    ax.set_xlabel('Mw')
    ax.set_ylabel('Annual rate of events ≥ Mw')
    ax.set_title('Magnitude–frequency distributions of the Makran alternatives',
                 fontsize=9)
    ax.set_ylim(1e-4, 0.3)
    ax.grid(alpha=0.3, which='both')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'Fig7_makran_MFD.png'), dpi=250)
    plt.close(fig)


if __name__ == '__main__':
    work = sys.argv[1]
    fig_sources(work)
    fig_seismicity(work)
    a, b = fig_completeness(work)
    print('regional G-R (shallow): a=%.2f b=%.2f' % (a, b))
    fig_smoothed(work)
    fig_logic_tree()
    fig_tests(work)
    fig_makran_mfd(work)
    print(sorted(f for f in os.listdir(OUT) if f.endswith('.png')))
