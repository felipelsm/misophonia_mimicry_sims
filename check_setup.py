#!/usr/bin/env python3
"""Check that everything the simulator needs is installed and working.

  python check_setup.py           # packages, ngspice, XSPICE filesource
  python check_setup.py --full    # also runs a short 15 s session end to end
"""
import importlib
import os
import shutil
import subprocess
import sys
import tempfile

OK, BAD = '  ok  ', '  FAIL'
HINT = ('On NixOS: run  direnv allow  (or  nix develop) in this folder so the flake shell provides them.\n'
        'Elsewhere: pip install -r requirements.txt and install ngspice (with XSPICE) from your package manager.')


def main():
    failed = False
    print(f'python {sys.version.split()[0]} at {sys.executable}')
    if sys.version_info < (3, 9):
        print(BAD, 'python 3.9 or newer is needed'); failed = True

    for mod in ('numpy', 'scipy', 'matplotlib', 'yaml'):
        try:
            m = importlib.import_module(mod)
            print(OK, f'{mod} {getattr(m, "__version__", "")}')
        except ImportError:
            print(BAD, f'{mod} is missing'); failed = True

    ng = shutil.which('ngspice')
    if not ng:
        print(BAD, 'ngspice not found on PATH'); failed = True
    else:
        v = subprocess.run([ng, '-v'], capture_output=True, text=True, timeout=30)
        line = next((l for l in (v.stdout + v.stderr).splitlines() if 'ngspice-' in l), '').strip('* ')
        print(OK, f'ngspice at {ng} ({line or "version unknown"})')
        failed |= not _filesource_test()

    if failed:
        print('\nSomething is missing.\n' + HINT)
        sys.exit(1)

    if '--full' in sys.argv:
        print('\nend-to-end run of the listen_haptic preset (45 s session) ...')
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from sim import config, pipeline
        cfg = config.load('listen_haptic', [])
        with tempfile.TemporaryDirectory() as d:
            m, _ = pipeline.run_session(cfg, d)
        n = sum(r['passed'] for r in m['checks'])
        print(OK if n == len(m['checks']) else BAD, f'{n}/{len(m["checks"])} checks passed in {m["runtime_s"]} s')
    print('\nAll set. Try:  python run.py --list   then   python run.py --preset listen_haptic')


def _filesource_test():
    """A 2-column XSPICE filesource must reproduce its input (the simulator relies on it)."""
    net = """filesource test
a1 %vd([p 0 q 0]) src
.model src filesource (file="in.txt" amploffset=[0 0] amplscale=[1 1] timeoffset=0 timescale=1 timerelative=false amplstep=false)
R1 p 0 1k
R2 q 0 1k
.control
set wr_singlescale
set wr_vecnames
tran 1m 10m
linearize v(p) v(q)
wrdata out.dat v(p) v(q)
.endc
.end
"""
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'in.txt'), 'w') as fh:
            for i in range(13):
                fh.write(f'{i * 1e-3:.6e} {i * 1e-3:.6e} {2e-5:.6e}\n')
        with open(os.path.join(d, 't.cir'), 'w') as fh:
            fh.write(net)
        r = subprocess.run(['ngspice', '-b', 't.cir'], cwd=d, capture_output=True, text=True, timeout=60)
        out = os.path.join(d, 'out.dat')
        if not os.path.exists(out):
            print(BAD, 'ngspice could not run an XSPICE filesource (is it built with --enable-xspice and '
                  'are the code models (analog.cm) loaded?). Last lines of its output:')
            print('\n'.join('        ' + l for l in (r.stdout + r.stderr).strip().splitlines()[-8:]))
            return False
        import numpy as np
        a = np.loadtxt(out, skiprows=1)
        ok = abs(a[-1, 1] - 0.01) < 1e-6 and np.allclose(a[:, 2], 2e-5, rtol=1e-3)
        print(OK if ok else BAD, 'XSPICE filesource with two columns' + ('' if ok else ' gives wrong values'))
        return ok


if __name__ == '__main__':
    main()
