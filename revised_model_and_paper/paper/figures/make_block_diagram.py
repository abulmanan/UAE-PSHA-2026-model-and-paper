"""
Figure 6 of the paper. Panel (a), the block diagram of the Makran subduction
zone with the modelled interface M1, is drawn here from ETOPO 2022 and the
geometry of the model (step 3). Panel (b), the section along 63.5 E, does not
depend on the revision of the model and is taken unchanged from the figure of
the submitted manuscript (Fig6_submitted.tif).

Usage (OpenQuake python):  python make_block_diagram.py
"""
import math
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource, LinearSegmentedColormap
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from shapely.geometry import LineString, Point, Polygon

import fig_style as fs
import make_map_figures as mm

HERE = os.path.dirname(os.path.abspath(__file__))
s3 = mm.s3
LON0, LON1, LAT0, LAT1 = 53.6, 63.5, 21.6, 29.9
KX, KY = 111.32 * math.cos(math.radians(26.0)), 110.57
EXD, EXT, LIFT, ZBOT = 2.0, 8.0, 125.0, -200.0        # depth x2, topography x8, lift of the upper plate, base (100 km)
HALO = [pe.withStroke(linewidth=2.0, foreground='white')]
DEPTH_CMAP = LinearSegmentedColormap.from_list('d', ['#fde3a7', '#f9a23b', '#e8531f', '#b5121b'])
TAN, TAN_D, GREY, GREY_D = '#d9c39a', '#c2a877', '#b9bec9', '#9aa0ad'


def X(lon):
    return (np.asarray(lon) - LON0) * KX


def Y(lat):
    return (np.asarray(lat) - LAT0) * KY


def edge_lat(edge, lon):
    """latitude of an edge (list of lon, lat, depth; ordered east -> west) at the longitudes lon"""
    e = np.array(edge)[::-1]
    return np.interp(lon, e[:, 0], e[:, 1], left=np.nan, right=np.nan)


def surface_rgb(z, land_lo, land_hi, strength=0.55):
    from scipy.ndimage import gaussian_filter
    ls = LightSource(azdeg=315, altdeg=45)
    hs = ls.hillshade(gaussian_filter(z, 1.2), vert_exag=0.012)
    sh = (1 + strength * (hs - 0.5))[..., None]
    t = np.clip(z / 2500., 0, 1)[..., None]
    land = (np.array(land_lo) * (1 - t) + np.array(land_hi) * t) * sh
    d = np.clip(-z / 3300., 0, 1)[..., None]
    sea = (np.array([0.88, 0.93, 0.97]) * (1 - d) + np.array([0.36, 0.59, 0.80]) * d) * (1 + 0.3 * strength * (hs[..., None] - 0.5))
    return np.clip(np.where((z >= 0)[..., None], land, sea), 0, 1)


