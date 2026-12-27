"""E5  Modern codes: a (3,6)-regular LDPC code with min-sum decoding and a polar code with successive
cancellation, both rate 1/2, over BPSK/AWGN (Module 5, CO5).   Requires: numpy, scipy, matplotlib."""
import numpy as np
import matplotlib.pyplot as plt
from scipy.special import erfc

Q = lambda x: 0.5*erfc(x/np.sqrt(2))
rng = np.random.default_rng(5)
# ---------------- LDPC: Gallager (3,6)-regular parity-check matrix, n = 1008, m = 504 -------------
n, dv, dc = 1008, 3, 6; m = n*dv//dc
def gallager():
    base = np.zeros((m//dv, n), int)
    for i in range(m//dv): base[i, i*dc:(i + 1)*dc] = 1
    return np.vstack([base] + [base[:, rng.permutation(n)] for _ in range(dv - 1)])
H = gallager()
chk, var = np.nonzero(H)                              # one entry per edge, sorted by check node
ordv = np.argsort(var, kind='stable')                 # the same edges sorted by variable node
print(f"LDPC: n = {n}, m = {m}, rate >= {1 - m/n:.2f}, edges = {len(var)}, column weight {dv}, row weight {dc}")
def minsum(llr, iters=50):
    msg_vc = llr[var].copy()
    for it in range(iters):
        M = msg_vc.reshape(m, dc)                      # check-node update (min-sum, scaled 0.8)
        sgn = np.sign(M); sgn[sgn == 0] = 1; tot = sgn.prod(1, keepdims=True)
        a = np.abs(M); i1 = a.argmin(1); m1 = a[np.arange(m), i1]
        a2 = a.copy(); a2[np.arange(m), i1] = np.inf; m2 = a2.min(1)
        mag = np.where(np.arange(dc)[None, :] == i1[:, None], m2[:, None], m1[:, None])
        msg_cv = (0.8*tot*sgn*mag).ravel()
        tot_v = llr + np.bincount(var, msg_cv, n)      # variable-node update
        hard = (tot_v < 0).astype(int)
        if not (np.bincount(chk, hard[var], m) % 2).any(): return hard, it + 1
        msg_vc = tot_v[var] - msg_cv
    return hard, iters
# all-zero codeword: valid for any linear code on a symmetric channel
print(f"{'Eb/N0 (dB)':>10s} {'LDPC BER':>10s} {'mean iters':>11s}")
E_l = [0.5, 1.0, 1.5, 2.0, 2.25, 2.5]; ber_l = []
for e in E_l:
    sig = np.sqrt(1/(2*0.5*10**(e/10))); errs = 0; it_s = 0; frames = 300
    for f in range(frames):
        y = 1 + sig*rng.standard_normal(n); llr = 2*y/sig**2
        hd, it = minsum(llr); errs += hd.sum(); it_s += it
    ber_l.append(errs/(frames*n)); print(f"{e:10.1f} {ber_l[-1]:10.2e} {it_s/frames:11.1f}")
# ---------------- polar code N = 256, K = 128, successive-cancellation decoding ----------------------
N, Kp = 256, 128; nlog = 8
z = np.array([np.exp(-0.5*10**(1.5/10))])           # Bhattacharyya construction at 1.5 dB (rate-1/2 Es/N0)
for _ in range(nlog): z = np.ravel(np.column_stack([2*z - z**2, z**2]))
frozen = np.ones(N, bool); frozen[np.argsort(z)[:Kp]] = False
def polar_encode(u):
    x = u.copy(); h = 1
    while h < N:
        for i in range(0, N, 2*h): x[i:i + h] ^= x[i + h:i + 2*h]
        h *= 2
    return x
f = lambda a, b: np.sign(a)*np.sign(b)*np.minimum(np.abs(a), np.abs(b))
def sc(L, fz):
    if len(L) == 1:
        u = np.array([0]) if fz[0] else np.array([int(L[0] < 0)]); return u, u
    h = len(L)//2
    uL, xL = sc(f(L[:h], L[h:]), fz[:h])
    uR, xR = sc(L[h:] + (1 - 2*xL)*L[:h], fz[h:])
    return np.r_[uL, uR], np.r_[xL ^ xR, xR]
print(f"\n{'Eb/N0 (dB)':>10s} {'polar BER':>10s} {'polar BLER':>11s}")
E_p = [1.0, 2.0, 3.0, 4.0]; ber_p = []
for e in E_p:
    sig = np.sqrt(1/(2*0.5*10**(e/10))); be = 0; bl = 0; frames = 1500
    for fr in range(frames):
        u = np.zeros(N, int); u[~frozen] = rng.integers(0, 2, Kp)
        y = 1 - 2*polar_encode(u) + sig*rng.standard_normal(N)
        uh, _ = sc(2*y/sig**2, frozen)
        d = (uh[~frozen] != u[~frozen]).sum(); be += d; bl += d > 0
    ber_p.append(be/(frames*Kp)); print(f"{e:10.1f} {ber_p[-1]:10.2e} {bl/frames:11.3f}")
E = np.linspace(0, 8, 50)
fig, ax = plt.subplots(figsize=(8, 4.8))
ax.semilogy(E, Q(np.sqrt(2*10**(E/10))), 'k-', label='uncoded BPSK')
ax.semilogy(E_l, np.maximum(ber_l, 1e-7), 'o-', label='LDPC (1008, 504) min-sum, 50 iterations')
ax.semilogy(E_p, np.maximum(ber_p, 1e-7), 's-', label='polar (256, 128) SC')
ax.axvline(0.19, color='C3', ls=':', label='Shannon limit, rate 1/2 BPSK (0.19 dB)')
ax.set(xlabel='Eb/N0 (dB)', ylabel='BER', ylim=(1e-6, 1), xlim=(-0.5, 8), title='Rate-1/2 modern codes approach the Shannon limit'); ax.grid(alpha=.35, which='both'); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig('m5_e5_ldpc_polar.png', dpi=110)
