"""E7  Error detection: CRC-16-CCITT and stop-and-wait ARQ throughput (Module 5, CO5).
Requires: numpy, matplotlib.   Run: python e7_crc_arq.py"""
import numpy as np
import matplotlib.pyplot as plt

POLY = 0x1021                                        # x^16 + x^12 + x^5 + 1
def crc16(bits):
    reg = 0xFFFF
    for b in bits:
        top = ((reg >> 15) & 1) ^ b
        reg = (reg << 1) & 0xFFFF
        if top: reg ^= POLY
    return reg
msg = [int(c) for c in ''.join(f"{ord(ch):08b}" for ch in "KLU MCMS")]
c = crc16(msg)
print(f"message 'KLU MCMS' ({len(msg)} bits) -> CRC-16 = 0x{c:04X}")
frame = msg + [int(x) for x in f"{c:016b}"]
rng = np.random.default_rng(7)
def detect(nerr=None, burst=None):
    f = np.array(frame)
    if burst: s = rng.integers(0, len(f) - burst + 1); f[s] ^= 1; f[s + burst - 1] ^= 1; f[s + 1:s + burst - 1] ^= rng.integers(0, 2, burst - 2)
    else: f[rng.choice(len(f), nerr, replace=False)] ^= 1
    return crc16(list(f[:-16])) != int(''.join(map(str, f[-16:])), 2)
print(f"\n{'error pattern':>22s} {'trials':>7s} {'detected':>9s}")
for k in (1, 2, 3, 4, 5):
    d = sum(detect(nerr=k) for _ in range(20000)); print(f"{k:>14d} random {20000:7d} {d/20000:9.4f}")
for b in (8, 16, 17, 24):
    d = sum(detect(burst=b) for _ in range(20000)); print(f"{'burst of ' + str(b):>22s} {20000:7d} {d/20000:9.4f}")
print("theory: every odd number of errors (x+1 is a factor) and every burst <= 16 bits is caught;")
print("        d_min = 4 at this length, so a very few 4-error patterns slip through; longer bursts escape with prob 2^-15 or 2^-16")
# stop-and-wait ARQ efficiency versus bit-error rate
L, a = 1000, 0.1                                     # frame bits, propagation/frame-time ratio
p = np.logspace(-6, -2, 100)
Pf = 1 - (1 - p)**L
eff = (1 - Pf)/(1 + 2*a)
for pp in (1e-5, 1e-4, 1e-3):
    P = 1 - (1 - pp)**L; print(f"BER {pp:.0e}: frame error rate {P:.3f}, stop-and-wait efficiency {(1 - P)/(1 + 2*a):.3f}")
fig, ax = plt.subplots(figsize=(7.5, 4.4))
ax.semilogx(p, eff, label='stop-and-wait, L = 1000 bits, a = 0.1'); ax.semilogx(p, 1 - Pf, '--', label='selective repeat (ideal)')
ax.set(xlabel='bit-error rate', ylabel='throughput efficiency', title='ARQ throughput collapses when frames are often hit'); ax.grid(alpha=.35, which='both'); ax.legend()
fig.tight_layout(); fig.savefig('m5_e7_crc_arq.png', dpi=110)
