"""
Post-processing of the city calculation (job_cities.ini, individual_rlzs=true).

From ONE OpenQuake run it produces, for the 8 cities:
  1. scenario means: the same branches re-weighted the way earlier studies did
     (Sawires-type, Barakat-type, Aldama-Bustos-type, equal, fault-dominant)
     next to the test-based weights of this study;
  2. ensemble range: 5000 random weight sets (Dirichlet around the tested
     weights) -> 5/50/95 % of the mean hazard (Marzocchi et al. 2015);
  3. tornado: hazard with each branch alone (all else at tested weights);
  4. risk-targeted ground motions (Luco et al. 2007; ASCE 7-16 method):
     1 % collapse probability in 50 yr, generic fragility beta = 0.6 with
     10 % collapse probability at the RTGM; MCE_R = RTGM x max-direction
     factor (1.1 at T <= 0.2 s, 1.3 at 1.0 s, 1.5 at >= 5 s; ASCE 7-16 21.2).
     The deterministic cap of ASCE 7-16 is not applied.

Usage (OpenQuake python, after the run):
    python postprocess.py <calc_id or path to calc_N.hdf5> [out_dir]
"""
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openquake.commonlib import datastore

HERE = os.path.dirname(os.path.abspath(__file__))
CITIES = pd.read_csv(os.path.join(HERE, 'cities_order.csv')).city.tolist()
RP = [475, 2475]
INV_T = 50.0
N_ENSEMBLE = 5000
DIRICHLET_K = 10.0            # concentration: larger = closer to tested weights
BETA, P_COLLAPSE_AT_RTGM, TARGET_50 = 0.6, 0.10, 0.01
MAXDIR = {0.0: 1.1, 0.2: 1.1, 1.0: 1.3, 5.0: 1.5}
REPORT_IMTS = ['PGA', 'SA(0.2)', 'SA(1.0)', 'SA(3.0)']

CRUST = ['A_zones', 'B_faults_smoothed', 'C_adaptive', 'D_zones_faults']
CRUST_LABEL = {'A_zones': 'A zones', 'B_faults_smoothed': 'B faults+smoothed',
               'C_adaptive': 'C adaptive smoothed',
               'D_zones_faults': 'D zones+line faults'}
MTYPES = ['3d', 'line', 'area']
MTYPE_LABEL = {'3d': 'Makran 3-D', 'line': 'Makran line (Barakat)',
               'area': 'Makran area (Sawires)'}

# weight sets as (crustal model weights, Makran type weights)
SCENARIOS = {
    'S1 tested (this study)': (None, None),
    # Sawires et al. (2020): Sawires zones 0.4 + El-Hussain zones 0.2 (both area zones -> A),
    # smoothed seismicity 0.4 (-> C)
    'S2 Sawires-type': ({'A_zones': .6, 'C_adaptive': .4}, {'area': 1.}),
    # Barakat et al. (2024), first scenario: area-zone model 0.8 (Makran as area
    # zones), line-fault model 0.2 (Makran interface as a line fault)
    'S3 Barakat-type': ({'A_zones': .8, 'D_zones_faults': .2}, {'area': .8, 'line': .2}),
    'S4 Aldama-Bustos-type': ({'A_zones': 1.}, {'3d': 1.}),
    'S5 equal weights': ({c: .25 for c in CRUST}, {t: 1 / 3. for t in MTYPES}),
    'S6 fault-dominant': ({'A_zones': .1, 'B_faults_smoothed': .4,
                           'C_adaptive': .1, 'D_zones_faults': .4},
                          {'3d': .5, 'line': .3, 'area': .2}),
}


def mtype(branch):
    b = branch.replace('mk_', '')
    return 'area' if b == 'area' else ('line' if b.startswith('line') else '3d')


