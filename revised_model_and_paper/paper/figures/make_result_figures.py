"""
Figures 7 and 9-17 of the paper, drawn from the model files and the result
tables of a finished run (model_v3):

  Fig7   magnitude-frequency distributions of the Makran alternatives
  Fig9   logic tree
  Fig10  mean uniform hazard spectra
  Fig11  hazard maps
  Fig12  source contributions
  Fig13  magnitude-distance deaggregation
  Fig14  range of the weight ensemble
  Fig15  sensitivity (tornado) diagrams
  Fig16  S_S and S_1
  Fig17  design spectra

Usage (OpenQuake python):  python make_result_figures.py [figure numbers]
"""
import math
import os
import re
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.colors import BoundaryNorm
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch, PathPatch
from matplotlib.path import Path
from scipy.stats import chi2

import fig_style as fs

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.join(HERE, '..', '..', 'model_v3')
MODEL = os.path.join(V3, 'model')
RES = os.path.join(MODEL, 'results_design_values')
PPD = os.path.join(MODEL, 'postprocess_results')
EXTRA = os.path.join(V3, 'results')
SCRIPTS = os.path.join(V3, 'scripts')
OUT = HERE
LEVELS = ['10% in 50 yr (475 yr)', '5% in 50 yr (975 yr)', '2% in 50 yr (2475 yr)']
SERIES = [fs.BLUE, fs.YELLOW, fs.RED]
MARKERS = ['o', 's', '^']


def period(imt):
    return 0.0 if imt == 'PGA' else float(imt[3:-1])


# ------------------------------------------------------------------ Fig 7
def cum_rates(xml, ids=None):
    """(magnitude bin edges, cumulative rate at each lower edge) of the incremental MFDs of a file"""
    s = open(xml, encoding='utf8').read()
    tot = {}
    for sid, m0, rates in re.findall(
            r'Source id="([^"]+)".*?<incrementalMFD minMag="([\d.]+)" binWidth="0.1">\s*<occurRates>([^<]+)</occurRates>',
            s, re.S):
        if ids and not any(k in sid for k in ids):
            continue
        for i, r in enumerate(rates.split()):
            m = round(float(m0) - 0.05 + 0.1 * i, 2)
            tot[m] = tot.get(m, 0.) + float(r)
    m = np.array(sorted(tot))
    r = np.array([tot[k] for k in m])
    return m, r[::-1].cumsum()[::-1]


def fig7():
    ssm = os.path.join(MODEL, 'ssm')
    a = open(os.path.join(ssm, 'makran_area.xml'), encoding='utf8').read()
    av, bv, mx, mn = [float(x) for x in re.search(
        r'aValue="([\d.\-]+)" bValue="([\d.]+)" maxMag="([\d.]+)" minMag="([\d.]+)"', a).groups()]
    mm = np.linspace(mn, mx - 0.03, 200)
    area = 10 ** (av - bv * mm) - 10 ** (av - bv * mx)
    dur = 2019.36 - 1920
    obs, lo, hi = 1 / dur, chi2.ppf(0.025, 2) / 2 / dur, chi2.ppf(0.975, 4) / 2 / dur
    fig, axs = plt.subplots(1, 3, figsize=(fs.WIDTH, 2.5), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, (kind, lab), letter in zip(axs, (('seg', 'M1, segmented (west + east)'), ('full', 'M1, full margin'),
                                             ('line', 'M2, line fault')), 'abc'):
        for (cid, c), col in zip((('c005', '0.05'), ('c015', '0.15'), ('c030', '0.30')), SERIES):
            m, r = cum_rates(os.path.join(ssm, 'makran_%s_%s.xml' % (kind, cid)))
            ax.step(np.append(m, m[-1] + 0.1), np.append(r, r[-1]), where='post', color=col, lw=2,
                    solid_joinstyle='miter')
        ax.plot(mm, area, color='#6b6b6b', lw=1.8, ls='-.')
        ax.errorbar([6.5], [obs], yerr=[[obs - lo], [hi - obs]], fmt='o', color=fs.INK, mfc='white', ms=6,
                    mew=1.3, capsize=4, lw=1.3, zorder=6)
        ax.set_yscale('log')
        ax.set_ylim(1e-4, 3e-1)
        ax.set_xlim(6.38, 9.0)
        ax.set_xticks([6.5, 7.0, 7.5, 8.0, 8.5] + ([9.0] if letter == 'c' else []))
        ax.set_xlabel('Magnitude M$_w$')
        ax.grid(color=fs.GRID, lw=0.6)
        ax.set_axisbelow(True)
        fs.title(ax, letter, lab, y=1.04, fontsize=7.6)
    axs[0].set_ylabel('Annual rate of events ≥ M$_w$')
    h = [Line2D([], [], color=c, lw=2, label='Coupling ' + l) for c, l in zip(SERIES, ('0.05', '0.15', '0.30'))]
    h.append(Line2D([], [], color='#6b6b6b', lw=1.8, ls='-.', label='M3 area zone Sh-08 (same in every panel)'))
    fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.05, 1.085), ncol=4, columnspacing=1.4, handlelength=1.6, fontsize=8)
    fig.legend(handles=[Line2D([], [], color=fs.INK, marker='o', mfc='white', ms=6, mew=1.3, lw=1.3,
                               label='Observed rate: one event of M$_w$ ≥ 6.5 in 1920–2019, with its 95 % Poisson interval')],
               loc='lower left', bbox_to_anchor=(0.05, 1.0), fontsize=8)
    fs.save(fig, OUT, 'Fig7')


