"""
Design values for the UAE emirates from the city calculation (job_cities.ini,
rock V_S30 = 760 m/s = reference condition of the ASCE 7-16 maps).

  R1  ground motions for 10 %, 5 % and 2 % probability of exceedance in
      50 years (475, 975, 2475 yr): mean and 16th/84th percentiles
  R2  mean uniform hazard spectra, PGA to 4 s
  R3  ASCE 7-16 Ch. 21 / 22 parameters:
        S_S = RTGM(0.2 s) x 1.1, S_1 = RTGM(1.0 s) x 1.3  (risk-targeted,
        1 % collapse in 50 yr, beta 0.6, maximum direction)
        PGA_M (MCE_G) = 2 % in 50 yr geometric-mean PGA
      The deterministic caps of ASCE 7-16 (21.2.2, 21.5.2) cannot govern
      because their lower limits (S_S 1.5 g, S_1 0.6 g, PGA 0.5 g) exceed
      all probabilistic values; this is checked and reported.
  R4  S_MS, S_M1, S_DS, S_D1 for Site Classes B, C, D with F_a, F_v of
      ASCE 7-16 Tables 11.4-1, 11.4-2, and the Seismic Design Category
      (Risk Category I-III, Tables 11.6-1, 11.6-2)

Usage (OpenQuake python):  python make_design_values.py <calc_id> [out_dir]
"""
import math
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import postprocess as pp

HERE = os.path.dirname(os.path.abspath(__file__))
EMIRATE = {'AbuDhabi': 'Abu Dhabi', 'Dubai': 'Dubai', 'Sharjah': 'Sharjah',
           'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain',
           'RasAlKhaimah': 'Ras Al Khaimah', 'Fujairah': 'Fujairah',
           'AlAin': 'Abu Dhabi'}
CITY = {'AbuDhabi': 'Abu Dhabi', 'Dubai': 'Dubai', 'Sharjah': 'Sharjah',
        'Ajman': 'Ajman', 'UmmAlQuwain': 'Umm Al Quwain',
        'RasAlKhaimah': 'Ras Al Khaimah', 'Fujairah': 'Fujairah',
        'AlAin': 'Al Ain'}
POE = {'10% in 50 yr (475 yr)': 475, '5% in 50 yr (975 yr)': 975,
       '2% in 50 yr (2475 yr)': 2475}

# ASCE 7-16 Table 11.4-1 (F_a) and 11.4-2 (F_v)
SS_PTS = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5]
FA = {'B': [0.9] * 6, 'C': [1.3, 1.3, 1.2, 1.2, 1.2, 1.2],
      'D': [1.6, 1.4, 1.2, 1.1, 1.0, 1.0]}
S1_PTS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
FV = {'B': [0.8] * 6, 'C': [1.5, 1.5, 1.5, 1.5, 1.5, 1.4],
      'D': [2.4, 2.2, 2.0, 1.9, 1.8, 1.7]}


def sdc(sds, sd1, rc4=False):
    """Seismic Design Category (ASCE 7-16 Tables 11.6-1 and 11.6-2), the more
    severe of the S_DS and S_D1 categories; Risk Category I-III, or IV.
    (S_1 >= 0.75 g, which gives E / F, does not occur in the UAE.)"""
    if rc4:
        a = 'A' if sds < 0.167 else 'C' if sds < 0.33 else 'D'
        b = 'A' if sd1 < 0.067 else 'C' if sd1 < 0.133 else 'D'
    else:
        a = 'A' if sds < 0.167 else 'B' if sds < 0.33 else 'C' if sds < 0.5 else 'D'
        b = 'A' if sd1 < 0.067 else 'B' if sd1 < 0.133 else 'C' if sd1 < 0.2 else 'D'
    return max(a, b)


def wquantile_curve(hc_site_imt, w, q):
    """weighted quantile of PoE at each level over realisations"""
    out = np.empty(hc_site_imt.shape[1])
    for l in range(hc_site_imt.shape[1]):
        v = hc_site_imt[:, l]
        o = np.argsort(v)
        cw = np.cumsum(w[o])
        out[l] = np.interp(q, cw / cw[-1], v[o])
    return out


