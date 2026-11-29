"""Ground-truth physiological signals and the participant's behaviour.

Everything here is the *truth* that the device then tries to measure. Times are in seconds,
voltages in volts, conductances in siemens, sound pressure in pascals.
"""
import numpy as np
from scipy import signal



def band_noise(n, fs, lo, hi, rng, order=2):
    """Unit-RMS Gaussian noise band-limited to lo..hi Hz."""
    x = rng.standard_normal(n + 2000)
    hi = min(hi, 0.45 * fs)
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=fs, output='sos')
    y = signal.sosfilt(sos, x)[2000:]
    return y / (np.std(y) + 1e-30)


def trials(cfg):
    """The protocol's trials with every flag filled in (clip, audio, haptic, mimic, label)."""
    out = []
    for raw in cfg['protocol']['trials']:
        tr = dict(raw)
        if 'clip' not in tr:                      # older configs used 'type'
            tr['clip'] = tr.pop('type', 'chewing')
        tr.setdefault('audio', tr['clip'] != 'silence')
        tr.setdefault('haptic', False)
        tr.setdefault('mimic', False)
        tr['label'] = label(tr)
        out.append(tr)
    return out


def label(tr):
    parts = []
    if tr['audio'] and tr['clip'] != 'silence':
        parts.append(f"{tr['clip']} audio")
    if tr['mimic']:
        parts.append('mimic')
    if tr['haptic']:
        parts.append('haptic')
    if not parts:
        return 'rest' if tr['clip'] == 'silence' else f"{tr['clip']} (muted)"
    if not (tr['audio'] and tr['clip'] != 'silence'):
        parts.insert(0, 'no audio')
    return ' + '.join(parts)


def in_trials(t, trs, pred=None):
    m = np.zeros_like(t, dtype=bool)
    for tr in trs:
        if pred is None or pred(tr):
            m |= (t >= tr['start_s']) & (t < tr['start_s'] + tr['length_s'])
    return m


def trial_index(times, trs):
    """Index of the trial each time falls in (-1 if none)."""
    idx = np.full(len(times), -1)
    for i, tr in enumerate(trs):
        idx[(times >= tr['start_s']) & (times < tr['start_s'] + tr['length_s'])] = i
    return idx


# ---------------------------------------------------------------- bites in the clip
def bite_times(cfg, rng):
    """Bite times in the chewing clip, on the laptop's timeline (when each bite is *scheduled* to play).
    Used for muted trials too: the vibration / chewing cue follows the same rhythm."""
    a = cfg['audio']
    out = []
    for tr in trials(cfg):
        if tr['clip'] != 'chewing':
            continue
        t = tr['start_s'] + 0.3
        end = tr['start_s'] + tr['length_s'] - 0.2
        while t < end:
            out.append(t)
            ibi = (1 / a['bite_rate_hz']) * (1 + a['bite_jitter'] * rng.standard_normal())
            t += max(ibi, 0.35)
    return np.array(out)


def chew_times(cfg, rng, cue_times):
    """When the participant actually bites in mimic trials (follows the cue with some asynchrony/jitter)."""
    e, trs = cfg['emg'], trials(cfg)
    idx = trial_index(cue_times, trs)
    out = [c + e['mimic_asynchrony_ms'] / 1000 + rng.normal(0, e['mimic_jitter_ms'] / 1000)
           for c, i in zip(cue_times, idx) if i >= 0 and trs[i]['mimic']]
    return np.sort(np.array(out))


def motor_t50_s(h):
    """Time from the start of the drive to 50 % vibration amplitude (same model as vib_envelope)."""
    return h['rise_ms'] / 2300.0 * np.log(2)


# ---------------------------------------------------------------- haptics
def vib_envelope(t, onsets, h):
    """Motor vibration envelope (0..1) for pulses starting at `onsets` (true vibration onset)."""
    env = np.zeros_like(t)
    tr, tb, L = h['rise_ms'] / 2300.0, h['brake_ms'] / 2300.0, h['pulse_ms'] / 1000.0
    for t0 in onsets:
        i0, i1 = np.searchsorted(t, [t0, t0 + L + 6 * tb])
        tt = t[i0:i1] - t0
        up = 1 - np.exp(-np.minimum(tt, L) / tr)
        e = np.where(tt <= L, up, up * np.exp(-(tt - L) / tb))
        env[i0:i1] = np.maximum(env[i0:i1], e)
    return env


