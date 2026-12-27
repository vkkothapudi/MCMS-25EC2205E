"""E5  Syllabus lab: decode one real signal - an ADS-B (Mode S extended squitter) message at 1090 MHz (Module 6, CO6).
With an RTL-SDR:  rtl_sdr -f 1090000000 -s 2000000 -g 40 -n 4000000 capture.bin   then   python e5_adsb_lab.py capture.bin
Without hardware the program builds a 2 Msample/s I/Q recording of two published example messages plus noise.
Requires: numpy, matplotlib."""
import sys
import numpy as np
import matplotlib.pyplot as plt

FS = 2_000_000                                        # 2 samples per microsecond
GEN = 0x1FFF409                                       # Mode S CRC-24 generator polynomial (25 bits)
def crc24(bits):
    """Remainder of the message (all 112 bits) divided by the generator: 0 for a good DF17 frame."""
    r = int(''.join(map(str, bits)), 2)
    n = len(bits)
    for i in range(n - 1, 23, -1):
        if r >> i & 1: r ^= GEN << (i - 24)
    return r
def hex2bits(h): return [int(b) for b in bin(int(h, 16))[2:].zfill(len(h)*4)]
def make_iq(msgs, snr_db=12, seed=1):
    rng = np.random.default_rng(seed); x = np.zeros(0, complex)
    for h in msgs:
        bits = hex2bits(h)
        pulse = np.zeros(16 + 2*len(bits)); pulse[[0, 2, 7, 9]] = 1         # preamble pulses at 0, 1, 3.5, 4.5 us
        for i, b in enumerate(bits): pulse[16 + 2*i + (0 if b else 1)] = 1  # PPM: 1 = first half, 0 = second half
        gap = np.zeros(int(rng.integers(300, 900)))
        x = np.r_[x, gap, pulse*np.exp(1j*rng.uniform(0, 2*np.pi)), np.zeros(200)]
    a = 10**(snr_db/20)
    return a*x + (rng.standard_normal(x.size) + 1j*rng.standard_normal(x.size))/np.sqrt(2)
def demodulate(mag):
    """Find preambles (pulses at samples 0, 2, 7, 9), slice 112 PPM bits, keep frames whose CRC-24 is zero."""
    found = []; i = 0; thr = 2.5*np.median(mag)
    hi_idx, lo_idx = [0, 2, 7, 9], [1, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15]
    while i < len(mag) - 16 - 224:
        w = mag[i:i + 16]
        if w[0] > thr and w[hi_idx].min() > 2*w[lo_idx].mean():
            d = mag[i + 16:i + 16 + 224].reshape(112, 2)
            bits = (d[:, 0] > d[:, 1]).astype(int)
            if crc24(bits) == 0:
                found.append((i, bits)); i += 16 + 224; continue
        i += 1
    return found
CHARS = '#ABCDEFGHIJKLMNOPQRSTUVWXYZ##### ###############0123456789######'
def decode(bits):
    v = lambda a, b: int(''.join(map(str, bits[a:b])), 2)
    df, icao, tc = int(v(0, 5)), f"{v(8, 32):06X}", int(v(32, 37))
    out = {'DF': df, 'ICAO': icao, 'TC': tc}
    if 1 <= tc <= 4: out['callsign'] = ''.join(CHARS[v(40 + 6*k, 46 + 6*k)] for k in range(8)).strip('#').strip()
    if 9 <= tc <= 18:
        a = list(bits[40:52])
        if a[7]:                                      # Q bit set: 25 ft resolution
            n = int(''.join(map(str, a[:7] + a[8:])), 2); out['altitude_ft'] = 25*n - 1000
    return out
if len(sys.argv) > 1:
    raw = np.fromfile(sys.argv[1], dtype=np.uint8).astype(float) - 127.5
    iq = raw[0::2] + 1j*raw[1::2]; src = sys.argv[1]
else:
    msgs = ['8D4840D6202CC371C32CE0576098', '8D40621D58C382D690C8AC2863A7']   # published examples (identification, position)
    iq = make_iq(msgs, 15); src = 'synthetic recording of two published example frames, SNR 15 dB'
mag = np.abs(iq)
print(f"source: {src}; {len(iq)} samples = {len(iq)/FS*1e3:.2f} ms")
print(f"CRC check of the first example frame: remainder = {crc24(hex2bits('8D4840D6202CC371C32CE0576098'))}")
frames = demodulate(mag)
for i, b in frames:
    h = f"{int(''.join(map(str, b)), 2):028X}"
    print(f"sample {i:6d}: {h}  ->  {decode(b)}")
print(f"{len(frames)} frame(s) with a valid CRC")
# robustness: frames decoded versus SNR
print(f"\n{'SNR (dB)':>8s} {'frames decoded / 200':>21s}")
rate = []
for s in (4, 6, 8, 10, 12):
    ok = 0
    for k in range(40):
        ok += len(demodulate(np.abs(make_iq(['8D4840D6202CC371C32CE0576098']*5, s, 100 + k))))
    rate.append(ok/200); print(f"{s:8d} {ok:21d}")
fig, ax = plt.subplots(2, 1, figsize=(13, 5.6))
i0 = frames[0][0] if frames else 0
seg = mag[i0 - 10:i0 + 16 + 60]; t = (np.arange(seg.size) - 10)/2
ax[0].plot(t, seg, '.-'); ax[0].axvspan(0, 8, color='C3', alpha=.12, label='preamble (8 µs)')
for k in range(30): ax[0].axvline(8 + k, color='k', lw=.3)
ax[0].set(xlabel='µs from frame start', ylabel='|I + jQ|', title='First ADS-B frame: preamble pulses, then 1 µs PPM bits (pulse early = 1, late = 0)'); ax[0].legend()
ax[1].plot((4, 6, 8, 10, 12), rate, 'o-'); ax[1].set(xlabel='SNR (dB)', ylabel='fraction of frames decoded', title='Decoder success versus SNR (CRC-24 must pass)', ylim=(0, 1.05))
for a in ax: a.grid(alpha=.35)
fig.tight_layout(); fig.savefig('m6_e5_adsb.png', dpi=110)
