"""Digital models of the chips and modules.

Where the datasheet does not specify something (for example the MAX30001's internal decimation
filter), the assumption is marked in scenarios/default.yaml and can be changed there.
"""
import numpy as np
from scipy import signal


def _quantize(x, lsb, full_scale):
    clipped = np.abs(x) > full_scale
    y = np.clip(np.round(x / lsb) * lsb, -full_scale, full_scale)
    return y, clipped


# ------------------------------------------------------------------ MAX30001: ECG channel (used for EMG)
def max30001_ecg(v_in, fs, m, rng):
    """v_in: differential voltage at ECGP-ECGN (V) sampled at fs. Returns input-referred samples (V)."""
    flags = {}
    n1 = int(fs)
    dc = float(np.mean(v_in[:n1]))
    flags['offset_mV'] = 1e3 * dc
    flags['offset_out_of_range'] = abs(dc) * 1e3 > m['ecg_offset_range_mV']
    # analog high-pass set by the external CHPF capacitor (removes electrode offset)
    sos = signal.butter(1, m['ecg_analog_hpf_hz'], 'high', fs=fs, output='sos')
    zi = signal.sosfilt_zi(sos) * v_in[0]
    x = signal.sosfilt(sos, v_in, zi=zi)[0]
    # AC dynamic range
    lim = m['ecg_ac_range_mVpp'] / 2 * 1e-3
    flags['ac_clipped_fraction'] = float(np.mean(np.abs(x) > lim))
    x = np.clip(x, -lim, lim)
    # 2-pole 600 Hz anti-alias filter
    x = signal.sosfilt(signal.butter(2, 600, 'low', fs=fs, output='sos'), x)
    # decimation to the output rate
    rate = m['ecg_rate_sps']
    q = int(round(fs / rate))
    if m['decimation'] == 'sinc3':
        h = np.ones(q) / q
        x = np.convolve(np.convolve(np.convolve(x, h), h), h)[: len(v_in)]
    elif m['decimation'] == 'ideal':
        x = signal.sosfiltfilt(signal.cheby2(8, 80, 0.45 * rate, 'low', fs=fs, output='sos'), x)
    y = x[q - 1::q]
    # digital filters
    if str(m['ecg_dlpf_hz']) != 'bypass':
        y = signal.sosfilt(signal.butter(2, float(m['ecg_dlpf_hz']), 'low', fs=rate, output='sos'), y)
    if str(m['ecg_dhpf_hz']) != 'bypass':
        sos = signal.butter(1, float(m['ecg_dhpf_hz']), 'high', fs=rate, output='sos')
        y = signal.sosfilt(sos, y)
    y = y + rng.normal(0, m['ecg_noise_uVrms'] * 1e-6, len(y))
    fsr = m['ecg_vref_V'] / m['ecg_gain']
    y, clip = _quantize(y, 2 * fsr / 2 ** 18, fsr)
    flags['adc_clipped_fraction'] = float(np.mean(clip))
    t = (np.arange(len(y)) * q + q - 1) / fs
    return t, y, flags


# ------------------------------------------------------------------ Grove GSR (EDA) -> STM32 ADC
def grove_gsr(t_true, G, gc, rng):
    """Seeed Grove GSR board read by the STM32 ADC.
    The board's exact schematic is not published; it is modelled by the transfer function behind Seeed's
    own conversion formula, R = 20k (1 + 2x) / (1 - 2x), i.e. output x = (1/2)(R - R0)/(R + R0) as a
    fraction of the supply (x = 0.5 with nothing connected). R is the skin resistance between the two
    finger electrodes. The board and the ADC share the 3.3 V supply, so the reading is ratiometric."""
    rate = gc['rate_hz']
    t = np.arange(0, t_true[-1], 1 / rate)
    g = np.interp(t, t_true, G)
    r0 = gc['r0_kohm'] * 1e3
    x = 0.5 * (1 - r0 * g) / (1 + r0 * g)
    v = x * gc['supply_V'] + rng.normal(0, gc['output_noise_mVrms'] * 1e-3, len(t))
    lsb = gc['supply_V'] / 2 ** gc['adc_bits']
    v_q = np.clip(np.round(v / lsb) * lsb, 0, gc['supply_V'] - lsb)
    flags = dict(min_V=float(np.min(v)), max_V=float(np.max(v)),
                 clipped=bool(np.any(v <= 0) or np.any(v >= gc['supply_V'] - lsb)))
    return t, v_q / gc['supply_V'], flags


def grove_to_conductance(x, gc):
    """Invert the Grove transfer function with the R0 you found when calibrating with known resistors."""
    r0 = gc['r0_kohm'] * 1e3 * (1 + gc['calibration_error_pct'] / 100)
    x = np.clip(x, 1e-6, 0.5 - 1e-6)
    return (1 - 2 * x) / (r0 * (1 + 2 * x))


# ------------------------------------------------------------------ MAX30101 PPG (SparkFun board)
def max30101(i_pd, ambient, mx, rng):
    """Photodiode current (A) sampled at the chip rate -> ADC reading in amperes.
    Ambient light cancellation removes up to 200 uA of room light (the residual is an ASSUMPTION)."""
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
