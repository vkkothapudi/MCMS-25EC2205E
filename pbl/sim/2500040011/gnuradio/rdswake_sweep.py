#!/usr/bin/env python3
"""RDS-Wake parameter sweep (research questions RQ1 and RQ2).

Runs the GNU Radio batch flowgraph (rdswake_batch.py, made from
rdswake_batch.grc by GRC or grcc) many times and collects:
  * probability of missing the alert within a deadline,
  * alert latency (time from alert start to wake-up),
  * standby duty cycle and average current.

Each trial starts the alert at a random moment, so the alert falls at a
random point of the receiver's sleep/wake cycle.

Usage (Linux, GNU Radio 3.10):
    python3 rdswake_sweep.py                 # default sweep, about 10 minutes
    python3 rdswake_sweep.py --quick         # smaller sweep, about 2 minutes
Outputs: sweep_results.csv, sweep_summary.csv, fig_*.png
"""
import argparse
import csv
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BATCH = os.path.join(HERE, 'rdswake_batch.py')


def run_one(cnr, period, window, alert_start, duration, my_district, csv_path):
    cmd = [sys.executable, BATCH, '--cnr-db', str(cnr), '--period-s', str(period),
           '--window-s', str(window), '--alert-start', str(alert_start),
           '--duration', str(duration), '--my-district', str(my_district),
           '--csv-path', csv_path]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    for line in out.splitlines():
        if 'summary:' in line:
            kv = dict(p.split('=') for p in line.split('summary:')[1].split())
            return {'cnr_db': cnr, 'period_s': period, 'window_s': window,
                    'alert_start_s': alert_start, 'detected': kv['detected'] == 'True',
                    'latency_s': None if kv['latency_s'] == 'none' else float(kv['latency_s']),
                    'duty': float(kv['standby_duty']), 'i_avg_ma': float(kv['avg_current_mA'])}
    raise RuntimeError('batch run failed:\n' + out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--trials', type=int, default=None)
    ap.add_argument('--deadline', type=float, default=60.0,
                    help='alert counts as missed if not detected within this many seconds')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2)))
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    random.seed(a.seed)

    if a.quick:
        periods, windows, cnrs, trials = [2, 5, 10, 20], [0.3, 0.5, 1.0], [10, 13, 16, 20], a.trials or 3
    else:
        periods, windows, cnrs, trials = [2, 5, 10, 20, 30], [0.2, 0.3, 0.5, 1.0], [8, 10, 12, 14, 16, 20, 25], a.trials or 6

    jobs = []
    # RQ1: wake period x listen window at a good signal (CNR 20 dB)
    for p in periods:
        for w in windows:
            for _ in range(trials):
                jobs.append(('RQ1', 20, p, w))
    # RQ2: signal quality at a fixed schedule (10 s period, 0.5 s window)
    for c in cnrs:
        for _ in range(trials):
            jobs.append(('RQ2', c, 10, 0.5))

    tmp_csv = os.path.join(HERE, '_batch_runs.csv')
    if os.path.exists(tmp_csv):
        os.remove(tmp_csv)

    def work(j):
        tag, c, p, w = j
        t0 = round(random.uniform(3, 3 + p), 2)
        r = run_one(c, p, w, t0, t0 + min(a.deadline, 3 * p + 10), 0x0A07, tmp_csv)
        r['study'] = tag
        print('%s cnr=%-4g period=%-4g window=%-4g -> detected=%s latency=%s Iavg=%.2f mA'
              % (tag, c, p, w, r['detected'], r['latency_s'], r['i_avg_ma']), flush=True)
        return r

    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(work, jobs))

    keys = ['study', 'cnr_db', 'period_s', 'window_s', 'alert_start_s', 'detected',
            'latency_s', 'duty', 'i_avg_ma']
    with open(os.path.join(HERE, 'sweep_results.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(res)

    # summary per setting
    groups = {}
    for r in res:
        groups.setdefault((r['study'], r['cnr_db'], r['period_s'], r['window_s']), []).append(r)
    summ = []
    for (s, c, p, w), rs in sorted(groups.items()):
        lat = [r['latency_s'] for r in rs if r['detected']]
        summ.append({'study': s, 'cnr_db': c, 'period_s': p, 'window_s': w,
                     'trials': len(rs),
                     'p_miss': 1 - len(lat) / len(rs),
                     'mean_latency_s': sum(lat) / len(lat) if lat else '',
                     'max_latency_s': max(lat) if lat else '',
                     'duty': sum(r['duty'] for r in rs) / len(rs),
                     'i_avg_ma': sum(r['i_avg_ma'] for r in rs) / len(rs)})
    with open(os.path.join(HERE, 'sweep_summary.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, list(summ[0]))
        w.writeheader()
        w.writerows(summ)
    print('wrote sweep_results.csv and sweep_summary.csv')
    plot(summ)


def plot(summ):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        print('matplotlib not installed: plots skipped (pip install matplotlib)')
        return
    rq1 = [s for s in summ if s['study'] == 'RQ1']
    windows = sorted({s['window_s'] for s in rq1})
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for w in windows:
        pts = sorted((s['period_s'], s) for s in rq1 if s['window_s'] == w)
        ax[0].plot([p for p, _ in pts], [s['i_avg_ma'] for _, s in pts], 'o-', label='window %g s' % w)
        ax[1].plot([p for p, _ in pts], [s['mean_latency_s'] or float('nan') for _, s in pts],
                   'o-', label='window %g s' % w)
    ax[0].set(xlabel='Wake period (s)', ylabel='Average standby current (mA)',
              title='RQ1: current vs wake period', yscale='log')
    ax[1].set(xlabel='Wake period (s)', ylabel='Mean alert latency (s)',
              title='RQ1: alert latency vs wake period')
    for x in ax:
        x.grid(alpha=.3)
        x.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'fig_rq1_current_latency.png'), dpi=130)

    rq2 = sorted((s['cnr_db'], s) for s in summ if s['study'] == 'RQ2')
    fig, ax = plt.subplots(figsize=(6, 4.2))
    ax.plot([c for c, _ in rq2], [s['p_miss'] for _, s in rq2], 'o-')
    ax.set(xlabel='Channel CNR in 200 kHz (dB)', ylabel='Probability of missed alert',
           title='RQ2: missed alert vs signal quality\n(period 10 s, window 0.5 s)', ylim=(-0.05, 1.05))
    ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'fig_rq2_miss_vs_cnr.png'), dpi=130)
    print('wrote fig_rq1_current_latency.png and fig_rq2_miss_vs_cnr.png')


if __name__ == '__main__':
    main()