# ------------------------------------------------------------------ Fig 9
def lt_weights(path):
    s = open(path, encoding='utf8').read()
    out = {}
    for bs, body in re.findall(r'branchSetID="([^"]+)"[^>]*>(.*?)</logicTreeBranchSet>', s, re.S):
        out[bs] = re.findall(r'branchID="([^"]+)">.*?<uncertaintyWeight>([\d.]+)', body, re.S)
    return out


def fig9():
    sm = lt_weights(os.path.join(MODEL, 'ssmLT.xml'))
    gm = lt_weights(os.path.join(MODEL, 'gmmLT.xml'))
    crust = {'A_zones': 'A  Area zones', 'B_faults_smoothed': 'B  Faults + smoothed seismicity',
             'C_adaptive': 'C  Adaptive smoothed seismicity', 'D_zones_faults': 'D  Zones + faults'}

    def mk(b):
        b = b[3:]
        if b == 'area':
            return 'M3 area zone Sh-08'
        t, c = b.split('_')
        return '%s, c = %.2f' % ({'seg': 'M1 3-D, segmented', 'full': 'M1 3-D, full margin', 'line': 'M2 line fault'}[t],
                                 int(c[1:]) / 100)
    dib = {'dibba_long': 'Digitised trace, 293 km', 'dibba_short': 'Central part, 64 km'}
    gname = {'asc_zaf': 'Zafarani et al. (2018)', 'asc_ask': 'Abrahamson et al. (2014)',
             'asc_k20_lo': 'Kotha et al. (2020), −1.28σ', 'asc_k20_ce': 'Kotha et al. (2020), median',
             'asc_k20_hi': 'Kotha et al. (2020), +1.28σ',
             'sif_p20': 'Parker et al. (2020)', 'sif_k20': 'Kuehn et al. (2020)', 'sif_ag20': 'Abrahamson & Gülerce (2020)',
             'slab_z06': 'Zhao et al. (2006)', 'slab_p20': 'Parker et al. (2020)', 'slab_k20': 'Kuehn et al. (2020)',
             'slab_ag20': 'Abrahamson & Gülerce (2020)'}
    order_mk = sorted(sm['bs_makran'], key=lambda kv: ({'seg': 0, 'full': 0, 'line': 1, 'area': 2}[kv[0][3:].split('_')[0]],
                                                      kv[0][-3:], {'seg': 0, 'full': 1}.get(kv[0][3:].split('_')[0], 0)))
    n_c, n_m, n_d = len(sm['bs_sm']), len(sm['bs_makran']), len(sm.get('bs_dibba', [])) or 1
    n_a, n_i, n_s = len(gm['bs_asc']), len(gm['bs_sif']), len(gm['bs_slab'])
    W, H = 100., 104.
    fig = plt.figure(figsize=(fs.WIDTH, fs.WIDTH * H / W))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis('off')
    bh, dy = 3.6, 4.75

    def column(x, w, y0, head, sub1, sub2, rows, fc, ec, note=True, wfmt='%s'):
        ax.text(x, y0 - 9.6, head, fontsize=9.5, fontweight='bold', va='center')
        ax.text(x, y0 - 6.9, sub1, fontsize=8, color=fs.INK2, va='center')
        ax.text(x, y0 - 4.4, sub2, fontsize=8, color=fs.INK2, va='center')
        for i, (lab, wgt) in enumerate(rows):
            y = y0 + i * dy
            ax.add_patch(FancyBboxPatch((x, y), w, bh, boxstyle='round,pad=0,rounding_size=0.5', fc=fc, ec=ec, lw=1.1))
            ax.text(x + 1.0, y + bh / 2, lab, va='center', fontsize=7.6)
            ax.text(x + w - 1.0, y + bh / 2, wfmt % wgt, va='center', ha='right', fontsize=7.6, fontweight='bold')
        if note:
            ax.text(x + w / 2, y0 + len(rows) * dy + 0.9, 'repeated after every branch to the left', fontsize=7.5,
                    style='italic', color=fs.INK2, ha='center', va='center')
        return [y0 + i * dy + bh / 2 for i in range(len(rows))]

    def link(x0, x1, ys, y_from):
        """connector from the first box of the previous column to every box of this one"""
        xm = (x0 + x1) / 2
        ax.plot([x0, xm], [y_from, y_from], color=fs.INK2, lw=0.8)
        ax.plot([xm, xm], [ys[0], ys[-1]], color=fs.INK2, lw=0.8)
        for y in ys:
            ax.plot([xm, x1], [y, y], color=fs.INK2, lw=0.8)

    def root(x, y):
        ax.plot([x - 3.4, x], [y, y], color=fs.INK2, lw=0.8)
        ax.plot([x - 3.4], [y], 'o', color=fs.INK, ms=4.5)

    # (a) source model
    ya = 12.5
    ax.text(0.3, ya - 9.6, '(a)', fontsize=10, fontweight='bold', va='center')
    xs, ws = (5.0, 40.5, 74.3), (33.5, 31.8, 25.5)
    yc = column(xs[0], ws[0], ya, 'Crustal source model', 'weights from the pseudo-prospective test',
                '%d branches → %d paths' % (n_c, n_c), [(crust[k], '%.3f' % float(w)) for k, w in sm['bs_sm']],
                '#dbe7f9', fs.BLUE, note=False)
    ym = column(xs[1], ws[1], ya, 'Makran subduction source', 'priors × likelihood of the 1945 earthquake',
                '%d branches → %d paths' % (n_m, n_c * n_m), [(mk(k), '%.4f' % float(w)) for k, w in order_mk],
                '#fde3d6', fs.ORANGE)
    root(xs[0], yc[0])
    link(xs[0] + ws[0], xs[1], ym, yc[0])
    if 'bs_dibba' in sm:
        yd = column(xs[2], ws[2], ya, 'Dibba fault trace', 'judgement',
                    '%d branches → %d paths' % (n_d, n_c * n_m * n_d),
                    [(dib[k], '%.2f' % float(w)) for k, w in sm['bs_dibba']], '#ece4f5', '#7b52ab')
        link(xs[1] + ws[1], xs[2], yd, ym[0])
    # (b) ground motion
    yb = ya + n_m * dy + 16.5
    ax.text(0.3, yb - 9.6, '(b)', fontsize=10, fontweight='bold', va='center')
    n0 = n_c * n_m * n_d
    xg, wg = (5.0, 35.4, 68.4), (28.4, 31.0, 31.4)
    y1 = column(xg[0], wg[0], yb, 'GMPE, shallow crust', 'judgement', '%d branches → %s paths' % (n_a, format(n0 * n_a, ',')),
                [(gname[k], w) for k, w in gm['bs_asc']], '#d9f1ea', fs.GREEN, note=False)
    y2 = column(xg[1], wg[1], yb, 'GMPE, subduction interface', 'judgement',
                '%d branches → %s paths' % (n_i, format(n0 * n_a * n_i, ',')),
                [(gname[k], w) for k, w in gm['bs_sif']], '#d9f1ea', fs.GREEN)
    y3 = column(xg[2], wg[2], yb, 'GMPE, intraslab', 'judgement',
                '%d branches → %s paths' % (n_s, format(n0 * n_a * n_i * n_s, ',')),
                [(gname[k], w) for k, w in gm['bs_slab']], '#d9f1ea', fs.GREEN)
    root(xg[0], y1[0])
    link(xg[0] + wg[0], xg[1], y2, y1[0])
    link(xg[1] + wg[1], xg[2], y3, y2[0])
    yt = yb + n_a * dy + 3.0
    ax.add_patch(FancyBboxPatch((5.0, yt), 94.8, 4.2, boxstyle='round,pad=0,rounding_size=0.5', fc='#f1f1f1', ec='none'))
    ax.text(52.4, yt + 2.1, 'Total: %s = %s end branches; the number in each box is the branch weight' % (
        ' × '.join(str(n) for n in ((n_c, n_m, n_d) if 'bs_dibba' in sm else (n_c, n_m)) + (n_a, n_i, n_s)),
        format(n0 * n_a * n_i * n_s, ',')), ha='center', va='center', fontsize=8.5)
    ax.set_ylim(yt + 5.2, 0)
    fig.set_size_inches(fs.WIDTH, fs.WIDTH * (yt + 5.2) / W)
    fs.save(fig, OUT, 'Fig9', tight=False)


