"""Offline analysis (what the Python side does after a session) and scoring against the truth."""
import numpy as np
from scipy import signal, stats

from . import physio


def _match(det, truth, lo, hi):
    """Greedy one-to-one matching of detections to truth events with det - truth in [lo, hi]."""
    det, truth = np.sort(np.asarray(det)), np.sort(np.asarray(truth))
    used, pairs = np.zeros(len(det), bool), []
    for j, tt in enumerate(truth):
        c = np.where(~used & (det - tt >= lo) & (det - tt <= hi))[0]
        if len(c):
            i = c[np.argmin(np.abs(det[c] - tt))]
            used[i] = True
            pairs.append((i, j))
    tp = len(pairs)
    prec = tp / len(det) if len(det) else (1.0 if not len(truth) else 0.0)
    rec = tp / len(truth) if len(truth) else 1.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return dict(tp=tp, fp=len(det) - tp, fn=len(truth) - tp, precision=prec, recall=rec, f1=f1, pairs=pairs)


def _active(tr):
    return (tr['audio'] and tr['clip'] != 'silence') or tr['haptic'] or tr['mimic']


def _quiet_mask(t, cfg, vib_onsets, pad=0.3):
    m = np.ones_like(t, bool)
    for tr in physio.trials(cfg):
        if _active(tr):
            m &= ~((t > tr['start_s'] - pad) & (t < tr['start_s'] + tr['length_s'] + pad))
    for t0 in vib_onsets:
        m &= ~((t > t0 - 0.05) & (t < t0 + 0.2))
    m &= t > 2.0
    return m