def main(calc, out=None):
    out = out or os.path.join(HERE, 'results_design_values')
    os.makedirs(out, exist_ok=True)
    ds, hc, imts, levels, info, gname, trts = pp.load(calc)
    cities = pp.CITIES[:hc.shape[0]]
    w = pp.rlz_weights(info)
    mean = pp.mean_curve(hc, w)
    mi = {imt: i for i, imt in enumerate(imts)}

    # R1 + R2
    r1, r2 = [], []
    for s, c in enumerate(cities):
        for lab, rp in POE.items():
            row = dict(Emirate=EMIRATE[c], City=CITY[c], Hazard_level=lab)
            for imt in ('PGA', 'SA(0.2)', 'SA(1.0)'):
                curve = mean[s, mi[imt]]
                row[imt + ' mean'] = pp.gm_at_rp(curve, levels[imt], rp)
                for q in (0.16, 0.84):
                    qc = wquantile_curve(hc[s, :, mi[imt]], w, q)
                    row['%s p%d' % (imt, q * 100)] = pp.gm_at_rp(qc, levels[imt], rp)
            r1.append(row)
            u = dict(Emirate=EMIRATE[c], City=CITY[c], Hazard_level=lab)
            for imt in imts:
                u[imt] = pp.gm_at_rp(mean[s, mi[imt]], levels[imt], rp)
            r2.append(u)
    r1, r2 = pd.DataFrame(r1), pd.DataFrame(r2)
    r1.round(3).to_csv(os.path.join(out, 'R1_hazard_10_5_2pct_in_50yr.csv'), index=False)
    r2.round(3).to_csv(os.path.join(out, 'R2_UHS_mean.csv'), index=False)

    # R3 ASCE 7-16 parameters
    r3 = []
    for s, c in enumerate(cities):
        g02 = pp.rtgm(mean[s, mi['SA(0.2)']], levels['SA(0.2)'])
        g10 = pp.rtgm(mean[s, mi['SA(1.0)']], levels['SA(1.0)'])
        u02 = pp.gm_at_rp(mean[s, mi['SA(0.2)']], levels['SA(0.2)'], 2475)
        u10 = pp.gm_at_rp(mean[s, mi['SA(1.0)']], levels['SA(1.0)'], 2475)
        pgam = pp.gm_at_rp(mean[s, mi['PGA']], levels['PGA'], 2475)
        ss, s1 = g02 * 1.1, g10 * 1.3
        r3.append(dict(Emirate=EMIRATE[c], City=CITY[c],
                       lon=float(ds['sitecol'].lons[s]), lat=float(ds['sitecol'].lats[s]),
                       **{'UHGM 2475 SA(0.2)': u02, 'RTGM SA(0.2)': g02,
                          'C_RS': g02 / u02, 'S_S': ss,
                          'UHGM 2475 SA(1.0)': u10, 'RTGM SA(1.0)': g10,
                          'C_R1': g10 / u10, 'S_1': s1, 'PGA_M': pgam,
                          'Deterministic cap governs': 'No' if (ss < 1.5 and s1 < 0.6 and pgam < 0.5) else 'Check'}))
    r3 = pd.DataFrame(r3)
    r3.round(3).to_csv(os.path.join(out, 'R3_ASCE7-16_Ss_S1_PGAM.csv'), index=False)

    # R4 site classes
    r4 = []
    for r in r3.itertuples():
        for sc in ('B', 'C', 'D'):
            fa = float(np.interp(r.S_S, SS_PTS, FA[sc]))
            fv = float(np.interp(r.S_1, S1_PTS, FV[sc]))
            sms, sm1 = fa * r.S_S, fv * r.S_1
            sds, sd1 = 2 / 3. * sms, 2 / 3. * sm1
            r4.append(dict(Emirate=r.Emirate, City=r.City, Site_class=sc,
                           S_S=r.S_S, S_1=r.S_1, F_a=fa, F_v=fv, S_MS=sms,
                           S_M1=sm1, S_DS=sds, S_D1=sd1,
                           T_0=0.2 * sd1 / sds, T_S=sd1 / sds,
                           SDC_RiskCat_I_II_III=sdc(sds, sd1),
                           SDC_RiskCat_IV=sdc(sds, sd1, rc4=True)))
    r4 = pd.DataFrame(r4)
    r4.round(3).to_csv(os.path.join(out, 'R4_site_classes_SDS_SD1_SDC.csv'), index=False)
    figures(out, cities, r2, r3, r4, imts)
    print(r3[['City', 'S_S', 'S_1', 'PGA_M', 'C_RS', 'C_R1']].round(3).to_string(index=False))
    return r1, r2, r3, r4


