"""E1  Why error control: a binary symmetric channel, repetition codes and the price of redundancy (Module 5, CO5).
Requires: numpy, scipy, matplotlib.   Run: python e1_why_coding.py"""
import numpy as np
import matplotlib.pyplot as plt
from math import comb
from scipy.special import erfc

Q = lambda x: 0.5*erfc(x/np.sqrt(2))
def rep_err(n, p):                       # majority vote fails if more than n//2 of n copies are flipped
    return sum(comb(n, k)*p**k*(1 - p)**(n - k) for k in range(n//2 + 1, n + 1))
print("Repetition codes on a BSC with p = 0.01")
print(f"{'n':>3s} {'rate':>6s} {'P(bit error)':>13s} {'d_min':>6s} {'corrects':>9s}")
for n in (1, 3, 5, 7):
    print(f"{n:3d} {1/n:6.3f} {rep_err(n, 0.01):13.2e} {n:6d} {(n - 1)//2:9d}")
# simulate rate-1/3 repetition on the BSC to check the formula
rng = np.random.default_rng(1)
b = rng.integers(0, 2, 200_000)
c = np.repeat(b, 3)
r = c ^ (rng.random(c.size) < 0.01)
bh = (r.reshape(-1, 3).sum(1) >= 2).astype(int)
print(f"simulated n = 3: {np.mean(bh != b):.2e} (formula {rep_err(3, 0.01):.2e})")
# with energy per information bit fixed, repetition does NOT pay on the AWGN channel
print(f"\n{'Eb/N0 (dB)':>10s} {'uncoded':>10s} {'rep-3 hard':>11s} {'rep-3 soft':>11s}")
E = np.arange(0, 11)
unc, h3, s3 = [], [], []
for e in E:
    g = 10**(e/10); p = Q(np.sqrt(2*g/3))            # each copy carries Eb/3
    unc.append(Q(np.sqrt(2*g))); h3.append(rep_err(3, p)); s3.append(Q(np.sqrt(2*g)))   # soft combining = uncoded
    print(f"{e:10d} {unc[-1]:10.2e} {h3[-1]:11.2e} {s3[-1]:11.2e}")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
p = np.logspace(-4, -0.4, 200)
for n in (1, 3, 5, 7): ax[0].loglog(p, [rep_err(n, x) for x in p], label=f'repetition n = {n}')
ax[0].set(xlabel='channel bit-error probability p', ylabel='decoded bit-error probability', title='More redundancy, fewer errors (fixed p)', ylim=(1e-12, 1)); ax[0].legend()
ax[1].semilogy(E, unc, 'k-', label='uncoded BPSK'); ax[1].semilogy(E, h3, 'o--', label='repetition 3, hard decision')
ax[1].set(xlabel='Eb/N0 (dB)', ylabel='BER', title='Fixed energy per bit: repetition loses', ylim=(1e-7, 1)); ax[1].legend()
for a in ax: a.grid(alpha=.35, which='both')
fig.tight_layout(); fig.savefig('m5_e1_why.png', dpi=110)
