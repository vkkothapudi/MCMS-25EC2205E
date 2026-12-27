"""E4  Cyclic prefix: with CP >= channel memory, multipath becomes one complex gain per subcarrier (Module 4, CO4).
802.11a numbers: 64-point FFT, 20 MHz, 16-sample (0.8 us) CP.   Requires: numpy, matplotlib."""
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(4)
N, ns = 64, 400
h = np.array([1, 0, 0, 0.6j, 0, 0, 0, 0, 0, 0.35, 0, 0, -0.2])          # 13-tap echo channel (0.6 us at 20 MHz)
h /= np.linalg.norm(h)
H = np.fft.fft(h, N)
X = (2*rng.integers(0, 2, (ns, N)) - 1 + 1j*(2*rng.integers(0, 2, (ns, N)) - 1))/np.sqrt(2)
def run(cp):
    tx = np.fft.ifft(X, axis=1)*np.sqrt(N)
    tx = np.hstack([tx[:, N-cp:], tx]) if cp else tx
    rx = np.convolve(tx.ravel(), h)[:tx.size].reshape(ns, N + cp)
    Y = np.fft.fft(rx[:, cp:], axis=1)/np.sqrt(N)
    Z = Y/H                                                            # one complex divide per subcarrier
    evm = np.sqrt(np.mean(np.abs(Z[1:] - X[1:])**2))                    # skip the first symbol (no history)
    ser = np.mean((np.sign(Z.real) != np.sign(X.real)) | (np.sign(Z.imag) != np.sign(X.imag)))
    return Z, evm, ser
print(f"channel memory L - 1 = {len(h) - 1} samples = {(len(h) - 1)/20:.2f} us at 20 MHz")
print(f"{'CP (samples)':>13s} {'CP (us)':>8s} {'EVM (%)':>8s} {'SER (no noise)':>15s} {'efficiency N/(N+CP)':>20s}")
res = {}
for cp in (0, 4, 8, 12, 16):
    Z, evm, ser = run(cp); res[cp] = Z
    print(f"{cp:13d} {cp/20:8.2f} {100*evm:8.2f} {ser:15.4f} {N/(N+cp):20.3f}")
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
for a, cp in zip(ax, (0, 8, 16)):
    z = res[cp][1:].ravel(); a.plot(z.real, z.imag, '.', ms=2, alpha=.5)
    a.set(title=f'CP = {cp} samples ({cp/20:.1f} us)', xlim=(-2, 2), ylim=(-2, 2), aspect='equal'); a.grid(alpha=.35)
fig.suptitle('QPSK after FFT and one-tap equalizer, 13-tap echo channel'); fig.tight_layout(); fig.savefig('m4_e4_cp.png', dpi=110)