# ------------------------------------------------------------------ Fig 10
def fig10():
    r2 = pd.read_csv(os.path.join(RES, 'R2_UHS_mean.csv'))
    imts = [c for c in r2.columns if c == 'PGA' or c.startswith('SA(')]
    T = np.array([period(i) for i in imts])
    fig, axs = plt.subplots(2, 4, figsize=(fs.WIDTH, 3.5), sharex=True, sharey=True,
                            gridspec_kw=dict(hspace=0.3, wspace=0.14))
    top = math.ceil(r2[imts].values.max() / 0.2 + 0.3) * 0.2
    for ax, c in zip(axs.flat, fs.ORDER):
        for k, lvl in enumerate(LEVELS):
            d = r2[(r2.City == c) & (r2.Hazard_level == lvl)][imts].values[0]
            ax.plot(T, d, color=SERIES[k], lw=1.8, marker=MARKERS[k], ms=4, mec='white', mew=0.5, clip_on=False)
        ax.set_title(c, loc='left', fontweight='bold', pad=4)
        ax.set_ylim(0, top)
        ax.set_xlim(0, 4)
        ax.set_xticks(range(5))
        fs.ygrid(ax)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    for ax in axs[:, 0]:
        ax.set_ylabel('Spectral acceleration (g)')
    fig.legend(handles=[Line2D([], [], color=SERIES[k], marker=MARKERS[k], ms=4, mec='white', mew=0.5, lw=1.8, label=l)
                        for k, l in enumerate(('10 % in 50 years (475 yr)', '5 % in 50 years (975 yr)',
                                               '2 % in 50 years (2475 yr)'))],
               title='Probability of exceedance (return period)', alignment='left',
               loc='lower left', bbox_to_anchor=(0.12, 0.93), ncol=3, columnspacing=2.5)
    fs.save(fig, OUT, 'Fig10')