# ------------------------------------------------------------------ EMG
def emg(t_out, y, ref_y, t_true, truth, cfg, vib_onsets_meas, art_refs, chews):
    a = cfg['analysis']
    fs = 1 / (t_out[1] - t_out[0])
    lo, hi = a['emg_band_hz']
    hi = min(hi, 0.49 * fs)
    sos = signal.butter(4, [lo, hi], 'bandpass', fs=fs, output='sos')
    raw = y.copy()
    yf = signal.sosfiltfilt(sos, y)
    if a['notch_60hz']:
        for f0 in (60, 120, 180, 240):
            if f0 < 0.49 * fs:
                b, aa = signal.iirnotch(f0, a['notch_q'], fs)
                yf = signal.filtfilt(b, aa, yf)
    # reference 1: the true EMG through the same chip model with no noise, no mains, no artifact,
    # no electrode network. device - reference = everything the hardware adds.
    rf = signal.sosfiltfilt(sos, ref_y)
    if a['notch_60hz']:
        for f0 in (60, 120, 180, 240):
            if f0 < 0.49 * fs:
                b, aa = signal.iirnotch(f0, a['notch_q'], fs)
                rf = signal.filtfilt(b, aa, rf)
    err = yf - rf
    # reference 2: the ideal band-limited truth (analysis.emg_band_hz), aligned with a sub-sample delay search.
    # device vs ideal = noise + filter distortion + aliasing.
    fs_t = 1 / (t_true[1] - t_true[0])
    hi_t = min(hi, 0.49 * fs)
    tr_fine = signal.sosfiltfilt(signal.butter(4, [lo, hi_t], 'bandpass', fs=fs_t, output='sos'), truth['physiological'])
    if a['notch_60hz']:                            # same notches, so the comparison is like for like
        for f0 in (60, 120, 180, 240):
            if f0 < 0.49 * fs:
                b, aa = signal.iirnotch(f0, a['notch_q'], fs_t)
                tr_fine = signal.filtfilt(b, aa, tr_fine)
    best, lag = -np.inf, 0.0
    for d in np.arange(0, 0.012, 0.0001):
        c = np.dot(yf[50:-50], np.interp(t_out - d, t_true, tr_fine)[50:-50])
        if c > best:
            best, lag = c, d
    tr_bl = np.interp(t_out - lag, t_true, tr_fine)
    yf_al = yf
    quiet = _quiet_mask(t_out, cfg, vib_onsets_meas)
    out = {}
    out['delay_ms'] = 1e3 * lag
    out['noise_uVrms'] = 1e6 * float(np.std(err[quiet])) if quiet.any() else float('nan')
    out['fidelity_snr_db'] = 10 * np.log10(np.var(tr_bl) / np.var(yf - tr_bl))
    hum_sig = raw - ref_y                     # what the hardware adds (mains, noise); EMG at 60 Hz excluded
    f, P = signal.welch(hum_sig - np.mean(hum_sig), fs, nperseg=int(4 * fs))
    k = np.argmin(np.abs(f - 60))
    out['hum_uVrms'] = 1e6 * float(np.sqrt(np.sum(P[k - 2:k + 3]) * (f[1] - f[0])))
    ft, Pt = signal.welch(truth['physiological'], fs_t, nperseg=int(fs_t))
    out['true_power_above_nyquist_pct'] = 100 * float(np.sum(Pt[ft > fs / 2]) / np.sum(Pt[ft > lo]))

    # motor artifact: remove it pulse by pulse. art_refs are the accelerometer's motor fundamental and
    # 2nd harmonic, each with a 90-degree shifted copy, already passed through the same chip model; here
    # they get the same digital filters, so they also carry the filters' ringing. Within a window from
    # 40 ms before the pulse until well after it has died away they can represent the artifact at any amplitude and phase,
    # so project them out. The same vectors are projected out of an equal window before the pulse, so
    # both lose the same degrees of freedom. (A reflex perfectly phase-locked to the vibration would be
    # removed too, which makes the reflex test conservative.)
    trs = physio.trials(cfg)
    R = []
    for r in art_refs:
        r = signal.sosfiltfilt(sos, r)
        if a['notch_60hz']:
            for f0 in (60, 120, 180, 240):
                if f0 < 0.49 * fs:
                    b, aa = signal.iirnotch(f0, a['notch_q'], fs)
                    r = signal.filtfilt(b, aa, r)
        R.append(r)
    pulse_s = cfg['hardware']['haptic']['pulse_ms'] / 1000
    tail_s = physio.motor_tail_s(cfg['hardware']['haptic'])
    pre, L = int(0.04 * fs), int(round((max(pulse_s + 0.14, tail_s + 0.06)) * fs))
    s0, s1 = pre - int(0.004 * fs), pre + int(round((pulse_s + 0.02) * fs))   # where a reflex can be
    clean = yf_al.copy()
    on, base, mm = [], [], np.zeros_like(t_out, bool)
    ti = physio.trial_index(np.asarray(vib_onsets_meas), trs)
    for t0, i in zip(vib_onsets_meas, ti):
        i1 = int(np.searchsorted(t_out, t0)) - pre
        i0 = i1 - L - int(0.03 * fs)
        if i0 < 0 or i1 + L > len(t_out):
            continue
        Q, _ = np.linalg.qr(np.column_stack([r[i1:i1 + L] for r in R]))
        y1, y0 = yf_al[i1:i1 + L], yf_al[i0:i0 + L]
        e1, e0 = y1 - Q @ (Q.T @ y1), y0 - Q @ (Q.T @ y0)
        clean[i1:i1 + L] = e1
        mm[i1 + s0:i1 + s1] = True
        if i >= 0 and trs[i]['mimic']:          # chewing bursts would swamp the reflex comparison
            continue
        on.append(np.sqrt(np.mean(e1[s0:s1] ** 2)))
        base.append(np.sqrt(np.mean(e0[s0:s1] ** 2)))
    out['artifact_removed_db'] = float('nan')
    if mm.any():
        before = np.std(yf_al[mm] - rf[mm])
        after = np.std(clean[mm] - rf[mm])
        out['artifact_removed_db'] = float(20 * np.log10(before / max(after, 1e-12)))
    if len(on) >= 5:
        tstat, p = stats.ttest_rel(on, base)
        out['reflex_increase_uV'] = 1e6 * float(np.mean(np.array(on) - np.array(base)))
        out['reflex_p'] = float(p)
        # also require a meaningful size: artifact removal is never perfect (about 20-30 dB here), and the
        # involuntary response to a chewing sound can overlap the pulse window
        out['reflex_detected'] = bool(p < 0.05 and tstat > 0 and
                                      out['reflex_increase_uV'] >= cfg['analysis']['reflex_min_increase_uV'])
        out['reflex_present'] = bool(cfg['emg']['reflex_uV'] > 0)

    # involuntary activity: 250 ms RMS windows inside the trial vs quiet baseline outside it, on the
    # artifact-removed EMG. Mimic trials are left out (the participant's own chewing swamps it). Any
    # window that touches a motor pulse (onset to motor_blank_ms later) is also skipped, so neither the
    # motor nor the vibration reflex can fake a response.
    blank = cfg['analysis']['motor_blank_ms'] / 1000

    def windows(spans):
        vals = []
        for s0, s1 in spans:
            t0 = s0
            while t0 + 0.25 <= s1:
                hit = any(v - 0.005 < t0 + 0.25 and t0 < v + blank for v in vib_onsets_meas)
                m = (t_out >= t0) & (t_out < t0 + 0.25)
                if m.any() and not hit:
                    vals.append(np.sqrt(np.mean(clean[m] ** 2)))
                t0 += 0.25
        return np.array(vals)
    test = [(tr['start_s'] + 0.5, tr['start_s'] + tr['length_s']) for tr in trs if not tr['mimic']]
    edges = sorted([(tr['start_s'] - 0.5, tr['start_s'] + tr['length_s'] + 1.0) for tr in trs])
    base, cur = [], 3.0
    for e0, e1 in edges:
        if e0 > cur:
            base.append((cur, e0))
        cur = max(cur, e1)
    base.append((cur, t_out[-1] - 0.5))
    tw, bw = windows(test), windows(base)
    if len(tw) > 3 and len(bw) > 3:
        tstat, p = stats.ttest_ind(tw, bw, equal_var=False)
        out['trial_rms_uV'] = 1e6 * float(np.mean(tw))
        out['baseline_rms_uV'] = 1e6 * float(np.mean(bw))
        out['involuntary_diff_uV'] = 1e6 * float(np.mean(tw) - np.mean(bw))
        out['involuntary_p'] = float(p)
        out['involuntary_detected'] = bool(p < 0.05 and tstat > 0)
        out['involuntary_present'] = bool(cfg['emg']['involuntary_uVrms'] > 0 and any(
            tr['clip'] == 'chewing' and tr['audio'] and not tr['mimic'] for tr in trs))

    # the participant's own chewing bursts (mimic trials)
    if len(chews):
        in_mimic = physio.in_trials(t_out, trs, lambda tr: tr['mimic'])
        env = np.sqrt(signal.sosfiltfilt(signal.butter(2, 8, 'low', fs=fs, output='sos'), yf_al ** 2).clip(0))
        thr = max(np.median(env) + 6 * np.median(np.abs(env - np.median(env))), 0.25 * np.percentile(env, 99))
        on_idx, last = [], -10**9
        for i in np.where((env[1:] > thr) & (env[:-1] <= thr) & in_mimic[1:])[0]:
            if i - last > int(0.3 * fs):           # crossings closer than 0.3 s belong to the same burst
                on_idx.append(i)
            last = i
        mt = _match(t_out[np.array(on_idx, int)], chews, -0.15, 0.25)
        out['chew_bursts_true'] = len(chews)
        out['chew_burst_f1'] = mt['f1']
    return out, dict(t=t_out, filtered=yf_al, truth=tr_bl, clean=clean, raw=raw)


