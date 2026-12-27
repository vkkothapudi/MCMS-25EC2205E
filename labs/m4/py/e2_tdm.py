"""E2  TDM: build T1 and E1 frames, check the line rates, and demultiplex the channels (Module 4, CO4).
Requires: numpy, matplotlib.   Run: python e2_tdm.py"""
import numpy as np
import matplotlib.pyplot as plt

fs = 8000                                         # every voice channel is sampled 8000 times per second
def frame_rate(name, slots, bits, extra):
    rate = (slots*bits + extra)*fs
    print(f"{name}: ({slots} x {bits} + {extra}) bits x {fs} frames/s = {rate/1e6:.3f} Mb/s, frame = {1e6/fs:.0f} us")
    return rate
frame_rate('T1 (DS1)', 24, 8, 1)                  # 24 channels + 1 framing bit
frame_rate('E1      ', 32, 8, 0)                  # 32 time slots: TS0 framing, TS16 signalling, 30 voice
print(f"E1 voice capacity: 30 channels x 64 kb/s = {30*64} kb/s of 2048 kb/s ({30*64/2048:.1%})")
print(f"T1 voice capacity: 24 channels x 64 kb/s = {24*64} kb/s of 1544 kb/s ({24*64/1544:.1%})")

# multiplex 24 channels of 8-bit samples into T1 frames and recover them
rng = np.random.default_rng(2)
nframes = 1000
samples = rng.integers(0, 256, size=(nframes, 24))           # one 8-bit sample per channel per frame
fbits = np.tile([1, 0], nframes//2 + 1)[:nframes]            # simple alternating framing pattern
stream = []
for k in range(nframes):
    stream.append(fbits[k])
    for ch in range(24):
        stream += [int(b) for b in f"{samples[k, ch]:08b}"]
stream = np.array(stream)
print(f"bits sent for {nframes} frames: {stream.size}  (= {nframes} x 193)")
rx = stream.reshape(nframes, 193)
assert np.array_equal(rx[:, 0], fbits)                        # framing bit found in position 0
back = np.array([[int(''.join(map(str, rx[k, 1+8*c:9+8*c])), 2) for c in range(24)] for k in range(nframes)])
print("demultiplexed samples equal the originals:", np.array_equal(back, samples))

fig, ax = plt.subplots(2, 1, figsize=(13, 4.8))
ax[0].step(np.arange(193*2), stream[:193*2], where='post'); ax[0].set(title='Two T1 frames on the line (193 bits each)', xlabel='bit index', yticks=[0, 1])
for k in range(3): ax[0].axvline(193*k, color='r', lw=1)
lab = ['F'] + [f'{c+1}' for c in range(24)]
w = [1] + [8]*24; x0 = np.cumsum([0] + w[:-1])
ax[1].barh(0, w, left=x0, color=['C3'] + ['C0', 'C2']*12, edgecolor='k')
for x, ww, l in zip(x0, w, lab): ax[1].text(x + ww/2, 0, l, ha='center', va='center', fontsize=8, color='w')
ax[1].set(xlim=(0, 193), yticks=[], title='T1 frame: framing bit + 24 time slots of 8 bits = 125 us', xlabel='bit position')
fig.tight_layout(); fig.savefig('m4_e2_tdm.png', dpi=110)
