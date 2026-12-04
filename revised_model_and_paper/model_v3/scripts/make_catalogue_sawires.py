"""
Catalogue of the model: the published unified catalogue of Sawires et al.
(2019), as distributed with Sawires et al. (2020, Data in Brief 28:104844;
Mendeley Data doi:10.17632/t4ck8gp3jh.3), and nothing else.

The published file already holds mainshocks only (Sawires et al. removed the
dependent events with Gardner and Knopoff 1974) and one homogeneous moment
magnitude Mw* per event, so the catalogue is NOT declustered again here. All
events with Mw* >= 4.0 are kept (1,381 of the 1,464 published mainshocks).

An earlier version of data/catalogue_*.csv was the Sawires part of a
Sawires + ComCat union that had been declustered a second time; that pass
removed 17 published mainshocks (1,364 left). This script replaces it.

Conventions kept from the earlier files: depth 0 (not reported) -> 10 km;
month/day 0 of historical events -> 1; shallow = depth <= 35 km.

Output (model_v2/scripts/data):
  catalogue_declustered.csv   all mainshocks with Mw* >= 4.0
  catalogue_shallow.csv       those with depth <= 35 km

Usage (any python with pandas and xlrd):
  python make_catalogue_sawires.py [path to Sawires2019_UAE_unified_earthquake_catalogue.xls]
"""
import os
import sys

import pandas as pd
import xlrd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
XLS = os.environ.get('SAWIRES_XLS', os.path.join(
    HERE, '..', '..', '..', 'literature', 'datasets',
    'Sawires2019_UAE_unified_earthquake_catalogue.xls'))
MW_MIN = 4.0
COLS = ['year', 'month', 'day', 'hour', 'minute', 'second',
        'longitude', 'latitude', 'depth', 'mw', 'source']


def read_sawires(path):
    wb = xlrd.open_workbook(path)
    frames = []
    for name in wb.sheet_names():
        if not name.lower().startswith('eq catalog'):
            continue
        sh = wb.sheet_by_name(name)
        hdr = [str(v).strip() for v in sh.row_values(0)]
        rows = [sh.row_values(r) for r in range(1, sh.nrows)]
        idx = {k: hdr.index(k) for k in
               ('Year', 'Month', 'Day', 'Hour', 'Minute', 'Second',
                'Longitude', 'Latitude', 'Depth (km)')}
        imw = len(hdr) - 1                   # 'Mw*', the homogenised column
        assert hdr[imw].startswith('Mw'), hdr[imw]
        d = pd.DataFrame({
            'year': [r[idx['Year']] for r in rows],
            'month': [r[idx['Month']] for r in rows],
            'day': [r[idx['Day']] for r in rows],
            'hour': [r[idx['Hour']] for r in rows],
            'minute': [r[idx['Minute']] for r in rows],
            'second': [r[idx['Second']] for r in rows],
            'longitude': [r[idx['Longitude']] for r in rows],
            'latitude': [r[idx['Latitude']] for r in rows],
            'depth': [r[idx['Depth (km)']] for r in rows],
            'mw': [r[imw] for r in rows]})
        frames.append(d.apply(pd.to_numeric, errors='coerce'))
    s = pd.concat(frames, ignore_index=True)
    n_all = int(s.mw.notna().sum())
    s = s[(s.mw >= MW_MIN) & s.longitude.notna() & s.latitude.notna()].copy()
    s['depth'] = s.depth.where(s.depth > 0, 10.)          # 0 = not reported
    s['month'] = s.month.fillna(1).clip(lower=1, upper=12).astype(int)
    s['day'] = s.day.fillna(1).clip(lower=1, upper=31).astype(int)
    s['hour'] = s.hour.fillna(0).clip(lower=0, upper=23).astype(int)
    s['minute'] = s.minute.fillna(0).clip(lower=0, upper=59).astype(int)
    s['second'] = s.second.fillna(0.).clip(lower=0.)
    s['source'] = 'sawires'
    s = s.sort_values(['year', 'month', 'day', 'hour', 'minute', 'second']).reset_index(drop=True)
    return s[COLS], n_all


def main(path):
    cat, n_all = read_sawires(path)
    sh = cat[cat.depth <= 35.]
    old = os.path.join(DATA, 'catalogue_declustered.csv')
    if os.path.exists(old):
        o = pd.read_csv(old)
        key = lambda d: set(zip(d.year.round(0), d.month, d.day, d.longitude.round(2),   # noqa: E731
                                d.latitude.round(2), d.mw.round(1)))
        new = sorted(key(cat) - key(o))
        print('previous file: %d events; events now added: %d' % (len(o), len(new)))
        for e in new:
            print('   %d-%02d-%02d  %.2fE %.2fN  Mw %.1f' % e)
    cat.to_csv(os.path.join(DATA, 'catalogue_declustered.csv'), index=False)
    sh.to_csv(os.path.join(DATA, 'catalogue_shallow.csv'), index=False)
    print('published mainshocks: %d; Mw* >= %.1f: %d' % (n_all, MW_MIN, len(cat)))
    print('depth <= 35 km: %d; 35-70 km: %d; > 70 km: %d' % (
        len(sh), int(((cat.depth > 35) & (cat.depth <= 70)).sum()), int((cat.depth > 70).sum())))
    print('Mw >= 5: %d; >= 6: %d; >= 7: %d; years %d-%d' % (
        int((cat.mw >= 5).sum()), int((cat.mw >= 6).sum()), int((cat.mw >= 7).sum()),
        int(cat.year.min()), int(cat.year.max())))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else XLS)
