"""One complete simulated session: truth -> analog circuit (ngspice) -> chips -> firmware -> analysis."""
import json
import os
import time

import numpy as np
from scipy import signal

from . import analysis, chips, firmware, physio, spice


def run_session(cfg, outdir, log=print):
    t_start = time.time()
    rng = np.random.default_rng(cfg['run']['seed'])
    hw = cfg['hardware']
    T, fs = cfg['run']['duration_s'], cfg['run']['sim_rate_hz']
    trs = physio.trials(cfg)

    # 1. the clip's bite list and the motor triggers (STM32 timer, no microphone)
    bites = physio.bite_times(cfg, rng)
    sched = firmware.run(cfg, rng, bites)
    chews = physio.chew_times(cfg, rng, np.where(np.isnan(sched['ear']), bites, sched['ear']))
    log(f"  {' | '.join(tr['label'] for tr in trs)}: {len(bites)} bites in the clip, "
        f"{len(sched['cmds'])} motor pulses, {len(chews)} participant bites")

    # 2. truth signals
    t = np.arange(int(T * fs)) / fs
    heard = sched['ear'][sched['audible'] & ~np.isnan(sched['ear'])]
    emg = physio.make_emg(cfg, rng, t, heard, chews, sched['vib_onsets'])
    acc_t, acc_true, _ = physio.make_accel(cfg, rng, sched['vib_onsets'], chews)
    acc = chips.accelerometer(acc_true, hw['accel'], rng)
    t_slow = np.arange(0, T + 0.01, 0.01)
    G, scr_events = physio.make_eda(cfg, rng, t_slow)

    # 3. analog circuit in ngspice (EMG electrodes, MyoWare inputs and REF, tinyGSR, body, mains)
    log('  ngspice: simulating the body, electrodes, MyoWare inputs and the tinyGSR circuit ...')
    an = spice.run(cfg, os.path.join(outdir, 'spice'), t, emg['total'], np.interp(t, t_slow, G))
    n = min(len(t), len(an['t']))
    t_an = an['t'][:n]

    # 4. chips
    t_emg, emg_y, emg_flags = chips.emg_chain(an['vd'][:n], an['vcm'][:n], fs, hw, rng)
    zero = np.zeros(n)
    _, emg_ref, _ = chips.emg_chain(emg['physiological'][:n], zero, fs, hw, np.random.default_rng(0), ideal=True)
    # artifact references for the analysis: the accelerometer's motor vibration (whole, and its 2nd harmonic
    # on its own), each with a 90-degree shifted copy, passed through the same, known EMG chain
    art_refs = []
    fs_a = hw['accel']['odr_hz']; hf = hw['haptic']['vib_freq_hz']
    for lo_k, hi_k in ((0.3, None), (1.6, 2.4)):
        if hi_k is None:
            x = signal.sosfiltfilt(signal.butter(2, lo_k * hf, 'high', fs=fs_a, output='sos'), acc)
        else:
            hi_f = min(hi_k * hf, 0.45 * fs_a)
            if lo_k * hf >= hi_f:
                continue
            x = signal.sosfiltfilt(signal.butter(2, [lo_k * hf, hi_f], 'bandpass', fs=fs_a, output='sos'), acc)
        for xx in (x, np.imag(signal.hilbert(x))):
            # band-limited (polyphase) resampling to the simulation grid: linear interpolation would add
            # images that the real artifact does not have and limit how well it can be removed
            up = signal.resample_poly(xx, int(fs), int(fs_a))
            xr = np.interp(t[:n], np.arange(len(up)) / fs, up)
            art_refs.append(chips.emg_chain(1e-4 * xr, zero, fs, hw, np.random.default_rng(0), ideal=True)[1])
    t_gsr, g_gsr, v_gsr, gsr_flags = chips.tinygsr(t_an, an['vgsr'][:n], hw['tinygsr'], rng, cfg['run']['seed'])
    rate = hw['max30102']['rate_sps']
    t_ppg = np.arange(int(T * rate)) / rate
    i_pd, amb, beats = physio.make_ppg(cfg, rng, t_ppg)
    ppg_y, ppg_flags = chips.max30102(i_pd, amb, hw['max30102'], rng)

    # 5. analysis
    m = {'config': {'conditions': [tr['label'] for tr in trs], 'duration_s': T}}
    m['timing'] = analysis.timing(sched, cfg, acc_t, acc)
    vib_meas = m['timing'].pop('_motor_onsets_measured')
    vib_meas = vib_meas[~np.isnan(vib_meas)]
    m['emg'], emg_tr = analysis.emg(t_emg, emg_y, emg_ref, t, emg, cfg, vib_meas, art_refs, chews)
    m['emg'].update({k: v for k, v in emg_flags.items()})
    m['eda'], eda_tr = analysis.eda(t_gsr, g_gsr, t_slow, G, scr_events, cfg)
    m['eda'].update(gsr_min_V=gsr_flags['min_V'], gsr_max_V=gsr_flags['max_V'], gsr_clipped=gsr_flags['clipped'],
                    gsr_fsr_V=gsr_flags['fsr_V'], gsr_calibration_resid_mV=gsr_flags['cal_resid_mV'])
    m['ppg'], ppg_tr = analysis.ppg(t_ppg, ppg_y, beats)
    m['ppg']['adc_clipped'] = ppg_flags['clipped']
    half = int(1.0 * fs)
    g_an = np.interp(t_an, t_slow, G)[half:]
    i_site1 = an['vs1'][half:n] * 2 * g_an          # current through each palm electrode site (A)
    i_site2 = an['vs2'][half:n] * 2 * g_an
    i_ref = an['i_ref'][half:n]
    m['safety'] = dict(ref_current_uA_dc=1e6 * float(abs(np.mean(i_ref))),
                       ref_current_uA_rms_ac=1e6 * float(np.std(i_ref)),
                       eda_current_uA_dc=1e6 * float(max(abs(np.mean(i_site1)), abs(np.mean(i_site2)))),
                       max_electrode_current_uA_dc=1e6 * float(max(abs(np.mean(i_ref)), abs(np.mean(i_site1)),
                                                                   abs(np.mean(i_site2)))))
    tim_err = m['timing'].pop('_timing_error', np.array([]))
    m['checks'] = checks(m, cfg)
    m['runtime_s'] = round(time.time() - t_start, 1)

    traces = dict(emg=emg_tr, emg_truth=emg, t_sim=t, eda=eda_tr, t_slow=t_slow, G=G, scr_events=scr_events,
                  ppg=ppg_tr, beats=beats, sched=sched, chews=chews, trials=trs,
                  acc_t=acc_t, acc=acc, vib_meas=vib_meas, tim_err=tim_err, gsr=(t_gsr, v_gsr))
    with open(os.path.join(outdir, 'metrics.json'), 'w') as fh:
        json.dump(_clean(m), fh, indent=1)
    return m, traces


