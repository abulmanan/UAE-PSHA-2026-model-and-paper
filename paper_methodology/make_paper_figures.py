"""
Figures for the methodology section of the UAE-PSHA-2026 paper (Figs. 1-7),
in the journal style of paper_style.py.

Run with the OpenQuake python:
    python make_paper_figures.py <work_dir>
<work_dir> holds scripts/ (catalogue, zones, csv, weights.json) and model/
(ssm/*.xml), i.e. the content of build_scripts_and_data.zip and of a model zip.
"""
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import Polygon

import paper_style as ps

OUT = os.path.dirname(os.path.abspath(__file__))
EXTENT = (46, 68, 19, 34)
CITIES = {'Abu Dhabi': (54.377, 24.454), 'Dubai': (55.271, 25.205),
          'Sharjah': (55.403, 25.346), 'Ajman': (55.479, 25.405),
          'Umm Al Quwain': (55.555, 25.565), 'Ras Al Khaimah': (55.943, 25.790),
          'Fujairah': (56.327, 25.129), 'Al Ain': (55.760, 24.208)}
COUNTRIES = {'IRAN': (55.5, 32.6), 'SAUDI ARABIA': (47.9, 25.4), 'OMAN': (56.8, 20.0),
             'UAE': (53.6, 23.0), 'PAKISTAN': (66.3, 30.6), 'Gulf of Oman': (59.2, 23.4),
             'Persian Gulf': (52.3, 25.75)}
# label anchors of the zones, placed away from the zone boundaries
ZONE_LABEL = {'Sh-01': (50.2, 27.6), 'Sh-02': (51.1, 28.75), 'Sh-03': (52.25, 29.35),
              'Sh-04': (53.4, 30.35), 'Sh-05': (59.3, 30.2), 'Sh-06': (57.9, 26.85),
              'Sh-07': (59.3, 25.75), 'Sh-08': (63.3, 25.35), 'Sh-09': (58.2, 23.25),
              'Sh-10': (63.0, 22.4), 'IN-01': (55.3, 27.25), 'IN-02': (61.3, 27.65)}
DEEP = '#8a5a2b'      # intermediate-depth zones (neutral brown, dashed)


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


def cities(ax, label=(), ms=3.2):
    for n, (x, y) in CITIES.items():
        ax.plot(x, y, '^', color=ps.INK, mec='white', mew=0.4, ms=ms, zorder=7)
    for n, dx, dy, ha in label:
        x, y = CITIES[n]
        ax.annotate(n, (x, y), xytext=(dx, dy), textcoords='offset points',
                    fontsize=6, ha=ha, va='center', color=ps.INK, zorder=7)


def weights(work):
    w = json.load(open(os.path.join(work, 'scripts', 'weights.json')))
    mw = pd.read_csv(os.path.join(work, 'scripts', 'makran_weights.csv'), index_col=0).weight
    m1 = mw[mw.index.str.startswith(('seg', 'full'))].sum()
    m2 = mw[mw.index.str.startswith('line')].sum()
    m3 = mw['area']
    seg = mw[mw.index.str.startswith('seg')].sum() / m1
    cpl = [mw[[k for k in mw.index if k.endswith(c) and not k.startswith('line')]].sum() / m1
           for c in ('c005', 'c015', 'c030')]
    return w, (m1, m2, m3), seg, cpl


