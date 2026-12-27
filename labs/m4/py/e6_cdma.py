"""E6  CDMA: four users share the same band with Walsh codes; despreading recovers each one (Module 4, CO4).
Requires: numpy, scipy, matplotlib.   Run: python e6_cdma.py"""
import numpy as np
import matplotlib.pyplot as plt
from scipy.linalg import hadamard

rng = np.random.default_rng(6)
SF = 8                                              # spreading factor = chips per bit = processing gain
W = hadamard(SF)                                    # rows are Walsh codes (+1/-1)
users = [1, 2, 5, 7]                                # code index of each user
nb = 2000
b = 2*rng.integers(0, 2, (len(users), nb)) - 1
tx = sum(np.repeat(b[u], SF)*np.tile(W[c], nb) for u, c in enumerate(users))      # chip-rate sum signal
print(f"Walsh-{SF} cross-correlations of the users' codes:\n{W[users] @ W[users].T}")
print(f"processing gain = {SF} = {10*np.log10(SF):.1f} dB")
for EbN0 in (4, 8):
    sigma = np.sqrt(SF/(2*10**(EbN0/10)))           # Eb = SF chips of unit energy
    r = tx + sigma*rng.standard_normal(tx.size)
    ber = [np.mean(np.sign((r.reshape(nb, SF)*W[c]).sum(1)) != b[u]) for u, c in enumerate(users)]
    print(f"Eb/N0 = {EbN0} dB, 4 users, synchronous Walsh: BER per user = {[f'{x:.4f}' for x in ber]}")
# what goes wrong with a one-chip timing offset and with random (PN) codes
pn = 2*rng.integers(0, 2, (len(users), SF)) - 1
txp = sum(np.repeat(b[u], SF)*np.tile(pn[u], nb) for u in range(len(users)))
mai = [(np.sign((txp.reshape(nb, SF)*pn[u]).sum(1)) != b[u]).mean() for u in range(len(users))]
print(f"no noise, random length-8 codes: BER per user = {[f'{x:.4f}' for x in mai]}  (multiple-access interference)")
late = np.roll(np.repeat(b[1], SF)*np.tile(W[users[1]], nb), 1)
txl = tx - np.repeat(b[1], SF)*np.tile(W[users[1]], nb) + late
z = (txl.reshape(nb, SF)*W[users[0]]).sum(1)/SF            # user 1 decision variable (ideal = +-1)
print(f"no noise, user 2 one chip late: user 1 decision spread {np.abs(z - b[0]).max():.2f} (0 when synchronous)")
# near-far: random codes, user 4 transmits 10 dB stronger than user 3
txn = sum(np.repeat(b[u], SF)*np.tile(pn[u], nb)*(np.sqrt(10) if u == 3 else 1) for u in range(len(users)))
nf = np.mean(np.sign((txn.reshape(nb, SF)*pn[2]).sum(1)) != b[2])
print(f"near-far, random codes, user 4 is 10 dB stronger: BER of user 3 = {nf:.3f}  -> power control is essential")
fig, ax = plt.subplots(3, 1, figsize=(13, 6.4), sharex=True)
n = 4*SF; tt = np.arange(n)
ax[0].step(tt, np.repeat(b[0], SF)[:n], where='post', label='user 1 bits'); ax[0].step(tt, np.tile(W[users[0]], nb)[:n]*0.6, where='post', label='Walsh code (×0.6)'); ax[0].legend(loc='upper right')
ax[1].step(tt, tx[:n], where='post', color='C3'); ax[1].set(title='sum of 4 spread users on the channel')
ax[2].bar(np.arange(4)*SF + SF/2, (tx[:n].reshape(4, SF)*W[users[0]]).sum(1)/SF, width=SF*0.8, alpha=.6); ax[2].step(tt, np.repeat(b[0], SF)[:n], where='post', color='k')
ax[2].set(title='user 1 after despreading (bars) equals the bits sent (line)', xlabel='chip index')
for a in ax: a.grid(alpha=.35)
fig.tight_layout(); fig.savefig('m4_e6_cdma.png', dpi=110)
