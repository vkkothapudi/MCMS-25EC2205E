"""E3  BCH and Reed-Solomon: a Reed-Solomon (15,11) code over GF(16) with a Berlekamp-Massey decoder (Module 5, CO5).
It corrects any t = 2 wrong symbols, so any burst of up to 5 bit errors.   Requires: numpy, matplotlib."""
import numpy as np
import matplotlib.pyplot as plt

# ---- GF(2^4) with primitive polynomial x^4 + x + 1
m, prim, n, k = 4, 0b10011, 15, 11
t = (n - k)//2
EXP = [0]*(2*n); LOG = [0]*(n + 1); x = 1
for i in range(n):
    EXP[i] = x; LOG[x] = i; x <<= 1
    if x & 0x10: x ^= prim
for i in range(n, 2*n): EXP[i] = EXP[i - n]
mul = lambda a, b: 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]
div = lambda a, b: 0 if a == 0 else EXP[(LOG[a] - LOG[b]) % n]
def pmul(p, q):                                      # polynomials as lists, highest power first
    r = [0]*(len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q): r[i + j] ^= mul(a, b)
    return r
def peval(p, x0):
    y = 0
    for c in p: y = mul(y, x0) ^ c
    return y
g = [1]
for i in range(1, 2*t + 1): g = pmul(g, [1, EXP[i]])  # generator with roots alpha^1 .. alpha^2t
def encode(msg):                                     # systematic: remainder of msg * x^(n-k) divided by g
    r = list(msg) + [0]*(n - k)
    for i in range(k):
        c = r[i]
        if c:
            for j in range(1, len(g)): r[i + j] ^= mul(g[j], c)
    return list(msg) + r[k:]
def lev(p, x0):                                      # evaluate a polynomial stored lowest power first
    y = 0
    for c in reversed(p): y = mul(y, x0) ^ c
    return y
def decode(rx):
    S = [peval(rx, EXP[j]) for j in range(1, 2*t + 1)]   # syndromes S_1 .. S_2t
    if not any(S): return list(rx), 0
    Lam, B, L, mm, b = [1], [1], 0, 1, 1                # Berlekamp-Massey, polynomials lowest power first
    for r in range(2*t):
        d = S[r]
        for i in range(1, L + 1):
            if i < len(Lam): d ^= mul(Lam[i], S[r - i])
        if d == 0: mm += 1; continue
        coef = div(d, b); shifted = [0]*mm + [mul(coef, v) for v in B]
        new = [(Lam[i] if i < len(Lam) else 0) ^ (shifted[i] if i < len(shifted) else 0) for i in range(max(len(Lam), len(shifted)))]
        if 2*L <= r: B, L, b, mm = Lam, r + 1 - L, d, 1
        else: mm += 1
        Lam = new
    # Chien search: an error at power e of x makes Lambda(alpha^-e) = 0
    errs = [e for e in range(n) if lev(Lam, EXP[(n - e) % n]) == 0]
    if len(errs) != L: return list(rx), -1               # more than t errors: detected, not corrected
    Om = [0]*(2*t)                                       # Omega(x) = S(x) Lambda(x) mod x^2t
    for i, si in enumerate(S):
        for j, lj in enumerate(Lam):
            if i + j < 2*t: Om[i + j] ^= mul(si, lj)
    dLam = [Lam[i] if i % 2 else 0 for i in range(1, len(Lam))]   # formal derivative
    out = list(rx)
    for e in errs:
        Xinv = EXP[(n - e) % n]
        out[n - 1 - e] ^= div(lev(Om, Xinv), lev(dLam, Xinv))   # Forney (first root alpha^1)
    return out, L
rng = np.random.default_rng(3)
msg = [int(v) for v in rng.integers(0, 16, k)]; cw = encode(msg)
print("message symbols :", msg)
print("codeword (15)   :", cw, " (4 parity symbols)")
print("syndromes of codeword:", [peval(cw, EXP[i]) for i in range(1, 2*t + 1)])
for ne in (1, 2, 3):
    r = cw[:]; where = rng.choice(n, ne, replace=False)
    for p in where: r[p] ^= int(rng.integers(1, 16))
    d, L = decode(r)
    print(f"{ne} symbol errors at {sorted(where.tolist())}: decoder {'corrected' if d == cw else 'FAILED (more than t = 2)'}")
# burst errors: 60-bit codeword, burst of b consecutive bits at a random place
print(f"\n{'burst (bits)':>12s} {'symbols hit (max)':>18s} {'blocks corrected':>17s}")
res = []
for blen in range(1, 13):
    ok = 0; hit_max = 0
    for trial in range(300):
        bits = np.array([int(c) for s in cw for c in f"{s:04b}"])
        st = rng.integers(0, 60 - blen + 1); bits[st:st + blen] ^= 1
        r = [int(''.join(map(str, bits[4*i:4*i + 4])), 2) for i in range(n)]
        hit_max = max(hit_max, sum(a != b for a, b in zip(r, cw)))
        ok += decode(r)[0] == cw
    res.append(ok/300); print(f"{blen:12d} {hit_max:18d} {ok/300:17.2f}")
# random symbol errors: block error rate versus symbol error probability
ps = [0.01, 0.03, 0.05, 0.1, 0.15]; bl = []
for ps_ in ps:
    fail = 0
    for trial in range(2000):
        r = [c ^ (int(rng.integers(1, 16)) if rng.random() < ps_ else 0) for c in cw]
        fail += decode(r)[0] != cw
    bl.append(fail/2000)
print("\nsymbol error prob :", ps, "\nblock failure rate:", bl)
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
ax[0].bar(range(1, 13), res, color=['C2' if v == 1 else 'C3' for v in res]); ax[0].set(xlabel='burst length (bits)', ylabel='fraction corrected', title='RS(15,11): every burst of ≤ 5 bits is corrected')
from math import comb
th = [1 - sum(comb(15, j)*p**j*(1 - p)**(15 - j) for j in range(3)) for p in ps]
ax[1].loglog(ps, bl, 'o', label='simulation'); ax[1].loglog(ps, th, '-', label='P(more than 2 symbol errors)')
ax[1].set(xlabel='symbol error probability', ylabel='block failure rate', title='RS(15,11) fails only when more than t = 2 symbols are wrong'); ax[1].legend()
for a in ax: a.grid(alpha=.35)
fig.tight_layout(); fig.savefig('m5_e3_rs.png', dpi=110)