# --------------------------------------------------------------------- Fig. 1
def fig_sources(work):
    Z = zones(work)
    F = gpd.read_file(os.path.join(OUT, '..', 'faults_shapefile', 'UAE2026_faults_all.shp'))
    mk = {m: gpd.read_file(os.path.join(OUT, '..', 'faults_shapefile', 'UAE2026_makran_%s.shp' % m))
          for m in ('3d', 'line', 'area')}
    _, (m1, m2, m3), _, _ = weights(work)
    fig = plt.figure(figsize=(ps.DOUBLE, 3.9))
    ax = fig.add_axes([0.0, 0.33, 0.47, 0.67])
    ps.basemap(ax, EXTENT, {'IRAN': (55.5, 32.6), 'SAUDI ARABIA': (49.1, 23.3), 'OMAN': (56.8, 20.0),
                               'UAE': (53.9, 23.35), 'PAKISTAN': (65.2, 31.0)})
    for zid, p in Z.items():
        deep = zid.startswith('IN')
        x, y = p.exterior.xy
        ax.plot(x, y, color=DEEP if deep else ps.BLUE, lw=0.8 if deep else 0.7,
                ls=(0, (3, 1.5)) if deep else '-', zorder=2)
        lx, ly = ZONE_LABEL[zid]
        ax.text(lx, ly, zid, fontsize=5.5, ha='center', va='center', zorder=4,
                color=DEEP if deep else ps.BLUE, fontweight='bold',
                bbox=dict(fc='white', ec='none', alpha=0.75, pad=0.4))
    bar = F[F.source_id.str.startswith('F_BAR')]
    F[~F.source_id.str.startswith('F_BAR')].plot(ax=ax, color=ps.ORANGE, lw=0.8, zorder=3)
    bar.plot(ax=ax, color=ps.INK, lw=1.6, zorder=5)
    for _, r in bar.iterrows():
        dibba = 'Dibba' in r.source_id
        xy = r.geometry.coords[0] if dibba else r.geometry.coords[-1]
        ax.annotate('Dibba fault' if dibba else 'Oman Range\nFrontal fault', xy,
                    xytext=(52.0, 24.9) if dibba else (58.9, 21.4), fontsize=6,
                    color=ps.INK, ha='left', va='center', zorder=6,
                    bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.3),
                    arrowprops=dict(arrowstyle='-', color=ps.INK2, lw=0.5,
                                    shrinkA=1, shrinkB=1))
    cities(ax)
    hdl_a = [
        Line2D([], [], color=ps.BLUE, lw=0.8, label='Shallow zones Sh-01–Sh-10'),
        Line2D([], [], color=DEEP, lw=0.8, ls=(0, (3, 1.5)), label='Intermediate-depth zones IN-01, IN-02'),
        Line2D([], [], color=ps.ORANGE, lw=0.9, label='Active faults, GEM/EMME (n = 40)'),
        Line2D([], [], color=ps.INK, lw=1.6, label='Dibba and Oman Range Frontal faults'),
        Line2D([], [], marker='^', color=ps.INK, lw=0, ms=3.5, label='UAE cities')]
    ax.set_xticks(range(46, 69, 4))
    ax.set_yticks(range(20, 35, 2))
    ax.set_anchor('N')
    ps.panel(ax, 'a', x=-0.02, y=1.035)
    fig.legend(handles=hdl_a, loc='upper left', bbox_to_anchor=(0.0, 0.3), ncol=1,
               handlelength=2.2, labelspacing=0.3)

    ax = fig.add_axes([0.535, 0.33, 0.465, 0.67])
    ext = (54, 68, 21.0, 30.5)
    ps.basemap(ax, ext, {'IRAN': (59.0, 29.3), 'PAKISTAN': (66.4, 28.7),
                         'OMAN': (57.3, 22.2), 'Gulf of Oman': (59.0, 23.6)})
    mk['3d'].plot(ax=ax, color=ps.BLUE, alpha=0.18, edgecolor=ps.BLUE, lw=0.8, zorder=2)
    mk['area'].plot(ax=ax, facecolor='none', edgecolor=ps.AQUA, lw=1.1, hatch='////', zorder=3)
    mk['line'].plot(ax=ax, color=ps.ORANGE, lw=2.0, zorder=4)
    ax.axvline(60.7, color=ps.INK2, ls=(0, (1, 1.5)), lw=0.7, zorder=4)
    ax.text(60.85, 30.3, 'W | E segment\nboundary 60.7°E', fontsize=5.5, color=ps.INK2,
            va='top', bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.4))
    ax.plot(63.47, 25.02, '*', color=ps.INK, mec='white', mew=0.5, ms=9, zorder=6)
    cities(ax, ms=2.8)
    hdl = [Patch(fc=ps.BLUE, alpha=0.3, ec=ps.BLUE, lw=0.8,
                 label='M1 3-D interface, 15–60 km (w = %.2f)' % m1),
           Line2D([], [], color=ps.ORANGE, lw=2, label='M2 line fault (w = %.2f)' % m2),
           Patch(fc='none', ec=ps.AQUA, hatch='////', label='M3 area zone Sh-08 (w = %.2f)' % m3)]
    hdl.append(Line2D([], [], marker='*', color=ps.INK, lw=0, ms=6, label='1945 $M_w$ 8.1 earthquake'))
    fig.legend(handles=hdl, loc='upper left', bbox_to_anchor=(0.535, 0.3), ncol=1, labelspacing=0.3)
    ax.set_xticks(range(54, 69, 3))
    ax.set_yticks(range(22, 31, 2))
    ax.set_anchor('N')
    ps.panel(ax, 'b', x=-0.02, y=1.035)
    ps.save(fig, OUT, 'Fig1_sources')


