"""E3  OFDM and the FFT: subcarriers are orthogonal, and one IFFT builds the whole OFDM symbol (Module 4, CO4).
Requires: numpy, matplotlib.   Run: python e3_ofdm_fft.py"""
import numpy as np
import matplotlib.pyplot as plt

N = 16                                            # subcarriers
rng = np.random.default_rng(3)
X = (2*rng.integers(0, 2, N) - 1 + 1j*(2*rng.integers(0, 2, N) - 1))/np.sqrt(2)   # QPSK symbols
n = np.arange(N)
# 1) the slow way: add N complex sinusoids, one per subcarrier
x_sum = np.array([sum(X[k]*np.exp(2j*np.pi*k*m/N) for k in range(N)) for m in n])/N
# 2) the fast way: one inverse FFT
x_ifft = np.fft.ifft(X)
print(f"max |sum of carriers - IFFT| = {np.max(np.abs(x_sum - x_ifft)):.2e}")
print(f"FFT at the receiver returns the QPSK symbols: max error = {np.max(np.abs(np.fft.fft(x_ifft) - X)):.2e}")
# orthogonality matrix: <e_k, e_m> over one symbol
E = np.exp(2j*np.pi*np.outer(n, n)/N)
G = E.conj().T @ E / N
print(f"Gram matrix of the {N} subcarriers: max off-diagonal = {np.max(np.abs(G - np.eye(N))):.2e}")
# complexity
for NN in (64, 1024, 4096):
    print(f"N = {NN:5d}: direct sum {NN*NN:>10,d} complex mults,  FFT about {NN//2*int(np.log2(NN)):>7,d}")
# inter-carrier interference from a carrier-frequency offset eps (fraction of the spacing), N = 64, 2000 symbols
Nc, ns = 64, 2000
Xs = (2*rng.integers(0, 2, (ns, Nc)) - 1 + 1j*(2*rng.integers(0, 2, (ns, Nc)) - 1))/np.sqrt(2)
print(f"\n{'eps':>6s} {'useful gain (dB)':>17s} {'SIR simulated (dB)':>19s} {'SIR approx 3/(pi eps)^2 (dB)':>29s}")
for eps in (0.01, 0.05, 0.1, 0.2):
    rot = np.exp(2j*np.pi*eps*np.arange(Nc)/Nc)
    Y = np.fft.fft(np.fft.ifft(Xs, axis=1)*rot, axis=1)
    c0 = rot.mean()                                   # common attenuation and rotation of every subcarrier
    ici = Y - c0*Xs
    sir = np.abs(c0)**2/np.mean(np.abs(ici)**2)
    print(f"{eps:6.2f} {20*np.log10(np.abs(c0)):17.2f} {10*np.log10(sir):19.1f} {10*np.log10(3/(np.pi*eps)**2):29.1f}")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
f = np.linspace(-1, 8, 2000)
for k in range(6): ax[0].plot(f, np.sinc(f - k), label=f'k = {k}' if k < 3 else None)
for k in range(8): ax[0].axvline(k, color='k', lw=.4, ls=':')
ax[0].set(xlabel='f / Δf', title='Subcarrier spectra: each peak sits on the others\' zeros'); ax[0].legend()
tt = np.linspace(0, 1, 400)
for k in range(1, 4): ax[1].plot(tt, np.cos(2*np.pi*k*tt), label=f'{k} cycle{"s" if k > 1 else ""} per symbol')
ax[1].set(xlabel='t / T_u', title='Integer numbers of cycles in one symbol ⇒ orthogonal'); ax[1].legend()
for a in ax: a.grid(alpha=.35)
fig.tight_layout(); fig.savefig('m4_e3_ofdm_fft.png', dpi=110)
