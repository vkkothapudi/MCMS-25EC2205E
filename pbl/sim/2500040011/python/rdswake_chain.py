"""
RDS-Wake end-to-end numpy simulation (same signal path as the GNU Radio
flowgraph): MPX build -> FM modulation -> AWGN channel -> FM demodulation ->
57 kHz down-conversion -> duty-cycled RDS wake receiver.

Run directly for a quick demo:   python3 rdswake_chain.py --cnr 12 --duty 0.05
"""
import argparse
import numpy as np
from scipy import signal
from rdswake_dsp import RdsAlertEncoder, RdsWakeReceiver

FS_MPX = 228000
FS_RF = 456000
FS_RDS = 19000
DEV = 75000.0


def simulate(cnr_db=15.0, period_s=10.0, window_s=0.5, duration_s=40.0,
             alert_start_s=12.0, tx_district=0x0A07, my_district=0x0A07,
             seed=1, chunk_s=0.25, verbose=False):
    rng = np.random.default_rng(seed)
    enc = RdsAlertEncoder(fs=FS_MPX, district=tx_district, alert_start_s=alert_start_s)
    rx = RdsWakeReceiver(fs=FS_RDS, period_s=period_s, window_s=window_s,
                         my_district=my_district)
    # filters (designed once)
    lp_rds = signal.firwin(255, 2400, fs=FS_MPX)
    lp_aud = signal.firwin(127, 15000, fs=FS_MPX)
    interp = signal.firwin(63, 100000, fs=FS_RF)
    dec2 = interp
    xl = signal.firwin(301, 2600, fs=FS_MPX)
    zi_r = np.zeros(len(lp_rds) - 1); zi_a = np.zeros(len(lp_aud) - 1)
    zi_i = np.zeros(len(interp) - 1); zi_d = np.zeros(len(dec2) - 1)
    zi_x = np.zeros(len(xl) - 1, complex)
    phase = 0.0
    prev = 1 + 0j
    # noise: carrier amplitude 1, CNR measured in 200 kHz
    n0 = 10 ** (-cnr_db / 10) * (FS_RF / 200e3)
    n_mpx = 0
    nch = int(chunk_s * FS_MPX)
    total = int(duration_s * FS_MPX)
    while n_mpx < total:
        t = (n_mpx + np.arange(nch)) / FS_MPX
        bb, zi_r = signal.lfilter(lp_rds, 1, enc.generate(nch), zi=zi_r)
        aud, zi_a = signal.lfilter(lp_aud, 1, rng.standard_normal(nch), zi=zi_a)
        aud = 0.75 * np.clip(aud / 0.35, -1, 1)
        mpx = aud + 0.09 * np.sin(2 * np.pi * 19000 * t) \
            + 0.04 * bb * np.sin(2 * np.pi * 57000 * t)
        # interpolate x2 and FM modulate
        up = np.zeros(2 * nch); up[::2] = 2 * mpx
        up, zi_i = signal.lfilter(interp, 1, up, zi=zi_i)
        ph = phase + np.cumsum(2 * np.pi * DEV * up / FS_RF)
        phase = ph[-1] % (2 * np.pi)
        x = np.exp(1j * ph)
        x = x + np.sqrt(n0 / 2) * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x)))
        # FM demod (quadrature discriminator)
        xx = np.r_[prev, x]
        d = np.angle(xx[1:] * np.conj(xx[:-1])) * FS_RF / (2 * np.pi * DEV)
        prev = x[-1]
        d, zi_d = signal.lfilter(dec2, 1, d, zi=zi_d)
        mpx_rx = d[::2]
        # down-convert 57 kHz, low-pass, decimate by 12 to 19 kHz
        lo = np.exp(-2j * np.pi * 57000 * t)
        y, zi_x = signal.lfilter(xl, 1, mpx_rx * lo, zi=zi_x)
        z = y[::12]
        rx.process(z)
        n_mpx += nch
    i_ma, dfrac = rx.avg_current_ma()
    latency = None if rx.alert_time is None else rx.alert_time - alert_start_s
    if verbose:
        for e in rx.events:
            print('%8.2f s  %s' % e)
    return dict(cnr_db=cnr_db, period_s=period_s, window_s=window_s,
                detected=rx.alert, latency_s=latency, duty=dfrac, i_avg_ma=i_ma,
                events=rx.events)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--cnr', type=float, default=15.0)
    ap.add_argument('--period', type=float, default=10.0)
    ap.add_argument('--window', type=float, default=0.5)
    ap.add_argument('--duration', type=float, default=40.0)
    ap.add_argument('--alert-start', type=float, default=12.0)
    ap.add_argument('--my-district', type=lambda s: int(s, 0), default=0x0A07)
    a = ap.parse_args()
    r = simulate(a.cnr, a.period, a.window, a.duration, a.alert_start,
                 my_district=a.my_district, verbose=True)
    print({k: v for k, v in r.items() if k != 'events'})