# --------------------------------------------------------------------- Fig. 2
def fig_seismicity(work):
    Z = zones(work)
    cat = pd.read_csv(os.path.join(work, 'scripts', 'data', 'catalogue_declustered.csv'))
    fig, ax = plt.subplots(figsize=(ps.DOUBLE, 4.3))
    ps.basemap(ax, EXTENT, dict(COUNTRIES, **{'SAUDI ARABIA': (48.8, 24.6)}))
    for zid, p in Z.items():
        x, y = p.exterior.xy
        ax.plot(x, y, color=ps.INK2, lw=0.45, ls='-' if zid.startswith('Sh') else (0, (3, 1.5)),
                zorder=2)
    size = lambda m: 1.2 * 2.8 ** (m - 4)
    classes = [(-1, 35, ps.BLUE, 'h ≤ 35 km'), (35, 70, ps.ORANGE, '35 < h ≤ 70 km'),
               (70, 999, ps.AQUA, 'h > 70 km')]
    inst = cat[cat.year >= 1900]
    hist = cat[cat.year < 1900]
    for lo, hi, col, lab in classes:
        s = inst[(inst.depth > lo) & (inst.depth <= hi)].sort_values('mw')
        ax.scatter(s.longitude, s.latitude, s=size(s.mw), c=col, alpha=0.7,
                   edgecolors='white', linewidths=0.2, zorder=3)
    ax.scatter(hist.longitude, hist.latitude, s=size(hist.mw), facecolors='none',
               edgecolors=ps.INK, linewidths=0.5, zorder=4)
    big = cat[cat.mw >= 7.0]
    ax.scatter(big.longitude, big.latitude, s=28, marker='*', c=ps.INK,
               edgecolors='white', linewidths=0.4, zorder=6)
    cities(ax)
    leg1 = ax.legend(handles=[Line2D([], [], marker='o', lw=0, color=c, mec='white', ms=4.5,
                                     label=lab) for _, _, c, lab in classes] + [
        Line2D([], [], marker='o', lw=0, mfc='none', mec=ps.INK, ms=4.5,
               label='Historical, before 1900'),
        Line2D([], [], marker='*', lw=0, color=ps.INK, ms=7, label='$M_w$ ≥ 7.0')],
        loc='upper left', bbox_to_anchor=(1.01, 1.0), title='Focal depth', handletextpad=0.4,
        borderaxespad=0.0)
    leg1._legend_box.align = 'left'
    ax.add_artist(leg1)
    leg2 = ax.legend(handles=[Line2D([], [], marker='o', lw=0, color=ps.INK2, mec='white', mew=0.2,
                              ms=math.sqrt(size(m)), label='%d' % m) for m in (4, 5, 6, 7, 8)],
              title='$M_w$', loc='lower left', bbox_to_anchor=(1.01, 0.0), borderaxespad=0.0,
              edgecolor='none', fontsize=6, labelspacing=0.9, borderpad=0.7, handletextpad=1.0)
    ax.set_xticks(range(46, 69, 2))
    ax.set_yticks(range(20, 35, 2))
    # both legends stand outside the map and must be part of the bounding box
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, 'Fig2_seismicity.' + ext), bbox_extra_artists=(leg1, leg2))
    plt.close(fig)
    return len(cat), int(cat.year.min())


