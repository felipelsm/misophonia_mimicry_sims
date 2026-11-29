# Simulation report: haptic_only

Condition: **no audio + haptic**, duration 45 s, seed 1, runtime 15.3 s.

## Checks: 15/15 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.72 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.18 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.23 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Jaw activity in trial > baseline = expected | False (p = 0.851) | False |
| PASS | Vibration reflex detected = present | True (+2.66 µV, p = 1.54e-18) | True |
| PASS | Skin conductance error, tinyGSR (%) | 0.03 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.995-1.011 | 0.015-2.048 |
| PASS | Stimulus SCRs found | 1/1, 0 false | ≥ 90%, 0 false |
| PASS |   spontaneous SCRs found | 1/1 | (info only) |
| PASS | SCR size per trial, worst error (µS) | 0.0029 | ≤ 0.02 |
| PASS | Every motor pulse seen by the accelerometer | 30/30 | all |
| PASS | Heart rate error (bpm) | 0.37 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.054 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7232
- fidelity_snr_db: -7.207
- hum_uVrms: 0.1778
- true_power_above_nyquist_pct: 1.7996
- artifact_removed_db: 23.8752
- reflex_increase_uV: 2.6607
- reflex_p: 0.0
- reflex_detected: True
- reflex_present: True
- trial_rms_uV: 1.9729
- baseline_rms_uV: 1.9689
- involuntary_diff_uV: 0.0039
- involuntary_p: 0.8513
- involuntary_detected: False
- involuntary_present: False
- offset_mV: 40.1146
- input_cm_V: -1.2284
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.0343
- noise_uS: 0.0019
- scr_true: 1
- scr_found: 2
- scr_hits: 1
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 1
- scr_spont_hits: 1
- scr_amp_error_pct: 11.2953
- scr_trial_error_uS: 0.0029
- gsr_min_V: 0.9954
- gsr_max_V: 1.0111
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): no audio + haptic 0.057 vs 0.054

**timing**

- pulses_commanded: 30
- pulses_seen_by_accel: 30
- motor_t50_ms: 16.5939

**ppg**

- beats_f1: 1.0
- hr_measured_bpm: 72.2892
- hr_true_bpm: 72.6585
- hr_error_bpm: 0.3693
- adc_clipped: False

**safety**

- ref_current_uA_dc: 0.0
- ref_current_uA_rms_ac: 0.0
- eda_current_uA_dc: 4.0538
- max_electrode_current_uA_dc: 4.0538

![dashboard](dashboard.png)
