# Simulation report: listen_mimic_haptic

Condition: **chewing audio + mimic + haptic**, duration 45 s, seed 1, runtime 16.0 s.

## Checks: 16/16 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.74 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.18 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.23 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Participant chewing bursts found (F1) | 1.0 | ≥ 0.9 |
| PASS | Skin conductance error, tinyGSR (%) | 0.04 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.960-1.011 | 0.015-2.048 |
| PASS | Stimulus SCRs found | 1/1, 0 false | ≥ 90%, 0 false |
| PASS |   spontaneous SCRs found | 1/1 | (info only) |
| PASS | SCR size per trial, worst error (µS) | 0.0013 | ≤ 0.02 |
| PASS | Every motor pulse seen by the accelerometer | 30/30 | all |
| PASS | 50 % vibration vs sound at the ear, median (ms) | 0.4 | |x| ≤ 10 |
| PASS |   90 % of pulses within (ms) | 2.5 | ≤ 20 |
| PASS | Heart rate error (bpm) | 0.74 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.071 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7387
- fidelity_snr_db: 12.9954
- hum_uVrms: 0.1776
- true_power_above_nyquist_pct: 2.2778
- artifact_removed_db: -10.4932
- chew_bursts_true: 30
- chew_burst_f1: 1.0
- offset_mV: 39.9935
- input_cm_V: -1.2306
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.0388
- noise_uS: 0.0056
- scr_true: 1
- scr_found: 2
- scr_hits: 1
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 1
- scr_spont_hits: 1
- scr_amp_error_pct: 2.9993
- scr_trial_error_uS: 0.0013
- gsr_min_V: 0.9599
- gsr_max_V: 1.0111
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): chewing audio + mimic + haptic 0.317 vs 0.315

**timing**

- pulses_commanded: 30
- pulses_seen_by_accel: 30
- motor_t50_ms: 16.5939
- timing_pulses: 30
- error_median_ms: 0.3943
- error_p90_ms: 2.5078
- error_sd_ms: 1.6165

**ppg**

- beats_f1: 1.0
- hr_measured_bpm: 71.4286
- hr_true_bpm: 72.1686
- hr_error_bpm: 0.74
- adc_clipped: False

**safety**

- ref_current_uA_dc: 0.0
- ref_current_uA_rms_ac: 0.0
- eda_current_uA_dc: 4.0707
- max_electrode_current_uA_dc: 4.0707

![dashboard](dashboard.png)
