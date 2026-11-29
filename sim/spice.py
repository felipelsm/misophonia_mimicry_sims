"""Analog part of the circuit, simulated in ngspice.

What is in the netlist: the body (one node) with 60 Hz mains coupling, the jaw EMG electrodes and
their input protection / EMI filter, and the MAX30001 VCM body-bias path to the mastoid.
(Skin conductance is measured by the separate Grove GSR board, modelled in chips.grove_gsr.)

The MAX30001 inputs are high impedance (> 1 GOhm), so the netlist stops at its pins; what happens
inside the chip (gain, filters, ADC) is modelled in chips.py.
"""
import os
import shutil
import subprocess

import numpy as np

def ngspice_path():
    return shutil.which('ngspice')


def build_netlist(cfg, in_file):
    e, b, hw = cfg['electrodes'], cfg['body'], cfg['hardware']
    m = hw['max30001']
    T, fs = cfg['run']['duration_s'], cfg['run']['sim_rate_hz']
    ip = hw['input_protection']
    re1 = e['jaw_R_kohm'] * 1e3
    re2 = re1 * (1 + e['jaw_mismatch'])
    ce1 = e['jaw_C_nF'] * 1e-9
    ce2 = ce1 / (1 + e['jaw_mismatch'])
    return f"""* mimicry wearable analog front end (MAX30001G based)
* ---- body: one node, coupled to 120 V mains, capacitance to earth; device floats on its battery
Vmains mains earth DC 0 SIN(0 {b['mains_vrms'] * 1.41421:.4g} 60)
Cmains mains body {b['mains_coupling_pF']}p
Cbody body earth {b['body_to_earth_pF']}p
Ciso 0 earth {b['circuit_to_earth_pF']}p
Rleak earth 0 1e12

* ---- input from a file: jaw EMG (+ offsets, artifact) at the E+ site
ain %vd([sp body]) insrc
.model insrc filesource (file="{in_file}" amploffset=[0] amplscale=[1] timeoffset=0 timescale=1 timerelative=false amplstep=false)
Vsn body sn DC 0
Re1 sp e1 {re1:.6g}
Ce1 sp e1 {ce1:.6g}
Re2 sn e2 {re2:.6g}
Ce2 sn e2 {ce2:.6g}
* input protection + EMI filter
Rp1 e1 ecgp {ip['series_R_kohm']}k
Rp2 e2 ecgn {ip['series_R_kohm']}k
Cc1 ecgp 0 {ip['cm_pF']}p
Cc2 ecgn 0 {ip['cm_pF']}p
Cd ecgp ecgn {ip['diff_pF']}p
* MAX30001 ECG inputs: > 1 GOhm, a few pF
Rin1 ecgp vcm 1e9
Rin2 ecgn vcm 1e9
Cin1 ecgp 0 5p
Cin2 ecgn 0 5p

* ---- VCM body bias: 0.65 V buffer through >= 200 k to the mastoid electrode
Vvcm vcm 0 DC 0.65
Rvcm vcm erx {hw['vcm_bias_R_kohm']}k
Vimast erx er DC 0
Rer er body {e['mastoid_R_kohm']}k
Cer er body {e['mastoid_C_nF']}n

.options noacct
.control
set wr_singlescale
set wr_vecnames
tran {1 / fs:.12g} {T} 0 {0.5 / fs:.12g}
linearize v(ecgp) v(ecgn) i(vimast) v(body)
wrdata out.dat v(ecgp) v(ecgn) i(vimast) v(body)
.endc
.end
"""


def run(cfg, workdir, t, emg_total):
    """Run the analog simulation. Returns a dict of uniformly sampled node waveforms."""
    if not ngspice_path():
        raise RuntimeError('ngspice not found on PATH (see README: nix develop / direnv allow)')
    os.makedirs(workdir, exist_ok=True)
    dt = t[1] - t[0]
    tt = np.append(t, [t[-1] + dt, t[-1] + 1.0])          # pad past the end of the run
    cols = np.column_stack([tt, np.append(emg_total, [emg_total[-1]] * 2)])
    np.savetxt(os.path.join(workdir, 'inputs.txt'), cols, fmt='%.7e')
    net = build_netlist(cfg, 'inputs.txt')
    with open(os.path.join(workdir, 'circuit.cir'), 'w') as fh:
        fh.write(net)
    r = subprocess.run(['ngspice', '-b', 'circuit.cir'], cwd=workdir, capture_output=True, text=True)
    log = r.stdout + r.stderr
    with open(os.path.join(workdir, 'ngspice.log'), 'w') as fh:
        fh.write(log)
    out = os.path.join(workdir, 'out.dat')
    if r.returncode != 0 or not os.path.exists(out):
        raise RuntimeError('ngspice failed, see ' + os.path.join(workdir, 'ngspice.log'))
    with open(out) as fh:
        head = fh.readline().split()
    a = np.loadtxt(out, skiprows=1)
    d = {h: a[:, i] for i, h in enumerate(head)}
    if not cfg['run'].get('keep_spice_data', False):      # the waveform files are ~50 MB per run
        for f in (out, os.path.join(workdir, 'inputs.txt')):
            os.remove(f)
    return dict(t=d['time'], ecgp=d['v(ecgp)'], ecgn=d['v(ecgn)'], i_mastoid=d['i(vimast)'], body=d['v(body)'])
