"""E2  Peak NR data rate with the 3GPP TS 38.306 (Section 4.1.2) formula, for Indian deployments (Module 6, CO6).
Requires: matplotlib.   Run: python e2_nr_throughput.py"""
import matplotlib.pyplot as plt

def nr_peak(layers, Qm, n_prb, mu, f=1.0, R=948/1024, oh=0.14):
    """Mb/s = 1e-6 * layers * Qm * f * Rmax * (N_PRB * 12) / Ts_mu * (1 - OH), Ts_mu = 1e-3/(14 * 2^mu)."""
    Ts = 1e-3/(14*2**mu)
    return 1e-6*layers*Qm*f*R*n_prb*12/Ts*(1 - oh)
cases = [('n78 100 MHz, 30 kHz, 4 layers, 256-QAM (DL)', 4, 8, 273, 1, 0.14),
         ('n78 100 MHz, 30 kHz, 2 layers, 256-QAM (DL)', 2, 8, 273, 1, 0.14),
         ('n78 100 MHz, 30 kHz, 1 layer, 64-QAM (UL)', 1, 6, 273, 1, 0.08),
         ('n28 10 MHz FDD, 15 kHz, 2 layers, 256-QAM (DL)', 2, 8, 52, 0, 0.14),
         ('n258 400 MHz, 120 kHz, 2 layers, 64-QAM (DL)', 2, 6, 264, 3, 0.18),
         ('LTE-like 20 MHz, 15 kHz, 4 layers, 256-QAM', 4, 8, 106, 0, 0.14)]
print(f"{'deployment':>48s} {'peak (Mb/s)':>12s}")
vals = []
for name, v, q, n, mu, oh in cases:
    r = nr_peak(v, q, n, mu, oh=oh); vals.append(r); print(f"{name:>48s} {r:12.1f}")
# spectral efficiency check
r = nr_peak(4, 8, 273, 1)
print(f"\n4-layer 256-QAM in 100 MHz: {r/100:.1f} bit/s/Hz (about 4 x 8 x 0.926 x 0.86 x 0.98 occupancy)")
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.barh([c[0] for c in cases], vals, color='C2'); ax.set(xlabel='peak data rate (Mb/s)', title='TS 38.306 peak rates for typical Indian bands'); ax.grid(alpha=.35, axis='x')
fig.tight_layout(); fig.savefig('m6_e2_throughput.png', dpi=110)
