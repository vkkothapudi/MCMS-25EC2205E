"""E7  Network slicing on one 100 MHz NR carrier: eMBB and URLLC share 273 PRBs (Module 6, CO6).
Compares no slicing (equal share), a static URLLC slice and dynamic (pre-emptive) slicing.
Requires: numpy, matplotlib."""
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(7)
SLOT = 0.5e-3; PRB = 273; BITS_PRB = 1200              # 30 kHz numerology; about 1200 bits per PRB per slot (64-QAM)
N_EMBB = 12                                          # full-buffer eMBB users
URLLC_BITS = 32*8*8                                  # 256-byte URLLC packets (sensors, robots)
def run(policy, lam_per_ms, reserve=0, T=20000):
    q = []; lat = []; embb_bits = 0
    for k in range(T):
        q += [k]*rng.poisson(lam_per_ms*SLOT*1e3)     # arrivals in this slot
        need = len(q)*int(np.ceil(URLLC_BITS/BITS_PRB))
        if policy == 'shared':  ur = min(need, PRB//(N_EMBB + 1))         # URLLC is one flow among 13
        elif policy == 'static': ur = min(need, reserve)
        else:                   ur = min(need, PRB)                        # dynamic: URLLC first, pre-empts eMBB
        served = ur//int(np.ceil(URLLC_BITS/BITS_PRB))
        for _ in range(served): lat.append((k - q.pop(0) + 1)*SLOT*1e3)
        used = served*int(np.ceil(URLLC_BITS/BITS_PRB))
        free = PRB - (reserve if policy == 'static' else used)
        embb_bits += free*BITS_PRB
    lat = np.array(lat) if lat else np.array([np.inf])
    return np.percentile(lat, 99.9), embb_bits/(T*SLOT)/1e6, len(q)
print(f"carrier: {PRB} PRBs, slot {SLOT*1e3} ms, URLLC packet {URLLC_BITS} bits = {int(np.ceil(URLLC_BITS/BITS_PRB))} PRBs")
print(f"{'URLLC load (pkt/ms)':>20s} {'policy':>16s} {'URLLC 99.9% latency (ms)':>25s} {'eMBB total (Mb/s)':>18s} {'backlog':>8s}")
res = {}
for lam in (10, 30, 60):
    for pol, r in (('shared', 0), ('static', 40), ('dynamic', 0)):
        l, th, bl = run(pol, lam, r)
        res[(lam, pol)] = (l, th)
        ls = f"{l:.2f}" if bl < 1000 else "unbounded (queue grows)"
        print(f"{lam:20d} {pol + (' (40 PRB)' if pol == 'static' else ''):>16s} {ls:>25s} {th:18.0f} {bl:8d}")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
lams = (10, 30, 60)
for pol, c in (('shared', 'C3'), ('static', 'C1'), ('dynamic', 'C2')):
    ax[0].semilogy(lams, [min(res[(l, pol)][0], 1e3) for l in lams], 'o-', color=c, label=pol)
    ax[1].plot(lams, [res[(l, pol)][1] for l in lams], 'o-', color=c, label=pol)
ax[0].axhline(1, color='k', ls=':', label='1 ms URLLC target'); ax[0].set(xlabel='URLLC load (packets/ms)', ylabel='99.9 % latency (ms)', title='URLLC latency')
ax[1].set(xlabel='URLLC load (packets/ms)', ylabel='eMBB throughput (Mb/s)', title='What eMBB keeps')
for a in ax: a.grid(alpha=.35, which='both'); a.legend()
fig.tight_layout(); fig.savefig('m6_e7_slicing.png', dpi=110)
