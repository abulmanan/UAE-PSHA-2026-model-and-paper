"""
UAE-wide design values from the rock-grid calculation (job_rock_grid.ini):
PGA for 10 %, 5 % and 2 % in 50 yr, ASCE 7-16 S_S, S_1 and PGA_M at every
grid site, summary per emirate, and maps.

Usage (OpenQuake python):  python make_design_maps.py <calc_id>[,<calc_id>...] [out_dir]
Several calc ids (comma-separated) are merged, e.g. a grid run in chunks.
NOTE OpenQuake 3.26.2: runs with more sites than max_sites_disagg take the
"classical" path, which drops source groups of this model; every run must
set max_sites_disagg >= number of sites (see job_chunk_*.ini).
"""
import os
import sys

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openquake.commonlib import datastore

import postprocess as pp

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = r'C:/Program Files/QGIS 4.2.2/apps/qgis/resources/data/world_map.gpkg'
EMIRATES = {'Abu Dhabi': 'Abu Dhabi', 'Dubay': 'Dubai', 'Sharjah': 'Sharjah',
            'Ajman': 'Ajman', 'Umm Al Qaywayn': 'Umm Al Quwain',
            'Ras Al Khaymah': 'Ras Al Khaimah', 'Fujayrah': 'Fujairah'}
RPS = {'PGA_475': 475, 'PGA_975': 975, 'PGA_2475': 2475}


def main(calc, out=None):
    out = out or os.path.join(HERE, 'results_design_values')
    os.makedirs(out, exist_ok=True)
    means, lons, lats = [], [], []
    for cid in str(calc).split(','):
        ds = datastore.read(int(cid))
        oq = ds['oqparam']
        assert oq.max_sites_disagg >= len(ds['sitecol']),             'calc %s ran on the "classical" path (max_sites_disagg too small)' % cid
        means.append(ds['hcurves-stats'][:, 0])        # (N, M, L) mean PoE
        lons.extend(ds['sitecol'].lons)
        lats.extend(ds['sitecol'].lats)
    mean = np.concatenate(means)
    imts = list(oq.imtls)
    lev = {imt: np.array(oq.imtls[imt]) for imt in imts}
    rows = []
    for s in range(len(mean)):
        r = dict(lon=float(lons[s]), lat=float(lats[s]))
        cp = mean[s, imts.index('PGA')]
        for k, rp in RPS.items():
            r[k] = pp.gm_at_rp(cp, lev['PGA'], rp)
        for imt, key in (('SA(0.2)', '02'), ('SA(1.0)', '10')):
            c = mean[s, imts.index(imt)]
            for rp in (475, 975, 2475):
                r['SA%s_%d' % (key, rp)] = pp.gm_at_rp(c, lev[imt], rp)
            r['RTGM_' + key] = pp.rtgm(c, lev[imt])
        r['S_S'] = r['RTGM_02'] * 1.1
        r['S_1'] = r['RTGM_10'] * 1.3
        r['PGA_M'] = r['PGA_2475']
        rows.append(r)
    g = pd.DataFrame(rows)
    em = gpd.read_file(WORLD, layer='states_provinces')
    em = em[(em.iso_a2 == 'AE') & em.name.isin(list(EMIRATES))].copy()
    em['Emirate'] = em.name.map(EMIRATES)
    # Emirate of each grid site, in metres (UTM 40N): a site on the land of
    # another country (Oman incl. Musandam and Madha, Saudi Arabia, Qatar,
    # Iran) is outside the UAE; otherwise it belongs to the emirate that
    # contains it or lies within 5 km of it (coarse coastlines, near-shore
    # sites); farther offshore it is outside the UAE.
    utm = 'EPSG:32640'
    pts = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs='EPSG:4326').to_crs(utm)
    cty = gpd.read_file(WORLD, layer='countries')
    other = cty[cty.iso_a2.isin(['OM', 'SA', 'QA', 'IR'])].to_crs(utm)
    on_other = gpd.sjoin(pts, other[['iso_a2', 'geometry']], how='left', predicate='within')
    on_other = on_other.groupby(level=0).iso_a2.first().map(
        {'OM': 'Oman', 'SA': 'Saudi Arabia', 'QA': 'Qatar', 'IR': 'Iran'}).values
    j = gpd.sjoin_nearest(pts, em[['Emirate', 'geometry']].to_crs(utm), how='left',
                          max_distance=5000., distance_col='d_m')
    near = j.groupby(level=0).Emirate.first().values
    g['Emirate'] = np.where(pd.notna(on_other), 'Outside the UAE (' + pd.Series(on_other).fillna('').astype(str) + ')',
                            np.where(pd.isna(near), 'Outside the UAE (sea)', near))
    g.round(4).to_csv(os.path.join(out, 'R5_grid_values_rock.csv'), index=False)
    keys = ['PGA_475', 'PGA_975', 'PGA_2475', 'S_S', 'S_1']
    summ = g.groupby('Emirate')[keys].agg(['min', 'mean', 'max'])
    summ.columns = ['%s %s' % (a, b) for a, b in summ.columns]
    summ['n_sites'] = g.groupby('Emirate').size()
    summ.round(3).to_csv(os.path.join(out, 'R6_summary_by_emirate.csv'))
    maps(out, g, em)
    print(summ[['PGA_475 max', 'PGA_2475 max', 'S_S min', 'S_S max',
                'S_1 min', 'S_1 max', 'n_sites']].round(3).to_string())


def maps(out, g, em):
    w = gpd.read_file(WORLD, layer='countries')
    panels = [('PGA_475', 'PGA, 10 % in 50 yr (475 yr)'),
              ('PGA_975', 'PGA, 5 % in 50 yr (975 yr)'),
              ('PGA_2475', 'PGA, 2 % in 50 yr (2475 yr) = PGA$_M$'),
              ('S_S', 'S$_S$ (MCE$_R$, 0.2 s)'), ('S_1', 'S$_1$ (MCE$_R$, 1.0 s)')]
    fig, axs = plt.subplots(2, 3, figsize=(16, 10))
    for ax, (k, t) in zip(axs.flat, panels):
        ax.set_facecolor('#dbe9f6')
        w.plot(ax=ax, color='#f4f1ea', edgecolor='#999', lw=0.4)
        sc = ax.scatter(g.lon, g.lat, c=g[k], s=10, marker='s', cmap='YlOrRd',
                        edgecolors='none')
        em.boundary.plot(ax=ax, color='k', lw=0.6)
        for _, r in em.iterrows():
            p = r.geometry.representative_point()
            ax.text(p.x, p.y, r.Emirate, fontsize=6.5, ha='center')
        ax.set_xlim(51.4, 56.6)
        ax.set_ylim(22.5, 26.3)
        ax.set_aspect(1 / np.cos(np.radians(24.5)))
        ax.set_title(t, fontsize=10)
        cb = fig.colorbar(sc, ax=ax, shrink=0.75)
        cb.set_label('g')
    axs.flat[-1].axis('off')
    axs.flat[-1].text(0.02, 0.6, 'Reference rock, V$_{S30}$ = 760 m/s\n'
                      '(ASCE 7-16 Site Class B)\n\n'
                      'S$_S$, S$_1$: risk-targeted MCE$_R$\n'
                      '(1 % collapse probability in 50 yr,\n'
                      'β = 0.6, maximum direction)\n\n'
                      'Mean hazard of the tested logic tree', fontsize=10, va='top')
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'FigR4_maps_PGA_Ss_S1.png'), dpi=220)
    plt.close(fig)


if __name__ == '__main__':
    main(*sys.argv[1:])