# --------------------------------------------------------------------- Fig. 3
COMPLETENESS = [(4.5, 2007), (5.0, 1960), (5.5, 1920), (6.0, 1920), (6.5, 1920)]


def fig_completeness(work):
    cat = pd.read_csv(os.path.join(work, 'scripts', 'data', 'catalogue_shallow.csv'))
    t = cat.year + (cat.month - 1) / 12.
    fig, axs = plt.subplots(1, 2, figsize=(ps.DOUBLE, 3.0),
                            gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.32))
    ax = axs[0]
    sel = t >= 1900
    ax.scatter(t[sel], cat.mw[sel], s=2.2, c=ps.BLUE, alpha=0.55, edgecolors='none')
    xs, ys = [2027], [4.0]
    for m, y in sorted(COMPLETENESS, key=lambda c: -c[1]):
        xs += [xs[-1], y]
        ys += [m, m]
    ax.plot(xs[1:], ys[1:], color=ps.INK, lw=1.1, drawstyle='default')
    for y in sorted({y for _, y in COMPLETENESS}):
        m = min(mm for mm, yy in COMPLETENESS if yy == y)
        ax.text(y + 1.5, m + 0.06, 'from %d' % y, fontsize=5.5, color=ps.INK, va='bottom',
                bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.3))
    ax.set_xlim(1900, 2020)
    ax.set_ylim(4.0, 8.8)
    ax.set_xlabel('Year')
    ax.set_ylabel('$M_w$')
    n_pre = int((~sel).sum())
    if n_pre:
        ax.text(0.02, 0.98, 'Black line: completeness periods\n'
                '%d historical events before 1900 not shown' % n_pre,
                transform=ax.transAxes, fontsize=5.5, color=ps.INK2, ha='left', va='top')
    ps.panel(ax, 'a', x=-0.1)
    # (b) annual cumulative rates with completeness
    ax = axs[1]
    ms = np.arange(4.5, 8.01, 0.1)
    rate = []
    for m in ms:
        y0 = max(y for mm, y in COMPLETENESS if mm <= m + 1e-9)
        n = ((cat.mw >= m) & (cat.year >= y0)).sum()
        rate.append(n / (2019.36 - y0))
    rate = np.array(rate)
    # one symbol per magnitude at which the cumulative count changes
    ok = (rate > 0) & np.append(np.diff(rate) != 0, True)
    ax.semilogy(ms[ok], rate[ok], 'o', ms=2.8, mfc='white', mec=ps.INK, mew=0.6,
                label='Observed, completeness-corrected')
    fit = (ms >= 5.0) & (ms <= 6.8) & (rate > 0)
    b, a = np.polyfit(ms[fit], np.log10(rate[fit]), 1)
    xx = np.linspace(4.5, 8.0, 50)
    ax.semilogy(xx, 10 ** (a + b * xx), color=ps.ORANGE, lw=1.2,
                label='log$_{10}$N = %.2f − %.2f $M_w$' % (a, -b))
    ax.set_xlabel('$M_w$')
    ax.set_ylabel('Annual rate of events ≥ $M_w$')
    ax.legend(loc='lower left', handlelength=1.4, borderaxespad=0.2)
    ax.grid(which='major', color=ps.GRID, lw=0.4)
    ax.set_axisbelow(True)
    ps.panel(ax, 'b', x=-0.12)
    ps.save(fig, OUT, 'Fig3_completeness_GR')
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
    data = [point_rates(os.path.join(ssm, 'sm_B_faults_smoothed.xml'), 'BG'),
            point_rates(os.path.join(ssm, 'sm_C_adaptive_smoothed.xml'), 'AS')]
    vmax = math.ceil(max(np.log10(d[2]).max() for d in data) * 2) / 2
    vmin = vmax - 4
    fig = plt.figure(figsize=(ps.DOUBLE, 2.75))
    axs = [fig.add_axes([0.0, 0.0, 0.445, 1]), fig.add_axes([0.47, 0.0, 0.445, 1])]
    cax = fig.add_axes([0.93, 0.12, 0.012, 0.76])
    for i, (ax, (x, y, r)) in enumerate(zip(axs, data)):
        ps.basemap(ax, EXTENT)
        sc = ax.scatter(x, y, c=np.clip(np.log10(r), vmin, None), s=6.5, marker='s', linewidths=0,
                        rasterized=True, cmap='Blues', vmin=vmin, vmax=vmax, edgecolors='none', zorder=2)
        for zid, p in Z.items():
            if zid.startswith('Sh'):
                xx, yy = p.exterior.xy
                ax.plot(xx, yy, color=ps.INK2, lw=0.35, zorder=3)
        cities(ax, ms=2.4)
        ax.set_xticks(range(46, 69, 4))
        ax.set_yticks(range(20, 35, 4))
        if i:
            ax.set_yticklabels([])
        ps.panel(ax, 'ab'[i], x=0.0, y=1.01)
    cb = fig.colorbar(sc, cax=cax, extend='min')
    cb.set_label('log$_{10}$ annual rate of $M_w$ ≥ 5.0 per 0.2° cell')
    cb.outline.set_linewidth(0.4)
    ps.save(fig, OUT, 'Fig4_smoothed_seismicity')


