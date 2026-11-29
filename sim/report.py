"""Dashboard figure and markdown report for one session."""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from . import physio

C1, C2, C3, C4, MUTED, INK = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#8a8983', '#1f1f1e'
plt.rcParams.update({'font.size': 8.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e6e4de', 'grid.linewidth': 0.6,
                     'legend.frameon': False, 'axes.titlesize': 9.5, 'axes.titlelocation': 'left'})


def _shade(ax, cfg, text=False):
    for tr in physio.trials(cfg):
        heard = tr['audio'] and tr['clip'] != 'silence'
        col = '#f9e3e3' if heard else ('#e3ebf7' if (tr['haptic'] or tr['mimic']) else '#f0f0f0')
        ax.axvspan(tr['start_s'], tr['start_s'] + tr['length_s'], color=col, lw=0, zorder=0)
        if text:
            ax.text(tr['start_s'] + 0.3, 0.97, tr['label'], transform=ax.get_xaxis_transform(), va='top',
                    fontsize=7.5, color='#6b6a66')


def dashboard(m, tr, cfg, path, title='default'):
    fig = plt.figure(figsize=(13, 11))
    gs = fig.add_gridspec(4, 2, hspace=0.55, wspace=0.22, top=0.93)

    # EMG zoom around a pulse or a bite
    ax = fig.add_subplot(gs[0, 0])
    e = tr['emg']
    if len(tr['vib_meas']):
        tz = tr['vib_meas'][len(tr['vib_meas']) // 2]
    elif len(tr['chews']):
        tz = tr['chews'][len(tr['chews']) // 2]
    else:
        tz = tr['trials'][0]['start_s'] + tr['trials'][0]['length_s'] / 2 if tr['trials'] else 10
    mz = (e['t'] > tz - 0.3) & (e['t'] < tz + 0.5)
    ax.plot(e['t'][mz], 1e6 * e['truth'][mz], color=INK, lw=1, label=f"true EMG ({cfg['analysis']['emg_band_hz'][0]}–{cfg['analysis']['emg_band_hz'][1]} Hz)")
    ax.plot(e['t'][mz], 1e6 * e['filtered'][mz], color=C1, lw=1, alpha=0.85, label='MyoWare → STM32 ADC (2 kHz), filtered')
    if len(tr['vib_meas']):
        ax.plot(e['t'][mz], 1e6 * e['clean'][mz], color=C2, lw=1, alpha=0.85, label='after artifact removal')
        ax.axvline(tz, color=MUTED, ls=(0, (3, 2)), lw=0.8)
    ax.set_ylabel('µV'); ax.set_xlabel('time (s)')
    ax.set_title('Jaw EMG, zoom (dashed: motor onset)'); ax.legend(fontsize=7, loc='upper left')

    # EMG RMS over the session
    ax = fig.add_subplot(gs[0, 1])
    fs = 1 / (e['t'][1] - e['t'][0]); w = int(0.25 * fs)
    rms = np.sqrt(np.convolve(e['clean'] ** 2, np.ones(w) / w, 'same'))
    rmt = np.sqrt(np.convolve(e['truth'] ** 2, np.ones(w) / w, 'same'))
    ax.plot(e['t'], 1e6 * rmt, color=INK, lw=1, label='truth')
    ax.plot(e['t'], 1e6 * rms, color=C1, lw=1, label='measured (artifact removed)')
    for v in tr['vib_meas']:
        ax.axvline(v, color=C2, lw=0.5, alpha=0.5)
    ax.set_ylabel('EMG RMS, 250 ms (µV)'); ax.set_xlabel('time (s)')
    _shade(ax, cfg, text=True)
    ax.set_title('EMG level over the session (shaded: trial; orange lines: motor pulses)'); ax.legend(fontsize=7, loc='upper right')

    # EDA
    ax = fig.add_subplot(gs[1, :]); _shade(ax, cfg, text=True)
    d = tr['eda']
    k = d['t'] > 3; ks = tr['t_slow'] > 3
    ax.plot(d['t'][k], 1e6 * d['g_meas'][k], color=C1, lw=0.4, alpha=0.35, label=f"tinyGSR reading ({cfg['hardware']['tinygsr']['rate_sps']} sps)")
    ax.plot(tr['t_slow'][ks], 1e6 * tr['G'][ks], color=INK, lw=1.4, label='true skin conductance')
    ax.plot(d['t'][k], 1e6 * d['g_smooth'][k], color=C1, lw=1.1, ls=(0, (4, 2)), label='tinyGSR, 1 Hz low-pass')
    for ev in tr['scr_events']:
        ax.axvline(ev['onset'], color=MUTED, lw=0.6, ls=(0, (3, 2)))
    for o in d['scr_onsets']:
        ax.plot(o, np.interp(o, d['t'], 1e6 * d['g_smooth']), '^', color=C3, ms=7)
    ax.set_xlim(0, cfg['run']['duration_s'])
    lo_, hi_ = np.percentile(1e6 * d['g_smooth'][k], [0.5, 99.5]); pad = 0.15 * (hi_ - lo_ + 1e-3)
    ax.set_ylim(lo_ - pad, hi_ + 2.2 * pad)
    ax.set_ylabel('µS'); ax.set_xlabel('time (s)')
    ax.set_title('EDA, tinyGSR → TLA2022 over I²C (dashed lines: true SCR onsets, green triangles: detected SCR onsets)')
    ax.legend(fontsize=7, loc='upper right', ncol=3)

    # haptic timing zoom: when the sound reached the ear vs the vibration (accelerometer envelope)
    ax = fig.add_subplot(gs[2, 0])
    sc = tr['sched']
    if len(sc['cmds']):
        fsa = 1 / (tr['acc_t'][1] - tr['acc_t'][0])
        hp = np.abs(tr['acc'] - np.convolve(tr['acc'], np.ones(9) / 9, 'same'))
        env = np.sqrt(np.convolve(hp ** 2, np.ones(int(0.006 * fsa)) / int(0.006 * fsa), 'same')) * np.sqrt(2)
        t0 = sc['cmds'][min(3, len(sc['cmds']) - 1)] - 0.2
        mz = (tr['acc_t'] > t0) & (tr['acc_t'] < t0 + 2.5)
        ax.plot(tr['acc_t'][mz], env[mz], color=C1, lw=1, label='vibration at the accelerometer (envelope)')
        first = True
        for k, b in enumerate(sc['cmd_bite']):
            if b >= 0 and sc['audible'][b] and t0 < sc['ear'][b] < t0 + 2.5:
                ax.axvline(sc['ear'][b], color=INK, lw=0.9, ls=(0, (3, 2)), label='sound reaches the ear' if first else None)
                first = False
        for v in sc['vib50']:
            if t0 < v < t0 + 2.5:
                ax.plot(v, 0.5 * cfg['hardware']['haptic']['vib_g'], 'o', color=C3, ms=4)
        ax.set_xlabel('time (s)'); ax.set_ylabel('g')
        ax.set_title('Haptic timing, no mic (dots: vibration reaches 50 %)')
        ax.legend(fontsize=7, loc='upper right'); ax.set_ylim(0, 1.45 * cfg['hardware']['haptic']['vib_g'])
    else:
        ax.text(0.5, 0.5, 'no haptic pulses in this condition', ha='center', transform=ax.transAxes, color=MUTED)
        ax.set_title('Haptic timing')

    # accelerometer around one pulse + timing error histogram
    ax = fig.add_subplot(gs[2, 1])
    if len(tr['vib_meas']):
        v = tr['vib_meas'][len(tr['vib_meas']) // 2]
        mz = (tr['acc_t'] > v - 0.03) & (tr['acc_t'] < v + 0.09)
        ax.plot(1e3 * (tr['acc_t'][mz] - v), tr['acc'][mz], color=C1, lw=1)
        ax.axvline(0, color=MUTED, ls=(0, (3, 2)))
        ax.set_xlabel('ms from measured motor onset'); ax.set_ylabel('g')
        te = tr['tim_err']
        if len(te):
            ins = ax.inset_axes([0.62, 0.55, 0.36, 0.42])
            lim = max(5.0, 1e3 * np.max(np.abs(te)) + 2)
            ins.hist(1e3 * te, bins=np.linspace(-lim, lim, 25), color=C2)
            ins.axvline(0, color=INK, lw=0.8); ins.set_xlim(-lim, lim)
            ins.set_title('vibration − sound (ms)', fontsize=7); ins.tick_params(labelsize=6)
        ax.set_title('One motor pulse at the accelerometer')
    else:
        ax.text(0.5, 0.5, 'no haptic pulses in this condition', ha='center', transform=ax.transAxes, color=MUTED)
        ax.set_title('Motor pulse at the accelerometer')

    # PPG
    ax = fig.add_subplot(gs[3, 0])
    p = tr['ppg']; mz = (p['t'] > 10) & (p['t'] < 20)
    ax.plot(p['t'][mz], 1e9 * p['filtered'][mz], color=C1, lw=1)
    for b in p['peaks']:
        if 10 < b < 20:
            ax.plot(b, 1e9 * np.interp(b, p['t'], p['filtered']), 'o', color=C2, ms=4)
    ax.set_xlabel('time (s)'); ax.set_ylabel('nA (filtered)')
    ax.set_title(f"PPG (MAX30102): HR {m['ppg']['hr_measured_bpm']:.1f} vs true {m['ppg']['hr_true_bpm']:.1f} bpm")

    # checks table
    ax = fig.add_subplot(gs[3, 1]); ax.axis('off')
    rows = m['checks']
    y = 1.0
    ax.text(0, y, 'Checks', fontsize=10, transform=ax.transAxes, va='top'); y -= 0.1
    for r in rows:
        ax.text(0.0, y, ('PASS  ' if r['passed'] else 'FAIL  '), color=C3 if r['passed'] else C2, fontsize=7.5,
                transform=ax.transAxes, va='top', family='monospace')
        ax.text(0.1, y, f"{r['check']}: {r['value']}  (target {r['target']})", fontsize=7.2, transform=ax.transAxes, va='top')
        y -= 0.065
    conds = ', '.join(t['label'] for t in physio.trials(cfg))
    fig.suptitle(f"Simulated session: {title}   ({conds})", x=0.06, y=0.975, ha='left', fontsize=12)
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)


def markdown(m, cfg, warnings, path, preset):
    L = [f"# Simulation report: {preset or 'default'}", '',
         f"Condition: **{', '.join(t['label'] for t in physio.trials(cfg))}**, duration {cfg['run']['duration_s']} s, "
         f"seed {cfg['run']['seed']}, runtime {m['runtime_s']} s.", '']
    if warnings:
        L += ['**Outside typical physiological range:**', ''] + [f'- {w}' for w in warnings] + ['']
    n_pass = sum(r['passed'] for r in m['checks'])
    L += [f"## Checks: {n_pass}/{len(m['checks'])} passed", '', '| | Check | Value | Target |', '|---|---|---|---|']
    for r in m['checks']:
        L.append(f"| {'PASS' if r['passed'] else '**FAIL**'} | {r['check']} | {r['value']} | {r['target']} |")
    L += ['', '## All metrics', '']
    for sec in ('emg', 'eda', 'timing', 'ppg', 'safety'):
        L += [f'**{sec}**', '']
        for k, v in m[sec].items():
            if k.startswith('_') or k == 'per_trial':
                continue
            L.append(f'- {k}: {round(v, 4) if isinstance(v, float) else v}')
        if sec == 'eda':
            L.append('- per trial (measured vs true SCR, µS): ' + ', '.join(
                f"{p['type']} {p['measured_uS']:.3f} vs {p['true_uS']:.3f}" for p in m['eda']['per_trial']))
        L.append('')
    L += ['![dashboard](dashboard.png)', '']
    with open(path, 'w') as fh:
        fh.write('\n'.join(L))
