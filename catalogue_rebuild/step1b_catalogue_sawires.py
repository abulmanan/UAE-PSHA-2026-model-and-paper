"""
Step 1b - Merged earthquake catalogue (Sawires backbone + ComCat margin).

Rationale: the branch weights are likelihood scores against the catalogue, so
the catalogue must not be single-provenance where a merged, peer-reviewed one
exists. Sawires et al. (2019, 2020) published a unified catalogue (ISC, ISC-GEM,
EHB, IIEES, EMME-SHM14, USGS and published compilations) already homogenised to
Mw, which Barakat et al. (2024) also adopt. It covers 47-66 E, 21-31 N, 658-2019.
That box stops short of the model domain (46-68 E, 18-34 N), so ComCat supplies
the margin only:

  inside  47-66 E / 21-31 N and <= the last Sawires event : Sawires Mw*
  outside the box, or after it                            : ComCat (to_mw)

NB the published Sawires catalogue is already declustered: "1473 mainshocks ...
spanning from 685 to 2019" (Sawires et al. 2019, sec. 3), Gardner & Knopoff
1974, the same algorithm used here. The ComCat margin is raw, so Gardner &
Knopoff is applied to the union: it leaves the Sawires part untouched and
declusters the margin, including across the seam.

  1. read both Sawires sheets (pre- and post-1900), take the Mw* column
  2. read the ComCat chunks, homogenise with step 1's relations
  3. keep ComCat only in the margin; report what is dropped and how the
     dropped events compare with Sawires Mw* (magnitude calibration)
  4. space-time dedup across the seam (60 s, 50 km)
  5. decluster (Gardner & Knopoff 1974, OpenQuake hmtk), split at 35 km,
     Stepp (1971) completeness
  6. seam check: ComCat declustered on its own inside the Sawires box over the
     same years, against the Sawires count - the two sides of the seam must
     carry comparable rates or the merged catalogue is inhomogeneous

Run with the OpenQuake python; needs xlrd for the .xls.
"""
import datetime as dt
import glob
import os
import sys

import numpy as np
import pandas as pd
import xlrd

from step1_catalogue import to_mw, decluster, stepp

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
XLS = os.environ.get('SAWIRES_XLS', os.path.join(
    DATA, 'Sawires2019_UAE_unified_earthquake_catalogue.xls'))

SAW_BOX = (47.0, 66.0, 21.0, 31.0)   # lon0, lon1, lat0, lat1 (published extent)
MW_MIN = 4.0
DT_MATCH = 60.0                      # s
DX_MATCH = 50.0                      # km
COLS = ['year', 'month', 'day', 'hour', 'minute', 'second',
        'longitude', 'latitude', 'depth', 'mw', 'source']


def epoch(df):
    """Seconds since year 1; works for historical years, unlike pandas."""
    out = np.empty(len(df))
    base = dt.datetime(1, 1, 1)
    for i, r in enumerate(df.itertuples(index=False)):
        try:
            t = dt.datetime(int(r.year), max(int(r.month), 1),
                            max(int(r.day), 1), min(int(r.hour), 23),
                            min(int(r.minute), 59))
        except ValueError:
            t = dt.datetime(int(r.year), 1, 1)
        out[i] = (t - base).total_seconds() + float(r.second or 0.)
    return out


def read_sawires(path=XLS):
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
        d = d.apply(pd.to_numeric, errors='coerce')
        d['sheet'] = name
        frames.append(d)
    s = pd.concat(frames, ignore_index=True)
    s = s[(s.mw >= MW_MIN) & s.longitude.notna() & s.latitude.notna()]
    s['depth'] = s.depth.where(s.depth > 0, 10.)   # 0 = not reported
    s['source'] = 'sawires'
    return s.reset_index(drop=True)


def read_comcat():
    fs = sorted(glob.glob(os.path.join(DATA, 'usgs_*.csv')))
    df = pd.concat([pd.read_csv(f) for f in fs]).drop_duplicates('id')
    df = df[df['type'] == 'earthquake'].copy()
    df['mw'] = [round(to_mw(m, t), 2) for m, t in zip(df.mag, df.magType)]
    t = pd.to_datetime(df.time, utc=True, format='ISO8601')
    df['year'], df['month'], df['day'] = t.dt.year, t.dt.month, t.dt.day
    df['hour'], df['minute'] = t.dt.hour, t.dt.minute
    df['second'] = t.dt.second.astype(float)
    df['depth'] = df.depth.fillna(10.).clip(lower=0.)
    df['source'] = 'comcat'
    return df[df.mw >= MW_MIN].reset_index(drop=True)


def fix_dates(df):
    """Historical events carry month = day = 0; hmtk needs 1..12 and 1..31."""
    d = df.copy()
    d['month'] = d.month.fillna(1).clip(lower=1, upper=12).astype(int)
    d['day'] = d.day.fillna(1).clip(lower=1, upper=28).astype(int)
    d['hour'] = d.hour.fillna(0).clip(lower=0, upper=23).astype(int)
    d['minute'] = d.minute.fillna(0).clip(lower=0, upper=59).astype(int)
    d['second'] = d.second.fillna(0.).clip(lower=0., upper=59.).astype(float)
    return d


def inside(df, box=SAW_BOX):
    return ((df.longitude >= box[0]) & (df.longitude <= box[1]) &
            (df.latitude >= box[2]) & (df.latitude <= box[3])).values