def panel_a(path):
    lon, lat, z = mm.etopo()
    st = 2
    i = (lon >= LON0 - 1e-6) & (lon <= LON1 + 1e-6)
    j = (lat >= LAT0 - 1e-6) & (lat <= LAT1 + 1e-6)
    lo, la, zz = lon[i][::st], lat[j][::st], z[np.ix_(j, i)][::st, ::st]
    LO, LA = np.meshgrid(lo, la)
    top, bot = s3.TOP, s3.BOT
    lon_w = top[-1][0]                                   # western end of the interface (top edge)
    # the overriding plate: north of the deformation front (top edge), east of the line
    # from the western end of the top edge through the western end of the bottom edge
    wx0, wy0, wx1, wy1 = top[-1][0], top[-1][1], bot[-1][0], bot[-1][1]
    west_line = lambda la_: wx0 + (wx1 - wx0) * (la_ - wy0) / (wy1 - wy0)
    front = edge_lat(top, LO)
    front = np.where(np.isnan(front), np.where(LO > top[0][0], top[0][1], 99.), front)
    upper = (LA >= front) & (LO >= west_line(LA))
    rgb = surface_rgb(zz, (0.955, 0.925, 0.84), (0.80, 0.69, 0.50))
    zs = np.where(zz >= 0, zz / 1000. * EXT, zz / 1000. * EXD)

    fig = plt.figure(figsize=(fs.WIDTH, 4.6))
    ax = fig.add_axes([-0.40, -0.25, 1.08, 1.5], projection='3d', computed_zorder=False)
    ax.set_proj_type('ortho')
    ax.view_init(elev=31, azim=-64)
    xr, yr = X(LON1), Y(LAT1)
    ax.set_xlim(0, xr)
    ax.set_ylim(0, yr)
    ax.set_zlim(ZBOT, ZBOT + 0.62 * xr)
    ax.set_box_aspect((xr, yr, 0.62 * xr), zoom=0.78)
    ax.set_axis_off()

    def poly(pts, fc, ec='none', lw=0.0, zo=1, alpha=1.0):
        ax.add_collection3d(Poly3DCollection([pts], facecolors=fc, edgecolors=ec, linewidths=lw, zorder=zo, alpha=alpha))

    # ---- walls of the lower block (south face and east face)
    k_s = 0
    prof_s = list(zip(X(lo), [0.] * len(lo), zs[k_s]))
    poly(prof_s + [(xr, 0, ZBOT), (0, 0, ZBOT)], GREY, zo=1)
    lat_f = float(edge_lat(top, LON1)) if not np.isnan(edge_lat(top, LON1)) else top[0][1]
    m = la <= lat_f
    prof_e = list(zip([xr] * m.sum(), Y(la[m]), zs[m, -1]))
    # east face of the lower plate: below the surface south of the front, below the interface and the slab north of it
    lat_b = float(edge_lat(bot, LON1))
    dip = (60. - 15.) / ((lat_b - lat_f) * KY)
    y_end = Y(LAT1)
    z_end = -(60. + dip * (y_end - Y(lat_b))) * EXD
    east = prof_e + [(xr, Y(lat_f), -15 * EXD), (xr, Y(lat_b), -60 * EXD)]
    if z_end > ZBOT:
        east += [(xr, y_end, z_end), (xr, y_end, ZBOT)]
    else:
        y_hit = Y(lat_b) + (-ZBOT / EXD - 60.) / dip
        east += [(xr, y_hit, ZBOT)]
    poly(east + [(xr, 0, ZBOT)], GREY_D, zo=1)

    # floor below the lifted plate where neither the interface nor the slab is drawn
    poly([(X(wx0), Y(wy0), ZBOT), (X(west_line(LAT1)), y_end, ZBOT), (xr, y_end, ZBOT), (xr, Y(lat_f), ZBOT)]
         + [(float(X(l)), float(Y(edge_lat(top, l))), ZBOT) for l in np.linspace(LON1, wx0, 40)], '#e4e6eb', zo=0.5)
    # ---- surface of the lower plate (everything that is not lifted)
    zl = np.where(upper, np.nan, zs)
    ax.plot_surface(X(LO), Y(LA), zl, facecolors=rgb, rstride=1, cstride=1, shade=False, linewidth=0,
                    antialiased=False, zorder=2)

    # ---- slab below 60 km (schematic) and the interface, coloured by depth
    lons = np.linspace(lon_w, LON1, 120)
    ft, fb = edge_lat(top, lons), edge_lat(bot, np.clip(lons, bot[-1][0], None))
    s = np.linspace(0, 1, 30)
    IX = X(lons)[None, :].repeat(len(s), 0)
    IY = Y(ft)[None, :] + s[:, None] * (Y(fb) - Y(ft))[None, :]
    IZ = -(15 + s * 45.)[:, None].repeat(len(lons), 1) * EXD
    # the western edge of the interface is the line between the western ends of the two edges
    IX = np.where(IX < X(west_line(IY / KY + LAT0)), np.nan, IX)
    n = 12
    sx = X(lons)[None, :].repeat(n, 0)
    sy = Y(fb)[None, :] + np.linspace(0, 1, n)[:, None] * (y_end - Y(fb))[None, :]
    sz = -(60 + dip * (sy - Y(fb)[None, :])) * EXD
    sz = np.where((sz < ZBOT) | (sx < X(west_line(sy / KY + LAT0))), np.nan, sz)
    ax.plot_surface(sx, sy, sz, color='#f3e3da', shade=False, linewidth=0, antialiased=False, zorder=3)
    for q in range(2, n, 2):
        ax.plot(sx[q], sy[q], sz[q], color='#d98a70', lw=0.5, ls=(0, (1, 2)), zorder=3)
    col = DEPTH_CMAP((-(IZ / EXD) - 15) / 45.)
    ax.plot_surface(IX, IY, IZ, facecolors=col, rstride=1, cstride=1, shade=False, linewidth=0, antialiased=False, zorder=4)
    for dep in (30., 45.):
        q = int(round((dep - 15) / 45. * (len(s) - 1)))
        ax.plot(IX[q], IY[q], IZ[q] + 0.5, color='white', lw=0.8, zorder=5)
    q = np.argmin(abs(lons - s3.LON_SPLIT))
    ax.plot(IX[:, q], IY[:, q], IZ[:, q] + 0.5, color=fs.INK, lw=1.1, ls=(0, (3, 2)), zorder=5)
    ax.plot(IX[0], IY[0], IZ[0] + 0.5, color='#8a1c12', lw=0.8, zorder=5)

    # ---- the overriding plate, lifted: west, south and east faces, then its surface
    zu = np.where(upper, zs + LIFT, np.nan)
    under = lambda lo_, la_: -np.clip(15 + (Y(la_) - Y(edge_lat(top, lo_))) * dip, 15, 100.) * EXD + LIFT
    # south face along the deformation front
    lf = lons[lons >= lon_w]
    fz = np.array([np.interp(l, lo, zs[np.searchsorted(la, edge_lat(top, l)).clip(0, len(la) - 1)]) for l in lf])
    poly(list(zip(X(lf), Y(edge_lat(top, lf)), fz + LIFT)) + list(zip(X(lf[::-1]), Y(edge_lat(top, lf[::-1])),
                                                                     [-15 * EXD + LIFT] * len(lf))), TAN, zo=6)
    # east face (wedge between the lifted surface and the lifted interface)
    me = la >= lat_f
    prof = list(zip([xr] * me.sum(), Y(la[me]), zs[me, -1] + LIFT))
    und = [(xr, y, float(under(LON1, y / KY + LAT0))) for y in Y(la[me])[::-1]]
    poly(prof + und, TAN_D, zo=6)
    ax.plot_surface(X(LO), Y(LA), zu, facecolors=rgb, rstride=1, cstride=1, shade=False, linewidth=0,
                    antialiased=False, zorder=7)
    # dotted verticals between the lower block and the lifted plate at the two front corners
    for (l_, a_) in ((LON1, lat_f), (lon_w, top[-1][1])):
        ax.plot([X(l_)] * 2, [Y(a_)] * 2, [-15 * EXD, -15 * EXD + LIFT], color=fs.INK2, lw=0.6, ls=(0, (2, 2)), zorder=8)

    # ---- symbols on the surfaces
    def surf_z(lon_, lat_):
        a, b = np.searchsorted(la, lat_).clip(0, len(la) - 1), np.searchsorted(lo, lon_).clip(0, len(lo) - 1)
        up = bool(upper[a, b])
        return max(zs[a, b], 0.) + (LIFT if up else 0.) + 2.0

    for name in ('Dibba', 'OmanRangeFrontal'):
        t = np.array(s3.BARAKAT_FAULTS[name]['trace'])
        t = t[(t[:, 1] >= LAT0)]
        dd = np.linspace(0, 1, 60)
        px = np.interp(dd, np.linspace(0, 1, len(t)), t[:, 0])
        py = np.interp(dd, np.linspace(0, 1, len(t)), t[:, 1])
        ax.plot(X(px), Y(py), [surf_z(a, b) for a, b in zip(px, py)], color=fs.INK, lw=1.8, zorder=9)
    P = lambda lon_, lat_, dz=0.: (float(X(lon_)), float(Y(lat_)), surf_z(lon_, lat_) + dz)
    for n_, (cx, cy) in (('Abu Dhabi', fs.CITY_XY['Abu Dhabi']), ('Dubai', fs.CITY_XY['Dubai']), ('Muscat', (58.41, 23.59))):
        ax.plot(*[[v] for v in P(cx, cy)], 's', color=fs.INK, mec='white', mew=0.4, ms=3.6, zorder=10)
        dx_, dy_ = {'Abu Dhabi': (-0.25, 0.25), 'Dubai': (-0.2, 0.45), 'Muscat': (-0.25, 0.25)}[n_]
        ax.text(*P(cx + dx_, cy + dy_), n_, fontsize=8.5, ha='right', va='center', zorder=11, path_effects=HALO)
    for vx, vy in ((60.0, 28.07), (61.13, 28.6), (62.47, 29.12)):
        ax.plot(*[[v] for v in P(vx, vy)], '^', color='#c1272d', mec='white', mew=0.4, ms=5.5, zorder=10)
    ax.plot(*[[v] for v in (float(X(63.47)), float(Y(25.02)), surf_z(63.47, 25.02) + 3)], '*', color='#ffc61a', mec=fs.INK,
            mew=0.7, ms=14, zorder=12)
    for txt, (tx, ty), kw in (
            ('UAE', (54.6, 23.75), {}), ('OMAN', (57.3, 22.6), {}), ('IRAN', (59.6, 28.9), {}),
            ('PAKISTAN', (62.5, 27.6), {}), ('Makran', (60.6, 26.2), dict(style='italic')),
            ('Gulf of Oman', (58.9, 24.9), dict(style='italic', color='#2f5f93')),
            ('Arabian Sea', (61.2, 22.6), dict(style='italic', color='#2f5f93'))):
        ax.text(*P(tx, ty, 1.0), txt, fontsize=8.5, ha='center', va='center', zorder=11,
                **dict(dict(color='#4a4a4a', path_effects=HALO), **kw))
    # convergence arrows on the lower plate
    for (ax0, ay0, lab_) in ((59.2, 22.9, '20 mm/yr'), (62.2, 22.3, '30 mm/yr')):
        p0, p1 = P(ax0, ay0, 2), P(ax0, ay0 + 0.95, 2)
        a2 = [proj3d.proj_transform(*p, ax.get_proj())[:2] for p in (p0, p1)]
        ax.annotate('', xy=a2[1], xytext=a2[0], zorder=12,
                    arrowprops=dict(arrowstyle='-|>', color=fs.INK, lw=1.8, mutation_scale=11, shrinkA=0, shrinkB=0))
        ax.text(*P(ax0 + 0.3, ay0 + 0.35, 2), lab_, fontsize=8.5, ha='left', va='center', zorder=12, path_effects=HALO)
    p0, p1 = P(54.0, 22.1, 2), P(54.0, 22.75, 2)
    a2 = [proj3d.proj_transform(*p, ax.get_proj())[:2] for p in (p0, p1)]
    ax.annotate('', xy=a2[1], xytext=a2[0], zorder=12,
                arrowprops=dict(arrowstyle='-|>', color=fs.INK, lw=1.4, mutation_scale=9, shrinkA=0, shrinkB=0))
    ax.text(*P(54.0, 22.95, 2), 'N', fontsize=9, fontweight='bold', ha='center', va='center', zorder=12)
    # 200 km scale along the south edge of the surface
    sb0, sb1 = P(54.6, 21.85, 2), (float(X(54.6)) + 200., float(Y(21.85)), surf_z(54.6, 21.85) + 2)
    ax.plot([sb0[0], sb1[0]], [sb0[1], sb1[1]], [sb0[2], sb0[2]], color=fs.INK, lw=2.0, zorder=12)
    ax.text((sb0[0] + sb1[0]) / 2, sb0[1] + 22, sb0[2], '200 km', fontsize=8.5, ha='center', va='center', zorder=12,
            path_effects=HALO)
    # plate name and depth scale on the faces
    ax.text(float(X(57.5)), 0, ZBOT * 0.5, 'ARABIAN PLATE', zdir='x', fontsize=9.5, color='#3a3f4a', ha='center',
            va='center', zorder=12)
    for dep in (0, 25, 50, 75, 100):
        ax.plot([xr, xr], [0, 14], [-dep * EXD] * 2, color=fs.INK, lw=0.7, zorder=12)
        ax.text(xr, 20, -dep * EXD, '%d' % dep, fontsize=8, ha='left', va='center', zorder=12)
    a_ = proj3d.proj_transform(xr, 0, ZBOT * 0.5, ax.get_proj())[:2]
    ax.annotate('Depth (km)', xy=a_, xytext=(52, 22), textcoords='offset points', rotation=90, fontsize=8.5,
                ha='center', va='center', zorder=12)
    for dep, la_ in ((15, lat_f), (60, lat_b)):
        ax.plot([xr], [Y(la_)], [-dep * EXD], 'o', mfc='white', mec=fs.INK, mew=0.7, ms=3.2, zorder=12)

    # ---- leader labels on the right
    fig.canvas.draw()

    def lead(txt, p, xy_txt, ha='left'):
        a = proj3d.proj_transform(*p, ax.get_proj())[:2]
        fx, fy = fig.transFigure.inverted().transform(ax.transData.transform(a))
        fig.text(xy_txt[0], xy_txt[1], txt, fontsize=8.5, ha=ha, va='center', linespacing=1.05, zorder=13)
        x0 = xy_txt[0] - 0.012 if ha == 'left' else xy_txt[0] + 0.012
        fig.add_artist(plt.Line2D([x0, fx], [xy_txt[1], fy], color=fs.INK, lw=0.6, transform=fig.transFigure, zorder=13))
    lead('Overriding plate\n(Eurasia), lifted\nfor display', (xr, Y(29.2), float(under(LON1, 29.2)) + 40), (0.565, 0.80))
    lead('Volcanic arc', P(62.47, 29.12, 6), (0.565, 0.69))
    lead('1945 M$_w$ 8.1\nepicentre', (float(X(63.47)), float(Y(25.02)), surf_z(63.47, 25.02)), (0.565, 0.60))
    lead('Slab below 60 km,\nnot modelled\n(schematic)', (X(62.6), Y(float(edge_lat(bot, 62.6))) + 60,
                                                         -(60 + dip * 60) * EXD), (0.565, 0.50))
    lead('M1 interface,\n15–60 km deep\n(colour: depth)', (X(62.0), (Y(float(edge_lat(top, 62.0))) + Y(float(edge_lat(bot, 62.0)))) / 2,
                                                          -37.5 * EXD), (0.565, 0.39))
    lead('Boundary of the\nwest and east\nsegments, 60.7°E', (X(60.7), (Y(float(edge_lat(top, 60.7))) * 0.75 + Y(float(edge_lat(bot, 60.7))) * 0.25),
                                                             -26. * EXD), (0.565, 0.28))
    lead('Western end of M1\n(Minab–Zendan\nfault zone)', (X(57.42), Y(25.5), -27 * EXD), (-0.06, 0.82), ha='right')
    fig.text(-0.25, 0.9, '(a)', fontsize=9, fontweight='bold', va='top')
    fig.text(-0.2, 0.9, 'Block diagram: overriding plate lifted off the plate interface', fontsize=9, fontweight='bold',
             va='top')
    from matplotlib.transforms import Bbox
    fig.savefig(path, dpi=600, bbox_inches=Bbox([[-1.60, -1.0], [4.70, 6.0]]))
    plt.close(fig)