# ------------------------------------------------------------------ Fig 11
EMIRATES = {'Abu Dhabi': 'Abu Dhabi', 'Dubay': 'Dubai', 'Sharjah': 'Sharjah', 'Ajman': 'Ajman',
            'Umm Al Qaywayn': 'Umm Al Quwain', 'Ras Al Khaymah': 'Ras Al Khaimah', 'Fujayrah': 'Fujairah'}


def uae_shapes():
    from shapely.ops import unary_union
    em = fs.world('states_provinces')
    em = em[(em.iso_a2 == 'AE') & em.name.isin(list(EMIRATES))].copy()
    return em, unary_union(list(em.geometry))


def clip_patch(geom, ax):
    verts, codes = [], []
    for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        for ring in [p.exterior] + list(p.interiors):
            xy = np.asarray(ring.coords)
            verts += xy.tolist()
            codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
    patch = PathPatch(Path(verts, codes), transform=ax.transData, fc='none', ec='none')
    ax.add_patch(patch)
    return patch


def fig11():
    g = pd.read_csv(os.path.join(RES, 'R5_grid_values_rock.csv'))
    em, uae = uae_shapes()
    tri = mtri.Triangulation(g.lon, g.lat)
    ext = (51.4, 56.65, 22.5, 26.3)
    lev_pga = [0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30, 0.40, 0.60]
    lev_ss = [0, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00, 1.20]
    lev_s1 = [0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50]
    if g.S_S.max() > lev_ss[-1]:
        lev_ss[-1] = math.ceil(g.S_S.max() * 10) / 10
    assert g.PGA_2475.max() <= lev_pga[-1] and g.S_1.max() <= lev_s1[-1], 'extend the contour levels'
    panels = [('PGA_475', 'PGA, 10 % in 50 years (475 yr)', lev_pga), ('PGA_975', 'PGA, 5 % in 50 years (975 yr)', lev_pga),
              ('PGA_2475', 'PGA, 2 % in 50 years (2475 yr)', lev_pga),
              ('S_S', 'S$_S$, risk-targeted (0.2 s)', lev_ss), ('S_1', 'S$_1$, risk-targeted (1.0 s)', lev_s1)]
    fig = plt.figure(figsize=(fs.WIDTH, 4.9))
    Wd, Hg, dx = 0.29, 0.31, 0.322
    pos = [(0.045, 0.66), (0.045 + dx, 0.66), (0.045 + 2 * dx, 0.66), (0.045, 0.13), (0.045 + dx, 0.13)]
    cs = {}
    cmap = plt.get_cmap('YlOrRd')

    def base(ax, i):
        fs.geo_axes(ax, ext)
        ax.set_xticks([52, 54, 56])
        ax.set_yticks([23, 24, 25, 26])
        if i not in (0, 3):
            ax.set_yticklabels([])
        ax.tick_params(labelsize=7.5)

    def cities(ax):
        for n, (x, y) in fs.CITY_XY.items():
            ax.plot(x, y, 's', color=fs.INK, mec='white', mew=0.5, ms=3.6, zorder=6)
    for i, ((k, ttl, lev), (x, y)) in enumerate(zip(panels, pos)):
        ax = fig.add_axes([x, y, Wd, Hg])
        base(ax, i)
        norm = BoundaryNorm(lev, cmap.N)
        cf = ax.tricontourf(tri, g[k].fillna(0.0).clip(upper=lev[-1] - 1e-6), levels=lev, cmap=cmap, norm=norm, zorder=1)
        cf.set_clip_path(clip_patch(uae, ax))
        em.boundary.plot(ax=ax, color=fs.INK, lw=0.5, zorder=3)
        cities(ax)
        fs.title(ax, 'abcde'[i], ttl, y=1.02, fontsize=7.4)
        cs[k] = (cf, lev)

    def cbar(key, rect, label, show):
        cf, lev = cs[key]
        cax = fig.add_axes(rect)
        cb = fig.colorbar(cf, cax=cax, orientation='horizontal', spacing='uniform', ticks=lev)
        cb.ax.set_xticklabels(['%.2f' % v if j in show else '' for j, v in enumerate(lev)])
        cb.ax.tick_params(labelsize=8, length=2.5)
        cb.outline.set_linewidth(0.6)
        cb.set_label(label, labelpad=2)
    cbar('PGA_475', [0.17, 0.575, 0.69, 0.018], 'Peak ground acceleration on rock (g), panels (a)–(c)', range(11))
    cbar('S_S', [0.06, 0.055, Wd - 0.03, 0.018], 'S$_S$ (g), panel (d)', (0, 2, 4, 6, 8, 10))
    cbar('S_1', [0.06 + dx, 0.055, Wd - 0.03, 0.018], 'S$_1$ (g), panel (e)', (0, 2, 4, 6, 8, 10))
    # key map
    ax = fig.add_axes([0.045 + 2 * dx, 0.13, Wd, Hg])
    base(ax, 5)
    em.plot(ax=ax, color='white', edgecolor=fs.INK, lw=0.5, zorder=1)
    cities(ax)
    lab = {'Ras Al Khaimah': (54.35, 26.08), 'Umm Al Quwain': (54.35, 25.74), 'Ajman': (54.35, 25.40),
           'Sharjah': (54.35, 25.06), 'Dubai': (54.35, 24.72), 'Abu Dhabi': (53.75, 23.85),
           'Al Ain': (55.55, 24.21), 'Fujairah': (55.9, 23.72)}
    for n, (x, y) in lab.items():
        cx, cy = fs.CITY_XY[n]
        if n == 'Al Ain':
            ax.text(x, y, n, fontsize=8, ha='right', va='center', zorder=7)
            continue
        ha = 'right' if n not in ('Abu Dhabi', 'Fujairah') else 'center'
        ax.annotate(n, (cx, cy), xytext=(x, y), fontsize=8, ha=ha, va='center', zorder=7,
                    arrowprops=dict(arrowstyle='-', color=fs.INK2, lw=0.5, shrinkA=1, shrinkB=2,
                                    relpos=(1.0, 0.5) if ha == 'right' else (0.5, 1.0)))
    ax.text(52.15, 23.05, 'SAUDI\nARABIA', fontsize=8, color=fs.INK2, ha='center', va='center')
    ax.text(56.0, 22.87, 'OMAN', fontsize=8, color=fs.INK2, ha='center', va='center')
    fs.title(ax, 'f', 'Emirates and the eight cities', y=1.02, fontsize=7.4)
    fig.legend(handles=[Line2D([], [], color=fs.INK, marker='s', lw=0, ms=4, label='City'),
                        Line2D([], [], color=fs.INK, lw=0.7, label='Emirate boundary')],
               loc='lower left', bbox_to_anchor=(0.045 + 2 * dx, -0.03))
    fs.save(fig, OUT, 'Fig11')


