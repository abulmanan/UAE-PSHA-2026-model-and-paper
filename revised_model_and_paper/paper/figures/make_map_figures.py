"""
Figure 1 of the paper: (a) seismic sources of the model, (b) the three
representations of the Makran subduction interface.

The relief is ETOPO 2022 (60 arc-second grid, 43-70 E, 17-36 N), read from
etopo60.nc; the file is downloaded once from the NOAA ERDDAP server if it is
not in this folder.

Usage (OpenQuake python):  python make_map_figures.py
"""
import json
import math
import os
import re
import sys
import urllib.request

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon as MPoly, Rectangle

import fig_style as fs

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.join(HERE, '..', '..', 'model_v3')
SCRIPTS = os.path.join(V3, 'scripts')
sys.path.insert(0, SCRIPTS)
import step3_makran_and_uae_faults_v2 as s3      # noqa: E402  (geometry of the Makran sources and the UAE faults)

ETOPO = os.path.join(HERE, 'etopo60.nc')
ETOPO_URL = ('https://oceanwatch.pifsc.noaa.gov/erddap/griddap/ETOPO_2022_v1_60s.nc'
             '?z%5B(17):1:(36)%5D%5B(43):1:(70)%5D')
NAVY, PURPLE, FAULT = '#1f3f77', '#7b3fa9', '#d62728'
M1C, M2C, M3C = '#d9512c', '#2a78d6', '#11956f'
HALO = [pe.withStroke(linewidth=2.2, foreground='white')]


def etopo():
    """lon, lat (ascending) and elevation z[lat, lon] in metres"""
    from scipy.io import netcdf_file
    if not os.path.exists(ETOPO):
        req = urllib.request.Request(ETOPO_URL, headers={'User-Agent': 'Mozilla/5.0'})
        open(ETOPO, 'wb').write(urllib.request.urlopen(req, timeout=300).read())
    f = netcdf_file(ETOPO, 'r', mmap=False)
    lon, lat = f.variables['longitude'][:].astype(float), f.variables['latitude'][:].astype(float)
    z = f.variables['z'][:].astype(float)
    if lat[0] > lat[-1]:
        lat, z = lat[::-1], z[::-1]
    return lon, lat, z


def relief_rgb(lon, lat, z, extent, strength=0.55):
    """pale shaded relief: light land, blue sea darkening with depth"""
    i0, i1 = np.searchsorted(lon, extent[0] - 0.1), np.searchsorted(lon, extent[1] + 0.1)
    j0, j1 = np.searchsorted(lat, extent[2] - 0.1), np.searchsorted(lat, extent[3] + 0.1)
    zz = z[j0:j1, i0:i1]
    ls = LightSource(azdeg=315, altdeg=45)
    hs = ls.hillshade(zz, vert_exag=0.02, dx=1.0, dy=1.0)          # 0..1
    sh = 1 + strength * (hs - 0.5)
    land = np.array([0.965, 0.955, 0.93])
    high = np.array([0.90, 0.88, 0.84])
    t = np.clip(zz / 3000., 0, 1)[..., None]
    rgb_land = (land * (1 - t) + high * t) * sh[..., None]
    shallow, deep = np.array([0.905, 0.94, 0.97]), np.array([0.70, 0.81, 0.91])
    d = np.clip(-zz / 3500., 0, 1)[..., None]
    rgb_sea = (shallow * (1 - d) + deep * d) * (1 + 0.25 * strength * (hs - 0.5))[..., None]
    rgb = np.where((zz >= 0)[..., None], rgb_land, rgb_sea)
    return np.clip(rgb, 0, 1), (lon[i0], lon[i1 - 1], lat[j0], lat[j1 - 1])


def zones():
    txt = open(os.path.join(SCRIPTS, 'sawires_zones_revised.xml'), encoding='utf8').read()
    out = {}
    for blk in re.findall(r'<areaSource.*?</areaSource>', txt, re.S):
        zid = re.search(r'id="([^"]+)"', blk).group(1)
        out[zid] = np.array(re.search(r'<gml:posList>(.*?)</gml:posList>', blk, re.S).group(1).split(),
                            float).reshape(-1, 2)
    return out


