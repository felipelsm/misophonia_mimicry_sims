# Simulation report: mimic_only

Condition: **no audio + mimic**, duration 45 s, seed 1, runtime 15.2 s.

## Checks: 12/12 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.74 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.07 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.23 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Participant chewing bursts found (F1) | 1.0 | ≥ 0.9 |
| PASS | Skin conductance error, tinyGSR (%) | 0.04 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.999-1.011 | 0.015-2.048 |
| PASS | Stimulus SCRs found | 1/1, 0 false | ≥ 90%, 0 false |
| PASS | SCR size per trial, worst error (µS) | 0.0037 | ≤ 0.02 |
| PASS | Heart rate error (bpm) | 0.52 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.049 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7395
- fidelity_snr_db: 13.0641
- hum_uVrms: 0.072
- true_power_above_nyquist_pct: 2.229
- artifact_removed_db: nan
- chew_bursts_true: 30
- chew_burst_f1: 1.0
- offset_mV: 39.8417
- input_cm_V: -1.2283
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.036
- noise_uS: 0.0015
- scr_true: 1
- scr_found: 1
- scr_hits: 1
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 0
- scr_spont_hits: 0
- scr_amp_error_pct: 25.037
- scr_trial_error_uS: 0.0037
- gsr_min_V: 0.999
- gsr_max_V: 1.0111
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): no audio + mimic 0.038 vs 0.034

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
- eda_current_uA_dc: 4.0491
- max_electrode_current_uA_dc: 4.0491

![dashboard](dashboard.png)