# ------------------------------------------------------------------ Fig 12
SRC_CATS = [('Crustal distributed seismicity', 'Crustal distributed seismicity', fs.BLUE),
            ('Iranian faults (GEM/EMME)', 'Faults in Iran (GEM/EMME)', fs.ORANGE),
            ('UAE faults (Dibba, Oman Range Frontal)', 'Dibba and Oman Range faults', fs.GREEN),
            ('Makran interface', 'Makran interface', fs.YELLOW),
            ('Intraslab zones', 'Intermediate-depth zones', fs.PINK)]


def fig12():
    sc = pd.read_csv(os.path.join(EXTRA, 'source_contributions.csv'))
    sc['city'] = sc.city.map(fs.PPCITY).fillna(sc.city)
    fig, axs = plt.subplots(1, 2, figsize=(fs.WIDTH, 2.6), sharey=True, gridspec_kw=dict(wspace=0.07))
    y = np.arange(len(fs.ORDER))[::-1]
    for i, (ax, imt) in enumerate(zip(axs, ('PGA', 'SA(1.0)'))):
        d = sc[(sc.imt == imt) & (sc.return_period == 2475)].pivot_table(
            index='city', columns='category', values='fraction').reindex(fs.ORDER).fillna(0)
        left = np.zeros(len(fs.ORDER))
        tot = sum(d[c].values for c, _, _ in SRC_CATS)
        for cat, lab, col in SRC_CATS:
            v = d[cat].values / tot * 100
            ax.barh(y, v, left=left, height=0.64, color=col, edgecolor='white', linewidth=0.8, label=lab)
            for yy, l0, vv in zip(y, left, v):
                if vv >= 10.5:
                    ax.text(l0 + vv / 2, yy, '%.0f' % vv, ha='center', va='center', fontsize=8.5,
                            color=fs.INK if col == fs.YELLOW else 'white')
            left += v
        ax.set_xlim(0, 100)
        ax.set_xlabel('Share of the 2475-year hazard (%)')
        ax.spines['left'].set_visible(False)
        fs.title(ax, 'ab'[i], 'PGA' if imt == 'PGA' else 'SA(1.0 s)', y=1.0)
    axs[0].set_yticks(y, fs.ORDER)
    for ax in axs:
        ax.tick_params(axis='y', length=0)
    h, l = axs[0].get_legend_handles_labels()
    o = [0, 1, 2, 3, 4]
    fig.legend([h[k] for k in o], [l[k] for k in o], loc='lower center', bbox_to_anchor=(0.52, 0.98), ncol=3,
               columnspacing=1.5, handlelength=1.4)
    fs.save(fig, OUT, 'Fig12')