def figures(out, cities, r2, r3, r4, imts):
    T = [pp.period(i) for i in imts]
    fig, axs = plt.subplots(2, 4, figsize=(15, 6.8), sharex=True)
    for ax, c in zip(axs.flat, cities):
        for (lab, rp), col in zip(POE.items(), ('#2980b9', '#e67e22', '#c0392b')):
            d = r2[(r2.City == CITY[c]) & (r2.Hazard_level == lab)]
            ax.plot(T, d[imts].values[0], 'o-', ms=3, color=col, label=lab)
        ax.set_title(CITY[c], fontsize=10)
        ax.grid(alpha=0.3)
    axs[0, 0].legend(fontsize=7)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    for ax in axs[:, 0]:
        ax.set_ylabel('Spectral acceleration (g)')
    fig.suptitle('Mean uniform hazard spectra on rock (V$_{S30}$ = 760 m/s)', fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'FigR1_UHS_10_5_2pct.png'), dpi=250)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(r3))
    ax.bar(x - 0.2, r3.S_S, 0.4, label='S$_S$ (0.2 s)', color='#2c6fbb')
    ax.bar(x + 0.2, r3.S_1, 0.4, label='S$_1$ (1.0 s)', color='#c0392b')
    for i, r in enumerate(r3.itertuples()):
        ax.text(i - 0.2, r.S_S + 0.008, '%.2f' % r.S_S, ha='center', fontsize=7.5)
        ax.text(i + 0.2, r.S_1 + 0.008, '%.2f' % r.S_1, ha='center', fontsize=7.5)
    ax.set_xticks(x, ['%s\n(%s)' % (r.City, r.Emirate) if r.City != r.Emirate else r.City
                      for r in r3.itertuples()], fontsize=8)
    ax.set_ylabel('g')
    ax.set_title('ASCE 7-16 risk-targeted MCE$_R$ parameters (Site Class B, V$_{S30}$ = 760 m/s)',
                 fontsize=10)
    ax.legend()
    ax.grid(alpha=0.3, axis='y')
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'FigR2_Ss_S1.png'), dpi=250)
    plt.close(fig)

    fig, axs = plt.subplots(2, 4, figsize=(15, 6.8), sharex=True)
    tt = np.linspace(0, 4, 400)
    for ax, c in zip(axs.flat, cities):
        for sc, col in zip(('B', 'C', 'D'), ('#2c3e50', '#2980b9', '#c0392b')):
            d = r4[(r4.City == CITY[c]) & (r4.Site_class == sc)].iloc[0]
            sa = np.where(tt < d.T_0, d.S_DS * (0.4 + 0.6 * tt / d.T_0),
                          np.where(tt <= d.T_S, d.S_DS,
                                   d.S_D1 / np.maximum(tt, 1e-6)))
            ax.plot(tt, sa, color=col, label='Site Class %s (SDC %s)' % (sc, d.SDC_RiskCat_I_II_III))
        ax.set_title(CITY[c], fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6.5)
    for ax in axs[1]:
        ax.set_xlabel('Period (s)')
    for ax in axs[:, 0]:
        ax.set_ylabel('S$_a$ (g)')
    fig.suptitle('ASCE 7-16 design response spectra (T < T$_L$)', fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'FigR3_design_spectra.png'), dpi=250)
    plt.close(fig)


if __name__ == '__main__':
    main(*sys.argv[1:])
