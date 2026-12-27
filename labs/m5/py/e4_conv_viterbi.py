"""E4  Convolutional code (7,5)_8, K = 3, rate 1/2, with a Viterbi decoder (hard and soft decisions) (Module 5, CO5).
Requires: numpy, scipy, matplotlib.   Run: python e4_conv_viterbi.py"""
import numpy as np
import matplotlib.pyplot as plt
from scipy.special import erfc

Q = lambda x: 0.5*erfc(x/np.sqrt(2))
G = [0b111, 0b101]                                   # generators 7 and 5 (octal), constraint length K = 3
K = 3; S = 1 << (K - 1)                              # 4 states
def encode(u):
    s = 0; out = []
    for b in np.r_[u, np.zeros(K - 1, int)]:         # K-1 tail zeros return the encoder to state 0
        reg = (b << (K - 1)) | s
        out += [bin(reg & g).count('1') & 1 for g in G]
        s = reg >> 1
    return np.array(out)
# trellis tables: next state and the two output bits for every (state, input)
NS = np.zeros((S, 2), int); OUT = np.zeros((S, 2, 2), int)
for s in range(S):
    for b in (0, 1):
        reg = (b << (K - 1)) | s; NS[s, b] = reg >> 1
        OUT[s, b] = [bin(reg & g).count('1') & 1 for g in G]
def viterbi(y, soft):
    """y: received values per coded bit. soft: y are BPSK samples (+1 = bit 0); hard: y are bits."""
    n = len(y)//2; pm = np.full(S, np.inf); pm[0] = 0
    prev = np.zeros((n, S), int); pin = np.zeros((n, S), int)
    ref = 1 - 2*OUT                                   # BPSK of each branch output
    for i in range(n):
        r = y[2*i:2*i + 2]
        if soft: bm = -(ref*r).sum(-1)               # correlation metric (maximise correlation)
        else:    bm = (OUT != r).sum(-1)             # Hamming distance
        new = np.full(S, np.inf)
        for s in range(S):
            for b in (0, 1):
                v = pm[s] + bm[s, b]; t = NS[s, b]
                if v < new[t]: new[t] = v; prev[i, t] = s; pin[i, t] = b
        pm = new
    s = 0; u = []                                     # trace back from state 0 (tail bits)
    for i in range(n - 1, -1, -1): u.append(pin[i, s]); s = prev[i, s]
    return np.array(u[::-1][:n - (K - 1)])
u = np.array([1, 0, 1, 1, 0, 0, 1]); c = encode(u)
print("input  :", u, "\ncoded  :", ''.join(map(str, c)), f"({len(c)} bits = 2 x ({len(u)} + {K-1} tail))")
r = c.copy(); r[[3, 10]] ^= 1
print("2 channel errors -> Viterbi output:", viterbi(r, False), " (free distance d_free = 5 corrects 2 errors)")
rng = np.random.default_rng(4)
nb = 400_000
print(f"\n{'Eb/N0 (dB)':>10s} {'uncoded':>10s} {'hard Viterbi':>13s} {'soft Viterbi':>13s}")
E = np.arange(0, 8.5, 1.0); res = []
for e in E:
    g = 10**(e/10); u = rng.integers(0, 2, nb); c = encode(u)
    x = 1 - 2*c + np.sqrt(1/(2*0.5*g))*rng.standard_normal(c.size)   # rate 1/2: Ec = Eb/2
    bh = np.mean(viterbi((x < 0).astype(int), False) != u)
    bs = np.mean(viterbi(x, True) != u)
    res.append((Q(np.sqrt(2*g)), bh, bs)); print(f"{e:10.1f} {res[-1][0]:10.2e} {bh:13.2e} {bs:13.2e}")
fig, ax = plt.subplots(figsize=(7.5, 4.6))
ax.semilogy(E, [r[0] for r in res], 'k-', label='uncoded BPSK')
ax.semilogy(E, [max(r[1], 1e-7) for r in res], 's--', label='(7,5) hard-decision Viterbi')
ax.semilogy(E, [max(r[2], 1e-7) for r in res], 'o-', label='(7,5) soft-decision Viterbi')
ax.set(xlabel='Eb/N0 (dB)', ylabel='BER', title='Rate-1/2, K = 3 convolutional code', ylim=(1e-6, 1)); ax.grid(alpha=.35, which='both'); ax.legend()
fig.tight_layout(); fig.savefig('m5_e4_viterbi.png', dpi=110)
