# Simulation report: listen

Condition: **chewing audio**, duration 45 s, seed 1, runtime 15.7 s.

## Checks: 13/13 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.72 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.07 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.23 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Jaw activity in trial > baseline = expected | True (p = 4.04e-12) | True |
| PASS | Skin conductance error, tinyGSR (%) | 0.03 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.962-1.011 | 0.015-2.048 |
| PASS | Stimulus SCRs found | 1/1, 0 false | ≥ 90%, 0 false |
| PASS |   spontaneous SCRs found | 1/1 | (info only) |
| PASS | SCR size per trial, worst error (µS) | 0.0007 | ≤ 0.02 |
| PASS | Heart rate error (bpm) | 0.77 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.071 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7245
- fidelity_snr_db: 8.9529
- hum_uVrms: 0.0668
- true_power_above_nyquist_pct: 2.1741
- artifact_removed_db: nan
- trial_rms_uV: 2.7605
- baseline_rms_uV: 1.9623
- involuntary_diff_uV: 0.7982
- involuntary_p: 0.0
- involuntary_detected: True
- involuntary_present: True
- offset_mV: 39.871
- input_cm_V: -1.231
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.0328
- noise_uS: 0.0057
- scr_true: 1
- scr_found: 2
- scr_hits: 1
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 1
- scr_spont_hits: 1
- scr_amp_error_pct: 0.9252
- scr_trial_error_uS: 0.0007
- gsr_min_V: 0.9616
- gsr_max_V: 1.0111
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): chewing audio 0.305 vs 0.304

**timing**

- pulses_commanded: 0
- pulses_seen_by_accel: 0
- motor_t50_ms: 16.5939

**ppg**

- beats_f1: 1.0
- hr_measured_bpm: 73.1707
- hr_true_bpm: 72.3986
- hr_error_bpm: 0.7721
- adc_clipped: False

**safety**

- ref_current_uA_dc: 0.0
- ref_current_uA_rms_ac: 0.0
- eda_current_uA_dc: 4.0706
- max_electrode_current_uA_dc: 4.0706

![dashboard](dashboard.png)