def match(a, b, dt_s=DT_MATCH, dx_km=DX_MATCH):
    """Index in b of the nearest event to each row of a, or -1."""
    ta, tb = epoch(a), epoch(b)
    order = np.argsort(tb)
    tb_s = tb[order]
    lon_s, lat_s = b.longitude.values[order], b.latitude.values[order]
    alon, alat = a.longitude.values, a.latitude.values
    out = np.full(len(a), -1)
    for i, t in enumerate(ta):
        lo, hi = np.searchsorted(tb_s, [t - dt_s, t + dt_s])
        if hi <= lo:
            continue
        dlat = (lat_s[lo:hi] - alat[i]) * 111.195
        dlon = (lon_s[lo:hi] - alon[i]) * 111.195 * np.cos(np.radians(alat[i]))
        d = np.hypot(dlat, dlon)
        j = int(np.argmin(d))
        if d[j] <= dx_km:
            out[i] = order[lo + j]
    return out


def main():
    saw = read_sawires()
    com = read_comcat()
    t_saw_max = epoch(saw).max()
    print('Sawires: %d events Mw>=%.1f, %d..%d' % (
        len(saw), MW_MIN, saw.year.min(), saw.year.max()))
    print('ComCat : %d events Mw>=%.1f, %d..%d' % (
        len(com), MW_MIN, com.year.min(), com.year.max()))

    in_box = inside(com)
    in_time = epoch(com) <= t_saw_max
    covered = in_box & in_time               # Sawires is authoritative here
    margin = com[~covered].copy()
    dropped = com[covered].copy()
    print('')
    print('ComCat split: %d inside the Sawires window (dropped), %d margin'
          % (len(dropped), len(margin)))
    print('  margin outside the box : %d' % int((~in_box).sum()))
    print('  margin after %d       : %d'
          % (saw.year.max(), int((in_box & ~in_time).sum())))
    print('  margin east of 66 E    : %d' % int((margin.longitude > 66).sum()))

    # ---- magnitude calibration on the overlapping (dropped) events ---------
    j = match(dropped, saw)
    ok = j >= 0
    if ok.sum():
        d_mw = dropped.mw.values[ok] - saw.mw.values[j[ok]]
        print('')
        print('Calibration on %d matched events (ComCat Mw - Sawires Mw*):'
              % int(ok.sum()))
        print('  mean %+.3f, median %+.3f, sd %.3f, over 0.3: %d' % (
            d_mw.mean(), np.median(d_mw), d_mw.std(),
            int((abs(d_mw) > 0.3).sum())))
    print('  ComCat events in the window with no Sawires match: %d of %d'
          % (int((~ok).sum()), len(dropped)))

    # ---- merge, dedup across the seam --------------------------------------
    merged = pd.concat([saw[COLS], margin[COLS]], ignore_index=True)
    k = match(margin, saw)
    if (k >= 0).sum():
        print('  seam duplicates removed: %d' % int((k >= 0).sum()))
        keep = np.ones(len(merged), bool)
        keep[len(saw) + np.where(k >= 0)[0]] = False
        merged = merged[keep].reset_index(drop=True)
    merged = fix_dates(merged).sort_values(
        ['year', 'month', 'day', 'hour', 'minute']).reset_index(drop=True)

    # ---- seam check: is ComCat, declustered alone, consistent with Sawires?
    own = decluster(fix_dates(dropped))[0]
    print('')
    print('Seam check inside %g-%g E / %g-%g N up to %d:' % (
        SAW_BOX + (saw.year.max(),)))
    print('  ComCat raw %d -> declustered on its own %d mainshocks'
          % (len(dropped), len(own)))
    saw_win = saw[inside(saw) & (saw.year >= 1900)]
    own_win = own[own.year >= 1900]
    print('  Sawires mainshocks (same box, 1900 on): %d vs ComCat %d'
          % (len(saw_win), len(own_win)))
    for m in (5.0, 6.0):
        print('    Mw>=%.1f  Sawires %d  ComCat %d' % (
            m, int((saw_win.mw >= m).sum()), int((own_win.mw >= m).sum())))

    main_, _, _ = decluster(merged)
    sh = main_[main_.depth <= 35.]
    print('')
    print('MERGED: %d events, %d mainshocks, %d shallow, %d deep' % (
        len(merged), len(main_), len(sh), len(main_) - len(sh)))
    line = ''
    for m in (4.0, 5.0, 6.0, 6.5):
        line += '  Mw>=%.1f: %d' % (m, int((main_.mw >= m).sum()))
    print('  mainshocks' + line)
    print('  max Mw %.2f, sources: %s' % (
        main_.mw.max(), dict(main_.source.value_counts())))

    main_.to_csv(os.path.join(DATA, 'catalogue_merged_declustered.csv'),
                 index=False)
    sh.to_csv(os.path.join(DATA, 'catalogue_merged_shallow.csv'), index=False)
    print('')
    print('Stepp completeness (merged, shallow):')
    print(stepp(sh))
    old = pd.read_csv(os.path.join(DATA, 'catalogue_shallow.csv'))
    print('')
    print('ComCat-only shallow mainshocks: %d  ->  merged: %d'
          % (len(old), len(sh)))


if __name__ == '__main__':
    sys.exit(main())