# ------------------------------------------------------------------ EDA
def eda(t_b, g_meas, t_true, G_true, events, cfg):
    """Skin conductance from the tinyGSR reading (already converted to siemens) vs the truth, and SCR scoring."""
    a = cfg['analysis']
    gt = np.interp(t_b, t_true, G_true)
    ok = t_b > 3
    out = {}
    out['error_pct'] = 100 * float(np.median(np.abs(g_meas[ok] / gt[ok] - 1)))
    fs0 = 1 / (t_b[1] - t_b[0])
    g1 = signal.sosfiltfilt(signal.butter(2, 1.0, 'low', fs=fs0, output='sos'), g_meas)
    out['noise_uS'] = 1e6 * float(np.std((g1 - gt)[ok] - np.median((g1 - gt)[ok])))
    fs = 1 / (t_b[1] - t_b[0])
    gs = 1e6 * g1
    # trough-to-peak SCR scoring (skip the start-up transient): every peak with enough prominence,
    # onset = lowest point in the 5 s before it (or since the previous peak)
    t_skip = 3.0
    i0 = int(np.searchsorted(t_b, t_skip))
    pk, _ = signal.find_peaks(gs[i0:], prominence=a['scr_min_uS'] * 0.2, distance=int(1.0 * fs))   # size is checked below
    pk = pk + i0
    dg = np.gradient(gs) * fs                      # slope, µS/s
    onsets, amps, prev = [], [], i0
    for p in pk:
        lo = max(prev, p - int(5 * fs))
        prev = p
        if p - lo < 2:
            continue
        s_max = lo + int(np.argmax(dg[lo:p]))      # steepest point of the rise
        j = s_max                                  # walk back until the slope has fallen to 10 %
        while j > lo and dg[j - 1] > 0.1 * dg[s_max]:
            j -= 1
        if gs[p] - gs[j] >= a['scr_min_uS'] and j < p:
            onsets.append(t_b[j])
            amps.append(gs[p] - gs[j])
    onsets, amps = np.array(onsets), np.array(amps)
    # score stimulus-locked SCRs (what the experiment compares) and spontaneous ones separately;
    # a false detection is one that matches no true SCR of either kind
    # true SCRs that start while an earlier one is still rising cannot be told apart by trough-to-peak
    # scoring (or by eye), so merge them into one event first
    gap = 2 * cfg['eda']['scr_rise_s'] + 0.5
    merged = []
    for e in sorted(events, key=lambda e: e['onset']):
        if merged and e['onset'] - merged[-1]['_last'] < gap:
            mg = merged[-1]
            if e['amp'] > mg['_big']:                 # the visible rise starts with the biggest member
                mg['onset'], mg['_big'] = e['onset'], e['amp']
            mg['amp'] += e['amp']
            mg['_last'] = e['onset']
            if e['kind'] != 'spontaneous':
                mg['kind'] = e['kind']
        else:
            merged.append(dict(e, _first=e['onset'], _last=e['onset'], _big=e['amp']))
    ok_ev = [e for e in merged if e['amp'] >= a['scr_min_uS'] and e['onset'] > t_skip]
    stim = [e for e in ok_ev if e['kind'] != 'spontaneous']
    spon = [e for e in ok_ev if e['kind'] == 'spontaneous']
    # a true SCR (or a merged group) is found if a detection lies within 1.5 s of any of its onsets;
    # a detection is false if it lies near no true SCR at all
    near = lambda o, e: e['_first'] - 1.5 <= o <= e['_last'] + 1.5
    hit = lambda e: any(near(o, e) for o in onsets)
    n_false = int(sum(not any(near(o, e) for e in ok_ev) for o in onsets))
    mt = _match(onsets, [e['onset'] for e in stim], -1.5, 1.5)
    out.update(scr_true=len(stim), scr_found=len(onsets), scr_hits=int(sum(hit(e) for e in stim)), scr_false=n_false,
               scr_hit_rate=float(np.mean([hit(e) for e in stim])) if stim else 1.0,
               scr_spont_true=len(spon), scr_spont_hits=int(sum(hit(e) for e in spon)))
    errs = [abs(amps[i] - stim[j]['amp']) / stim[j]['amp'] for i, j in mt['pairs']]
    out['scr_amp_error_pct'] = 100 * float(np.median(errs)) if errs else float('nan')
    # stimulus-locked SCR per trial (what the experiment compares between conditions)
    per = []
    for tr in physio.trials(cfg):
        m = (t_b >= tr['start_s'] + 1) & (t_b < tr['start_s'] + 6)
        b0 = np.interp(tr['start_s'] + 1, t_b, gs)
        tr_m = (t_true >= tr['start_s'] + 1) & (t_true < tr['start_s'] + 6)
        per.append(dict(type=tr['label'], measured_uS=float(np.max(gs[m]) - b0),
                        true_uS=float(1e6 * (np.max(G_true[tr_m]) - np.interp(tr['start_s'] + 1, t_true, G_true)))))
    out['per_trial'] = per
    out['scr_trial_error_uS'] = max((abs(p['measured_uS'] - p['true_uS']) for p in per), default=0.0)
    return out, dict(t=t_b, g_meas=g_meas, g_smooth=g1, g_true=gt, scr_onsets=onsets)