def makran_weights():
    mw = pd.read_csv(os.path.join(SCRIPTS, 'makran_weights.csv'), index_col=0).weight
    return (mw[mw.index.str.startswith(('seg', 'full'))].sum(), mw[mw.index.str.startswith('line')].sum(), mw['area'])


def base(ax, extent, rgb, rext, xt, yt):
    ax.imshow(rgb, extent=rext, origin='lower', interpolation='bilinear', zorder=0, aspect='auto')
    from shapely.geometry import box
    w = fs.world().clip(box(extent[0] - 3, extent[2] - 3, extent[1] + 3, extent[3] + 3))
    w.boundary.plot(ax=ax, color='#8c8c8c', lw=0.5, zorder=1)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect(1 / math.cos(math.radians((extent[2] + extent[3]) / 2)))
    for s in ax.spines.values():
        s.set_visible(True)
    ax.tick_params(top=True, right=True, labelsize=8.5)
    ax.set_xticks(xt)
    ax.set_yticks(yt)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '%g°E' % v))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '%g°N' % v))


def scale_bar(ax, x, y, km, lat):
    d = km / (111.32 * math.cos(math.radians(lat)))
    ax.plot([x, x + d], [y, y], color=fs.INK, lw=2.2, solid_capstyle='butt', zorder=8)
    ax.text(x + d / 2, y + 0.12, '%d km' % km, ha='center', va='bottom', fontsize=8.5, zorder=8)


def country(ax, labels, size=9):
    for n, (x, y) in labels.items():
        sea = 'Sea' in n or 'Gulf' in n
        ax.text(x, y, n, fontsize=size if not sea else 8.5, color='#3f6f9f' if sea else '#6a6a6a',
                style='italic' if sea else 'normal', ha='center', va='center', zorder=2)