# ------------------------------------------------------------------ Fig 13
def fig13(rp=2475, r_max=400.):
    d = pd.read_csv(os.path.join(EXTRA, 'deagg_M_R_eps.csv'))
    d = d[d.return_period == rp]
    summ = pd.read_csv(os.path.join(EXTRA, 'deagg_summary.csv'))
    lev = [0.1, 0.5, 1, 2, 3, 5, 7.5, 10, 15, 20, 25, 30, 40]
    cmap = plt.get_cmap('YlOrRd')
    norm = BoundaryNorm(lev, cmap.N)
    cities = ['AbuDhabi', 'Dubai', 'RasAlKhaimah', 'Fujairah']
    fig, axs = plt.subplots(4, 2, figsize=(fs.WIDTH * 0.8, 7.2), sharex=True, sharey=True,
                            gridspec_kw=dict(hspace=0.3, wspace=0.07))
    mb = np.arange(4.5, 9.01, 0.5)
    rb = np.arange(0, r_max + 1, 25.)
    for r, city in enumerate(cities):
        for c, imt in enumerate(('PGA', 'SA(1.0)')):
            ax = axs[r, c]
            g = d[(d.city == city) & (d.imt == imt)].groupby(['M_lo', 'R_lo']).share.sum().reset_index()
            z = np.full((len(mb) - 1, len(rb) - 1), np.nan)
            for _, q in g.iterrows():
                i, j = int(round((q.M_lo - mb[0]) / 0.5)), int(round(q.R_lo / 25.))
                if 0 <= i < z.shape[0] and 0 <= j < z.shape[1] and 100 * q.share >= lev[0]:
                    z[i, j] = min(100 * q.share, lev[-1] - 1e-6)
            pc = ax.pcolormesh(rb, mb, np.ma.masked_invalid(z), cmap=cmap, norm=norm, edgecolors='#e9e9e9', linewidth=0.4)
            for v in rb:
                ax.axvline(v, color='#ededed', lw=0.4, zorder=0)
            for v in mb:
                ax.axhline(v, color='#ededed', lw=0.4, zorder=0)
            sm = summ[(summ.city == city) & (summ.imt == imt) & (summ.return_period == rp)].iloc[0]
            ax.plot(sm.R_mean, sm.M_mean, 'D', mfc='white', mec=fs.INK, mew=1.4, ms=6.5, zorder=6)
            ax.text(0.985, 0.04, 'mean: M$_w$ %.1f, %.0f km, ε = %.1f' % (sm.M_mean, sm.R_mean, sm.eps_mean),
                    transform=ax.transAxes, ha='right', va='bottom', fontsize=8.5,
                    bbox=dict(fc='white', ec='none', alpha=0.8, pad=1))
            ax.set_xlim(0, r_max)
            ax.set_xticks([0, 100, 200, 300] + ([400] if c else []))
            ax.set_ylim(4.5, 9.0)
            ax.set_yticks([5, 6, 7, 8, 9])
            for s in ax.spines.values():
                s.set_visible(True)
            fs.title(ax, 'abcdefgh'[2 * r + c], '%s, %s' % (fs.PPCITY[city], 'PGA' if imt == 'PGA' else 'SA(1.0 s)'), y=1.03)
            if c == 0:
                ax.set_ylabel('Magnitude M$_w$')
            if r == 3:
                ax.set_xlabel('Rupture distance R$_{rup}$ (km)')
    cax = fig.add_axes([0.93, 0.36, 0.022, 0.38])
    cb = fig.colorbar(pc, cax=cax, ticks=lev, spacing='uniform')
    cb.ax.set_yticklabels(['%g' % v for v in lev])
    cb.set_label('Contribution to the hazard per bin (%); white: below 0.1 %')
    cb.outline.set_linewidth(0.6)
    fig.legend(handles=[Line2D([], [], marker='D', mfc='white', mec=fs.INK, mew=1.4, ms=6.5, lw=0,
                               label='Mean\nmagnitude\nand distance')],
               loc='center left', bbox_to_anchor=(0.9, 0.27), handletextpad=0.3)
    fs.save(fig, OUT, 'Fig13')


# ------------------------------------------------------------------ Fig 14
def fig14():
    en = pd.read_csv(os.path.join(PPD, '2_ensemble_range.csv'))
    en['city'] = en.city.map(fs.PPCITY)
    imts = [('PGA', 'PGA'), ('SA(0.2)', 'SA(0.2 s)'), ('SA(1.0)', 'SA(1.0 s)'), ('SA(3.0)', 'SA(3.0 s)')]
    fig, axs = plt.subplots(1, 4, figsize=(fs.WIDTH, 2.75), sharey=True, gridspec_kw=dict(wspace=0.12))
    y = np.arange(len(fs.ORDER))[::-1]
    for i, (ax, (imt, lab)) in enumerate(zip(axs, imts)):
        d = en[(en.imt == imt) & (en.return_period == 2475)].set_index('city').loc[fs.ORDER]
        for yy in y[::2]:
            ax.axhspan(yy - 0.5, yy + 0.5, color='#f3f3f3', lw=0, zorder=0)
        ax.barh(y, d.p95 - d.p05, left=d.p05, height=0.42, color='#a5c8f3', zorder=2)
        ax.vlines(d.p50, y - 0.32, y + 0.32, color=fs.NAVY, lw=2.2, zorder=3)
        ax.plot(d.tested, y, 'o', color=fs.RED, mec='white', mew=0.6, ms=5.5, zorder=5)
        ax.set_xlim(0, d.p95.max() * 1.13)
        ax.xaxis.set_major_locator(plt.MaxNLocator(3))
        ax.set_xlabel(lab + ' (g)')
        ax.set_ylim(-0.5, len(y) - 0.5)
        fs.xgrid(ax)
        ax.spines['left'].set_visible(False)
        ax.tick_params(axis='y', length=0)
        fs.title(ax, 'abcd'[i], lab, y=1.01)
    axs[0].set_yticks(y, fs.ORDER)
    fig.legend(handles=[Patch(color='#a5c8f3', label='5–95 % range of the weight sets'),
                        Line2D([], [], color=fs.NAVY, lw=2.2, label='Median'),
                        Line2D([], [], color=fs.RED, marker='o', mec='white', lw=0, ms=6,
                               label='Test-based weights (adopted)')],
               loc='lower center', bbox_to_anchor=(0.53, 0.99), ncol=3, columnspacing=2.5)
    fs.save(fig, OUT, 'Fig14')


