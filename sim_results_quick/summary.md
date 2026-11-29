# Mimicry simulator: all conditions

2026-11-29 16:21, quick run, 8.9 min. Each condition: 8 s quiet baseline, 20 s trial, 17 s recovery (seed 1).

## Checks per condition

| Condition | What it is | Passed | Failed checks |
|---|---|---|---|
| rest | no audio, no haptics, no chewing: noise floor and 60 Hz pickup | 12/12 | – |
| listen | only listen to the chewing audio | 13/13 | – |
| listen_mimic | listen and chew along (mimic) | 12/12 | – |
| listen_haptic | listen with a vibration on every bite | 17/17 | – |
| listen_mimic_haptic | listen, chew along and vibration | 16/16 | – |
| mimic_only | no audio, chew to the rhythm | 12/12 | – |
| haptic_only | no audio, vibration on the rhythm | 15/15 | – |
| lra_motor | listen + haptic with a 170 Hz LRA instead of the ERM disc (comparison) | 17/17 | – |
| noisy_conditions | listen + haptic, hardware worst case (whatever fails is the weak spot) | 17/17 | – |
| with_ref_electrode | listen + haptic with the MyoWare REF electrode also attached (expected to fail EDA) | 13/16 | Skin conductance error, tinyGSR (%) = 60.97; SCR size per trial, worst error (µS) = 0.1604; DC current through the EMG REF electrode (µA) = 7.189 |
| eda_isolated | listen + haptic, REF attached and the tinyGSR behind an ISO1540 (needs that part) | 16/16 | – |
| dry_skin | listen + haptic, low skin conductance | 17/17 | – |
| sweaty_skin | listen + haptic, high skin conductance | 17/17 | – |

## Key numbers per condition

| Condition | EMG trial − baseline (µV) | p | reflex increase (µV) | p | chewing bursts F1 | SCR measured / true (µS) | vibration − sound median / 90 % (ms) | HR error (bpm) | noise (µV) | hum (µV) |
|---|---|---|---|---|---|---|---|---|---|---|
| rest | 0.00 | 0.7992 | – | – | – | 0.013 / 0.008 | – / – | 0.07 | 0.72 | 0.07 |
| listen | 0.80 | 0.0000 | – | – | – | 0.305 / 0.304 | – / – | 0.77 | 0.72 | 0.07 |
| listen_mimic | – | – | – | – | 1.00 | 0.305 / 0.304 | – / – | 0.52 | 0.74 | 0.07 |
| listen_haptic | 0.22 | 0.0023 | 2.83 | 0.0000 | – | 0.305 / 0.304 | 0.4 / 2.5 | 0.37 | 0.72 | 0.18 |
| listen_mimic_haptic | – | – | – | – | 1.00 | 0.317 / 0.315 | 0.4 / 2.5 | 0.74 | 0.74 | 0.18 |
| mimic_only | – | – | – | – | 1.00 | 0.038 / 0.034 | – / – | 0.52 | 0.74 | 0.07 |
| haptic_only | 0.00 | 0.8513 | 2.66 | 0.0000 | – | 0.057 / 0.054 | – / – | 0.37 | 0.72 | 0.18 |
| lra_motor | 0.16 | 0.0037 | 3.53 | 0.0000 | – | 0.304 / 0.304 | 0.2 / 1.3 | 0.36 | 0.72 | 0.08 |
| noisy_conditions | 0.27 | 0.0002 | 3.31 | 0.0000 | – | 0.304 / 0.304 | 1.0 / 6.3 | 0.37 | 0.72 | 0.52 |
| with_ref_electrode | 0.22 | 0.0023 | 2.83 | 0.0000 | – | 0.143 / 0.304 | 0.4 / 2.5 | 0.37 | 0.72 | 0.18 |
| eda_isolated | 0.22 | 0.0023 | 2.83 | 0.0000 | – | 0.305 / 0.304 | 0.4 / 2.5 | 0.37 | 0.72 | 0.18 |
| dry_skin | 0.22 | 0.0023 | 2.83 | 0.0000 | – | 0.104 / 0.104 | 0.4 / 2.5 | 0.37 | 0.72 | 0.18 |
| sweaty_skin | 0.22 | 0.0023 | 2.83 | 0.0000 | – | 0.804 / 0.804 | 0.4 / 2.5 | 0.37 | 0.72 | 0.18 |

## Sweeps

**involuntary** (`sweeps/involuntary/sweep.png`)

| value | emg.involuntary_detected | emg.involuntary_diff_uV |
|---|---|---|
| 0 | 50 % of runs | 0.0111 |
| 2 | 100 % of runs | 0.0719 |
| 8 | 100 % of runs | 0.795 |

**reflex** (`sweeps/reflex/sweep.png`)

| value | emg.reflex_detected | emg.reflex_increase_uV |
|---|---|---|
| 0 | 0 % of runs | 0.233 |
| 4 | 100 % of runs | 0.519 |
| 15 | 100 % of runs | 2.77 |

**electrode_mismatch** (`sweeps/electrode_mismatch/sweep.png`)

| value | emg.hum_uVrms | emg.noise_uVrms |
|---|---|---|
| 0 | 0.0532 | 0.73 |
| 1 | 0.118 | 0.73 |
| 2 | 0.212 | 0.73 |

**laptop_audio_jitter** (`sweeps/laptop_audio_jitter/sweep.png`)

| value | timing.error_median_ms | timing.error_p90_ms |
|---|---|---|
| 0 | 0.164 | 2.6 |
| 5 | 4.31 | 6.8 |
| 20 | 16.8 | 21.4 |

Per-condition details: `presets/<name>/report.md` and `dashboard.png`.