# --------------------------------------------------------------------- Fig. 5
def fig_logic_tree(work):
    """complete logic tree in one row: every branch of every level is shown,
    the top branch of each level is expanded to the next level; source-model
    weights are read from model/ssmLT.xml"""
    txt = open(os.path.join(work, 'model', 'ssmLT.xml'), encoding='utf8').read()
    lt = dict(re.findall(r'branchID="([^"]+)">\s*<uncertaintyModel>[^<]*</uncertaintyModel>'
                         r'\s*<uncertaintyWeight>([^<]+)<', txt))
    lt = {k: float(v) for k, v in lt.items()}
    mk = [('mk_seg_c005', 'M1', '3-D, segmented, c = 0.05'), ('mk_full_c005', 'M1', '3-D, full margin, c = 0.05'),
          ('mk_seg_c015', 'M1', '3-D, segmented, c = 0.15'), ('mk_full_c015', 'M1', '3-D, full margin, c = 0.15'),
          ('mk_full_c030', 'M1', '3-D, full margin, c = 0.30'),
          ('mk_line_c005', 'M2', 'line fault, c = 0.05'), ('mk_line_c015', 'M2', 'line fault, c = 0.15'),
          ('mk_line_c030', 'M2', 'line fault, c = 0.30'), ('mk_area', 'M3', 'area zone')]
    levels = [
        ('Crustal source model', [('A  Area zones', lt['A_zones']),
                                  ('B  Faults + smoothed', lt['B_faults_smoothed']),
                                  ('C  Adaptive smoothed', lt['C_adaptive']),
                                  ('D  Zones + faults', lt['D_zones_faults'])]),
        ('Makran subduction', [('%s  %s' % (g, lab), lt[k]) for k, g, lab in mk]),
        ('GMPE shallow crust', [('Zafarani et al. (2018)', 0.33),
                                ('Abrahamson et al. (2014)', 0.33),
                                ('Kotha et al. (2020), −1.28σ', 0.068),
                                ('Kotha et al. (2020), 0', 0.204),
                                ('Kotha et al. (2020), +1.28σ', 0.068)]),
        ('GMPE interface', [('Parker et al. (2020)', 0.34), ('Kuehn et al. (2020)', 0.33),
                            ('Abrahamson & Gülerce (2020)', 0.33)]),
        ('GMPE intraslab', [('Zhao et al. (2006)', 0.25), ('Parker et al. (2020)', 0.25),
                            ('Kuehn et al. (2020)', 0.25),
                            ('Abrahamson & Gülerce (2020)', 0.25)]),
    ]
    assert abs(sum(w for _, w in levels[0][1]) - 1) < 1e-3
    assert abs(sum(w for _, w in levels[1][1]) - 1) < 1e-3
    # axes span the whole figure in inches, so that every column starts where
    # the widest text of the column before it ends (measured, not guessed);
    # (a) source models and (b) ground-motion models in two rows
    W, dy, head = ps.DOUBLE, 0.36, 0.66
    rows = [('a', levels[:2]), ('b', levels[2:])]
    hrow = [head + (max(len(br) for _, br in lv) - 1) * dy + 0.34 for _, lv in rows]
    Hfig = sum(hrow)
    fig = plt.figure(figsize=(W, Hfig))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis('off')
    ax.set_xlim(0, W)
    ax.set_ylim(0, Hfig)
    rend = fig.canvas.get_renderer()
    inv = ax.transData.inverted()

    def right(t):
        bb = t.get_window_extent(rend)
        return inv.transform((bb.x1, bb.y1))[0]

    col = ps.INK
    tick, pad, gap = 0.05, 0.04, 0.14
    ytop, run = Hfig, 1
    for (letter, lv), hr in zip(rows, hrow):
        ax.text(0.0, ytop - 0.03, '(%s)' % letter, fontsize=10, fontweight='bold', va='top')
        px, py = 0.42, ytop - head
        ax.plot(px, py, 's', color=col, ms=3.5)
        x0 = px + 0.10
        for title, br in lv:
            run *= len(br)
            ys = [py - k * dy for k in range(len(br))]
            ax.plot([px, x0], [py, py], color=col, lw=0.6)
            ax.plot([x0, x0], [ys[-1], ys[0]], color=col, lw=0.6)
            texts = []
            for (lab, wt), y in zip(br, ys):
                ax.plot([x0, x0 + tick], [y, y], color=col, lw=0.6)
                ax.plot(x0 + tick, y, 'o', color=col, ms=1.8)
                texts.append(ax.text(x0 + tick + pad, y + 0.02, lab, va='bottom', fontsize=8))
                texts.append(ax.text(x0 + tick + pad, y - 0.03, 'w = %s' % ('%.4f' % wt).rstrip('0'),
                                     va='top', color=ps.INK2, fontsize=8))
            texts.append(ax.text(x0 + tick + pad, ytop - 0.03, title, ha='left', va='top',
                                 fontsize=8.5, fontweight='bold'))
            texts.append(ax.text(x0 + tick + pad, ytop - 0.20, '%d branches, total %s'
                                 % (len(br), format(run, ',')), ha='left', va='top',
                                 color=ps.INK2, fontsize=8))
            xr = max(right(t) for t in texts)
            px, py = x0 + tick, ys[0]
            x0 = xr + gap
            assert xr < W, 'logic tree wider than the page: %.2f in' % xr
        ytop -= hr
    ps.save(fig, OUT, 'Fig5_logic_tree')


