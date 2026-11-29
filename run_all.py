#!/usr/bin/env python3
"""Run every condition preset and the standard sweeps, then bundle the results.

  python run_all.py            # everything (about 10-20 min, depending on your CPU)
  python run_all.py --quick    # fewer sweep values and repeats (about 3-5 min)

Writes runs/all_<time>/ with one folder per preset, one per sweep, a summary.md that compares the
conditions, and results_for_claude.zip (summaries, dashboards and sweep plots, no raw data) to send back.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sim import config  # noqa: E402

PRESETS = [
    ('rest', 'no audio, no haptics, no chewing: noise floor and 60 Hz pickup'),
    ('listen', 'only listen to the chewing audio'),
    ('listen_mimic', 'listen and chew along (mimic)'),
    ('listen_haptic', 'listen with a vibration on every bite'),
    ('listen_mimic_haptic', 'listen, chew along and vibration'),
    ('mimic_only', 'no audio, chew to the rhythm'),
    ('haptic_only', 'no audio, vibration on the rhythm'),
    ('lra_motor', 'listen + haptic with a 170 Hz LRA instead of the ERM disc (comparison)'),
    ('noisy_conditions', 'listen + haptic, hardware worst case (whatever fails is the weak spot)'),
    ('with_ref_electrode', 'listen + haptic with the MyoWare REF electrode also attached (expected to fail EDA)'),
    ('eda_isolated', 'listen + haptic, REF attached and the tinyGSR behind an ISO1540 (needs that part)'),
    ('dry_skin', 'listen + haptic, low skin conductance'),
    ('sweaty_skin', 'listen + haptic, high skin conductance'),
]

SWEEPS = [  # (name, args, quick args)
    ('involuntary', ['emg.involuntary_uVrms', '0', '1', '2', '4', '8', '--preset', 'listen', '--repeats', '5',
                     '--metric', 'emg.involuntary_detected', '--metric', 'emg.involuntary_diff_uV'],
     ['emg.involuntary_uVrms', '0', '2', '8', '--preset', 'listen', '--repeats', '2',
      '--metric', 'emg.involuntary_detected', '--metric', 'emg.involuntary_diff_uV']),
    ('reflex', ['emg.reflex_uV', '0', '1', '2', '4', '8', '15', '--preset', 'haptic_only', '--repeats', '5',
                '--metric', 'emg.reflex_detected', '--metric', 'emg.reflex_increase_uV',
                '--metric', 'emg.involuntary_detected'],
     ['emg.reflex_uV', '0', '4', '15', '--preset', 'haptic_only', '--repeats', '2',
      '--metric', 'emg.reflex_detected', '--metric', 'emg.reflex_increase_uV']),
    ('electrode_mismatch', ['electrodes.jaw_mismatch', '0', '0.5', '1', '2', '--preset', 'rest', '--repeats', '3',
                            '--metric', 'emg.hum_uVrms', '--metric', 'emg.noise_uVrms'],
     ['electrodes.jaw_mismatch', '0', '1', '2', '--preset', 'rest', '--repeats', '1',
      '--metric', 'emg.hum_uVrms', '--metric', 'emg.noise_uVrms']),
    # standalone vs "what if the laptop played the sound": how a jittery laptop audio delay hurts timing
    ('laptop_audio_jitter', ['trigger.audio_latency_sd_ms', '0', '2', '5', '10', '20', '--preset', 'listen_haptic',
                             '--set', 'trigger.source=laptop', '--repeats', '5',
                             '--metric', 'timing.error_median_ms', '--metric', 'timing.error_p90_ms'],
     ['trigger.audio_latency_sd_ms', '0', '5', '20', '--preset', 'listen_haptic', '--set', 'trigger.source=laptop',
      '--repeats', '2', '--metric', 'timing.error_median_ms', '--metric', 'timing.error_p90_ms']),
]


def _preset_job(args):
    name, out = args
    import run  # noqa: E402  (imported in the worker)
    cfg = config.load(name, [])
    m = run.run_one(cfg, out, name, config.range_warnings(cfg), log=lambda *a: None)
    return name, m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--quick', action='store_true', help='fewer sweep values and repeats')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2), help='parallel runs')
    ap.add_argument('--out', help='output folder (default runs/all_<time>)')
    args = ap.parse_args()
    root = args.out or os.path.join(HERE, 'runs', f"all_{time.strftime('%Y%m%d-%H%M%S')}")
    os.makedirs(root, exist_ok=True)
    t0 = time.time()

    print(f'1/2  {len(PRESETS)} condition presets on {args.jobs} processes -> {root}')
    results = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as ex:
        jobs = [(n, os.path.join(root, 'presets', n)) for n, _ in PRESETS]
        for name, m in ex.map(_preset_job, jobs):
            results[name] = m
            n_ok = sum(r['passed'] for r in m['checks'])
            print(f"     {name:22s} {n_ok}/{len(m['checks'])} checks passed")

    print('2/2  sweeps')
    for name, full, quick in SWEEPS:
        a = quick if args.quick else full
        out = os.path.join(root, 'sweeps', name)
        print(f'     {name}: python sweep.py ' + ' '.join(a))
        r = subprocess.run([sys.executable, os.path.join(HERE, 'sweep.py')] + a + ['--out', out, '--jobs', str(args.jobs)],
                           cwd=HERE, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout[-2000:], r.stderr[-2000:])

    summary = os.path.join(root, 'summary.md')
    write_summary(results, root, summary, args.quick, time.time() - t0)
    zpath = os.path.join(root, 'results_for_claude.zip')
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ('spice', 'sessions')]
            for f in files:
                if f.endswith(('.md', '.json', '.png', '.csv')):
                    p = os.path.join(dirpath, f)
                    z.write(p, os.path.relpath(p, root))
    print(f'\ndone in {(time.time() - t0) / 60:.1f} min')
    print(f'summary: {summary}')
    print(f'send this file: {zpath}')


def _f(x, nd=2):
    return '–' if x is None or (isinstance(x, float) and x != x) else (f'{x:.{nd}f}' if isinstance(x, float) else str(x))


def write_summary(results, root, path, quick, secs):
    L = [f"# Mimicry simulator: all conditions", '',
         f"{time.strftime('%Y-%m-%d %H:%M')}, {'quick' if quick else 'full'} run, {secs / 60:.1f} min. "
         'Each condition: 8 s quiet baseline, 20 s trial, 17 s recovery (seed 1).', '',
         '## Checks per condition', '', '| Condition | What it is | Passed | Failed checks |', '|---|---|---|---|']
    for name, desc in PRESETS:
        m = results.get(name)
        if not m:
            continue
        fails = '; '.join(f"{r['check'].strip()} = {r['value']}" for r in m['checks'] if not r['passed']) or '–'
        L.append(f"| {name} | {desc} | {sum(r['passed'] for r in m['checks'])}/{len(m['checks'])} | {fails} |")
    L += ['', '## Key numbers per condition', '',
          '| Condition | EMG trial − baseline (µV) | p | reflex increase (µV) | p | chewing bursts F1 | '
          'SCR measured / true (µS) | vibration − sound median / 90 % (ms) | HR error (bpm) | noise (µV) | hum (µV) |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    for name, _ in PRESETS:
        m = results.get(name)
        if not m:
            continue
        e, d, t, p = m['emg'], m['eda'], m['timing'], m['ppg']
        scr = ', '.join(f"{x['measured_uS']:.3f} / {x['true_uS']:.3f}" for x in d['per_trial'])
        L.append(f"| {name} | {_f(e.get('involuntary_diff_uV'))} | {_f(e.get('involuntary_p'), 4)} | "
                 f"{_f(e.get('reflex_increase_uV'))} | {_f(e.get('reflex_p'), 4)} | {_f(e.get('chew_burst_f1'))} | {scr} | "
                 f"{_f(t.get('error_median_ms'), 1)} / {_f(t.get('error_p90_ms'), 1)} | {_f(p['hr_error_bpm'])} | "
                 f"{_f(e['noise_uVrms'])} | {_f(e['hum_uVrms'])} |")
    L += ['', '## Sweeps', '']
    for name, _, _ in SWEEPS:
        f = os.path.join(root, 'sweeps', name, 'sweep.csv')
        if not os.path.exists(f):
            L += [f'**{name}**: no results', '']
            continue
        with open(f) as fh:
            rows = list(csv.DictReader(fh))
        cols = [c for c in rows[0] if c not in ('value', 'seed', 'all_checks_passed')]
        L += [f'**{name}** (`sweeps/{name}/sweep.png`)', '', '| value | ' + ' | '.join(cols) + ' |',
              '|---' * (len(cols) + 1) + '|']
        for v in dict.fromkeys(r['value'] for r in rows):
            sub = [r for r in rows if r['value'] == v]
            cells = []
            for c in cols:
                vals = [r[c] for r in sub if r[c] not in ('', 'None')]
                if vals and vals[0] in ('True', 'False'):
                    cells.append(f"{100 * sum(x == 'True' for x in vals) / len(vals):.0f} % of runs")
                elif vals:
                    xs = [float(x) for x in vals]
                    cells.append(f"{sum(xs) / len(xs):.3g}")
                else:
                    cells.append('–')
            L.append(f'| {v} | ' + ' | '.join(cells) + ' |')
        L.append('')
    L += ['Per-condition details: `presets/<name>/report.md` and `dashboard.png`.']
    with open(path, 'w') as fh:
        fh.write('\n'.join(L))


if __name__ == '__main__':
    main()