def fig1():
    lon, lat, z = etopo()
    Z = zones()
    F = json.load(open(os.path.join(SCRIPTS, 'data', 'faults_gem_emme.json')))['faults']
    m1, m2, m3 = makran_weights()
    fig = plt.figure(figsize=(fs.WIDTH, 6.55))
    # ------------------------------------------------------------- (a)
    ext = (46, 68, 19, 34)
    ax = fig.add_axes([0.055, 0.535, 0.6, 0.44])
    rgb, rext = relief_rgb(lon, lat, z, ext)
    base(ax, ext, rgb, rext, range(46, 69, 4), range(20, 35, 2))
    for zid, xy in Z.items():
        if zid.startswith('Sh'):
            ax.add_patch(MPoly(xy, closed=True, fc='#c9dcf5', ec='none', alpha=0.55, zorder=2))
            ax.add_patch(MPoly(xy, closed=True, fc='none', ec=NAVY, lw=0.9, zorder=3))
    for zid, xy in Z.items():
        if zid.startswith('IN'):
            ax.add_patch(MPoly(xy, closed=True, fc='none', ec=PURPLE, lw=1.1, ls=(0, (4, 2)), zorder=4))
    for f in F:
        t = np.array(f['trace'])
        ax.plot(t[:, 0], t[:, 1], color=FAULT, lw=0.9, zorder=5)
    for name in ('Dibba', 'OmanRangeFrontal'):
        t = np.array(s3.BARAKAT_FAULTS[name]['trace'])
        ax.plot(t[:, 0], t[:, 1], color=fs.INK, lw=2.4, zorder=6, solid_capstyle='butt')
    t = np.array(s3.BARAKAT_FAULTS['DibbaShort']['trace'])
    ax.plot(t[:, 0], t[:, 1], color='#ffd21f', lw=1.1, zorder=7, solid_capstyle='butt')
    lab = {'Sh-01': (49.5, 28.75, -42), 'Sh-02': (52.8, 27.55, -33), 'Sh-03': (52.1, 29.3, -45),
           'Sh-04': (54.1, 28.75, -28), 'Sh-05': (59.0, 30.05, 0), 'Sh-06': (57.75, 27.15, 0),
           'Sh-07': (59.25, 26.25, 0), 'Sh-08': (63.4, 25.95, 0), 'Sh-09': (58.7, 23.15, -38),
           'Sh-10': (62.9, 22.35, 38), 'IN-01': (55.3, 30.2, 0), 'IN-02': (63.6, 28.05, 0)}
    for zid, (x, y, rot) in lab.items():
        ax.text(x, y, zid, fontsize=8.5, fontweight='bold', ha='center', va='center', rotation=rot,
                color=PURPLE if zid.startswith('IN') else NAVY, zorder=8, path_effects=HALO)
    ax.plot([55.3, 55.75], [29.85, 28.95], color=PURPLE, lw=0.7, zorder=8)
    for n, (x, y) in fs.CITY_XY.items():
        ax.plot(x, y, 's', color=fs.INK, mec='white', mew=0.4, ms=3.0, zorder=9)
    ax.annotate('Dibba fault', (56.25, 25.6), xytext=(52.2, 24.9), fontsize=8.5, ha='center', va='center', zorder=9,
                path_effects=HALO, arrowprops=dict(arrowstyle='-', color=fs.INK, lw=0.6, shrinkA=1, shrinkB=1))
    ax.annotate('Oman Range\nFrontal fault', (56.1, 23.55), xytext=(54.4, 21.35), fontsize=8.5, ha='center',
                va='center', zorder=9, path_effects=HALO, linespacing=1.0,
                arrowprops=dict(arrowstyle='-', color=fs.INK, lw=0.6, shrinkA=1, shrinkB=1))
    country(ax, {'IRAN': (56.0, 32.7), 'IRAQ': (46.9, 32.4), 'PAKISTAN': (65.6, 30.7), 'SAUDI\nARABIA': (48.4, 25.0),
                 'UAE': (54.0, 23.5), 'OMAN': (57.2, 20.05), 'Arabian Sea': (64.3, 20.65)})
    scale_bar(ax, 61.9, 19.6, 500, 19.6)
    fs.title(ax, 'a', 'Seismic sources of the model', y=1.02)
    ins = fig.add_axes([0.062, 0.553, 0.125, 0.105])
    fs.geo_axes(ins, (25, 80, 5, 45), land='#f4f4f4', sea='#dfeaf3')
    ins.set_aspect('auto')
    ins.set_xticks([])
    ins.set_yticks([])
    ins.add_patch(Rectangle((46, 19), 22, 15, fc=FAULT, alpha=0.25, ec='none'))
    ins.add_patch(Rectangle((46, 19), 22, 15, fc='none', ec=FAULT, lw=1.0))
    fig.legend(handles=[
        Patch(fc='#c9dcf5', ec=NAVY, lw=0.9, label='Shallow area zones\nSh-01 to Sh-10 (0–35 km)'),
        Line2D([], [], color=PURPLE, lw=1.1, ls=(0, (4, 2)), label='Intermediate-depth zones\nIN-01, IN-02 (35–70 km)'),
        Line2D([], [], color=FAULT, lw=1.0, label='Active faults in Iran,\nGEM/EMME (n = 40)'),
        Line2D([], [], color=fs.INK, lw=2.4, label='Dibba and Oman Range\nFrontal faults'),
        Line2D([], [], color='#ffd21f', lw=1.6, path_effects=[pe.withStroke(linewidth=3.2, foreground=fs.INK)],
               label='Dibba fault, central part\n(alternative trace, 64 km)'),
        Line2D([], [], color=fs.INK, marker='s', lw=0, ms=3.5, label='UAE cities (8 sites)')],
        loc='upper left', bbox_to_anchor=(0.675, 0.975), labelspacing=0.75, handlelength=2.3, fontsize=8.5)
    # ------------------------------------------------------------- (b)
    ext = (54, 68, 21.0, 30.5)
    ax = fig.add_axes([0.055, 0.035, 0.6, 0.44])
    rgb, rext = relief_rgb(lon, lat, z, ext)
    base(ax, ext, rgb, rext, range(54, 69, 2), range(22, 31, 2))
    poly = np.array([p[:2] for p in s3.TOP] + [p[:2] for p in s3.BOT[::-1]])
    ax.add_patch(MPoly(poly, closed=True, fc='#f4a582', ec='none', alpha=0.6, zorder=2))
    ax.add_patch(MPoly(poly, closed=True, fc='none', ec=M1C, lw=1.4, zorder=3))
    sh08 = Z['Sh-08']
    ax.add_patch(MPoly(sh08, closed=True, fc='none', ec=M3C, lw=1.6, hatch='///', zorder=4))
    lt = np.array(s3.LINE_TRACE)
    ax.plot(lt[:, 0], lt[:, 1], color='white', lw=4.4, zorder=5, solid_capstyle='butt')
    ax.plot(lt[:, 0], lt[:, 1], color=M2C, lw=3.2, zorder=6, solid_capstyle='butt')
    ax.plot([60.7, 60.7], [23.6, 27.7], color=fs.INK, lw=0.9, ls=(0, (2, 2)), zorder=7)
    ax.text(60.55, 28.0, 'West segment', ha='right', va='center', fontsize=8.5, zorder=8, path_effects=HALO)
    ax.text(60.85, 28.0, 'East segment', ha='left', va='center', fontsize=8.5, zorder=8, path_effects=HALO)
    ax.text(60.7, 23.35, '60.7°E', ha='center', va='center', fontsize=8.5, zorder=8, path_effects=HALO)
    ax.text(59.0, 26.5, 'M1', fontweight='bold', fontsize=9.5, ha='center', va='center', zorder=8, path_effects=HALO)
    ax.text(58.9, 24.08, 'M2', fontweight='bold', fontsize=9.5, ha='center', va='center', zorder=8, path_effects=HALO)
    ax.text(65.2, 26.2, 'M3', fontweight='bold', fontsize=9.5, ha='center', va='center', zorder=8, path_effects=HALO)
    ax.plot(63.47, 25.02, '*', color='#ffc61a', mec=fs.INK, mew=0.7, ms=15, zorder=9)
    ax.annotate('1945 M$_w$ 8.1', (63.47, 25.02), xytext=(64.4, 22.95), fontsize=8.5, ha='center', va='center',
                zorder=8, path_effects=HALO, arrowprops=dict(arrowstyle='-', color=fs.INK, lw=0.6, shrinkB=5))
    for n, (x, y) in fs.CITY_XY.items():
        ax.plot(x, y, 's', color=fs.INK, mec='white', mew=0.4, ms=3.4, zorder=9)
    for n, xy in (('Dubai', (54.85, 26.05)), ('Abu Dhabi', (55.2, 23.6)), ('Fujairah', (57.5, 23.55))):
        ax.annotate(n, fs.CITY_XY[n], xytext=xy, fontsize=8.5, ha='center', va='center', zorder=9, path_effects=HALO,
                    arrowprops=dict(arrowstyle='-', color=fs.INK, lw=0.6, shrinkA=1, shrinkB=2))
    country(ax, {'IRAN': (59.3, 29.4), 'PAKISTAN': (65.6, 29.0), 'OMAN': (57.4, 22.3), 'Gulf of Oman': (58.9, 25.25),
                 'Arabian Sea': (64.2, 21.9)})
    scale_bar(ax, 54.5, 21.45, 200, 21.5)
    fs.title(ax, 'b', 'Three representations of the Makran subduction interface', y=1.02)
    fig.legend(handles=[
        Patch(fc='#f4a582', ec=M1C, lw=1.4, label='M1  3-D dipping interface,\n15–60 km depth (weight %.2f)' % m1),
        Line2D([], [], color=M2C, lw=3.2, label='M2  line fault: planar, dip 10°\nfrom this trace (weight %.2f)' % m2),
        Patch(fc='none', ec=M3C, lw=1.6, hatch='///', label='M3  area zone Sh-08\n(weight %.2f)' % m3),
        Line2D([], [], color=fs.INK, lw=0.9, ls=(0, (2, 2)), label='Boundary of the west and\neast segments (M1)'),
        Line2D([], [], color='#ffc61a', marker='*', mec=fs.INK, mew=0.7, lw=0, ms=11, label='1945 M$_w$ 8.1 earthquake'),
        Line2D([], [], color=fs.INK, marker='s', lw=0, ms=3.5, label='UAE cities')],
        loc='upper left', bbox_to_anchor=(0.675, 0.475), labelspacing=0.75, handlelength=2.3, fontsize=8.5)
    fs.save(fig, HERE, 'Fig1')


if __name__ == '__main__':
    fig1()
