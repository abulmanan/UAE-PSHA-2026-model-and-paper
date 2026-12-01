"""
Common figure style for the UAE-PSHA-2026 paper (journal print).

- Arial 9 pt (labels) / 8 pt (ticks, legends, notes); no lettering below 8 pt
  (journal guide: 8-12 pt at final size); no titles inside the figures,
  the caption carries the description; panels are labelled (a), (b), ...
- widths of Springer / Elsevier journals: single column 84 mm, 1.5 column
  129 mm, double column 174 mm
- categorical colours: blue, orange, aqua (validated for colour-vision
  deficiency in every pair); observations and reference lines in dark ink;
  always combined with a second cue (line style, marker or direct label)
- each figure saved as 600 dpi PNG (embedded in the Word file) and as vector PDF
"""
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

MM = 1 / 25.4
MIN_PT = 8.0     # smallest lettering in any figure

from matplotlib.font_manager import FontProperties as _FP      # noqa: E402

_set_size = _FP.set_size


def _min_size(self, size):
    """every explicit font size is raised to MIN_PT"""
    try:
        size = max(float(size), MIN_PT)
    except (TypeError, ValueError):
        pass
    _set_size(self, size)


_FP.set_size = _min_size
SINGLE, ONEHALF, DOUBLE = 84 * MM, 129 * MM, 174 * MM

BLUE, ORANGE, AQUA = '#2a78d6', '#eb6834', '#1baf7a'
# slots 4-5, only for stacked bars (validated as adjacent pairs, with legend)
YELLOW, MAGENTA = '#eda100', '#e87ba4'
SERIES = [BLUE, ORANGE, AQUA]
INK, INK2, GRID = '#1a1a1a', '#5a5a5a', '#d9d9d9'
LAND, SEA, BORDER = '#f2f0eb', '#e6eef5', '#9a9a9a'
# sequential ramp of the hazard maps (one hue, light -> dark; orange so that
# it does not compete with the blue sea)
HAZARD_CMAP = 'Oranges'

WORLD = r'C:/Program Files/QGIS 4.2.2/apps/qgis/resources/data/world_map.gpkg'

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 9, 'axes.labelsize': 9, 'axes.titlesize': 9,
    'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8,
    'legend.title_fontsize': 8, 'legend.frameon': False,
    'axes.linewidth': 0.6, 'axes.edgecolor': INK, 'axes.labelcolor': INK,
    'xtick.color': INK, 'ytick.color': INK,
    'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
    'xtick.minor.width': 0.4, 'ytick.minor.width': 0.4,
    'xtick.major.size': 3, 'ytick.major.size': 3,
    'xtick.minor.size': 1.8, 'ytick.minor.size': 1.8,
    'xtick.direction': 'out', 'ytick.direction': 'out',
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': False, 'grid.color': GRID, 'grid.linewidth': 0.4,
    'lines.linewidth': 1.2, 'lines.markersize': 4,
    'mathtext.default': 'regular', 'mathtext.fontset': 'custom',
    'mathtext.rm': 'Arial', 'mathtext.it': 'Arial:italic',
    'mathtext.bf': 'Arial:bold',
    'savefig.dpi': 600, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02,
    'pdf.fonttype': 42, 'ps.fonttype': 42,
    'figure.dpi': 150,
})

MW = 'M$_w$'
G = 'g'


def panel(ax, letter, x=-0.02, y=1.02, **kw):
    """bold panel label (a), (b), ... above the top-left corner"""
    ax.text(x, y, '(%s)' % letter, transform=ax.transAxes, fontsize=10,
            fontweight='bold', ha='right', va='bottom', color=INK, **kw)


def ygrid(ax):
    ax.grid(axis='y', color=GRID, lw=0.4)
    ax.set_axisbelow(True)


def save(fig, out_dir, name):
    """name without extension -> name.png (600 dpi) and name.pdf"""
    fig.savefig(os.path.join(out_dir, name + '.png'))
    fig.savefig(os.path.join(out_dir, name + '.pdf'))
    plt.close(fig)


_WORLD = {}


def world(layer='countries'):
    import geopandas as gpd
    if layer not in _WORLD:
        _WORLD[layer] = gpd.read_file(WORLD, layer=layer)
    return _WORLD[layer]


def basemap(ax, extent, labels=None, frame=True):
    """land/sea basemap in a geographic frame with degree tick labels"""
    from shapely.geometry import box
    w = world().clip(box(extent[0] - 3, extent[2] - 3, extent[1] + 3, extent[3] + 3))
    ax.set_facecolor(SEA)
    w.plot(ax=ax, color=LAND, edgecolor=BORDER, lw=0.4, zorder=0)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect(1 / math.cos(math.radians((extent[2] + extent[3]) / 2)))
    for s in ax.spines.values():
        s.set_visible(frame)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '%g°E' % v))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '%g°N' % v))
    for n, (x, y) in (labels or {}).items():
        ax.text(x, y, n, fontsize=6, color=INK2, ha='center', va='center',
                style='italic' if n.startswith('Gulf') or n.startswith('Persian') else 'normal',
                zorder=1)
