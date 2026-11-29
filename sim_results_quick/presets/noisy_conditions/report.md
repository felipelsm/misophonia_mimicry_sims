# Simulation report: noisy_conditions

Condition: **chewing audio + haptic**, duration 45 s, seed 1, runtime 15.2 s.

## Checks: 17/17 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.72 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.52 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.13 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Jaw activity in trial > baseline = expected | True (p = 0.000226) | True |
| PASS | Vibration reflex detected = present | True (+3.31 µV, p = 1.44e-20) | True |
| PASS | Skin conductance error, tinyGSR (%) | 0.04 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.961-1.011 | 0.015-2.048 |
| PASS | Stimulus SCRs found | 1/1, 0 false | ≥ 90%, 0 false |
| PASS |   spontaneous SCRs found | 2/2 | (info only) |
| PASS | SCR size per trial, worst error (µS) | 0.0001 | ≤ 0.02 |
| PASS | Every motor pulse seen by the accelerometer | 30/30 | all |
| PASS | 50 % vibration vs sound at the ear, median (ms) | 1.0 | |x| ≤ 10 |
| PASS |   90 % of pulses within (ms) | 6.3 | ≤ 20 |
| PASS | Heart rate error (bpm) | 0.37 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.073 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7231
- fidelity_snr_db: -13.425
- hum_uVrms: 0.5188
- true_power_above_nyquist_pct: 1.9462
- artifact_removed_db: 26.4662
- reflex_increase_uV: 3.3053
- reflex_p: 0.0
- reflex_detected: True
- reflex_present: True
- trial_rms_uV: 2.2361
- baseline_rms_uV: 1.969
- involuntary_diff_uV: 0.267
- involuntary_p: 0.0002
- involuntary_detected: True
- involuntary_present: True
- offset_mV: 249.8725
- input_cm_V: -1.1254
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.0355
- noise_uS: 0.0056
- scr_true: 1
- scr_found: 3
- scr_hits: 1
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 2
- scr_spont_hits: 2
- scr_amp_error_pct: 1.6573
- scr_trial_error_uS: 0.0001
- gsr_min_V: 0.9614
- gsr_max_V: 1.0112
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): chewing audio + haptic 0.304 vs 0.304

**timing**

- pulses_commanded: 30
- pulses_seen_by_accel: 30
- motor_t50_ms: 16.5939
- timing_pulses: 30
- error_median_ms: 0.9841
- error_p90_ms: 6.2589
- error_sd_ms: 4.0398

**ppg**

- beats_f1: 0.9174
- hr_measured_bpm: 72.2892
- hr_true_bpm: 72.6585
- hr_error_bpm: 0.3693
- adc_clipped: False

**safety**

- ref_current_uA_dc: 0.0
- ref_current_uA_rms_ac: 0.0
- eda_current_uA_dc: 4.0725
- max_electrode_current_uA_dc: 4.0725

![dashboard](dashboard.png)
