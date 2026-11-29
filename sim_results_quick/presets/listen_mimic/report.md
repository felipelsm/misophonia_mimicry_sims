# Simulation report: listen_mimic

Condition: **chewing audio + mimic**, duration 45 s, seed 1, runtime 15.8 s.

## Checks: 12/12 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.74 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.07 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.23 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Participant chewing bursts found (F1) | 1.0 | ≥ 0.9 |
| PASS | Skin conductance error, tinyGSR (%) | 0.03 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.962-1.011 | 0.015-2.048 |
| PASS | Stimulus SCRs found | 1/1, 0 false | ≥ 90%, 0 false |
| PASS | SCR size per trial, worst error (µS) | 0.0006 | ≤ 0.02 |
| PASS | Heart rate error (bpm) | 0.52 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.067 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7395
- fidelity_snr_db: 13.0615
- hum_uVrms: 0.0722
- true_power_above_nyquist_pct: 2.2286
- artifact_removed_db: nan
- chew_bursts_true: 30
- chew_burst_f1: 1.0
- offset_mV: 39.8417
- input_cm_V: -1.2301
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.0301
- noise_uS: 0.0056
- scr_true: 1
- scr_found: 1
- scr_hits: 1
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 0
- scr_spont_hits: 0
- scr_amp_error_pct: 0.9886
- scr_trial_error_uS: 0.0006
- gsr_min_V: 0.9616
- gsr_max_V: 1.0111
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): chewing audio + mimic 0.305 vs 0.304

**timing**

- pulses_commanded: 0
- pulses_seen_by_accel: 0
- motor_t50_ms: 16.5939

**ppg**

- beats_f1: 1.0
- hr_measured_bpm: 73.1707
- hr_true_bpm: 72.6494
- hr_error_bpm: 0.5214
- adc_clipped: False

**safety**

- ref_current_uA_dc: 0.0
- ref_current_uA_rms_ac: 0.0
- eda_current_uA_dc: 4.0666
- max_electrode_current_uA_dc: 4.0666

![dashboard](dashboard.png)