def vib_wave(t, onsets, h):
    """Vibration waveform (unit amplitude) phase-locked to each pulse onset, with a 2nd harmonic."""
    env = vib_envelope(t, onsets, h)
    ph = np.zeros_like(t)
    for t0 in onsets:   # phase restarts at each pulse
        i0 = np.searchsorted(t, t0)
        ph[i0:] = 2 * np.pi * h['lra_freq_hz'] * (t[i0:] - t0)
    return env, env * (np.sin(ph) + 0.2 * np.sin(2 * ph + 0.5))


def make_accel(cfg, rng, vib_onsets, chews):
    ac, h, T = cfg['hardware']['accel'], cfg['hardware']['haptic'], cfg['run']['duration_s']
    t = np.arange(int(T * ac['odr_hz'])) / ac['odr_hz']
    env, w = vib_wave(t, vib_onsets, h)
    a = h['vib_g'] * w
    for tb in chews:   # jaw motion when the participant chews (about 0.3 g per bite)
        a += 0.3 * np.exp(-((t - tb - 0.15) / 0.12) ** 2)
    return t, a, env


# ---------------------------------------------------------------- EMG
def _wavelet(fs, width_s=0.003):
    tt = np.arange(-3 * width_s, 3 * width_s, 1 / fs)
    w = -tt / width_s * np.exp(-0.5 * (tt / width_s) ** 2)   # biphasic motor-unit-like shape
    return w / np.max(np.abs(w))


def make_emg(cfg, rng, t, heard_bites, chews, vib_onsets):
    """Differential jaw EMG at the electrodes, split into labelled components (V).
    heard_bites: when chewing sounds reach the ear; chews: the participant's own bites."""
    e, h, fs = cfg['emg'], cfg['hardware']['haptic'], cfg['run']['sim_rate_hz']
    n = len(t)
    comp = {}
    comp['rest'] = band_noise(n, fs, 20, 450, rng) * e['rest_uVrms'] * 1e-6

    inv = np.zeros(n)
    if e['involuntary_uVrms'] > 0:
        base = band_noise(n, fs, 20, 450, rng)
        win = np.zeros(n)
        for tb in heard_bites:
            c = tb + e['involuntary_delay_ms'] / 1000
            win += np.exp(-0.5 * ((t - c) / 0.07) ** 2)
        inv = base * np.minimum(win, 1) * e['involuntary_uVrms'] * 1e-6
    comp['involuntary'] = inv

    chew = np.zeros(n)
    if len(chews):
        base = band_noise(n, fs, 20, 450, rng)
        win = np.zeros(n)
        for tb in chews:
            win += np.exp(-0.5 * ((t - tb - 0.05) / 0.09) ** 2)
        chew = base * np.minimum(win, 1) * e['chew_burst_uVrms'] * 1e-6 * 1.6
    comp['chewing'] = chew

    env, w = vib_wave(t, vib_onsets, h)
    reflex = np.zeros(n)
    if e['reflex_uV'] > 0 and len(vib_onsets):
        wl = _wavelet(fs)
        period = 1 / h['lra_freq_hz']
        for t0 in vib_onsets:
            k = 0
            while k * period < h['pulse_ms'] / 1000:
                tc = t0 + k * period
                amp = np.interp(tc, t, env)
                if amp > 0.3 and rng.random() < e['reflex_fire_prob']:
                    tf = tc + e['reflex_latency_ms'] / 1000 + rng.normal(0, 0.0015)
                    i = int(round(tf * fs)) - len(wl) // 2
                    if 0 <= i < n - len(wl):
                        reflex[i:i + len(wl)] += wl * e['reflex_uV'] * 1e-6 * amp * rng.uniform(0.6, 1.4)
                k += 1
    comp['reflex'] = reflex
    comp['artifact'] = w * e['motion_artifact_uV'] * 1e-6

    # slow electrode drift: random walk at 10 Hz, smoothed below 0.5 Hz
    t10 = np.arange(0, t[-1] + 1, 0.1)
    walk = np.cumsum(rng.standard_normal(len(t10))) / np.sqrt(600) * e['offset_drift_mV_per_min'] * 1e-3
    walk = signal.sosfiltfilt(signal.butter(2, 0.5, 'low', fs=10, output='sos'), walk)
    drift = np.interp(t, t10, walk)
    comp['offset'] = e['electrode_offset_mV'] * 1e-3 + drift
    comp['physiological'] = comp['rest'] + comp['involuntary'] + comp['chewing'] + comp['reflex']
    comp['total'] = comp['physiological'] + comp['artifact'] + comp['offset']
    comp['vib_env'] = env
    return comp