# ------------------------------------------------------------------ PPG
def ppg(t, y, beats_true):
    fs = 1 / (t[1] - t[0])
    x = signal.sosfiltfilt(signal.butter(2, [0.5, 5], 'bandpass', fs=fs, output='sos'), y)
    # the spectrum's strongest peak in 40-200 bpm gives the beat period; use it to space the peak search
    f, P = signal.welch(x, fs, nperseg=min(len(x), int(16 * fs)))
    band = (f > 0.67) & (f < 3.3)
    f_hr = f[band][np.argmax(P[band])]
    pk, _ = signal.find_peaks(x, distance=max(1, int(0.6 / f_hr * fs)), prominence=0.3 * np.std(x))
    tp = t[pk]
    lag = np.median([tp[np.argmin(np.abs(tp - b))] - b for b in beats_true]) if len(tp) else 0
    mt = _match(tp - lag, beats_true, -0.1, 0.1)
    hr_m = 60 / np.median(np.diff(tp)) if len(tp) > 2 else 60 * f_hr
    if abs(hr_m - 60 * f_hr) > 0.15 * 60 * f_hr:      # peaks unreliable (motion): fall back to the spectrum
        hr_m = 60 * f_hr
    hr_t = 60 / np.median(np.diff(beats_true))
    return dict(beats_f1=mt['f1'], hr_measured_bpm=float(hr_m), hr_true_bpm=float(hr_t),
                hr_error_bpm=float(abs(hr_m - hr_t))), dict(t=t, filtered=x, peaks=tp)


