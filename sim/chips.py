"""Digital models of the chips and modules (everything after the analog netlist in spice.py).

Numbers from datasheets are in scenarios/default.yaml with their source; anything a datasheet does not
give is marked ASSUMPTION there and can be changed.
"""
import numpy as np
from scipy import optimize, signal

from . import spice


def _sos1(kind, fc, fs):
    return signal.butter(1, fc, kind, fs=fs, output='sos')


# ------------------------------------------------------------------ MyoWare 2.0 (RAW output)
def myoware_raw(vd, vcm, fs, my, rng):
    """vd: differential voltage at the MyoWare inputs (V), vcm: their common-mode voltage relative to the
    MyoWare reference, both sampled at fs. Returns the RAW output voltage (V, centred at supply/2).
    RAW per the MyoWare 2.0 Advanced Guide: gain 200, active 1st-order high-pass 20.8 Hz (with offset
    removal, so electrode DC offset does not reach the gain), active 1st-order low-pass 498.4 Hz."""
    flags = {}
    n1 = int(fs)
    flags['offset_mV'] = 1e3 * float(np.mean(vd[:n1]))
    flags['input_cm_V'] = float(np.mean(vcm[n1:]))          # MyoWare inputs relative to its reference
    x = vd + vcm * 10 ** (-my['cmrr_db'] / 20)
    if my['noise_nV_rtHz'] > 0:    # input-referred white noise density; the filters shape it
        x = x + rng.normal(0, my['noise_nV_rtHz'] * 1e-9 * np.sqrt(fs / 2), len(x))
    sos = _sos1('high', my['hpf_hz'], fs)
    x = signal.sosfilt(sos, x, zi=signal.sosfilt_zi(sos) * x[0])[0]
    x = my['gain'] * x
    sos = _sos1('low', my['lpf_hz'], fs)
    x = signal.sosfilt(sos, x, zi=signal.sosfilt_zi(sos) * x[0])[0]
    v = my['supply_V'] / 2 + x
    lo, hi = my['output_swing_V'], my['supply_V'] - my['output_swing_V']
    flags['out_clipped_fraction'] = float(np.mean((v < lo) | (v > hi)))
    return np.clip(v, lo, hi), flags


# ------------------------------------------------------------------ STM32H723 ADC1 + firmware decimation
def stm32_adc_emg(v_raw, fs, ad, my, rng):
    """MyoWare RAW -> R1/C1 filter at the pin -> ADC1 at ad['rate_hz'] -> FIR low-pass and keep every
    k-th sample (firmware) -> stored at ad['store_hz']. Returns times, input-referred EMG (V), flags."""
    flags = {}
    tau = ad['rc_R_ohm'] * ad['rc_C_nF'] * 1e-9            # exact single-pole RC at the sim rate
    alpha = 1 - np.exp(-1 / (fs * tau))
    v = signal.lfilter([alpha], [1, alpha - 1], v_raw, zi=[v_raw[0] * (1 - alpha)])[0]
    q = int(round(fs / ad['rate_hz']))
    v = v[q - 1::q]
    v = v + rng.normal(0, ad['noise_uVrms'] * 1e-6, len(v))
    lsb = ad['vref_V'] / 2 ** ad['bits']
    flags['adc_clipped_fraction'] = float(np.mean((v < 0) | (v > ad['vref_V'] - lsb)))
    v = np.clip(np.round(v / lsb) * lsb, 0, ad['vref_V'] - lsb)
    k = int(round(ad['rate_hz'] / ad['store_hz']))
    h = signal.firwin(ad['fir_taps'], 0.4 * ad['store_hz'], fs=ad['rate_hz'])
    y = signal.lfilter(h, 1, v - v[0]) + v[0]
    y = y[k - 1::k]
    t = (np.arange(len(y)) * k + k - 1) * q / fs + (q - 1) / fs
    y_in = (y - my['supply_V'] / 2) / my['gain']               # back to volts at the electrodes
    return t, y_in, flags


def emg_chain(vd, vcm, fs, hw, rng, ideal=False):
    """Full EMG path. ideal=True: no noise, no common-mode error (the analysis' noise-free reference)."""
    my, ad = dict(hw['myoware']), dict(hw['adc'])
    if ideal:
        my.update(noise_nV_rtHz=0.0, cmrr_db=400.0)
        ad.update(noise_uVrms=0.0)
    raw, f1 = myoware_raw(vd, vcm, fs, my, rng)
    t, y, f2 = stm32_adc_emg(raw, fs, ad, my, rng)
    f1.update(f2)
    return t, y, f1


# ------------------------------------------------------------------ tinyGSR: TLA2022 reading + calibration
TLA_FSR = (0.512, 1.024, 2.048)