def load(calc):
    ds = datastore.read(int(calc) if str(calc).isdigit() else calc)
    oq = ds['oqparam']
    hc = ds['hcurves-rlzs'][()]                    # (N, R, M, L) PoE in 50 yr
    imts = list(oq.imtls)
    levels = {imt: np.array(oq.imtls[imt]) for imt in imts}
    flt = ds['full_lt']
    rl = flt.get_realizations()
    gl = flt.gsim_lt
    trts = list(gl.values)
    gname = {b.id: (b.trt, str(b.gsim).replace('\n', ' ')) for b in gl.branches}
    rows = []
    for r in rl:
        c, m = r.sm_lt_path[0], r.sm_lt_path[1]
        row = dict(rlz=r.ordinal, crust=c, mak=m, mtype=mtype(m),
                   dibba=r.sm_lt_path[2] if len(r.sm_lt_path) > 2 else 'none',
                   weight=float(r.weight[0]))
        for trt, gid in zip(trts, r.gsim_lt_path):
            row[trt] = gid
        rows.append(row)
    info = pd.DataFrame(rows).set_index('rlz').sort_index()
    return ds, hc, imts, levels, info, gname, trts


def tested_weights(info):
    """branch weights implied by the run (ssmLT/gmmLT weights)"""
    wc = info.groupby('crust').weight.sum().to_dict()
    wm = info.groupby('mak').weight.sum().to_dict()
    return wc, wm


def rlz_weights(info, wc_new=None, wt_new=None):
    """re-weight realisations: crustal model and Makran type replaced,
    within-type Makran weights and GMPE weights kept"""
    wc0, wm0 = tested_weights(info)
    wt0 = {t: sum(v for k, v in wm0.items() if mtype(k) == t) for t in MTYPES}
    w = info.weight.values.copy()
    if wc_new is not None:
        f = np.array([wc_new.get(c, 0.) / wc0[c] for c in info.crust])
        w = w * f
    if wt_new is not None:
        f = np.array([wt_new.get(t, 0.) / wt0[t] for t in info.mtype])
        w = w * f
    return w / w.sum()


def mean_curve(hc, w):
    return np.einsum('nrml,r->nml', hc, w)


def gm_at_rp(curve, levels, rp):
    """ground motion with return period rp from a PoE(50 yr) curve"""
    poe = 1 - math.exp(-INV_T / rp)
    c = np.maximum(curve, 1e-15)
    if poe > c[0] or poe < c[-1]:
        return np.nan
    return float(np.exp(np.interp(np.log(poe), np.log(c[::-1]),
                                  np.log(levels[::-1]))))


def rtgm(curve, levels):
    """Luco et al. (2007) risk-targeted ground motion"""
    lam = -np.log(np.maximum(1 - curve, 1e-15)) / INV_T     # annual rate
    x = np.exp(np.linspace(np.log(levels[0]), np.log(levels[-1]) + 1.0, 600))
    lx = np.exp(np.interp(np.log(x), np.log(levels),
                          np.log(np.maximum(lam, 1e-20)), right=-46.))
    dl = -np.diff(lx)
    xm = np.sqrt(x[1:] * x[:-1])

    def pc50(gm):
        theta = gm * math.exp(-norm.ppf(P_COLLAPSE_AT_RTGM) * BETA)
        lc = np.sum(norm.cdf(np.log(xm / theta) / BETA) * dl)
        return 1 - math.exp(-INV_T * lc)

    lo, hi = levels[0] * 0.5, levels[-1] * 3
    if pc50(lo) < TARGET_50:
        return lo
    for _ in range(80):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if pc50(mid) > TARGET_50 else (lo, mid)
    return math.sqrt(lo * hi)


def period(imt):
    return 0.0 if imt == 'PGA' else float(imt[3:-1])


def maxdir(t):
    ts = sorted(MAXDIR)
    return float(np.interp(t, ts, [MAXDIR[k] for k in ts]))