# ---------------------------------------------------------------- EDA
def scr_shape(tt, rise_s, half_rec_s):
    tr, td = rise_s / 2.0, half_rec_s / np.log(2)
    s = np.where(tt > 0, np.exp(-tt / td) - np.exp(-tt / tr), 0.0)
    peak = np.max(np.exp(-np.linspace(0, 10 * td, 4000) / td) - np.exp(-np.linspace(0, 10 * td, 4000) / tr))
    return s / peak


def make_eda(cfg, rng, t):
    """Total skin conductance (S) of the two finger sites in series, plus the true SCR list."""
    d = cfg['eda']
    G = np.full_like(t, d['scl_uS'] * 1e-6) + d['drift_uS_per_min'] * 1e-6 * t / 60
    events = []
    for tr in trials(cfg):
        heard = tr['audio'] and tr['clip'] != 'silence'
        if heard:
            amp = d['scr_amp_uS'].get(tr['clip'], 0.0)
            for act in ('haptic', 'mimic'):
                if tr[act]:
                    amp *= d['condition_factor'][act]
        else:
            amp = sum(d['scr_no_audio_uS'][act] for act in ('haptic', 'mimic') if tr[act])
        if amp > 0:
            events.append(dict(onset=tr['start_s'] + d['scr_latency_s'], amp=amp, kind=tr['label']))
    tns = 0.0
    while d['ns_scr_per_min'] > 0:
        tns += rng.exponential(60 / d['ns_scr_per_min'])
        if tns > t[-1] - 3:
            break
        events.append(dict(onset=tns, amp=d['ns_scr_amp_uS'] * rng.uniform(0.6, 1.6), kind='spontaneous'))
    for ev in events:
        G += ev['amp'] * 1e-6 * scr_shape(t - ev['onset'], d['scr_rise_s'], d['scr_half_recovery_s'])
    events.sort(key=lambda e: e['onset'])
    return G, events


# ---------------------------------------------------------------- PPG
def make_ppg(cfg, rng, t):
    p = cfg['ppg']
    beats, tb = [], rng.uniform(0, 0.5)
    while tb < t[-1]:
        beats.append(tb)
        tb += 60 / p['hr_bpm'] + rng.normal(0, p['hrv_ms'] / 1000)
    beats = np.array(beats)
    pulse = np.zeros_like(t)
    for b in beats:   # systolic peak + smaller diastolic wave
        pulse += np.exp(-0.5 * ((t - b - 0.12) / 0.06) ** 2) + 0.35 * np.exp(-0.5 * ((t - b - 0.38) / 0.08) ** 2)
    pulse = pulse / (np.max(pulse) + 1e-12)
    dc = p['dc_uA'] * 1e-6
    i_pd = dc * (1 + p['perfusion_index_pct'] / 100 * pulse)
    if p['motion_noise_pct'] > 0:
        i_pd += dc * p['perfusion_index_pct'] / 100 * p['motion_noise_pct'] / 100 * band_noise(len(t), 1 / (t[1] - t[0]), 0.3, 4, rng)
    amb = p['ambient_uA'] * 1e-6 * (1 + p['ambient_flicker_pct'] / 100 * np.sin(2 * np.pi * 120 * t))
    return i_pd, amb, beats + 0.12
