"""Analog part of the circuit, simulated in ngspice.

Everything that touches the body is in ONE netlist, because the sensors interact through the body:
  - the body (one node) with 60 Hz mains coupling; the device floats on its battery;
  - the jaw EMG electrodes (MID, END) and the MyoWare 2.0 inputs, and its REF electrode on the mastoid,
    held at the MyoWare's reference voltage (hardware.myoware.ref_V, an ASSUMPTION: see default.yaml);
  - the ProtoCentral tinyGSR analog circuit, copied from its published schematic (pc_tinyGSR.sch):
    VCC/2 divider (R1, R2 4.7k, C1), skin from node N2 to the board's ground through R3 = 200k,
    baseline pot R6 (200k trimmer, wiper to ground) under R4 = 200k, LMV324 buffers on both,
    a gain-2 difference amplifier (R8, R9 100k; R10, R11 200k) and the R12 = 1M / C3 = 100 nF filter
    into the TLA2022 (AIN0; AIN1 is grounded). One palm electrode is on the board's ground.
    With hardware.tinygsr.isolated = true the board's ground is a separate island (ISO1540 I2C isolator
    + isolated DC-DC), coupled to the main ground only through the isolation capacitance.
The op-amps are ideal apart from a rail-to-rail output limit. What happens after the MyoWare inputs
and after the TLA2022 input is modelled in chips.py.
"""
import os
import shutil
import subprocess

import numpy as np


def ngspice_path():
    return shutil.which('ngspice')


def tinygsr_parts(tg, rng_seed):
    """Resistor values on this particular tinyGSR board (nominal x a random 1 % style tolerance, fixed per
    seed) and the pot setting that gives the chosen baseline voltage. Shared with the calibration in chips.py."""
    r = np.random.default_rng(rng_seed + 7919)
    tol = tg['tolerance_pct'] / 100
    nom = dict(R1=4.7e3, R2=4.7e3, R3=200e3, R4=200e3, R8=100e3, R9=100e3, R10=200e3, R11=200e3, R12=1e6)
    p = {k: v * (1 + tol * r.uniform(-1, 1)) for k, v in nom.items()}
    vh = tg['supply_V'] * p['R1'] / (p['R1'] + p['R2'])              # unloaded VCC/2
    vb = tg['baseline_V']
    p['Rpot'] = p['R4'] * vb / (vh - vb)                                # wiper-to-ground part of the 200k pot
    if not 0 < p['Rpot'] <= 200e3:
        raise ValueError(f"hardware.tinygsr.baseline_V = {vb} V cannot be set with the 200k pot "
                         f"(possible: 0 to {vh * 200e3 / (200e3 + p['R4']):.3f} V)")
    p['Radc'] = tg['adc_input_impedance_Mohm'] * 1e6
    return p