# --------------------------------------------------------------------- Fig. 6
def fig_tests(work):
    """single pseudo-prospective test (model_v2/scripts/step2_sources_v2.py):
    models learnt before 2011, tested on 2011-May 2019 Mw >= 5"""
    t = pd.read_csv(os.path.join(work, 'scripts', 'model_test_results.csv'))
    lab = ['A', 'B', 'C', 'D']
    fig, axs = plt.subplots(1, 3, figsize=(ps.DOUBLE, 2.9),
                            gridspec_kw=dict(wspace=0.8))
    x = np.arange(4)
    bw = 0.36
    ax = axs[0]
    ax.bar(x - bw / 2 - 0.01, t.N_fc, bw, color=ps.BLUE, label='Forecast, $M_w$ ≥ 5.0')
    ax.bar(x + bw / 2 + 0.01, t.N_fc_M6, bw, color=ps.ORANGE, label='Forecast, $M_w$ ≥ 6.0')
    for v, c, txt in ((t.N_obs[0], ps.BLUE, 'Observed, $M_w$ ≥ 5.0'),
                      (t.N_obs_M6[0], ps.ORANGE, 'Observed, $M_w$ ≥ 6.0')):
        ax.axhline(v, color=c, lw=0.9, ls=(0, (4, 2)), label='%s (%d)' % (txt, v))
    ax.set_xticks(x, lab, fontsize=6)
    ax.set_xlabel('Crustal source model')
    ax.set_ylabel('Earthquakes in 2011–2019')
    # head-room above the observed line for the legend, clear of the bars
    ax.set_ylim(0, max(t.N_obs[0], t.N_fc.max()) * 1.15)
    ax.set_xlim(-0.6, 3.6)
    ax.legend(loc='lower left', bbox_to_anchor=(-0.3, 1.14), ncol=2, handlelength=1.4,
              columnspacing=0.8, handletextpad=0.5)
    ps.ygrid(ax)
    ps.panel(ax, 'a', x=-0.2, y=1.02)
    ax = axs[1]
    ig = t.IG_per_eq_vs_A
    lo, hi = min(ig.min(), 0) * 1.35, max(ig.max(), 0) * 1.35
    pad = 0.04 * max(hi - lo, 0.02)
    ax.bar(x, ig, 0.6, color=ps.BLUE)
    ax.axhline(0, color=ps.INK, lw=0.6)
    for i, v in enumerate(ig):
        ax.text(i, v + pad if v >= 0 else v - pad, ('%+.3f' % v).replace('-', '−') if v else '0',
                ha='center', va='bottom' if v >= 0 else 'top', fontsize=6)
    ax.set_xticks(x, lab, fontsize=6)
    ax.set_xlabel('Crustal source model')
    ax.set_ylabel('Information gain per\nearthquake, relative to A')
    ax.set_ylim(min(lo, -0.01) - pad, max(hi, 0.01) + 2 * pad)
    ps.ygrid(ax)
    ps.panel(ax, 'b', x=-0.2, y=1.02)
    ax = axs[2]
    ax.bar(x, t.weight, 0.6, color=ps.BLUE, label='Test-based weight')
    ax.axhline(0.25, color=ps.INK, lw=0.9, ls=(0, (4, 2)), label='Equal weight (0.25)')
    for i, v in enumerate(t.weight):
        ax.text(i, 0.012, '%.3f' % v, ha='center', va='bottom', rotation=90, color='white')
    ax.set_xticks(x, lab, fontsize=6)
    ax.set_xlabel('Crustal source model')
    ax.set_ylabel('Logic-tree weight')
    ax.set_ylim(0, 0.30)
    ax.legend(loc='lower right', bbox_to_anchor=(1.05, 1.14), ncol=1, handlelength=1.4,
              handletextpad=0.5)
    ps.ygrid(ax)
    ps.panel(ax, 'c', x=-0.2, y=1.02)
    ps.save(fig, OUT, 'Fig6_model_tests')


