"""
Common style of the figures of the paper (print, 600 dpi).

Arial, 8-9 pt at the final size, panels labelled (a), (b), ..., no top or right
spines. Categorical colours: blue, yellow, red (ordered series) and blue,
orange, green, yellow, pink (stacked bars).
"""
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WIDTH = 6.3                    # inch, full text width (160 mm)
BLUE, YELLOW, RED = '#2a78d6', '#eda100', '#c1272d'
ORANGE, GREEN, PINK = '#f47835', '#00b894', '#e87ba4'
NAVY = '#123f7a'
INK, INK2, GRID = '#1a1a1a', '#5a5a5a', '#dcdcdc'
LAND, SEA, BORDER = '#ececec', '#dde8f1', '#9a9a9a'
ORDER = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain',
         'Ras Al Khaimah', 'Fujairah']
PPCITY = {'AbuDhabi': 'Abu Dhabi', 'AlAin': 'Al Ain', 'Dubai': 'Dubai',
          'Sharjah': 'Sharjah', 'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain',
          'RasAlKhaimah': 'Ras Al Khaimah', 'Fujairah': 'Fujairah'}
CITY_XY = {'Abu Dhabi': (54.377, 24.454), 'Al Ain': (55.760, 24.208), 'Dubai': (55.271, 25.205),
           'Sharjah': (55.391, 25.357), 'Ajman': (55.479, 25.405), 'Umm Al Quwain': (55.553, 25.565),
           'Ras Al Khaimah': (55.943, 25.789), 'Fujairah': (56.327, 25.129)}
WORLD = r'C:/Program Files/QGIS 4.2.2/apps/qgis/resources/data/world_map.gpkg'

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 8.5, 'axes.labelsize': 9, 'axes.titlesize': 9,
    'xtick.labelsize': 8.5, 'ytick.labelsize': 8.5, 'legend.fontsize': 8.5,
    'legend.frameon': False,
    'axes.linewidth': 0.7, 'axes.edgecolor': INK, 'axes.labelcolor': INK,
    'xtick.color': INK, 'ytick.color': INK, 'text.color': INK,
    'xtick.major.width': 0.7, 'ytick.major.width': 0.7,
    'xtick.major.size': 3, 'ytick.major.size': 3,
    'axes.spines.top': False, 'axes.spines.right': False,
    'lines.linewidth': 1.6, 'lines.markersize': 4,
    'mathtext.default': 'regular', 'mathtext.fontset': 'custom',
    'mathtext.rm': 'Arial', 'mathtext.it': 'Arial:italic', 'mathtext.bf': 'Arial:bold',
    'savefig.dpi': 600, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.03,
    'pdf.fonttype': 42, 'figure.dpi': 150,
})


def title(ax, letter, text, x=0.0, y=1.03, fontsize=9, **kw):
    """bold panel title '(a)  text' above the top-left corner"""
    ax.text(x, y, ('(%s)  %s' % (letter, text)) if letter else text, transform=ax.transAxes,
            fontsize=fontsize, fontweight='bold', ha='left', va='bottom', **kw)


def ygrid(ax):
    ax.grid(axis='y', color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def xgrid(ax):
    ax.grid(axis='x', color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def save(fig, out_dir, name, tight=True):
    """name.png (600 dpi, for the manuscript) and name.tif (600 dpi, LZW, for submission)"""
    from PIL import Image
    png = os.path.join(out_dir, name + '.png')
    fig.savefig(png, **({} if tight else dict(bbox_inches=None)))
    plt.close(fig)
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(png).convert('RGB')
    im.save(os.path.join(out_dir, name + '.tif'), dpi=(600, 600), compression='tiff_lzw')
    print(name, im.size)


_WORLD = {}


def world(layer='countries'):
    import geopandas as gpd
    if layer not in _WORLD:
        _WORLD[layer] = gpd.read_file(WORLD, layer=layer)
    return _WORLD[layer]


def geo_axes(ax, extent, land=LAND, sea=SEA, countries=True):
    """land / sea basemap in a geographic frame with degree labels"""
    from shapely.geometry import box
    ax.set_facecolor(sea)
    if countries:
        w = world().clip(box(extent[0] - 3, extent[2] - 3, extent[1] + 3, extent[3] + 3))
        w.plot(ax=ax, color=land, edgecolor=BORDER, lw=0.5, zorder=0)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect(1 / math.cos(math.radians((extent[2] + extent[3]) / 2)))
    for s in ax.spines.values():
        s.set_visible(True)
    ax.tick_params(top=True, right=True)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '%g°E' % v))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '%g°N' % v))