def checks(m, cfg):
    tg, rows = cfg['targets'], []
    add = lambda name, val, target, ok: rows.append(dict(check=name, value=val, target=target, passed=bool(ok)))
    e, d, b, p, s = m['emg'], m['eda'], m['timing'], m['ppg'], m['safety']
    add('EMG noise floor (µV rms)', round(e['noise_uVrms'], 2), f"≤ {tg['emg_noise_uVrms']}", e['noise_uVrms'] <= tg['emg_noise_uVrms'])
    add('EMG 60 Hz hum before the notch (µV rms)', round(e['hum_uVrms'], 2), f"≤ {tg['emg_hum_uVrms']}", e['hum_uVrms'] <= tg['emg_hum_uVrms'])
    if not cfg['hardware']['myoware']['ref_connected']:
        add('  MyoWare inputs vs its reference, no REF electrode (V)', round(e['input_cm_V'], 2), '(info: bench test)', True)
    add('EMG never clipped (MyoWare output, ADC) (%)', round(100 * max(e['out_clipped_fraction'], e['adc_clipped_fraction']), 3),
        '0 %', max(e['out_clipped_fraction'], e['adc_clipped_fraction']) == 0)
    if 'involuntary_detected' in e:
        add('Jaw activity in trial > baseline = expected', f"{e['involuntary_detected']} (p = {e['involuntary_p']:.3g})",
            str(e['involuntary_present']), e['involuntary_detected'] == e['involuntary_present'])
    if 'reflex_detected' in e:
        add('Vibration reflex detected = present', f"{e['reflex_detected']} (+{e['reflex_increase_uV']:.2f} µV, p = {e['reflex_p']:.3g})",
            str(e['reflex_present']), e['reflex_detected'] == e['reflex_present'])
    if 'chew_burst_f1' in e:
        add('Participant chewing bursts found (F1)', round(e['chew_burst_f1'], 2), '≥ 0.9', e['chew_burst_f1'] >= 0.9)
    add('Skin conductance error, tinyGSR (%)', round(d['error_pct'], 2), f"≤ {tg['eda_error_pct']}", d['error_pct'] <= tg['eda_error_pct'])
    add('tinyGSR reading inside the TLA2022 range (V)', f"{d['gsr_min_V']:.3f}-{d['gsr_max_V']:.3f}",
        f"0.015-{d['gsr_fsr_V']:.3f}", not d['gsr_clipped'])
    if d['scr_true']:
        add('Stimulus SCRs found', f"{d['scr_hits']}/{d['scr_true']}, {d['scr_false']} false", f"≥ {tg['scr_hit_rate']:.0%}, 0 false",
            d['scr_hit_rate'] >= tg['scr_hit_rate'] and d['scr_false'] == 0)
    if d.get('scr_spont_true'):
        add('  spontaneous SCRs found', f"{d['scr_spont_hits']}/{d['scr_spont_true']}", '(info only)', True)
    if d['per_trial']:
        add('SCR size per trial, worst error (µS)', round(d['scr_trial_error_uS'], 4), f"≤ {tg['scr_trial_error_uS']}",
            d['scr_trial_error_uS'] <= tg['scr_trial_error_uS'])
    if b['pulses_commanded']:
        add('Every motor pulse seen by the accelerometer', f"{b['pulses_seen_by_accel']}/{b['pulses_commanded']}", 'all',
            b['pulses_seen_by_accel'] == b['pulses_commanded'])
    if 'error_median_ms' in b:
        add('50 % vibration vs sound at the ear, median (ms)', round(b['error_median_ms'], 1), f"|x| ≤ {tg['timing_median_ms']}",
            abs(b['error_median_ms']) <= tg['timing_median_ms'])
        add('  90 % of pulses within (ms)', round(b['error_p90_ms'], 1), f"≤ {tg['timing_p90_ms']}",
            b['error_p90_ms'] <= tg['timing_p90_ms'])
    add('Heart rate error (bpm)', round(p['hr_error_bpm'], 2), f"≤ {tg['hr_error_bpm']}", p['hr_error_bpm'] <= tg['hr_error_bpm'])
    add('DC current through the EMG REF electrode (µA)', round(s['ref_current_uA_dc'], 3), f"< {tg['ref_current_uA']}",
        s['ref_current_uA_dc'] < tg['ref_current_uA'])
    add('Largest DC current through any electrode (µA)', round(s['max_electrode_current_uA_dc'], 3),
        f"< {tg['patient_current_uA']}", s['max_electrode_current_uA_dc'] < tg['patient_current_uA'])
    return rows


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items() if not k.startswith('_')}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o