# ------------------------------------------------------------------ Fig 15
GROUP = ['GMPE, shallow crust', 'Crustal source model', 'Makran branch', 'Makran representation',
         'Dibba fault trace', 'GMPE, interface', 'GMPE, intraslab']
GROUP_OF = {'GMPE Active Shallow Crust': 'GMPE, shallow crust', 'Crustal source model': 'Crustal source model',
            'Makran branch': 'Makran branch', 'Makran representation': 'Makran representation',
            'Dibba fault trace': 'Dibba fault trace',
            'GMPE Subduction Interface': 'GMPE, interface', 'GMPE Subduction IntraSlab': 'GMPE, intraslab'}


def branch_name(b):
    b = b.strip('[]').replace(']', '')
    names = {'A_zones': 'A', 'B_faults_smoothed': 'B', 'C_adaptive': 'C', 'D_zones_faults': 'D',
             '3d': 'M1', 'line': 'M2', 'area': 'M3', 'mk_area': 'M3', 'dibba_long': '293 km', 'dibba_short': '64 km'}
    if b in names:
        return names[b]
    if b.startswith('mk_'):
        t, c = b[3:].split('_')
        return '%s, c = %.2f' % ({'seg': 'M1 seg.', 'full': 'M1 full', 'line': 'M2'}[t], int(c[1:]) / 100)
    for k, v in (('Zafarani', 'Zafarani'), ('AbrahamsonEtAl2014', 'ASK14'), ('Kotha', 'Kotha'), ('Parker', 'Parker'),
                 ('Kuehn', 'Kuehn'), ('AbrahamsonGulerce', 'A&G'), ('Zhao', 'Zhao')):
        if k in b:
            if k == 'Kotha':
                e = float(b.split('=')[1])
                return ('Kotha %+.2fσ' % e).replace('-', '−') if e else 'Kotha median'
            return v
    return b


def fig15():
    t = pd.read_csv(os.path.join(PPD, '3_tornado_branches.csv'))
    sc = pd.read_csv(os.path.join(PPD, '1_scenarios_UHS.csv'))
    s1 = sc[sc.scenario.str.startswith('S1') & (sc.return_period == 2475)].set_index('city')
    groups = [g for g in GROUP if g in set(t.group.map(GROUP_OF))]
    fig, axs = plt.subplots(2, 2, figsize=(fs.WIDTH, 4.9 + 0.3 * (len(groups) - 6)),
                            gridspec_kw=dict(hspace=0.55, wspace=0.1))
    for r, city in enumerate(('Dubai', 'RasAlKhaimah')):
        for c, (col, lab, imt) in enumerate((('PGA_2475', 'PGA', 'PGA'), ('SA(1.0)_2475', 'SA(1.0 s)', 'SA(1.0)'))):
            ax = axs[r, c]
            d = t[t.city == city]
            mean = s1.loc[city, imt]
            rows = {}
            for gname, gg in d.groupby('group'):
                lo, hi = gg.loc[gg[col].idxmin()], gg.loc[gg[col].idxmax()]
                rows[GROUP_OF[gname]] = (lo[col], hi[col], branch_name(lo.branch), branch_name(hi.branch))
            lo_all, hi_all = min(v[0] for v in rows.values()), max(v[1] for v in rows.values())
            span = hi_all - lo_all
            for k, g in enumerate(groups):
                lo, hi, nlo, nhi = rows[g]
                yk = len(groups) - 1 - k
                ax.barh(yk, mean - lo, left=lo, height=0.6, color=fs.BLUE)
                ax.barh(yk, hi - mean, left=mean, height=0.6, color=fs.ORANGE)
                if hi - lo > 0.035 * span:
                    ax.text(lo - 0.012 * span, yk, nlo, ha='right', va='center', fontsize=8.5)
                    ax.text(hi + 0.012 * span, yk, nhi, ha='left', va='center', fontsize=8.5)
                else:
                    ax.text(max(hi, mean) + 0.015 * span, yk, 'negligible', ha='left', va='center', fontsize=8.5,
                            color=fs.INK2)
            ax.axvline(mean, color=fs.INK, lw=1.4)
            ax.set_yticks(range(len(groups)), groups[::-1] if c == 0 else [''] * len(groups))
            ax.tick_params(axis='y', length=0, pad=12)
            ax.set_ylim(-0.6, len(groups) - 0.4)
            ax.set_xlim(max(0, lo_all - 0.95 * span), hi_all + 1.25 * span)
            ax.xaxis.set_major_locator(plt.MaxNLocator(4))
            ax.set_xlabel('%s, 2475 yr (g)' % lab)
            fs.xgrid(ax)
            ax.spines['left'].set_visible(False)
            fs.title(ax, 'abcd'[2 * r + c], '%s, %s' % (fs.PPCITY[city], lab), y=1.02)
    fig.legend(handles=[Patch(color=fs.BLUE, label='Lowest branch'), Patch(color=fs.ORANGE, label='Highest branch'),
                        Line2D([], [], color=fs.INK, lw=1.4, label='Mean with the test-based weights')],
               loc='lower center', bbox_to_anchor=(0.5, 0.94), ncol=3, columnspacing=2.5)
    fs.save(fig, OUT, 'Fig15')


