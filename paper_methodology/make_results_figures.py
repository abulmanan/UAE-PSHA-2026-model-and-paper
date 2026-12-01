"""
Figures of the results section of the UAE-PSHA-2026 paper, drawn from the
result tables in the journal style of paper_style.py:

  FigR1_UHS_10_5_2pct     mean uniform hazard spectra, 8 cities   (R2)
  FigR4_maps_PGA_Ss_S1    hazard maps of the UAE, rock            (R5)
  fig2_ensemble_range     weight-ensemble range at the 8 cities   (2_ensemble_range)
  fig3_tornado            sensitivity, Dubai and Ras Al Khaimah   (3_tornado_branches)
  FigR2_Ss_S1             ASCE 7-16 S_S and S_1, 8 cities         (R3)
  FigR3_design_spectra    ASCE 7-16 design spectra, B / C / D     (R4)
  FigR5_source_contributions  source-type shares of the 2475-yr hazard (source_contributions)

Usage (OpenQuake python):
    python make_results_figures.py <results_design_values dir> <postprocess_results dir> [<model_v2/results dir>]
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path

import paper_style as ps

OUT = os.path.dirname(os.path.abspath(__file__))
ORDER = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain',
         'Ras Al Khaimah', 'Fujairah']
PPCITY = {'AbuDhabi': 'Abu Dhabi', 'AlAin': 'Al Ain', 'Dubai': 'Dubai',
          'Sharjah': 'Sharjah', 'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain',
          'RasAlKhaimah': 'Ras Al Khaimah', 'Fujairah': 'Fujairah'}
LEVELS = ['10% in 50 yr (475 yr)', '5% in 50 yr (975 yr)', '2% in 50 yr (2475 yr)']
LEVEL_LABEL = ['10 % in 50 yr (475 yr)', '5 % in 50 yr (975 yr)', '2 % in 50 yr (2475 yr)']
# ordered categories (hazard level, site class): one hue, light -> dark,
# with a marker as second cue
ORDINAL = ['#86b6ef', '#2a78d6', '#104281']
MARKERS = ['o', 's', '^']
EMIRATES = {'Abu Dhabi': 'Abu Dhabi', 'Dubay': 'Dubai', 'Sharjah': 'Sharjah',
            'Ajman': 'Ajman', 'Umm Al Qaywayn': 'Umm Al Quwain',
            'Ras Al Khaymah': 'Ras Al Khaimah', 'Fujayrah': 'Fujairah'}


def period(imt):
    return 0.0 if imt == 'PGA' else float(imt[3:-1])


# --------------------------------------------------------------------- R1 UHS
def fig_uhs(res):
    r2 = pd.read_csv(os.path.join(res, 'R2_UHS_mean.csv'))
    imts = [c for c in r2.columns if c == 'PGA' or c.startswith('SA(')]
    T = np.array([period(i) for i in imts])
    fig, axs = plt.subplots(2, 4, figsize=(ps.DOUBLE, 4.2), sharex=True,
                            gridspec_kw=dict(hspace=0.36, wspace=0.5))
    for ax, c in zip(axs.flat, ORDER):
        for k, lvl in enumerate(LEVELS):
            d = r2[(r2.City == c) & (r2.Hazard_level == lvl)][imts].values[0]
            ax.plot(T, d, color=ORDINAL[k], lw=1.1, marker=MARKERS[k], ms=2.4,
                    mec='white', mew=0.3)
        ax.set_title(c, loc='right', fontweight='bold', pad=3)
        ax.set_ylim(0, None)
        ax.set_xlim(0, 4)
        ps.ygrid(ax)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    for ax in axs[:, 0]:
        ax.set_ylabel('Spectral acceleration (g)')
    fig.legend(handles=[Line2D([], [], color=ORDINAL[k], marker=MARKERS[k], ms=3, label=l)
                        for k, l in enumerate(LEVEL_LABEL)],
               loc='lower center', bbox_to_anchor=(0.5, 0.9), ncol=3)
    ps.save(fig, OUT, 'FigR1_UHS_10_5_2pct')


# --------------------------------------------------------------------- R4 maps
def uae_shapes():
    from shapely.ops import unary_union
    em = ps.world('states_provinces')
    em = em[(em.iso_a2 == 'AE') & em.name.isin(list(EMIRATES))].copy()
    em['Emirate'] = em.name.map(EMIRATES)
    return em, unary_union(list(em.geometry))


def clip_patch(geom, ax):
    verts, codes = [], []
    polys = geom.geoms if hasattr(geom, 'geoms') else [geom]
    for p in polys:
        for ring in [p.exterior] + list(p.interiors):
            xy = np.asarray(ring.coords)
            verts += xy.tolist()
            codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
    patch = PathPatch(Path(verts, codes), transform=ax.transData, fc='none', ec='none')
    ax.add_patch(patch)
    return patch


def fig_maps(res):
    g = pd.read_csv(os.path.join(res, 'R5_grid_values_rock.csv'))
    em, uae = uae_shapes()
    tri = mtri.Triangulation(g.lon, g.lat)
    ext = (51.4, 56.6, 22.5, 26.3)
    pga_levels = np.arange(0, 0.30001, 0.025)
    panels = [('PGA_475', 'PGA, 475 yr', pga_levels), ('PGA_975', 'PGA, 975 yr', pga_levels),
              ('PGA_2475', 'PGA, 2475 yr (PGA$_M$)', pga_levels),
              ('S_S', 'S$_S$ (MCE$_R$, 0.2 s)', np.arange(0, 0.70001, 0.05)),
              ('S_1', 'S$_1$ (MCE$_R$, 1.0 s)', np.arange(0, 0.20001, 0.02))]
    assert g.PGA_2475.max() <= pga_levels[-1] and g.S_S.max() <= 0.7 and g.S_1.max() <= 0.2, \
        'extend the contour levels'
    fig = plt.figure(figsize=(ps.DOUBLE, 5.2))
    W, H, dx, dy = 0.285, 0.38, 0.345, 0.545
    pos = [(0.0, dy), (dx, dy), (2 * dx, dy), (0.0, 0.0), (dx, 0.0)]
    cs = {}
    for i, ((k, title, lev), (x, y)) in enumerate(zip(panels, pos)):
        ax = fig.add_axes([x, y + 0.06, W, H])
        ps.basemap(ax, ext)
        # NaN = hazard below the lowest intensity level of the calculation (< 0.001 g)
        cf = ax.tricontourf(tri, g[k].fillna(0.0), levels=lev, cmap=ps.HAZARD_CMAP, zorder=1)
        cf.set_clip_path(clip_patch(uae, ax))
        em.boundary.plot(ax=ax, color=ps.INK2, lw=0.35, zorder=3)
        ax.set_xticks(range(52, 57, 2))
        ax.set_yticks(range(23, 27, 1))
        if i not in (0, 3):
            ax.set_yticklabels([])
        ax.tick_params(labelsize=6)
        ax.text(0.03, 0.04, title, transform=ax.transAxes, fontsize=6.5, va='bottom',
                bbox=dict(fc='white', ec='none', alpha=0.85, pad=1.2))
        ps.panel(ax, 'abcde'[i], x=0.0, y=1.01)
        cs[k] = (cf, ax)
    # colour bars: one shared by the three PGA maps, one each for S_S and S_1
    cax = fig.add_axes([0.07, 0.522, 0.86, 0.014])
    cb = fig.colorbar(cs['PGA_475'][0], cax=cax, orientation='horizontal')
    cb.set_label('Mean PGA on rock (g)', labelpad=1)
    for k, x in (('S_S', 0.0), ('S_1', dx)):
        cax = fig.add_axes([x + 0.02, 0.005, W - 0.04, 0.014])
        cb = fig.colorbar(cs[k][0], cax=cax, orientation='horizontal')
        cb.set_label(('S$_S$' if k == 'S_S' else 'S$_1$') + ' (g)', labelpad=1)
    for c in fig.axes:
        if c.get_label() == '<colorbar>':
            c.tick_params(labelsize=6, length=2)
            c.xaxis.set_major_formatter(plt.FormatStrFormatter('%g'))
    # key map: emirates and cities
    ax = fig.add_axes([2 * dx, 0.06, W, H])
    ps.basemap(ax, ext)
    em.plot(ax=ax, color='white', edgecolor=ps.INK2, lw=0.4, zorder=1)
    lab = {'Abu Dhabi': (53.6, 23.6), 'Dubai': (54.25, 24.72), 'Sharjah': (54.45, 25.07),
           'Ajman': (54.75, 25.42), 'Umm Al Quwain': (54.45, 25.77),
           'Ras Al Khaimah': (54.75, 26.12), 'Fujairah': (56.02, 23.45)}
    anchor = {'Ajman': (55.48, 25.40), 'Umm Al Quwain': (55.62, 25.52),
              'Ras Al Khaimah': (55.95, 25.75), 'Sharjah': (55.45, 25.33),
              'Dubai': (55.3, 25.0), 'Fujairah': (56.3, 25.2)}
    for n, (x, y) in lab.items():
        if n in anchor:
            ax.annotate(n, anchor[n], xytext=(x, y), fontsize=5.5, ha='center', va='center',
                        arrowprops=dict(arrowstyle='-', color=ps.INK2, lw=0.4,
                                        relpos=(0.5, 1.0) if n == 'Fujairah' else (1.0, 0.5)))
        else:
            ax.text(x, y, n, fontsize=5.5, ha='center', va='center')
    for n, (x, y) in {'Abu Dhabi': (54.377, 24.454), 'Dubai': (55.271, 25.205),
                      'Al Ain': (55.760, 24.208), 'Fujairah': (56.327, 25.129)}.items():
        ax.plot(x, y, '^', color=ps.INK, mec='white', mew=0.3, ms=3, zorder=5)
    ax.annotate('Al Ain', (55.76, 24.208), xytext=(55.42, 23.8), fontsize=5.5, ha='right',
                arrowprops=dict(arrowstyle='-', color=ps.INK2, lw=0.4))
    ax.set_xticks(range(52, 57, 2))
    ax.set_yticks(range(23, 27, 1))
    ax.set_yticklabels([])
    ax.tick_params(labelsize=6)
    ax.text(0.03, 0.04, 'Emirates', transform=ax.transAxes, fontsize=6.5, va='bottom',
            bbox=dict(fc='white', ec='none', alpha=0.85, pad=1.2))
    ps.panel(ax, 'f', x=0.0, y=1.01)
    ps.save(fig, OUT, 'FigR4_maps_PGA_Ss_S1')


# --------------------------------------------------------------------- ensemble
def fig_ensemble(ppd):
    en = pd.read_csv(os.path.join(ppd, '2_ensemble_range.csv'))
    en['city'] = en.city.map(PPCITY)
    imts = [('PGA', 'PGA'), ('SA(0.2)', 'SA(0.2 s)'), ('SA(1.0)', 'SA(1.0 s)'), ('SA(3.0)', 'SA(3.0 s)')]
    fig, axs = plt.subplots(1, 4, figsize=(ps.DOUBLE, 3.0), sharey=True,
                            gridspec_kw=dict(wspace=0.16))
    y = np.arange(len(ORDER))[::-1]
    for i, (ax, (imt, lab)) in enumerate(zip(axs, imts)):
        d = en[(en.imt == imt) & (en.return_period == 2475)].set_index('city').loc[ORDER]
        ax.hlines(y, d.p05, d.p95, color=ps.BLUE, lw=2.2, alpha=0.45)
        ax.plot(d.p50, y, '|', color=ps.BLUE, ms=6, mew=1)
        ax.plot(d.tested, y, 'o', color=ps.INK, mfc='white', ms=3.6, mew=0.8, zorder=5)
        ax.set_xlim(0, d.p95.max() * 1.12)
        ax.set_xlabel(lab + ' (g)')
        ax.grid(axis='x', color=ps.GRID, lw=0.4)
        ax.set_axisbelow(True)
        ps.panel(ax, 'abcd'[i], x=0.0, y=1.02)
    axs[0].set_yticks(y, ORDER)
    axs[0].tick_params(axis='y', length=0)
    fig.legend(handles=[Line2D([], [], color=ps.BLUE, lw=2.2, alpha=0.45,
                               label='Weight ensemble, 5–95 %'),
                        Line2D([], [], color=ps.BLUE, marker='|', lw=0, ms=6, mew=1,
                               label='Ensemble median'),
                        Line2D([], [], color=ps.INK, marker='o', mfc='white', lw=0, ms=3.6,
                               label='Test-based weights')],
               loc='lower center', bbox_to_anchor=(0.5, 0.97), ncol=3)
    ps.save(fig, OUT, 'fig2_ensemble_range')


# --------------------------------------------------------------------- tornado
GROUP = {'GMPE Active Shallow Crust': 'GMPE, shallow crust',
         'Crustal source model': 'Crustal source model',
         'Makran branch': 'Makran branch',
         'Makran representation': 'Makran representation',
         'GMPE Subduction Interface': 'GMPE, interface',
         'GMPE Subduction IntraSlab': 'GMPE, intraslab'}


def branch_name(b):
    b = b.strip('[]').replace(']', '')
    names = {'A_zones': 'A', 'B_faults_smoothed': 'B', 'C_adaptive': 'C', 'D_zones_faults': 'D',
             '3d': 'M1', 'line': 'M2', 'area': 'M3', 'mk_area': 'M3'}
    if b in names:
        return names[b]
    if b.startswith('mk_'):
        t, c = b[3:].split('_')
        return '%s %s' % ({'seg': 'M1 seg.', 'full': 'M1 full', 'line': 'M2'}[t],
                          '%.2f' % (int(c[1:]) / 100))
    for k, v in (('Zafarani', 'Zafarani'), ('AbrahamsonEtAl2014', 'ASK14'),
                 ('Kotha', 'Kotha'), ('Parker', 'Parker'), ('Kuehn', 'Kuehn'),
                 ('AbrahamsonGulerce', 'A&G'), ('Zhao', 'Zhao')):
        if k in b:
            if k == 'Kotha':
                e = float(b.split('=')[1])
                return 'Kotha %+.2fσ' % e if e else 'Kotha 0σ'
            return v
    return b


def fig_tornado(ppd, mean_rows):
    t = pd.read_csv(os.path.join(ppd, '3_tornado_branches.csv'))
    fig, axs = plt.subplots(2, 2, figsize=(ps.DOUBLE, 5.2),
                            gridspec_kw=dict(hspace=0.6, wspace=0.95))
    for r, city in enumerate(('Dubai', 'RasAlKhaimah')):
        for c, (col, lab) in enumerate((('PGA_2475', 'PGA'), ('SA(1.0)_2475', 'SA(1.0 s)'))):
            ax = axs[r, c]
            d = t[t.city == city]
            rows = []
            for gname, gg in d.groupby('group'):
                lo, hi = gg.loc[gg[col].idxmin()], gg.loc[gg[col].idxmax()]
                rows.append((GROUP[gname], lo[col], hi[col], branch_name(lo.branch),
                             branch_name(hi.branch)))
            rows.sort(key=lambda x: x[2] - x[1])
            mean = mean_rows[(city, col)]
            for k, (g, lo, hi, nlo, nhi) in enumerate(rows):
                ax.barh(k, mean - lo, left=lo, height=0.6, color=ps.BLUE)
                ax.barh(k, hi - mean, left=mean, height=0.6, color=ps.ORANGE)
                if hi - lo > 0.06 * (rows[-1][2] - rows[-1][1]):
                    ax.text(lo, k, nlo + ' ', ha='right', va='center', fontsize=5.3,
                            color=ps.INK2)
                    ax.text(hi, k, ' ' + nhi, ha='left', va='center', fontsize=5.3,
                            color=ps.INK2)
            ax.axvline(mean, color=ps.INK, lw=0.8)
            ax.set_yticks(range(len(rows)), [x[0] for x in rows])
            ax.tick_params(axis='y', length=0, pad=16)
            lo_all = min(x[1] for x in rows)
            hi_all = max(x[2] for x in rows)
            span = hi_all - lo_all
            ax.set_xlim(max(0, lo_all - 0.45 * span), hi_all + 0.75 * span)
            ax.set_xlabel('%s, 2475 yr (g)' % lab)
            ax.grid(axis='x', color=ps.GRID, lw=0.4)
            ax.set_axisbelow(True)
            ax.spines['left'].set_visible(False)
            ps.panel(ax, 'abcd'[2 * r + c], x=0.0, y=1.03)
            ax.text(1.0, 1.03, PPCITY[city], transform=ax.transAxes, ha='right', va='bottom',
                    fontsize=7, fontweight='bold')
    fig.legend(handles=[Patch(color=ps.BLUE, label='Branch below the mean'),
                        Patch(color=ps.ORANGE, label='Branch above the mean'),
                        Line2D([], [], color=ps.INK, lw=0.8, label='Mean, test-based weights')],
               loc='lower center', bbox_to_anchor=(0.5, 0.93), ncol=3)
    ps.save(fig, OUT, 'fig3_tornado')


# --------------------------------------------------------------------- R2
def fig_ss_s1(res):
    r3 = pd.read_csv(os.path.join(res, 'R3_ASCE7-16_Ss_S1_PGAM.csv'))
    r3 = r3.set_index('City').loc[ORDER].reset_index()
    fig, ax = plt.subplots(figsize=(ps.DOUBLE, 2.9))
    x = np.arange(len(r3))
    bw = 0.38
    ax.bar(x - bw / 2 - 0.01, r3.S_S, bw, color=ps.BLUE, label='S$_S$ (0.2 s)')
    ax.bar(x + bw / 2 + 0.01, r3.S_1, bw, color=ps.ORANGE, label='S$_1$ (1.0 s)')
    for i, r in r3.iterrows():
        ax.text(i - bw / 2, r.S_S + 0.008, '%.2f' % r.S_S, ha='center', va='bottom', fontsize=5.5)
        ax.text(i + bw / 2, r.S_1 + 0.008, '%.2f' % r.S_1, ha='center', va='bottom', fontsize=5.5)
    ax.set_xticks(x, [c.replace(' ', '\n', 1) if len(c) > 9 else c for c in r3.City], fontsize=6.3)
    ax.tick_params(axis='x', length=0)
    ax.set_ylabel('MCE$_R$ spectral acceleration (g)')
    ax.set_ylim(0, r3.S_S.max() * 1.15)
    ax.legend(loc='upper left')
    ps.ygrid(ax)
    ps.save(fig, OUT, 'FigR2_Ss_S1')


# --------------------------------------------------------------------- R3
def fig_design_spectra(res):
    r4 = pd.read_csv(os.path.join(res, 'R4_site_classes_SDS_SD1_SDC.csv'))
    fig, axs = plt.subplots(2, 4, figsize=(ps.DOUBLE, 4.3), sharex=True,
                            gridspec_kw=dict(hspace=0.36, wspace=0.5))
    tt = np.linspace(0, 4, 801)
    for ax, c in zip(axs.flat, ORDER):
        sdc = []
        for k, scl in enumerate(('B', 'C', 'D')):
            d = r4[(r4.City == c) & (r4.Site_class == scl)].iloc[0]
            sa = np.where(tt < d.T_0, d.S_DS * (0.4 + 0.6 * tt / d.T_0),
                          np.where(tt <= d.T_S, d.S_DS, d.S_D1 / np.maximum(tt, 1e-6)))
            ax.plot(tt, sa, color=ORDINAL[k], lw=1.1)
            sdc.append('%s: %s' % (scl, d.SDC_RiskCat_I_II_III))
        ax.set_title(c, loc='right', fontweight='bold', pad=3)
        ax.text(0.97, 0.96, 'SDC  ' + ' / '.join(x.split(': ')[1] for x in sdc), transform=ax.transAxes, ha='right',
                va='top', fontsize=5.5, color=ps.INK2,
                bbox=dict(fc='white', ec='none', alpha=0.85, pad=0.6))
        ax.set_ylim(0, None)
        ax.set_xlim(0, 4)
        ps.ygrid(ax)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    for ax in axs[:, 0]:
        ax.set_ylabel('S$_a$ (g)')
    fig.legend(handles=[Line2D([], [], color=ORDINAL[k], lw=1.1, label='Site Class %s' % s)
                        for k, s in enumerate('BCD')],
               loc='lower center', bbox_to_anchor=(0.5, 0.9), ncol=3)
    ps.save(fig, OUT, 'FigR3_design_spectra')


SRC_CATS = [('Crustal distributed seismicity', 'Crustal distributed seismicity'),
            ('Iranian faults (GEM/EMME)', 'Faults in Iran (GEM/EMME)'),
            ('UAE faults (Dibba, Oman Range Frontal)', 'Dibba and Oman Range Frontal faults'),
            ('Makran interface', 'Makran interface'),
            ('Intraslab zones', 'Intermediate-depth (intraslab) zones')]


def fig_source_contributions(extra):
    sc = pd.read_csv(os.path.join(extra, 'source_contributions.csv'))
    sc['city'] = sc.city.map(PPCITY).fillna(sc.city)
    cols = [ps.BLUE, ps.ORANGE, ps.AQUA, ps.YELLOW, ps.MAGENTA]
    fig, axs = plt.subplots(1, 2, figsize=(ps.DOUBLE, 2.6), sharey=True,
                            gridspec_kw=dict(wspace=0.08))
    y = np.arange(len(ORDER))[::-1]
    for i, (ax, imt) in enumerate(zip(axs, ('PGA', 'SA(1.0)'))):
        d = sc[(sc.imt == imt) & (sc.return_period == 2475)].pivot_table(
            index='city', columns='category', values='fraction').reindex(ORDER).fillna(0)
        left = np.zeros(len(ORDER))
        for (cat, lab), col in zip(SRC_CATS, cols):
            v = d[cat].values * 100 if cat in d else np.zeros(len(ORDER))
            ax.barh(y, v, left=left, height=0.62, color=col, edgecolor='white', linewidth=0.6, label=lab)
            left += v
        ax.set_xlim(0, 100)
        ax.set_xlabel('Contribution, %s (%%)' % ('PGA' if imt == 'PGA' else 'SA(1.0 s)'))
        ax.grid(axis='x', color=ps.GRID, lw=0.4)
        ax.set_axisbelow(True)
        ps.panel(ax, 'ab'[i], x=0.0, y=1.02)
    axs[0].set_yticks(y, ORDER)
    axs[0].tick_params(axis='y', length=0)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', bbox_to_anchor=(0.5, 0.96), ncol=2)
    ps.save(fig, OUT, 'FigR5_source_contributions')


DEAGG_CITIES = ['AbuDhabi', 'Dubai', 'RasAlKhaimah', 'Fujairah']
DEAGG_MIN = 0.0025    # magnitude-distance bins below 0.25 % of the hazard are not drawn
# epsilon classes: one sequential hue, light (low epsilon) to dark (high epsilon)
EPS_RAMP = ['#e6f0fd', '#b4d2f5', '#6fa8ea', '#2a78d6', '#17509e', '#0a2a5c']


def fig_deagg3d(extra, rp=2475, r_max=400.):
    """3-D magnitude-distance deaggregation of the mean hazard, bars stacked by
    epsilon (model_v2/results/deagg_M_R_eps.csv, from v2_summaries.py deagg)"""
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
    d = pd.read_csv(os.path.join(extra, 'deagg_M_R_eps.csv'))
    d = d[d.return_period == rp]
    summ = pd.read_csv(os.path.join(extra, 'deagg_summary.csv'))
    eps = sorted(d[['eps_lo', 'eps_hi']].drop_duplicates().itertuples(index=False))
    fig = plt.figure(figsize=(ps.DOUBLE, 8.9))
    zmax = {}
    for row, imt in enumerate(('PGA', 'SA(1.0)')):
        z = d[d.imt == imt].groupby(['city', 'M_lo', 'R_lo']).share.sum()
        zmax[imt] = 100 * z.max() * 1.05
    for row, imt in enumerate(('PGA', 'SA(1.0)')):
        for col, city in enumerate(DEAGG_CITIES):
            # overlapping, transparent axes: a 3-D axes uses only part of its box
            # (row, col) of the loop = (ground-motion measure, city); drawn as city rows
            ax = fig.add_axes([0.03 + 0.45 * row, 0.71 - 0.224 * col, 0.33, 0.30],
                              projection='3d')
            g = d[(d.city == city) & (d.imt == imt) & (d.R_lo < r_max)]
            mr = g.groupby(['M_lo', 'R_lo', 'M_hi', 'R_hi']).share.sum().reset_index()
            mr = mr[mr.share >= DEAGG_MIN]       # smaller bins are not drawn
            g = g.merge(mr[['M_lo', 'R_lo']], on=['M_lo', 'R_lo'])
            base = {(m, r): 0. for m, r in zip(mr.M_lo, mr.R_lo)}
            for k, (e0, e1) in enumerate(eps):
                ge = g[(g.eps_lo == e0)]
                if ge.empty:
                    continue
                ge = ge.groupby(['M_lo', 'R_lo', 'M_hi', 'R_hi']).share.sum().reset_index()
                x = ge.R_lo.values + 0.15 * (ge.R_hi.values - ge.R_lo.values)
                y = ge.M_lo.values + 0.15 * (ge.M_hi.values - ge.M_lo.values)
                z0 = np.array([base[(m, r)] for m, r in zip(ge.M_lo, ge.R_lo)])
                dz = 100 * ge.share.values
                ax.bar3d(x, y, z0, 0.7 * (ge.R_hi.values - ge.R_lo.values),
                         0.7 * (ge.M_hi.values - ge.M_lo.values), dz,
                         color=EPS_RAMP[k], edgecolor='white', linewidth=0.15, shade=True, zsort='max')
                for m, r, v in zip(ge.M_lo, ge.R_lo, dz):
                    base[(m, r)] += v
            ax.set_xlim(0, r_max)
            ax.set_ylim(4.0, 9.0)
            ax.set_zlim(0, zmax[imt])
            ax.view_init(elev=26, azim=-58)
            ax.set_box_aspect((1.25, 1.0, 0.85), zoom=0.8)
            ax.patch.set_alpha(0)
            ax.tick_params(labelsize=8, pad=-3)
            ax.set_xlabel('Distance (km)', labelpad=-3)
            ax.set_ylabel('$M_w$', labelpad=-6)
            ax.zaxis.set_rotate_label(False)
            ax.set_zlabel('Contribution (%)', labelpad=-5, rotation=90)
            ax.set_xticks([0, 200, 400])
            ax.set_yticks([5, 6, 7, 8])
            ax.zaxis.set_major_locator(plt.MultipleLocator(10))
            for a in (ax.xaxis, ax.yaxis, ax.zaxis):
                a.pane.set_facecolor('white')
                a.pane.set_edgecolor(ps.GRID)
                a._axinfo['grid'].update(color=ps.GRID, linewidth=0.3)
            # mean M and R of the whole deaggregation, as in Table 17
            sm = summ[(summ.city == city) & (summ.imt == imt) & (summ.return_period == rp)].iloc[0]
            ax.set_title('%s, %s\n' % (PPCITY[city], 'PGA' if imt == 'PGA' else 'SA(1.0 s)')
                         + r'$\bar{M}$ %.1f, $\bar{R}$ %.0f km' % (sm.M_mean, sm.R_mean),
                         fontsize=8.5, y=0.84, pad=0)
            ax.text2D(0.03, 0.85, '(%s)' % 'abcdefgh'[2 * col + row], transform=ax.transAxes,
                      fontsize=10, fontweight='bold', ha='left', va='bottom', color=ps.INK)
    handles = [Patch(color=EPS_RAMP[k], label=('ε %+.0f to %+.0f' % (e0, e1)).replace('-', '−'))
               for k, (e0, e1) in enumerate(eps)]
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.43, 0.012), ncol=len(eps),
               handlelength=1.2, columnspacing=1.0)
    # the whole canvas is saved: a tight bounding box cuts the labels of 3-D axes
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, 'FigR6_deaggregation_3d.' + ext), bbox_inches=fig.bbox_inches)
    plt.close(fig)


def main(res, ppd, extra=None):
    fig_uhs(res)
    if os.path.exists(os.path.join(res, 'R5_grid_values_rock.csv')):
        fig_maps(res)
    fig_ensemble(ppd)
    sc = pd.read_csv(os.path.join(ppd, '1_scenarios_UHS.csv'))
    s1 = sc[sc.scenario.str.startswith('S1') & (sc.return_period == 2475)].set_index('city')
    mean_rows = {(c, col): s1.loc[c, imt] for c in s1.index
                 for col, imt in (('PGA_2475', 'PGA'), ('SA(1.0)_2475', 'SA(1.0)'))}
    fig_tornado(ppd, mean_rows)
    fig_ss_s1(res)
    fig_design_spectra(res)
    if extra and os.path.exists(os.path.join(extra, 'source_contributions.csv')):
        fig_source_contributions(extra)
    if extra and os.path.exists(os.path.join(extra, 'deagg_M_R_eps.csv')):
        fig_deagg3d(extra)


if __name__ == '__main__':
    main(*sys.argv[1:])