def build_netlist(cfg, in_file):
    e, b, hw = cfg['electrodes'], cfg['body'], cfg['hardware']
    my, tg = hw['myoware'], hw['tinygsr']
    T, fs = cfg['run']['duration_s'], cfg['run']['sim_rate_hz']
    re1 = e['jaw_R_kohm'] * 1e3
    re2 = re1 * (1 + e['jaw_mismatch'])
    ce1 = e['jaw_C_nF'] * 1e-9
    ce2 = ce1 / (1 + e['jaw_mismatch'])
    zin = my['input_impedance_Gohm'] * 1e9
    p = tinygsr_parts(tg, cfg['run']['seed'])
    vcc, vlo, vhi = tg['supply_V'], tg['opamp_swing_V'], tg['supply_V'] - tg['opamp_swing_V']
    clamp = lambda x: f'max(min({x}, {vhi:.6g}), {vlo:.6g})'
    if my['ref_connected']:
        ref_lines = f"Rer erx body {e['mastoid_R_kohm']}k\nCer erx body {e['mastoid_C_nF']}n\n"
    else:
        ref_lines = "* REF electrode not attached: the body is referenced only by the tinyGSR's grounded palm electrode\nRer erx body 1e12\n"
    if tg['isolated']:
        gnd_gsr = f"* tinyGSR on its own island: isolated DC-DC + ISO1540, {tg['iso_capacitance_pF']} pF across the barrier\n" \
                  f"Cisob gg 0 {tg['iso_capacitance_pF']}p\nRisob gg 0 1e12\n"
    else:
        gnd_gsr = "* tinyGSR ground = main ground (as ordered, no isolator)\nVggsh gg 0 DC 0\n"
    return f"""* mimicry wearable: body, MyoWare 2.0 EMG inputs, ProtoCentral tinyGSR
* ---- body: one node, coupled to 120 V mains, capacitance to earth; device floats on its battery
Vmains mains earth DC 0 SIN(0 {b['mains_vrms'] * 1.41421:.4g} 60)
Cmains mains body {b['mains_coupling_pF']}p
Cbody body earth {b['body_to_earth_pF']}p
Ciso 0 earth {b['circuit_to_earth_pF']}p
Rleak earth 0 1e12

* ---- inputs from a file: col 1 = jaw EMG (+ offsets, artifact) at the MID site; col 2 = skin conductance in uS
ain %vd([sp body gus 0]) insrc
.model insrc filesource (file="{in_file}" amploffset=[0 0] amplscale=[1 1] timeoffset=0 timescale=1 timerelative=false amplstep=false)
Rgus gus 0 1e6
Vsn body sn DC 0

* ---- MyoWare 2.0: MID / END electrodes (R || C each) straight into the instrumentation amplifier
Re1 sp inp {re1:.6g}
Ce1 sp inp {ce1:.6g}
Re2 sn inn {re2:.6g}
Ce2 sn inn {ce2:.6g}
Rin1 inp vref {zin:.6g}
Rin2 inn vref {zin:.6g}
Cin1 inp 0 {my['input_capacitance_pF']}p
Cin2 inn 0 {my['input_capacitance_pF']}p
* REF electrode on the mastoid, held at the MyoWare reference voltage (or left off: open snap)
Vref vref 0 DC {my['ref_V']}
Vimast vref erx DC 0
{ref_lines}
* ---- ProtoCentral tinyGSR (pc_tinyGSR.sch)
{gnd_gsr}Vgsr vcc gg DC {vcc}
R2 vcc n3 {p['R2']:.6g}
R1 n3 gg {p['R1']:.6g}
C1 n3 gg 100n
R3 n3 n2 {p['R3']:.6g}
R4 n3 n5 {p['R4']:.6g}
Rpot n5 gg {p['Rpot']:.6g}
* LMV324: buffers A (baseline) and B (skin node), difference amplifier C (gain 2)
Boa oa gg V = {clamp('V(n5,gg)')}
Bob ob gg V = {clamp('V(n2,gg)')}
R8 oa n4 {p['R8']:.6g}
R11 n4 oc {p['R11']:.6g}
R9 ob n8 {p['R9']:.6g}
R10 n8 gg {p['R10']:.6g}
Boc oc gg V = {clamp('2e4*(V(n8,gg)-V(n4,gg))')}
R12 oc sig {p['R12']:.6g}
C3 sig gg 100n
Radc sig gg {p['Radc']:.6g}
* two palm electrode sites in series (each half of the skin resistance), N2 -> body -> board ground
Bs1 n2 body I = V(n2,body) * 2e-6 * V(gus)
Cs1 n2 body {e['palm_C_nF']}n
Bs2 body gg I = V(body,gg) * 2e-6 * V(gus)
Cs2 body gg {e['palm_C_nF']}n

.options noacct
.control
set wr_singlescale
set wr_vecnames
tran {1 / fs:.12g} {T} 0 {0.5 / fs:.12g}
linearize v(inp) v(inn) v(vref) v(body) v(n2) v(gg) v(sig) i(vimast)
let vd = v(inp) - v(inn)
let vcm = (v(inp) + v(inn)) / 2 - v(vref)
let vgsr = v(sig) - v(gg)
let vs1 = v(n2) - v(body)
let vs2 = v(body) - v(gg)
wrdata out.dat vd vcm vgsr vs1 vs2 i(vimast) v(body)
.endc
.end
"""


def run(cfg, workdir, t, emg_total, g_siemens):
    """Run the analog simulation. emg_total (V) and g_siemens (S) are on the time grid t.
    Returns a dict of uniformly sampled waveforms."""
    if not ngspice_path():
        raise RuntimeError('ngspice not found on PATH (see README: nix develop / direnv allow)')
    os.makedirs(workdir, exist_ok=True)
    dt = t[1] - t[0]
    tt = np.append(t, [t[-1] + dt, t[-1] + 1.0])          # pad past the end of the run
    pad = lambda x: np.append(x, [x[-1]] * 2)
    cols = np.column_stack([tt, pad(emg_total), pad(1e6 * g_siemens)])
    np.savetxt(os.path.join(workdir, 'inputs.txt'), cols, fmt='%.9e')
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
    if not cfg['run'].get('keep_spice_data', False):      # the waveform files are large
        for f in (out, os.path.join(workdir, 'inputs.txt')):
            os.remove(f)
    return dict(t=d['time'], vd=d['vd'], vcm=d['vcm'], vgsr=d['vgsr'], vs1=d['vs1'], vs2=d['vs2'],
                i_ref=d['i(vimast)'], body=d['v(body)'])