def tinygsr_dc(G, p, tg):
    """DC output (volts at the TLA2022 input) of the tinyGSR circuit for skin conductance(s) G (S), solved
    exactly (nodal analysis of the same circuit and resistor values as the ngspice netlist, no body)."""
    G = np.atleast_1d(np.asarray(G, float))
    vcc, out = tg['supply_V'], []
    for g in G:
        # unknowns: V(n3), V(n2), V(n5); conductances
        g1, g2, g3, g4, gp = 1 / p['R1'], 1 / p['R2'], 1 / p['R3'], 1 / p['R4'], 1 / p['Rpot']
        A = np.array([[g1 + g2 + g3 + g4, -g3, -g4],
                      [-g3, g3 + g, 0],
                      [-g4, 0, g4 + gp]])
        n3, n2, n5 = np.linalg.solve(A, [g2 * vcc, 0, 0])
        lo, hi = tg['opamp_swing_V'], vcc - tg['opamp_swing_V']
        oa, ob = np.clip(n5, lo, hi), np.clip(n2, lo, hi)
        # difference amplifier with ideal op-amp: V+ = ob R10/(R9+R10); oc = V+ (1 + R11/R8) - oa R11/R8
        vp = ob * p['R10'] / (p['R9'] + p['R10'])
        oc = np.clip(vp * (1 + p['R11'] / p['R8']) - oa * p['R11'] / p['R8'], lo, hi)
        out.append(oc * p['Radc'] / (p['R12'] + p['Radc']))
    return np.array(out)


def tla2022(v, tg, fsr, rng):
    """Quantise volts to TLA2022 codes (12-bit, +-FSR) and back to volts; returns volts, clipped mask."""
    lsb = fsr / 2048
    x = v + rng.normal(0, tg['adc_noise_uVrms'] * 1e-6, np.shape(v))
    code = np.round(x / lsb)
    clipped = (code > 2047) | (code < -2048)
    return np.clip(code, -2048, 2047) * lsb, clipped


def choose_fsr(v_start, tg):
    """Firmware auto-range at session start: the smallest FSR that keeps the reading below 80 % of it
    (skin conductance rises lower the reading, so the room that matters is at the top)."""
    if tg['fsr_V'] != 'auto':
        return float(tg['fsr_V'])
    for f in TLA_FSR:
        if v_start <= 0.8 * f:
            return f
    return TLA_FSR[-1]


def tinygsr_calibrate(p, tg, rng):
    """Bench calibration: clip each known resistor across the leads, average 2 s of readings at the FSR that
    fits it, then fit V = a / (1 + R3 G) - b (a, b, R3 unknown). Returns the fitted parameters."""
    Rk = np.array(tg['calibration_resistors_kohm'], float) * 1e3
    v_true = tinygsr_dc(1 / Rk, p, tg)
    v_meas = []
    for v in v_true:
        f = choose_fsr(v, dict(tg, fsr_V='auto'))
        vq, _ = tla2022(np.full(2 * tg['rate_sps'], v), tg, f, rng)
        v_meas.append(np.mean(vq))
    v_meas = np.array(v_meas)
    model = lambda q, g: q[0] / (1 + q[2] * g) - q[1]
    q0 = [tg['supply_V'], 2 * tg['baseline_V'], 200e3]
    res = optimize.least_squares(lambda q: model(q, 1 / Rk) - v_meas, q0, x_scale=[1, 0.1, 1e5])
    return dict(a=res.x[0], b=res.x[1], R3=res.x[2], resid_mV=1e3 * float(np.max(np.abs(res.fun))))


def tinygsr_to_conductance(v, cal):
    x = np.maximum(v + cal['b'], 1e-6)
    return np.maximum((cal['a'] / x - 1) / cal['R3'], 0)


def tinygsr(t_sim, v_sim, tg, rng, seed):
    """TLA2022 at rate_sps reading the tinyGSR output (already through R12/C3 in ngspice), converted to
    siemens with the bench calibration. Returns times, conductance (S), raw volts, flags."""
    rate = tg['rate_sps']
    t = np.arange(0, t_sim[-1], 1 / rate)
    v = np.interp(t, t_sim, v_sim)
    fsr = choose_fsr(float(np.median(v[(t > 1.0) & (t < 2.0)])), tg)
    vq, clipped = tla2022(v, tg, fsr, rng)
    p = spice.tinygsr_parts(tg, seed)
    cal = tinygsr_calibrate(p, tg, np.random.default_rng(seed + 31))
    g = tinygsr_to_conductance(vq, cal)
    flags = dict(fsr_V=fsr, min_V=float(np.min(v)), max_V=float(np.max(v)),
                 clipped=bool(np.any(clipped[t > 1.0]) or np.any(v[t > 1.0] <= tg['opamp_swing_V'] * 1.5)),
                 cal_resid_mV=cal['resid_mV'])
    return t, g, vq, flags


# ------------------------------------------------------------------ MAX30102 PPG
def max30102(i_pd, ambient, mx, rng):
    """Photodiode current (A) sampled at the chip rate -> ADC reading in amperes.
    Ambient light cancellation removes up to 200 uA of room light (datasheet); the residual is an ASSUMPTION."""
    amb_left = np.maximum(ambient - mx['alc_max_uA'] * 1e-6, 0)
    resid = np.minimum(ambient, mx['alc_max_uA'] * 1e-6) * 10 ** (-mx['ambient_rejection_db'] / 20) + amb_left
    x = i_pd + resid + rng.normal(0, mx['noise_nA'] * 1e-9, len(i_pd))
    fsr = mx['full_scale_nA'] * 1e-9
    lsb = fsr / 2 ** mx['adc_bits']
    y = np.clip(np.round(x / lsb) * lsb, 0, fsr)
    return y, dict(clipped=bool(np.any(x > fsr)))


# ------------------------------------------------------------------ accelerometer
def accelerometer(a_g, ac, rng):
    x = a_g + rng.normal(0, ac['noise_mg'] * 1e-3, len(a_g))
    lsb = ac['lsb_mg'] * 1e-3
    return np.clip(np.round(x / lsb) * lsb, -ac['range_g'], ac['range_g'])
