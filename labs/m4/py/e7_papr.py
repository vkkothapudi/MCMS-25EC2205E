"""E7  PAPR: OFDM versus SC-FDMA (DFT-spread OFDM) — why the LTE uplink uses SC-FDMA (Module 4, CO4).
Requires: numpy, matplotlib.   Run: python e7_papr.py"""
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(7)
Nfft, M, ns, os_ = 512, 120, 20000, 4              # 120 occupied subcarriers (10 resource blocks)
def qam(n, kind):
    if kind == 'QPSK': return ((2*rng.integers(0, 2, n) - 1) + 1j*(2*rng.integers(0, 2, n) - 1))/np.sqrt(2)
    lv = np.array([-3, -1, 1, 3]); return (rng.choice(lv, n) + 1j*rng.choice(lv, n))/np.sqrt(10)
def papr(kind, sc):
    d = qam(ns*M, kind).reshape(ns, M)
    if sc: d = np.fft.fft(d, axis=1)/np.sqrt(M)        # DFT spreading
    Xg = np.zeros((ns, Nfft*os_), complex); Xg[:, :M] = d       # localized mapping, 4x oversampled IFFT
    x = np.fft.ifft(Xg, axis=1)
    p = np.abs(x)**2
    return 10*np.log10(p.max(1)/p.mean(1))
g = np.linspace(2, 12, 201)
print(f"{'waveform':>22s} {'PAPR exceeded by 0.1% of symbols (dB)':>38s}")
fig, ax = plt.subplots(figsize=(8, 4.6))
for kind in ('QPSK', '16QAM'):
    for sc in (False, True):
        v = papr(kind, sc); ccdf = [(v > x).mean() for x in g]
        name = f"{'SC-FDMA' if sc else 'OFDM'} {kind}"
        print(f"{name:>22s} {np.percentile(v, 99.9):38.2f}")
        ax.semilogy(g, ccdf, ('-' if sc else '--'), label=name)
ax.set(xlabel='PAPR₀ (dB)', ylabel='P(PAPR > PAPR₀)', ylim=(1e-4, 1), title='CCDF of PAPR, 120 subcarriers, localized mapping'); ax.grid(alpha=.35); ax.legend()
fig.tight_layout(); fig.savefig('m4_e7_papr.png', dpi=110)
