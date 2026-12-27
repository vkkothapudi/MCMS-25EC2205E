"""E6  The Shannon limit: capacity, minimum Eb/N0 and how far each code is from it (Module 5, CO5).
Requires: numpy, matplotlib.   Run: python e6_shannon.py"""
import numpy as np
import matplotlib.pyplot as plt

# AWGN capacity: eta = C/B = log2(1 + eta Eb/N0)  ->  Eb/N0 = (2^eta - 1)/eta
eta = np.linspace(0.01, 8, 400)
ebn0 = (2**eta - 1)/eta
print(f"Eb/N0 needed as eta -> 0: {10*np.log10(np.log(2)):.2f} dB (the ultimate Shannon limit, ln 2)")
for e_ in (0.5, 1, 2, 4, 6):
    print(f"eta = {e_:3.1f} bit/s/Hz needs Eb/N0 >= {10*np.log10((2**e_ - 1)/e_):5.2f} dB")
# capacity of BPSK on AWGN (binary input), by numerical integration
def bpsk_cap(esn0):
    s = np.sqrt(1/(2*esn0)); y = np.linspace(-1 - 10*s, 1 + 10*s, 4001)
    p0 = np.exp(-(y - 1)**2/(2*s*s)); p1 = np.exp(-(y + 1)**2/(2*s*s)); p0 /= np.trapezoid(p0, y); p1 /= np.trapezoid(p1, y)
    py = 0.5*(p0 + p1)
    return np.trapezoid(p0*np.log2(np.maximum(p0, 1e-300)/np.maximum(py, 1e-300)), y)
from scipy.optimize import brentq
lim = brentq(lambda d: bpsk_cap(0.5*10**(d/10)) - 0.5, -2, 3)
print(f"rate-1/2 code with BPSK: Shannon limit Eb/N0 = {lim:.2f} dB (unconstrained input: 0.00 dB)")
# required Eb/N0 for BER 1e-5 (values from programs E2, E4, E5 and theory)
pts = [('uncoded BPSK', 9.6, 1.0), ('uncoded 16-QAM', 13.4, 4.0), ('Hamming (7,4) hard', 9.0, 4/7),
       ('(7,5) Viterbi soft', 6.0, 0.5), ('LDPC (1008,504)', 2.4, 0.5), ('5G LDPC long blocks (published)', 1.0, 0.5)]
print(f"\n{'scheme at BER 1e-5':>34s} {'Eb/N0 (dB)':>10s} {'rate':>6s} {'gap to limit (dB)':>18s}")
for name, e, r in pts:
    print(f"{name:>34s} {e:10.1f} {r:6.2f} {e - 10*np.log10((2**r - 1)/r):18.1f}")
fig, ax = plt.subplots(figsize=(8.5, 4.8))
ax.plot(10*np.log10(ebn0), eta, 'k', lw=2, label='capacity C/B = log₂(1 + η Eb/N0)')
ax.fill_betweenx(eta, -2, 10*np.log10(ebn0), color='C3', alpha=.08)
ax.axvline(-1.59, color='C3', ls=':'); ax.text(-1.5, 6.5, '−1.59 dB', color='C3')
for name, e, r in pts: ax.plot(e, r, 'o'); ax.annotate(name, (e, r), textcoords='offset points', xytext=(5, 4), fontsize=8)
ax.text(-1.2, 3.2, 'impossible\n(no code can work)', color='C3', fontsize=9)
ax.set(xlim=(-2, 16), ylim=(0, 7), xlabel='Eb/N0 (dB)', ylabel='spectral efficiency η (bit/s/Hz)', title='How close each scheme gets to Shannon at BER 10⁻⁵'); ax.grid(alpha=.35); ax.legend(loc='upper left', fontsize=8)
fig.tight_layout(); fig.savefig('m5_e6_shannon.png', dpi=110)