def main(calc, out=None):
    out = out or os.path.join(HERE, 'postprocess_results')
    os.makedirs(out, exist_ok=True)
    ds, hc, imts, levels, info, gname, trts = load(calc)
    n_sites = hc.shape[0]
    cities = CITIES[:n_sites]
    wc0, wm0 = tested_weights(info)
    wt0 = {t: sum(v for k, v in wm0.items() if mtype(k) == t) for t in MTYPES}
    m_idx = {imt: i for i, imt in enumerate(imts)}

    # ---------------------------------------------------------- 1 scenarios
    rows, uhs = [], []
    for sname, (wc, wt) in SCENARIOS.items():
        mc = mean_curve(hc, rlz_weights(info, wc, wt))
        for s, city in enumerate(cities):
            for rp in RP:
                r = dict(scenario=sname, city=city, return_period=rp)
                for imt in imts:
                    r[imt] = gm_at_rp(mc[s, m_idx[imt]], levels[imt], rp)
                rows.append(r)
    scen = pd.DataFrame(rows)
    scen.round(4).to_csv(os.path.join(out, '1_scenarios_UHS.csv'), index=False)

    # ---------------------------------------------------------- 2 ensemble
    rng = np.random.default_rng(23)
    # mean curve for every (crustal model, Makran type) pair
    pair = {}
    for c in CRUST:
        for t in MTYPES:
            sel = ((info.crust == c) & (info.mtype == t)).values
            w = info.weight.values * sel
            pair[c, t] = mean_curve(hc, w / w.sum())
    a_c = DIRICHLET_K * np.array([wc0[c] for c in CRUST])
    a_t = DIRICHLET_K * np.array([wt0[t] for t in MTYPES])
    WC = rng.dirichlet(a_c, N_ENSEMBLE)
    WT = rng.dirichlet(a_t, N_ENSEMBLE)
    ens_rows = []
    for imt in REPORT_IMTS:
        mi = m_idx[imt]
        stack = np.array([[pair[c, t][:, mi] for t in MTYPES] for c in CRUST])
        # (C, T, N, L) -> samples (S, N, L)
        curves = np.einsum('sc,st,ctnl->snl', WC, WT, stack)
        for s, city in enumerate(cities):
            for rp in RP:
                v = np.array([gm_at_rp(curves[k, s], levels[imt], rp)
                              for k in range(N_ENSEMBLE)])
                q = np.nanpercentile(v, [5, 50, 95])
                ens_rows.append(dict(city=city, imt=imt, return_period=rp,
                                     p05=q[0], p50=q[1], p95=q[2],
                                     tested=scen[(scen.scenario.str.startswith('S1')) &
                                                 (scen.city == city) &
                                                 (scen.return_period == rp)][imt].iloc[0]))
    ens = pd.DataFrame(ens_rows)
    ens.round(4).to_csv(os.path.join(out, '2_ensemble_range.csv'), index=False)

    # ---------------------------------------------------------- 3 tornado
    tor = []
    groups = {'Crustal source model': ('crust', CRUST),
              'Makran representation': ('mtype', MTYPES),
              'Makran branch': ('mak', sorted(info.mak.unique())),
              'Dibba fault trace': ('dibba', sorted(info.dibba.unique()))}
    for trt in trts:
        groups['GMPE ' + trt] = (trt, sorted(info[trt].unique()))
    base = rlz_weights(info)
    for gname_, (col, branches) in groups.items():
        for br in branches:
            sel = (info[col] == br).values
            if not sel.any():
                continue
            w = base * sel
            mc = mean_curve(hc, w / w.sum())
            label = gname.get(br, (None, br))[1] if col in trts else br
            for s, city in enumerate(cities):
                r = dict(group=gname_, branch=label, city=city)
                for imt in REPORT_IMTS:
                    r[imt + '_2475'] = gm_at_rp(mc[s, m_idx[imt]],
                                                levels[imt], 2475)
                tor.append(r)
    tor = pd.DataFrame(tor)
    tor.round(4).to_csv(os.path.join(out, '3_tornado_branches.csv'), index=False)

    # ---------------------------------------------------------- 4 RTGM
    mc = mean_curve(hc, base)
    rt = []
    for s, city in enumerate(cities):
        for imt in imts:
            t = period(imt)
            g = rtgm(mc[s, m_idx[imt]], levels[imt])
            u = gm_at_rp(mc[s, m_idx[imt]], levels[imt], 2475)
            rt.append(dict(city=city, imt=imt, T=t, UHGM_2475=u, RTGM=g,
                           CR=g / u if u else np.nan,
                           MCER_maxdir=g * maxdir(t) if imt != 'PGA' else np.nan))
    rt = pd.DataFrame(rt)
    rt.round(4).to_csv(os.path.join(out, '4_risk_targeted.csv'), index=False)
    design = []
    for city in cities:
        d = rt[rt.city == city].set_index('imt')
        ss, s1 = d.loc['SA(0.2)', 'MCER_maxdir'], d.loc['SA(1.0)', 'MCER_maxdir']
        design.append(dict(city=city, PGA_M_2475=d.loc['PGA', 'UHGM_2475'],
                           Ss=ss, S1=s1))   # S_DS, S_D1 need the site coefficients: make_design_values.py (R4)
    design = pd.DataFrame(design)
    design.round(4).to_csv(os.path.join(out, '4_design_parameters_rock.csv'),
                           index=False)

    plots(out, cities, scen, ens, tor, rt, imts)
    print(design.round(3).to_string(index=False))
    print('\nresults in', out)


