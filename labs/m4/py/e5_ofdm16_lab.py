"""E5  Syllabus lab: 16-subcarrier OFDM link in Python (Module 4, CO4).
QPSK on 16 subcarriers -> IFFT -> cyclic prefix (4) -> 3-tap multipath + AWGN -> remove CP -> FFT -> one-tap equalizer.
Requires: numpy, scipy, matplotlib.   Run: python e5_ofdm16_lab.py"""
import numpy as np
import matplotlib.pyplot as plt
from scipy.special import erfc

rng = np.random.default_rng(5)
N, CP, nsym = 16, 4, 20000
h = np.array([0.8, 0.5, 0.3j]); h /= np.linalg.norm(h)        # channel memory 2 samples < CP
H = np.fft.fft(h, N)
Q = lambda x: 0.5*erfc(x/np.sqrt(2))
bits = rng.integers(0, 2, (nsym, N, 2))
X = ((2*bits[..., 0] - 1) + 1j*(2*bits[..., 1] - 1))/np.sqrt(2)  # Gray QPSK, Es = 1
tx = np.fft.ifft(X, axis=1)*np.sqrt(N)                          # unit average power per sample
tx = np.hstack([tx[:, -CP:], tx])                               # add cyclic prefix
line = np.convolve(tx.ravel(), h)[:tx.size]
print(f"N = {N}, CP = {CP}, channel taps = {len(h)},  |H_k| from {np.abs(H).min():.2f} to {np.abs(H).max():.2f}")
print(f"{'Eb/N0 (dB)':>10s} {'BER sim':>10s} {'BER theory':>11s} {'AWGN only':>10s}")
out = {}
for EbN0 in (0, 4, 8, 12, 16, 20):
    # Eb/N0 counts the useful part only: energy per sample 1, QPSK has 2 bits per subcarrier, CP wastes (N+CP)/N
    N0 = (N + CP)/N/(2*10**(EbN0/10))
    rx = line + np.sqrt(N0/2)*(rng.standard_normal(line.size) + 1j*rng.standard_normal(line.size))
    rx = rx.reshape(nsym, N + CP)[:, CP:]
    Y = np.fft.fft(rx, axis=1)/np.sqrt(N)
    Z = Y/H
    bhat = np.stack([Z.real > 0, Z.imag > 0], -1).astype(int)
    ber = np.mean(bhat != bits)
    # theory: QPSK on subcarrier k sees SNR |H_k|^2 Eb/N0 (after removing the CP loss)
    th = np.mean(Q(np.sqrt(2*np.abs(H)**2*10**(EbN0/10)*N/(N + CP))))
    print(f"{EbN0:10d} {ber:10.2e} {th:11.2e} {Q(np.sqrt(2*10**(EbN0/10))):10.2e}")
    out[EbN0] = (Z, ber, th)
fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
ax[0].stem(range(N), np.abs(H)); ax[0].set(title='|H_k| on the 16 subcarriers', xlabel='subcarrier k')
z = out[16][0][:300].ravel(); ax[1].plot(z.real, z.imag, '.', ms=2, alpha=.4); ax[1].set(title='Equalized QPSK at Eb/N0 = 16 dB', aspect='equal', xlim=(-2, 2), ylim=(-2, 2))
e = sorted(out); ax[2].semilogy(e, [out[k][1] for k in e], 'o', label='simulation')
ax[2].semilogy(e, [out[k][2] for k in e], '-', label='theory (average over subcarriers)')
ax[2].semilogy(e, [Q(np.sqrt(2*10**(k/10))) for k in e], '--', label='QPSK in AWGN')
ax[2].set(xlabel='Eb/N0 (dB)', ylabel='BER', title='BER of the 16-subcarrier OFDM link', ylim=(1e-6, 1)); ax[2].legend()
for a in ax: a.grid(alpha=.35)
fig.tight_layout(); fig.savefig('m4_e5_ofdm16.png', dpi=110)
