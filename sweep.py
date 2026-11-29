#!/usr/bin/env python3
"""Sweep one setting over several values, repeat each with different random seeds, and plot how the
detection rates and errors change. Use it to find where a signal stops being detected.

Examples
  python sweep.py emg.reflex_uV 0 2 5 10 15 25 --repeats 4
  python sweep.py eda.scl_uS 0.5 1 2 5 10 20 --preset dry_skin
  python sweep.py electrodes.jaw_mismatch 0 0.5 1 2 --metric emg.hum_uVrms --metric emg.noise_uVrms
  python sweep.py trigger.audio_latency_sd_ms 0 2 5 10 20 --metric timing.error_p90_ms

Writes <out>/sweep.csv and <out>/sweep.png.
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim import config, pipeline  # noqa: E402

DEFAULT_METRICS = [
    'emg.involuntary_detected', 'emg.involuntary_diff_uV', 'emg.reflex_detected', 'emg.noise_uVrms', 'emg.hum_uVrms',
    'eda.error_pct', 'eda.scr_hit_rate', 'eda.scr_trial_error_uS',
    'timing.error_median_ms', 'timing.error_p90_ms', 'ppg.hr_error_bpm',
]


def _get(m, path):
    cur = m
    for k in path.split('.'):
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def _one(job):
    preset, sets, param, value, seed, outdir = job
    cfg = config.load(preset, list(sets) + [f'{param}={value}', f'run.seed={seed}'])
    os.makedirs(outdir, exist_ok=True)
    m, _ = pipeline.run_session(cfg, outdir, log=lambda *a: None)
    m['all_checks_passed'] = all(r['passed'] for r in m['checks'])
    return value, seed, m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('param', help='setting to vary, e.g. emg.reflex_uV')
    ap.add_argument('values', nargs='+', help='values to try')
    ap.add_argument('--repeats', type=int, default=3, help='random seeds per value (default 3)')
    ap.add_argument('--preset', help='start from this preset')
    ap.add_argument('--set', action='append', default=[], metavar='KEY=VALUE', help='other fixed overrides')
    ap.add_argument('--metric', action='append', help='metric to plot (repeatable); default: a standard set')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2), help='parallel runs')
    ap.add_argument('--out', help='output folder (default runs/sweep_<param>_<time>)')
    args = ap.parse_args()

    values = [yaml.safe_load(v) for v in args.values]
    metrics = args.metric or DEFAULT_METRICS
    out = args.out or os.path.join('runs', f"sweep_{args.param.replace('.', '-')}_{time.strftime('%Y%m%d-%H%M%S')}")
    os.makedirs(out, exist_ok=True)
    jobs = [(args.preset, tuple(args.set), args.param, v, 1000 + r, os.path.join(out, 'sessions', f'{v}_{r}'))
            for v in values for r in range(args.repeats)]
    print(f'{len(jobs)} runs ({len(values)} values x {args.repeats} seeds) on {args.jobs} processes -> {out}')
    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=args.jobs) as ex:
        for i, (v, seed, m) in enumerate(ex.map(_one, jobs), 1):
            row = {'value': v, 'seed': seed, 'all_checks_passed': m['all_checks_passed']}
            row.update({k: _get(m, k) for k in metrics})
            rows.append(row)
            print(f'  [{i}/{len(jobs)}] {args.param}={v} seed={seed}  ' +
                  '  '.join(f"{k.split('.')[-1]}={_fmt(row[k])}" for k in metrics[:4]))
    with open(os.path.join(out, 'sweep.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    _plot(rows, values, metrics, args, os.path.join(out, 'sweep.png'))
    print(f'done in {time.time() - t0:.0f} s: {os.path.join(out, "sweep.csv")}, {os.path.join(out, "sweep.png")}')


def _fmt(x):
    return f'{x:.3g}' if isinstance(x, float) else str(x)


def _plot(rows, values, metrics, args, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    metrics = [k for k in metrics if any(r[k] is not None for r in rows)]    # skip metrics this protocol lacks
    if not metrics:
        return
    numeric_x = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values)
    xs = values if numeric_x else list(range(len(values)))
    n = len(metrics)
    cols = 2 if n > 1 else 1
    fig, axs = plt.subplots((n + cols - 1) // cols, cols, figsize=(5.2 * cols, 2.6 * ((n + cols - 1) // cols)),
                            squeeze=False)
    for ax, k in zip(axs.flat, metrics):
        per = [[r[k] for r in rows if r['value'] == v and r[k] is not None] for v in values]
        is_bool = any(isinstance(x, bool) for p in per for x in p)
        if is_bool:
            y = [100 * np.mean(p) if p else np.nan for p in per]
            ax.plot(xs, y, 'o-', color='#2a78d6')
            ax.set_ylim(-5, 105)
            ax.set_ylabel('% of runs')
            ax.set_title(f'{k} (rate)', fontsize=9, loc='left')
        else:
            mu = [np.mean(p) if p else np.nan for p in per]
            sd = [np.std(p) if p else np.nan for p in per]
            ax.errorbar(xs, mu, yerr=sd, fmt='o-', color='#2a78d6', capsize=3)
            for x, p in zip(xs, per):
                ax.plot([x] * len(p), p, '.', color='#8a8983', ms=3)
            ax.set_title(f'{k} (mean ± sd)', fontsize=9, loc='left')
        if not numeric_x:
            ax.set_xticks(xs, [str(v) for v in values])
        ax.set_xlabel(args.param)
        ax.grid(alpha=0.3)
    for ax in list(axs.flat)[n:]:
        ax.axis('off')
    fig.suptitle(f"Sweep of {args.param}  ({args.repeats} seeds per value{', preset ' + args.preset if args.preset else ''})",
                 x=0.02, ha='left')
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


if __name__ == '__main__':
    main()