# ------------------------------------------------------------------ Fig 16
def fig16():
    r3 = pd.read_csv(os.path.join(RES, 'R3_ASCE7-16_Ss_S1_PGAM.csv')).set_index('City').loc[fs.ORDER].reset_index()
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 2.35))
    x = np.arange(len(r3))
    bw = 0.37
    ax.bar(x - bw / 2 - 0.012, r3.S_S, bw, color=fs.BLUE, label='S$_S$ (0.2 s)')
    ax.bar(x + bw / 2 + 0.012, r3.S_1, bw, color=fs.ORANGE, label='S$_1$ (1.0 s)')
    for i, r in r3.iterrows():
        ax.text(i - bw / 2 - 0.012, r.S_S + 0.012, '%.2f' % r.S_S, ha='center', va='bottom', fontsize=8.5)
        ax.text(i + bw / 2 + 0.012, r.S_1 + 0.012, '%.2f' % r.S_1, ha='center', va='bottom', fontsize=8.5)
    ax.set_xticks(x, [c.replace(' ', '\n', 1) if len(c) > 9 else c for c in r3.City])
    ax.tick_params(axis='x', length=0)
    ax.set_ylabel('Risk-targeted spectral acceleration (g)')
    ax.set_ylim(0, max(1.0, math.ceil(r3.S_S.max() * 5 + 0.5) / 5))
    ax.set_xlim(-0.6, len(r3) - 0.4)
    ax.legend(loc='upper left', ncol=2, handlelength=1.4, borderaxespad=0.2)
    fs.ygrid(ax)
    fs.save(fig, OUT, 'Fig16')


# ------------------------------------------------------------------ Fig 17
def fig17():
    r4 = pd.read_csv(os.path.join(RES, 'R4_site_classes_SDS_SD1_SDC.csv'))
    fig, axs = plt.subplots(2, 4, figsize=(fs.WIDTH, 3.5), sharex=True, sharey=True,
                            gridspec_kw=dict(hspace=0.3, wspace=0.14))
    tt = np.linspace(0, 4, 801)
    top = math.ceil(r4.S_DS.max() / 0.2 + 0.9) * 0.2
    for ax, c in zip(axs.flat, fs.ORDER):
        sdc = []
        for k, scl in enumerate(('B', 'C', 'D')):
            d = r4[(r4.City == c) & (r4.Site_class == scl)].iloc[0]
            sa = np.where(tt < d.T_0, d.S_DS * (0.4 + 0.6 * tt / d.T_0),
                          np.where(tt <= d.T_S, d.S_DS, d.S_D1 / np.maximum(tt, 1e-6)))
            ax.plot(tt, sa, color=SERIES[k], lw=1.8)
            sdc.append('%s: %s' % (scl, d.SDC_RiskCat_I_II_III))
        ax.set_title(c, loc='left', fontweight='bold', pad=4)
        ax.text(0.98, 0.97, 'SDC by site class\n' + '    '.join(sdc), transform=ax.transAxes, ha='right', va='top',
                fontsize=8.5, linespacing=1.25)
        ax.set_ylim(0, top)
        ax.set_xlim(0, 4)
        ax.set_xticks(range(5))
        fs.ygrid(ax)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    fig.text(0.055, 0.5, 'Design spectral acceleration S$_a$ (g)', rotation=90, va='center', ha='center', fontsize=9)
    fig.legend(handles=[Line2D([], [], color=SERIES[k], lw=1.8, label='Site Class %s' % s) for k, s in enumerate('BCD')],
               loc='lower left', bbox_to_anchor=(0.12, 0.93), ncol=3, columnspacing=2.5)
    fs.save(fig, OUT, 'Fig17')


FIGS = {7: fig7, 9: fig9, 10: fig10, 11: fig11, 12: fig12, 13: fig13, 14: fig14, 15: fig15, 16: fig16, 17: fig17}

if __name__ == '__main__':
    for n in ([int(a) for a in sys.argv[1:]] or sorted(FIGS)):
        FIGS[n]()
