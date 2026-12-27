"""E4  Beamforming with a uniform linear array: gain, beamwidth, steering and grating lobes (Module 6, CO6).
Requires: numpy, matplotlib.   Run: python e4_beamforming.py"""
import numpy as np
import matplotlib.pyplot as plt

th = np.radians(np.linspace(-90, 90, 3601))
def af(N, d, steer):                                  # normalised array factor, d in wavelengths
    n = np.arange(N)[:, None]
    w = np.exp(2j*np.pi*d*n*np.sin(np.radians(steer)))/np.sqrt(N)   # steering weights
    a = np.exp(2j*np.pi*d*n*np.sin(th))
    return np.abs((w.conj()*a).sum(0))**2              # array gain relative to one element (peak = N)
print(f"{'N':>3s} {'d/λ':>5s} {'steer':>6s} {'peak gain (dB)':>15s} {'10log N':>8s} {'HPBW (deg)':>11s} {'50.8/(N d cos)':>15s} {'grating lobe?':>14s}")
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6), subplot_kw={})
for N, d, s in [(8, 0.5, 0), (16, 0.5, 0), (64, 0.5, 0), (16, 0.5, 30), (16, 1.0, 30)]:
    G = af(N, d, s); Gdb = 10*np.log10(G + 1e-12)
    pk = Gdb.max(); i = np.argmax(Gdb); half = np.nonzero(Gdb >= pk - 3)[0]
    hp = half[(half >= i - 400) & (half <= i + 400)]
    bw = np.degrees(th[hp[-1]] - th[hp[0]])
    far = np.abs(np.degrees(th) - s) > 3*bw
    lobes = np.nonzero(far & (Gdb > pk - 3))[0]
    print(f"{N:3d} {d:5.2f} {s:6d} {pk:15.2f} {10*np.log10(N):8.2f} {bw:11.1f} {50.8/(N*d*np.cos(np.radians(s))):15.1f} {'yes (%.0f°)' % np.degrees(th[lobes[np.argmax(Gdb[lobes])]]) if len(lobes) else 'no':>14s}")
    ax[0 if s == 0 else 1].plot(np.degrees(th), Gdb, label=f'N = {N}, d = {d}λ, steer {s}°')
for a in ax: a.set(ylim=(-30, 20), xlabel='angle (degrees)', ylabel='gain (dBi, isotropic elements)'); a.grid(alpha=.35); a.legend(fontsize=8)
ax[0].set_title('More elements: higher gain, narrower beam'); ax[1].set_title('Steering to 30°; d = λ creates a grating lobe')
fig.tight_layout(); fig.savefig('m6_e4_beam.png', dpi=110)