# ------------------------------------------------------------------ haptic timing
def timing(sched, cfg, accel_t, accel_y):
    """Did each vibration land on its sound? Uses the truth (when the sound really reached the ear,
    when the motor really hit 50 %) and also finds each pulse in the accelerometer like the device would."""
    out = dict(pulses_commanded=int(len(sched['cmds'])))
    fs = 1 / (accel_t[1] - accel_t[0])
    # 30 Hz high-pass: keeps the ERM's vibration from early in its spin-up, removes jaw motion (< 10 Hz)
    hp = signal.sosfilt(signal.butter(2, 30, 'high', fs=fs, output='sos'), accel_y)
    env = signal.sosfilt(signal.butter(1, 60, 'low', fs=fs, output='sos'), np.abs(hp))
    thr = 0.15 * cfg['hardware']['haptic']['vib_g']
    meas_on = []
    for tc in sched['cmds']:
        m = np.where((accel_t >= tc) & (accel_t < tc + 0.15) & (env > thr))[0]
        meas_on.append(accel_t[m[0]] if len(m) else np.nan)
    meas_on = np.array(meas_on)
    out['_motor_onsets_measured'] = meas_on
    out['pulses_seen_by_accel'] = int(np.sum(~np.isnan(meas_on)))
    out['motor_t50_ms'] = 1e3 * physio.motor_t50_s(cfg['hardware']['haptic'])
    err = []
    for k, b in enumerate(sched['cmd_bite']):
        if b >= 0 and sched['audible'][b]:
            err.append(sched['vib50'][k] - sched['ear'][b])
    err = np.array(err)
    out['_timing_error'] = err
    if len(err):
        out['timing_pulses'] = int(len(err))
        out['error_median_ms'] = 1e3 * float(np.median(err))
        out['error_p90_ms'] = 1e3 * float(np.percentile(np.abs(err), 90))
        out['error_sd_ms'] = 1e3 * float(np.std(err))
    return out
