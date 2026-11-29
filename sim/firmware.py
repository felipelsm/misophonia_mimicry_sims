"""Haptic timing without a microphone.

Standalone design (trigger.source = onboard, the default): the STM32 plays each clip from the W25Q
flash through an I2S amplifier and already has the clip's bite list. One hardware timer runs the
audio DMA, the motor triggers and the sensor timestamps, so the only delay between "sample leaves
memory" and "sound leaves the speaker" is the fixed DMA buffer (onboard_audio_delay_ms), which the
firmware knows exactly. Each motor trigger is scheduled early by that delay plus the motor delay,
so the vibration reaches 50 % strength when the sound reaches the ear. Buttons start/stop trials.

Laptop mode (trigger.source = laptop) is kept for comparison: the laptop plays the clip and sends a
trigger per bite over an isolated link. Then the laptop's audio delay is only approximately known
and changes from one playback to the next (audio_latency_sd_ms), and USB adds ~1 ms of jitter.

Both modes: the motor delay you measured on the bench may be off (motor_delay_assumed_ms).
"""
import numpy as np

from . import physio


def run(cfg, rng, bites):
    tg, h = dict(cfg['trigger']), cfg['hardware']['haptic']
    if tg.get('source', 'onboard') == 'onboard':          # one clock: delays fixed and known, no USB
        tg.update(audio_latency_ms=tg['onboard_audio_delay_ms'], audio_latency_sd_ms=0.0,
                  compensation_ms=tg['onboard_audio_delay_ms'], trigger_latency_ms=0.0, trigger_jitter_ms=0.02)
    trs = physio.trials(cfg)
    travel = cfg['audio']['speaker_distance_m'] / 343.0
    true_delay = h['trigger_ms'] / 1000 + physio.motor_t50_s(h)            # trigger -> 50 % vibration
    assumed = true_delay if tg['motor_delay_assumed_ms'] == 'auto' else tg['motor_delay_assumed_ms'] / 1000

    idx = physio.trial_index(bites, trs)
    offsets = {i: (tg['audio_latency_ms'] + rng.normal(0, tg['audio_latency_sd_ms'])) / 1000
               for i in range(len(trs))}                                    # one audio delay per playback
    ear = np.array([b + offsets[i] + travel if i >= 0 else np.nan for b, i in zip(bites, idx)])
    audible = np.array([i >= 0 and trs[i]['audio'] for i in idx], bool)

    cmds, cmd_bite = [], []
    if cfg['protocol']['haptic_timing'] == 'random':
        for k, (b, i) in enumerate(zip(bites, idx)):
            if i >= 0 and trs[i]['haptic']:
                tr = trs[i]
                cmds.append(rng.uniform(tr['start_s'] + 0.3, tr['start_s'] + tr['length_s'] - 0.2))
                cmd_bite.append(-1)
    else:
        for k, (b, i) in enumerate(zip(bites, idx)):
            if i >= 0 and trs[i]['haptic']:
                usb = (tg['trigger_latency_ms'] + tg['trigger_jitter_ms'] / 2) / 1000     # average USB delay, known
                send = b + tg['compensation_ms'] / 1000 + travel - assumed - usb + tg['target_offset_ms'] / 1000
                cmds.append(send + tg['trigger_latency_ms'] / 1000 + rng.uniform(0, tg['trigger_jitter_ms'] / 1000))
                cmd_bite.append(k)
    order = np.argsort(cmds)
    cmds = np.array(cmds)[order] if cmds else np.array([])
    cmd_bite = np.array(cmd_bite, int)[order] if cmds.size else np.array([], int)
    # motor drive starts; the LRA's start-up varies a little from pulse to pulse
    vib_onsets = cmds + h['trigger_ms'] / 1000 + rng.normal(0, h.get('start_jitter_ms', 0) / 1000, len(cmds))
    return dict(bites=bites, ear=ear, audible=audible, trial=idx, cmds=cmds, cmd_bite=cmd_bite,
                vib_onsets=vib_onsets, vib50=vib_onsets + physio.motor_t50_s(h))