def plots(out, cities, scen, ens, tor, rt, imts):
    T = [period(i) for i in imts]
    # UHS by scenario, 2475 yr
    fig, axs = plt.subplots(2, 4, figsize=(16, 7), sharex=True)
    for ax, city in zip(axs.flat, cities):
        for sname in SCENARIOS:
            d = scen[(scen.scenario == sname) & (scen.city == city) &
                     (scen.return_period == 2475)]
            ax.plot(T, d[imts].values[0], lw=2.5 if sname.startswith('S1') else 1,
                    label=sname)
        ax.set_title(city)
        ax.grid(alpha=.3)
    axs[0, 0].legend(fontsize=7)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    for ax in axs[:, 0]:
        ax.set_ylabel('SA (g), 2475 yr')
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'fig1_UHS_2475_scenarios.png'), dpi=150)
    plt.close(fig)
    # ensemble range
    fig, axs = plt.subplots(1, len(REPORT_IMTS), figsize=(16, 4.5))
    for ax, imt in zip(axs, REPORT_IMTS):
        d = ens[(ens.imt == imt) & (ens.return_period == 2475)]
        y = np.arange(len(d))
        ax.errorbar(d.p50, y, xerr=[d.p50 - d.p05, d.p95 - d.p50], fmt='o',
                    capsize=3, label='ensemble 5-95 %')
        ax.plot(d.tested, y, 'r*', ms=10, label='tested weights')
        ax.set_yticks(y, d.city)
        ax.set_title(imt + ', 2475 yr')
        ax.set_xlabel('g')
        ax.grid(alpha=.3)
    axs[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'fig2_ensemble_range.png'), dpi=150)
    plt.close(fig)
    # tornado for two cities
    for city in ('Dubai', 'Fujairah', 'RasAlKhaimah', 'AbuDhabi'):
        if city not in cities:
            continue
        d = tor[tor.city == city]
        fig, axs = plt.subplots(1, 2, figsize=(13, 6))
        for ax, col in zip(axs, ['PGA_2475', 'SA(1.0)_2475']):
            g = d.groupby('group')[col].agg(['min', 'max'])
            g = g.assign(span=g['max'] - g['min']).sort_values('span')
            ref = scen[(scen.scenario.str.startswith('S1')) &
                       (scen.city == city) & (scen.return_period == 2475)][
                col.replace('_2475', '')].iloc[0]
            ax.barh(g.index, g['max'] - g['min'], left=g['min'])
            ax.axvline(ref, color='r', label='tested mean')
            ax.set_title('%s: %s' % (city, col.replace('_', ' ')))
            ax.set_xlabel('g')
            ax.legend()
        fig.tight_layout()
        fig.savefig(os.path.join(out, 'fig3_tornado_%s.png' % city), dpi=150)
        plt.close(fig)
    # RTGM vs UHS
    fig, axs = plt.subplots(2, 4, figsize=(16, 7), sharex=True)
    for ax, city in zip(axs.flat, cities):
        d = rt[rt.city == city]
        ax.plot(d['T'], d.UHGM_2475, 'k-', label='UHS 2475 yr')
        ax.plot(d['T'], d.RTGM, 'b--', label='RTGM (1 %/50 yr collapse)')
        ax.plot(d['T'], d.MCER_maxdir, 'r-', label='MCE_R (max direction)')
        ax.set_title(city)
        ax.grid(alpha=.3)
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'fig4_risk_targeted_spectra.png'), dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main(*sys.argv[1:])