# --------------------------------------------------------------------- Fig. 7
def fig_makran_mfd(work):
    from openquake.hazardlib.mfd import YoungsCoppersmith1985MFD
    alt = pd.read_csv(os.path.join(work, 'scripts', 'makran_alternatives.csv'))
    ms = np.arange(6.5, 9.0, 0.05)
    fig, ax = plt.subplots(figsize=(ps.ONEHALF, 3.0))
    styles = {'3d_seg': (ps.BLUE, '-'), '3d_full': (ps.BLUE, (0, (4, 1.5))),
              'line': (ps.ORANGE, '-')}
    lws = {'c005': 0.6, 'c015': 1.2, 'c030': 2.0}
    for (model, cid), g in alt[alt.model != 'area'].groupby(['model', 'coupling'], sort=False):
        tot = np.zeros_like(ms)
        for _, r in g.iterrows():
            mfd = YoungsCoppersmith1985MFD.from_total_moment_rate(
                6.5, 0.85, r.Mmax - 0.25, float(r.Mo_rate), 0.1)
            rr = mfd.get_annual_occurrence_rates()
            tot += np.array([sum(v for m, v in rr if m >= x - 1e-6) for x in ms])
        col, ls = styles[model]
        ax.semilogy(ms, np.where(tot > 0, tot, np.nan), color=col, ls=ls, lw=lws[cid],
                    drawstyle='steps-post')
    # M3: the truncated G-R of the model file (Sh-08, Mw 6.5-8.1)
    mk3 = open(os.path.join(work, 'model', 'ssm', 'makran_area.xml'), encoding='utf8').read()
    a, b3, m3 = (float(v) for v in re.search(
        r'aValue="([\d.\-]+)" bValue="([\d.]+)" maxMag="([\d.]+)"', mk3).groups())
    area = 10 ** (a - b3 * ms) - 10 ** (a - b3 * m3)
    ax.semilogy(ms, np.where(area > 0, area, np.nan), color=ps.AQUA, lw=1.6,
                ls=(0, (5, 1.5, 1, 1.5)))
    # observed: one event of Mw >= 6.5 (1945) in 1920.0-2019.36, with the exact 95 % Poisson
    # interval of one event (0.0253 to 5.572 events)
    from scipy.stats import chi2
    obs = 1 / (2019.36 - 1920.0)
    lo, hi = chi2.ppf(0.025, 2) / 2, chi2.ppf(0.975, 4) / 2
    ax.errorbar([6.5], [obs], yerr=[[obs * (1 - lo)], [obs * (hi - 1)]], fmt='o', color=ps.INK,
                mfc='white', ms=4.5, mew=0.9, capsize=2.5, lw=0.9, zorder=6)
    ax.annotate('Observed: one event $M_w$ ≥ 6.5\n(1945, $M_w$ 8.1) in 1920–2019,\n'
                'with 95 % Poisson interval', (6.5, obs * 0.2), xytext=(6.6, 3.6e-4),
                va='center', color=ps.INK)
    ax.legend(handles=[
        Line2D([], [], color=ps.BLUE, label='M1 3-D, segmented W + E'),
        Line2D([], [], color=ps.BLUE, ls=(0, (4, 1.5)), label='M1 3-D, full margin'),
        Line2D([], [], color=ps.ORANGE, label='M2 line fault'),
        Line2D([], [], color=ps.AQUA, lw=1.6, ls=(0, (5, 1.5, 1, 1.5)), label='M3 area zone Sh-08'),
        Line2D([], [], color=ps.INK2, lw=lws['c005'], label='Coupling 0.05'),
        Line2D([], [], color=ps.INK2, lw=lws['c015'], label='Coupling 0.15'),
        Line2D([], [], color=ps.INK2, lw=lws['c030'], label='Coupling 0.30')],
        loc='upper center', bbox_to_anchor=(0.45, -0.2), ncol=2, columnspacing=1.2,
        handlelength=2.4)
    ax.set_xlabel('$M_w$')
    ax.set_ylabel('Annual rate of events ≥ $M_w$')
    ax.set_xlim(6.4, 9.0)
    ax.set_ylim(1e-4, 1.0)
    ax.grid(which='major', color=ps.GRID, lw=0.4)
    ax.set_axisbelow(True)
    ps.save(fig, OUT, 'Fig7_makran_MFD')


if __name__ == '__main__':
    work = sys.argv[1]
    fig_sources(work)
    print('catalogue n, first year:', fig_seismicity(work))
    a, b = fig_completeness(work)
    print('regional G-R (shallow): a=%.2f b=%.2f' % (a, b))
    fig_smoothed(work)
    fig_logic_tree(work)
    fig_tests(work)
    fig_makran_mfd(work)
    print(sorted(f for f in os.listdir(OUT) if f.endswith('.png')))
