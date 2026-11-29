# Mimicry wearable simulator (standalone, no-microphone design)

This is an end-to-end simulation of the wearable:
- **MAX30001** (ProtoCentral breakout): its ECG channel records the jaw EMG.
- **Grove GSR board → STM32 ADC**: skin conductance (EDA), measured with a simple DC method.
- **MAX30101** (SparkFun board): PPG / heart rate.
- **Accelerometer**: measures the motor vibration.
- **DRV2605L + 170 Hz LRA**: the haptic motor.

There is no microphone and no laptop during a session:
- the STM32 plays each chewing clip from the W25Q flash through an I2S amplifier and a speaker;
- it already has each clip's bite list, so it fires the motor on the same timer;
- buttons start and stop the trials;
- everything is logged to the flash and offloaded over USB afterwards, with the electrodes off.

The old laptop-trigger version can still be simulated with `--set trigger.source=laptop`.

You choose the condition (audio, mimicry, haptics) and the body's inputs within normal physiological ranges. The simulator pushes them through the electrodes and analog circuit (ngspice), the chip models and the trigger timing. It then checks whether each signal is good enough and is detected.

```
truth (physio.py)                     analog circuit (spice.py, ngspice)        chips (chips.py)      analysis (analysis.py)
 jaw EMG: rest, involuntary,     ──►  electrodes, protection, VCM bias,   ──►  MAX30001 ECG ch  ──►  noise, hum, trial vs baseline,
   own chewing, reflex, artifact      mains coupling                                                    reflex, chewing bursts
 skin conductance (SCL + SCRs)  ──────────────────────────────────────────►  Grove GSR → ADC  ──►  calibration → µS, SCRs per trial
 pulse (PPG), ambient light     ──────────────────────────────────────────►  MAX30101        ──►  heart rate
 clip + bite list in flash ──► firmware.py: STM32 plays audio, one timer fires the motor ──► DRV2605L + LRA ──► accelerometer
                                                                                                   ──►  vibration vs sound timing
```

## Setup on NixOS (flake + direnv)

1. Copy this folder anywhere, for example `~/projects/mimicry_sim`.
2. In that folder, run `direnv allow`.
   - The included `.envrc` contains `use flake`.
   - The first time, Nix fetches Python with numpy, scipy, matplotlib and pyyaml, plus `ngspice` (built with XSPICE).
   - Without direnv, run `nix develop` instead.
   - If the folder is inside a git repository, run `git add flake.nix` first.
3. Run `python check_setup.py --full`. It checks the packages, ngspice and its XSPICE file input, then runs one full session end to end.

**Other systems:** run `pip install -r requirements.txt`, install ngspice from your package manager, then run `python check_setup.py`.

## Run everything (what to send back)

```bash
python run_all.py            # all conditions + all sweeps, about 10-20 min
python run_all.py --quick    # fewer sweep points, about 3-5 min
```

This writes `runs/all_<time>/` containing:
- one folder per condition;
- one folder per sweep;
- `summary.md`, which compares all conditions in tables;
- `results_for_claude.zip`, which bundles the summaries, dashboards and sweep plots without the raw data. **Send this zip back for analysis.**

What `run_all.py` runs:

| Step | Command it runs | What it answers |
|---|---|---|
| 11 presets | `python run.py --preset <name>` for every preset below | Does every check pass in each condition? |
| sweep 1 | `python sweep.py emg.involuntary_uVrms 0 1 2 4 8 --preset listen --repeats 5` | Smallest involuntary jaw response we can detect |
| sweep 2 | `python sweep.py emg.reflex_uV 0 1 2 4 8 15 --preset haptic_only --repeats 5` | Smallest vibration reflex we can detect (no audio, so the involuntary response can't confuse it) |
| sweep 3 | `python sweep.py electrodes.jaw_mismatch 0 0.5 1 2 --preset rest --repeats 3` | How electrode mismatch turns into 60 Hz hum |
| sweep 4 | `python sweep.py trigger.audio_latency_sd_ms 0 2 5 10 20 --preset listen_haptic --set trigger.source=laptop --repeats 5` | Why standalone: how much timing would suffer if a laptop played the sound instead |

The old microphone sweep `hardware.haptic.rise_ms` was dropped. The firmware corrects for the motor delay, so changing the rise time no longer moves the timing.

## Presets (`scenarios/presets/`)

Each condition preset is one session:
- 8 s of quiet baseline;
- a 20 s trial;
- 17 s of recovery.

| Preset | Audio | Mimic (participant chews) | Haptic | What it tests |
|---|---|---|---|---|
| `rest` | – | – | – | noise floor, 60 Hz pickup, spontaneous SCRs, no false alarms |
| `listen` | chewing | – | – | involuntary jaw activity and the chewing SCR |
| `listen_mimic` | chewing | ✓ | – | chewing bursts found, EDA still clean during chewing |
| `listen_haptic` | chewing | – | ✓ | haptic timing, motor artifact removal, reflex |
| `listen_mimic_haptic` | chewing | ✓ | ✓ | everything at once |
| `mimic_only` | muted | ✓ | – | control: chewing without the sound |
| `haptic_only` | muted | – | ✓ | control: does the motor alone fake jaw activity or an SCR? |
| `erm_motor` | chewing | – | ✓ | the teammate's ERM motor instead of the LRA |
| `noisy_conditions` | chewing | – | ✓ | worst case; is **expected to fail** some checks |
| `dry_skin`, `sweaty_skin` | chewing | – | ✓ | EDA at 1.5 µS and 20 µS |

In a muted trial, the clip's bite rhythm is still used: the vibration follows it, or a visual cue does for the participant.

**About the SCR results:** comparing SCR size across conditions only gives back what you set in `eda.condition_factor` and `eda.scr_no_audio_uS`. The defaults are 1.0, meaning no effect. The simulator can't know the real answer; the experiment finds that out. What the simulator does check is that the hardware measures each condition's SCR correctly.

## One run, your own settings

```bash
python run.py --preset listen --set emg.involuntary_uVrms=4
python run.py --preset haptic_only --set emg.reflex_uV=0          # should report "no reflex" and still pass
python run.py --preset listen_haptic --set trigger.audio_latency_sd_ms=15
python run.py --preset dry_skin --set eda.scl_uS=1
python run.py --preset listen_mimic --set "eda.condition_factor={haptic: 1.0, mimic: 0.7}"   # your hypothesis
python run.py --list
```

Each run writes these files to `runs/<name>_<time>/`:
- `dashboard.png`
- `report.md`
- `metrics.json`
- `config_used.json`
- `spice/`, holding the netlist and the ngspice log. The large waveform files are deleted unless you set `run.keep_spice_data=true`.

## Inputs and typical ranges

All settings live in `scenarios/default.yaml`, with comments.

| Setting | Default | Range | Meaning |
|---|---|---|---|
| `emg.involuntary_uVrms` | 8 | 0–30 | small jaw activation after each chewing sound (the effect to detect) |
| `emg.chew_burst_uVrms` | 300 | 100–1000 | the participant's own chewing (mimic) |
| `emg.reflex_uV` | 15 | 0–50 | vibration-evoked reflex spikes |
| `emg.motion_artifact_uV` | 60 | 0–300 | vibration leaking into the EMG electrodes |
| `emg.electrode_offset_mV` | 40 | 0–300 | electrode half-cell offset |
| `electrodes.jaw_R_kohm`, `jaw_mismatch` | 100, 0.5 | 10–500, 0–2 | skin–electrode contact quality |
| `eda.scl_uS` | 5 | 1–50 | tonic skin conductance |
| `eda.scr_amp_uS.chewing` | 0.30 | 0.02–1 | SCR to the chewing sound |
| `eda.condition_factor` | 1.0 / 1.0 | | multiplies that SCR when haptic or mimic is added (your hypothesis) |
| `ppg.hr_bpm`, `perfusion_index_pct` | 72, 1 | 40–150, 0.2–5 | heart rate and pulse strength |
| `audio.bite_rate_hz` | 1.5 | 0.8–2.5 | chewing rhythm in the clip |
| `audio.speaker_distance_m` | 1.0 | 0–3 | 0 for headphones |
| `trigger.source` | onboard | onboard / laptop | who plays the sound (standalone STM32, or a laptop for comparison) |
| `trigger.onboard_audio_delay_ms` | 8 | | fixed I2S buffer delay, known exactly by the firmware |
| `hardware.haptic.start_jitter_ms` | 1 | 0–5 | pulse-to-pulse variation of motor start-up (measure it on the bench) |
| `trigger.audio_latency_sd_ms` | 4 | 0–15 | laptop mode only: how much the laptop's audio delay changes per playback |
| `body.mains_coupling_pF` | 3 | 0.5–15 | body-to-mains coupling |

## What the checks mean

| Check | Pass if | How |
|---|---|---|
| EMG noise floor | ≤ 3 µV | Device output minus a noise-free copy through the same chip model, in quiet stretches. |
| 60 Hz hum before the notch | ≤ 10 µV | Mains pickup only. The digital notch removes it afterwards. |
| Jaw activity in trial > baseline = expected | matches the truth | 250 ms RMS windows inside the trial vs the quiet baseline. Windows touching a motor pulse (0–90 ms) are skipped, and mimic trials are excluded. It should say **True** for `listen`/`listen_haptic` and **False** for `rest`/`haptic_only`. At p < 0.05 about 1 run in 20 is a false alarm by design, so judge from the sweep. |
| Vibration reflex detected = present | matches the truth | Motor interference is removed using the accelerometer as a reference. Then each pulse window is compared with the window before it: p < 0.05 **and** at least 0.5 µV larger. |
| Chewing bursts found | F1 ≥ 0.9 | Mimic trials: found bursts vs the participant's true bites. |
| Skin conductance error | ≤ 3 % | Grove reading converted to µS with your calibration, vs the true conductance. |
| Grove output inside the ADC range | 0–3.3 V | The Grove output heads to 0 V for very sweaty skin (about 50 µS). |
| Stimulus SCRs found; SCR size per trial | ≥ 90 %, 0 false; ≤ 0.02 µS | The SCR detector, and the per-trial amplitude the experiment compares. |
| Every motor pulse seen by the accelerometer | all | Confirms the motor fired. |
| 50 % vibration vs sound at the ear | median within ±10 ms, 90 % within 20 ms | Includes the audio buffer delay, motor start-up variation and, in laptop mode, laptop audio delay error and USB jitter. |
| Heart rate error | ≤ 3 bpm | MAX30101 PPG. |
| EMG bias current through the body | < 10 µA | MAX30001 VCM bias current. The Grove board's DC current isn't published: measure it with a multimeter (keep it under 10 µA). |

## Findings so far

1. **EDA uses the Grove board because the plain MAX30001 can't do it.** Its smallest BioZ drive current is 8 µA, which drives skin far past the ±90 mV input limit; only the MAX30001G (out of stock) goes low enough.
2. **The Grove reading is good enough if you calibrate it.** Its exact circuit isn't published, so it's modelled with the transfer function behind Seeed's own formula. With a 1 mV noise assumption, a 12-bit reading and R0 known to 1 %, the error is about 1 % and SCRs of 0.02 µS and up are found. Calibrate with 2-3 known resistors (for example 100 kΩ, 200 kΩ, 470 kΩ) and power the board from the same 3.3 V as the ADC.
3. **Standalone timing is about ±1 ms.** When the STM32 plays the sound, one timer runs audio and motor, so only the motor's own start-up variation is left. If a laptop played the sound instead, its playback-to-playback audio delay would dominate: about ±5 ms is fine, about ±20 ms fails.
4. **Motor interference can be removed to about 20–30 dB** using the accelerometer as a reference. Reflexes from about 4 µV up are detected. In `listen_*` conditions the involuntary response overlaps the pulse window, so test the reflex in `haptic_only`.
5. **The 512 sps EMG channel covers only 20–250 Hz.** That's fine for activity and RMS, but not for spectral EMG measures.

## Files

```
run.py, run_all.py, sweep.py, check_setup.py      what you run
flake.nix, .envrc, requirements.txt               setup
scenarios/default.yaml, scenarios/presets/        settings and conditions
sim/physio.py      truth: EMG parts, participant chewing, SCRs, PPG, vibration
sim/firmware.py    haptic timing: STM32 plays the clip and fires the motor (or the laptop-trigger variant)
sim/spice.py       ngspice netlist (EMG electrodes, body, mains, protection, VCM bias)
sim/chips.py       MAX30001 ECG channel, Grove GSR + STM32 ADC, MAX30101, accelerometer
sim/analysis.py    scoring against the truth
sim/report.py      dashboard and report
docs/schematics/   Mimicry_Unified_Schematic.pdf/.png: the whole device on one sheet (start here);
                   plus the analog front-end details that ngspice simulates
docs/battery/      battery / power circuit, buttons, LEDs and audio output
```