def fig6(width=3689):
    """panel (a) drawn here above the legend row and panel (b) of the submitted figure"""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    tmp = os.path.join(HERE, '_fig6a.png')
    panel_a(tmp)
    a = Image.open(tmp).convert('RGB')
    from PIL import ImageChops
    box = ImageChops.difference(a, Image.new('RGB', a.size, 'white')).getbbox()
    a = a.crop((0, max(box[1] - 30, 0), a.width, min(box[3] + 30, a.height)))
    a = a.resize((width, round(a.height * width / a.width)), Image.LANCZOS)
    old = Image.open(os.path.join(HERE, 'Fig6_submitted.tif')).convert('RGB')
    assert old.width == width, old.size
    y0 = int(sys.argv[1]) if len(sys.argv) > 1 else 2420          # first row of the legend below panel (a)
    out = Image.new('RGB', (width, a.height + old.height - y0), 'white')
    out.paste(a, (0, 0))
    out.paste(old.crop((0, y0, width, old.height)), (0, a.height))
    out.save(os.path.join(HERE, 'Fig6.png'), dpi=(600, 600))
    out.save(os.path.join(HERE, 'Fig6.tif'), dpi=(600, 600), compression='tiff_lzw')
    os.remove(tmp)
    print('Fig6', out.size)


if __name__ == '__main__':
    fig6()
