#!/usr/bin/env python3
"""Run one simulated session and write a report.

Examples
  python run.py                                  # default scenario (chewing audio + haptic)
  python run.py --preset listen
  python run.py --preset dry_skin --set eda.scl_uS=1 --set hardware.grove_gsr.output_noise_mVrms=3
  python run.py --list                           # show presets
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim import config, pipeline, report  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--preset', help='name in scenarios/presets or a path to a YAML file')
    ap.add_argument('--set', action='append', default=[], metavar='KEY=VALUE',
                    help='override any setting, e.g. emg.reflex_uV=25 (repeatable)')
    ap.add_argument('--out', help='output folder (default runs/<preset>_<time>)')
    ap.add_argument('--list', action='store_true', help='list presets and exit')
    args = ap.parse_args()
    if args.list:
        print('\n'.join(config.list_presets()))
        return
    cfg = config.load(args.preset, args.set)
    name = os.path.splitext(os.path.basename(args.preset))[0] if args.preset else 'default'
    out = args.out or os.path.join('runs', f"{name}_{time.strftime('%Y%m%d-%H%M%S')}")
    os.makedirs(out, exist_ok=True)
    warns = config.range_warnings(cfg)
    for w in warns:
        print('warning:', w)
    print(f'running {name} -> {out}')
    m = run_one(cfg, out, name, warns)
    print()
    for r in m['checks']:
        print(f"  {'PASS' if r['passed'] else 'FAIL'}  {r['check']}: {r['value']}  (target {r['target']})")
    print(f"\nreport: {os.path.join(out, 'report.md')}   dashboard: {os.path.join(out, 'dashboard.png')}")


def run_one(cfg, out, name, warns=(), log=print):
    """Simulate one session and write config_used.json, metrics.json, dashboard.png and report.md."""
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'config_used.json'), 'w') as fh:
        json.dump(cfg, fh, indent=1)
    m, tr = pipeline.run_session(cfg, out, log=log)
    report.dashboard(m, tr, cfg, os.path.join(out, 'dashboard.png'), name)
    report.markdown(m, cfg, list(warns), os.path.join(out, 'report.md'), name)
    return m


if __name__ == '__main__':
    main()
