"""E1  FDM: three voice channels stacked with SSB in 4 kHz slots, then one channel recovered (Module 4, CO4).
Requires: numpy, scipy, matplotlib.   Run: python e1_fdm.py"""
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import firwin, lfilter, hilbert

fs = 192_000; t = np.arange(0, 0.25, 1/fs)
rng = np.random.default_rng(1)
# three band-limited "voice" messages (300–3400 Hz): sums of tones
tones = [(500, 1200, 2700), (800, 1900, 3100), (400, 1500, 2300)]
msgs = [sum(np.cos(2*np.pi*f*t + rng.uniform(0, 2*np.pi)) for f in ft)/3 for ft in tones]
carriers = [64_000, 68_000, 72_000]               # 4 kHz slots, upper sideband (like a telephone group)
fdm = np.zeros_like(t)
for m, fc in zip(msgs, carriers):
    fdm += np.real(hilbert(m)*np.exp(2j*np.pi*fc*t))   # USB SSB: m cos - m^ sin
# receiver for channel 2: band-pass 68–72 kHz, mix down by 68 kHz, low-pass 3.4 kHz
bp = firwin(801, [68_100, 71_900], pass_zero=False, fs=fs)
lp = firwin(401, 3_600, fs=fs)
ch = lfilter(bp, 1, fdm)
rec = 2*lfilter(lp, 1, ch*np.cos(2*np.pi*68_000*(t - 400/fs)))   # local carrier aligned with the band-pass delay
d = 600                                             # group delay (800/2 + 400/2 samples)
err = rec[d+2000:] - msgs[1][2000:len(t)-d]
snr = 10*np.log10(np.mean(msgs[1][2000:len(t)-d]**2)/np.mean(err**2))
f = np.fft.rfftfreq(len(t), 1/fs); S = 20*np.log10(np.abs(np.fft.rfft(fdm*np.hanning(len(t))))+1e-9); S -= S.max()
B_msg, B_guard = 3_400 - 300, 4_000 - (3_400 - 300)
print(f"channels: 3, slot = 4 kHz, message band 300-3400 Hz -> guard = {B_guard} Hz per slot")
print(f"total FDM band (SSB): {3*4} kHz   with DSB it would need {3*2*4} kHz")
print(f"recovered channel 2: SNR vs original message = {snr:.1f} dB")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
ax[0].plot(f/1e3, S); ax[0].set(xlim=(60, 78), ylim=(-70, 3), xlabel='kHz', ylabel='dB', title='FDM spectrum: three SSB channels in 4 kHz slots')
for fc in carriers: ax[0].axvline(fc/1e3, color='k', ls=':', lw=.8)
n = int(0.01*fs)
ax[1].plot(t[:n]*1e3, msgs[1][:n], 'k', lw=2, label='channel 2 sent')
ax[1].plot(t[:n]*1e3, rec[d:d+n], 'C1--', label='channel 2 recovered')
ax[1].set(xlabel='ms', title=f'Demultiplexed by band-pass + mixer + low-pass (SNR {snr:.0f} dB)'); ax[1].legend()
for a in ax: a.grid(alpha=.35)
fig.tight_layout(); fig.savefig('m4_e1_fdm.png', dpi=110)
