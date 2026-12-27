"""E2  Syllabus lab: (7,4) Hamming encoder and syndrome decoder, BER over AWGN with hard decisions (Module 5, CO5).
Requires: numpy, scipy, matplotlib.   Run: python e2_hamming74_lab.py"""
import numpy as np
import matplotlib.pyplot as plt
from math import comb
from scipy.special import erfc

Q = lambda x: 0.5*erfc(x/np.sqrt(2))
P = np.array([[1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
G = np.hstack([np.eye(4, dtype=int), P])            # systematic generator: c = [d | p]
H = np.hstack([P.T, np.eye(3, dtype=int)])          # parity-check matrix: H c^T = 0
assert not (G @ H.T % 2).any()
# syndrome table: the syndrome of a single error in position i is column i of H
syn2pos = {tuple(H[:, i]): i for i in range(7)}
print("G =\n", G, "\nH =\n", H)
print("syndrome -> error position:", {''.join(map(str, s)): i + 1 for s, i in syn2pos.items()})
# all 16 codewords and the minimum distance
D = np.array([[int(x) for x in f"{k:04b}"] for k in range(16)])
C = D @ G % 2
w = C.sum(1); print(f"codeword weights: {sorted(int(x) for x in w)}  -> d_min = {int(w[w > 0].min())}")
# worked example
d = np.array([1, 0, 1, 1]); c = d @ G % 2; r = c.copy(); r[2] ^= 1
s = H @ r % 2; i = syn2pos[tuple(s)]; rc = r.copy(); rc[i] ^= 1
print(f"data {d} -> codeword {c}; received {r} (bit 3 flipped); syndrome {s} -> flip bit {i + 1} -> {rc}; data {rc[:4]}")

def decode(R):
    S = R @ H.T % 2
    idx = S @ np.array([4, 2, 1])
    lut = np.full(8, -1)
    for sy, pos in syn2pos.items(): lut[sy[0]*4 + sy[1]*2 + sy[2]] = pos
    R = R.copy(); pos = lut[idx]; rows = np.nonzero(pos >= 0)[0]
    R[rows, pos[rows]] ^= 1
    return R[:, :4]
rng = np.random.default_rng(2)
nblk = 1_000_000
print(f"\n{'Eb/N0 (dB)':>10s} {'uncoded':>10s} {'Hamming sim':>12s} {'Hamming approx':>15s}")
E = np.arange(0, 11); res = []
for e in E:
    g = 10**(e/10); R_ = 4/7
    data = rng.integers(0, 2, (nblk, 4)); cw = data @ G % 2
    x = 1 - 2*cw + np.sqrt(1/(2*R_*g))*rng.standard_normal(cw.shape)    # BPSK, Ec = R Eb
    ber = np.mean(decode((x < 0).astype(int)) != data)
    p = Q(np.sqrt(2*R_*g))
    # j channel errors leave about beta_j bit errors in the block (2 errors become 3 after a wrong correction)
    approx = sum((3 if j == 2 else j)*comb(7, j)*p**j*(1 - p)**(7 - j) for j in range(2, 8))/7
    res.append((Q(np.sqrt(2*g)), ber, approx))
    print(f"{e:10d} {res[-1][0]:10.2e} {ber:12.2e} {approx:15.2e}")
fig, ax = plt.subplots(figsize=(7.5, 4.6))
ax.semilogy(E, [r[0] for r in res], 'k-', label='uncoded BPSK')
ax.semilogy(E, [r[1] for r in res], 'o', label='Hamming (7,4) simulation')
ax.semilogy(E, [r[2] for r in res], '--', label='Hamming (7,4) approximation')
ax.set(xlabel='Eb/N0 (dB)', ylabel='BER', title='(7,4) Hamming code, hard decisions', ylim=(1e-7, 1)); ax.grid(alpha=.35, which='both'); ax.legend()
fig.tight_layout(); fig.savefig('m5_e2_hamming.png', dpi=110)
