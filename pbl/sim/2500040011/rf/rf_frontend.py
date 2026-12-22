#!/usr/bin/env python3
"""RDS-Wake RF front end: FM-band (87.5-108 MHz) band-pass filter, antenna
L-match and receiver noise budget. Writes values, a Touchstone file and plots
that students compare with their Keysight ADS / Cadence AWR results.

Filter: 3rd-order Chebyshev band-pass, 0.1 dB ripple, 50 ohm, shunt-first
(shunt parallel LC - series LC - shunt parallel LC), designed from the
low-pass prototype g1 = g3 = 1.0316, g2 = 1.1474.
"""
import numpy as np

Z0 = 50.0
F1, F2 = 86e6, 110e6                 # design band edges (margin around 87.5-108)
F0 = np.sqrt(F1 * F2)
FBW = (F2 - F1) / F0
W0 = 2 * np.pi * F0
G = [1.0316, 1.1474, 1.0316]
Q_L = 50.0                           # assumed inductor Q near 100 MHz (check your inductor's datasheet)

E24 = np.array([1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6,
                3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1])


def e24(x):
    d = 10 ** np.floor(np.log10(x))
    m = x / d
    return E24[np.argmin(np.abs(E24 - m))] * d if np.min(np.abs(E24 - m)) < np.abs(10 - m) else 10 * d


def design():
    ideal = {
        'C1': G[0] / (Z0 * W0 * FBW), 'L1': Z0 * FBW / (G[0] * W0),
        'L2': G[1] * Z0 / (W0 * FBW), 'C2': FBW / (G[1] * Z0 * W0),
        'C3': G[2] / (Z0 * W0 * FBW), 'L3': Z0 * FBW / (G[2] * W0),
    }
    std = {k: e24(v) for k, v in ideal.items()}
    return ideal, std


def s_params(v, f, q=Q_L):
    w = 2 * np.pi * f
    zl = lambda L: 1j * w * L + w * L / q      # inductor with loss (series R = wL/Q)
    zc = lambda C: 1 / (1j * w * C)
    y1 = 1 / zl(v['L1']) + 1 / zc(v['C1'])
    z2 = zl(v['L2']) + zc(v['C2'])
    y3 = 1 / zl(v['L3']) + 1 / zc(v['C3'])
    # shunt y1 -> series z2 -> shunt y3, ABCD matrices multiplied out
    A, B = 1 + z2 * y3, z2
    C, D = y1 + (y1 * z2 + 1) * y3, y1 * z2 + 1
    den = A + B / Z0 + C * Z0 + D
    s11 = (A + B / Z0 - C * Z0 - D) / den
    s21 = 2 / den
    s22 = (-A + B / Z0 - C * Z0 + D) / den
    return s11, s21, s21, s22


def lmatch(r_ant=36.5, f=98e6):
    """L-match from a resonant quarter-wave whip (about 36.5 ohm) to 50 ohm:
    series L on the antenna side, shunt C on the 50 ohm side."""
    q = np.sqrt(Z0 / r_ant - 1)
    xs, xp = q * r_ant, Z0 / q
    return {'Q': q, 'Ls_nH': xs / (2 * np.pi * f) * 1e9, 'Cp_pF': 1 / (2 * np.pi * f * xp) * 1e12}


def friis(stages):
    """stages: list of (name, gain_dB, nf_dB). Returns cascade NF and gain."""
    f_tot, g_tot, rows = 1.0, 1.0, []
    for name, g_db, nf_db in stages:
        f = 10 ** (nf_db / 10)
        f_tot += (f - 1) / g_tot
        g_tot *= 10 ** (g_db / 10)
        rows.append((name, g_db, nf_db, 10 * np.log10(g_tot), 10 * np.log10(f_tot)))
    return rows


if __name__ == '__main__':
    ideal, std = design()
    print('Chebyshev 0.1 dB, 3rd order, f0 = %.2f MHz, FBW = %.3f' % (F0 / 1e6, FBW))
    print('%-4s %12s %12s' % ('part', 'calculated', 'E24 value'))
    for k in ['C1', 'L1', 'L2', 'C2', 'C3', 'L3']:
        u, s = ('pF', 1e12) if k[0] == 'C' else ('nH', 1e9)
        print('%-4s %9.2f %s %9.1f %s' % (k, ideal[k] * s, u, std[k] * s, u))

    f = np.arange(50e6, 200.001e6, 0.25e6)
    s11, s21, s12, s22 = s_params(std, f)
    with open('fm_bpf_e24_q50.s2p', 'w') as fh:
        fh.write('! RDS-Wake FM-band BPF, E24 parts, inductor Q = 50 (computed, ABCD)\n')
        fh.write('# MHz S DB R 50\n')
        for i in range(len(f)):
            vals = []
            for s in (s11[i], s21[i], s12[i], s22[i]):
                vals += [20 * np.log10(abs(s)), np.degrees(np.angle(s))]
            fh.write('%.3f ' % (f[i] / 1e6) + ' '.join('%.4f' % v for v in vals) + '\n')
    for fm in [76, 87.5, 98, 108, 120, 150]:
        i = np.argmin(abs(f - fm * 1e6))
        print('  %6.1f MHz  S21 %6.2f dB  S11 %6.2f dB' % (fm, 20 * np.log10(abs(s21[i])), 20 * np.log10(abs(s11[i]))))

    m = lmatch()
    print('L-match 36.5 -> 50 ohm at 98 MHz: Q %.3f, series L %.1f nH, shunt C %.1f pF'
          % (m['Q'], m['Ls_nH'], m['Cp_pF']))

    i98 = np.argmin(abs(f - 98e6))
    il = -20 * np.log10(abs(s21[i98]))
    stages = [('Antenna match', -0.5, 0.5), ('FM band-pass filter', -il, il),
              ('LNA (target spec)', 15.0, 1.0), ('FM tuner IC (assumed)', 20.0, 8.0)]
    rows = friis(stages)
    print('%-24s %7s %6s %9s %8s' % ('stage', 'G dB', 'NF dB', 'cum G dB', 'cum NF'))
    for r in rows:
        print('%-24s %7.2f %6.2f %9.2f %8.2f' % r)
    nf = rows[-1][4]
    floor = -174 + 10 * np.log10(200e3) + nf
    print('Noise floor in 200 kHz: %.1f dBm' % floor)
    for cnr in [10, 13, 16]:
        p = floor + cnr
        print('  CNR %2d dB needs %.1f dBm = %.1f dBuV at 50 ohm' % (cnr, p, p + 107))

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    _, s21i, _, _ = s_params(ideal, f, q=1e9)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(f / 1e6, 20 * np.log10(abs(s21i)), '--', label='S21 ideal parts, lossless')
    ax.plot(f / 1e6, 20 * np.log10(abs(s21)), label='S21 E24 parts, inductor Q = 50')
    ax.plot(f / 1e6, 20 * np.log10(abs(s11)), label='S11 E24 parts, inductor Q = 50')
    ax.axvspan(87.5, 108, color='g', alpha=.08, label='FM band 87.5-108 MHz')
    ax.set(xlabel='Frequency (MHz)', ylabel='dB', ylim=(-50, 2),
           title='RDS-Wake FM-band band-pass filter: expected result')
    ax.grid(alpha=.3)
    ax.legend(loc='lower right', fontsize=8)
    fig.tight_layout()
    fig.savefig('fig_bpf_expected.png', dpi=130)
    print('wrote fm_bpf_e24_q50.s2p and fig_bpf_expected.png')
