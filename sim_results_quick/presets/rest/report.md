# Simulation report: rest

Condition: **rest**, duration 45 s, seed 1, runtime 15.6 s.

## Checks: 12/12 passed

| | Check | Value | Target |
|---|---|---|---|
| PASS | EMG noise floor (µV rms) | 0.72 | ≤ 3.0 |
| PASS | EMG 60 Hz hum before the notch (µV rms) | 0.07 | ≤ 10.0 |
| PASS |   MyoWare inputs vs its reference, no REF electrode (V) | -1.23 | (info: bench test) |
| PASS | EMG never clipped (MyoWare output, ADC) (%) | 0.0 | 0 % |
| PASS | Jaw activity in trial > baseline = expected | False (p = 0.799) | False |
| PASS | Skin conductance error, tinyGSR (%) | 0.03 | ≤ 3.0 |
| PASS | tinyGSR reading inside the TLA2022 range (V) | 0.985-1.011 | 0.015-2.048 |
| PASS |   spontaneous SCRs found | 1/2 | (info only) |
| PASS | SCR size per trial, worst error (µS) | 0.0042 | ≤ 0.02 |
| PASS | Heart rate error (bpm) | 0.07 | ≤ 3 |
| PASS | DC current through the EMG REF electrode (µA) | 0.0 | < 1 |
| PASS | Largest DC current through any electrode (µA) | 4.052 | < 10 |

## All metrics

**emg**

- delay_ms: 4.1
- noise_uVrms: 0.7247
- fidelity_snr_db: 7.5863
- hum_uVrms: 0.0652
- true_power_above_nyquist_pct: 2.1442
- artifact_removed_db: nan
- trial_rms_uV: 1.9644
- baseline_rms_uV: 1.96
- involuntary_diff_uV: 0.0044
- involuntary_p: 0.7992
- involuntary_detected: False
- involuntary_present: False
- offset_mV: 40.0188
- input_cm_V: -1.229
- out_clipped_fraction: 0.0
- adc_clipped_fraction: 0.0

**eda**

- error_pct: 0.0328
- noise_uS: 0.0019
- scr_true: 0
- scr_found: 1
- scr_hits: 0
- scr_false: 0
- scr_hit_rate: 1.0
- scr_spont_true: 2
- scr_spont_hits: 1
- scr_amp_error_pct: nan
- scr_trial_error_uS: 0.0042
- gsr_min_V: 0.9852
- gsr_max_V: 1.0111
- gsr_clipped: False
- gsr_fsr_V: 2.048
- gsr_calibration_resid_mV: 0.0068
- per trial (measured vs true SCR, µS): rest 0.013 vs 0.008

**timing**

- pulses_commanded: 0
- pulses_seen_by_accel: 0
- motor_t50_ms: 16.5939

**ppg**

- beats_f1: 0.9908
- hr_measured_bpm: 72.2892
- hr_true_bpm: 72.3579
- hr_error_bpm: 0.0687
- adc_clipped: False

**safety**

- ref_current_uA_dc: 0.0
- ref_current_uA_rms_ac: 0.0
- eda_current_uA_dc: 4.0521
- max_electrode_current_uA_dc: 4.0521

![dashboard](dashboard.png)
