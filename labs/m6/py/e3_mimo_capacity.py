"""E3  MIMO capacity: N x N Rayleigh channels give N parallel streams (Module 6, CO6).
C = log2 det(I + (SNR/Nt) H H^H), averaged over random channels.   Requires: numpy, matplotlib."""
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(3)
snr_db = np.arange(-5, 31, 5)
def ergodic(nt, nr, snr, trials=2000):
    H = (rng.standard_normal((trials, nr, nt)) + 1j*rng.standard_normal((trials, nr, nt)))/np.sqrt(2)
    M = np.eye(nr) + snr/nt*H @ H.conj().transpose(0, 2, 1)
    return np.mean(np.log2(np.real(np.linalg.det(M))))
print(f"{'SNR (dB)':>8s} {'1x1':>6s} {'2x2':>6s} {'4x4':>6s} {'8x8':>6s} {'1x8 (beamforming)':>18s}   bit/s/Hz")
res = {k: [] for k in ['1x1', '2x2', '4x4', '8x8', '1x8']}
for s in snr_db:
    g = 10**(s/10)
    for k, (nt, nr) in {'1x1': (1, 1), '2x2': (2, 2), '4x4': (4, 4), '8x8': (8, 8), '1x8': (1, 8)}.items():
        res[k].append(ergodic(nt, nr, g))
    print(f"{s:8d} " + ' '.join(f"{res[k][-1]:6.2f}" for k in ['1x1', '2x2', '4x4', '8x8']) + f" {res['1x8'][-1]:18.2f}")
slope = {k: (res[k][-1] - res[k][-3])/(10/3.0103) for k in res}
print("\nslope at high SNR (bit/s/Hz per 3 dB) = multiplexing gain: " + ", ".join(f"{k} {v:.2f}" for k, v in slope.items()))
fig, ax = plt.subplots(figsize=(8, 4.6))
for k in res: ax.plot(snr_db, res[k], 'o-', label=k)
ax.set(xlabel='SNR (dB)', ylabel='ergodic capacity (bit/s/Hz)', title='N×N MIMO: capacity grows N times faster with SNR'); ax.grid(alpha=.35); ax.legend()
fig.tight_layout(); fig.savefig('m6_e3_mimo.png', dpi=110)
