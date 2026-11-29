# Mimicry wearable simulator (standalone, parts as ordered)

This is an end-to-end simulation of the wearable, built from the parts on the parts list:
- **MyoWare 2.0 + Cable Shield → STM32 ADC**: jaw EMG (RAW output, sampled at 8 kHz, stored at 2 kHz).
- **ProtoCentral tinyGSR → TLA2022 over I²C**: skin conductance (EDA). Its op-amp circuit is copied from ProtoCentral's published schematic.
- **MAX30102 module**: PPG / heart rate.
- **LIS3DH accelerometer**: measures the motor vibration.
- **DRV2605L + ERM vibration disc (Adafruit 1201)**: the haptic motor.
- **The MyoWare REF electrode is left off.** The tinyGSR holds one palm electrode at ground, and the MyoWare's REF electrode would hold the body at a different voltage; with both, they fight over the body. With REF off, the tinyGSR's palm electrode is the body's only reference. The preset `with_ref_electrode` shows what happens with both attached.

There is no microphone and no laptop during a session:
- the STM32 plays each chewing clip from the W25Q flash through an I2S amplifier and a speaker;
- it already has each clip's bite list, so it fires the motor on the same timer;
- buttons start and stop the trials;
- everything is logged to the flash and offloaded over USB afterwards, with the electrodes off.

The old laptop-trigger version can still be simulated with `--set trigger.source=laptop`.

You choose the condition (audio, mimicry, haptics) and the body's inputs within normal physiological ranges. The simulator pushes them through the electrodes and analog circuits (ngspice), the chip models and the trigger timing. It then checks whether each signal is good enough and is detected.

```
truth (physio.py)                     one analog netlist (spice.py, ngspice)        chips (chips.py)              analysis (analysis.py)
 jaw EMG: rest, involuntary,     ──►  MID/END electrodes → MyoWare inputs,    ──►  MyoWare RAW → STM32 ADC  ──►  noise, hum, trial vs baseline,
   own chewing, reflex, artifact      REF electrode, body, mains                    → FIR → 2 kHz                 reflex, chewing bursts
 skin conductance (SCL + SCRs)  ──►  tinyGSR circuit + palm electrodes,     ──►  TLA2022 (auto range)     ──►  calibration → µS, SCRs per trial
                                      isolated or on the main ground
 pulse (PPG), ambient light     ──────────────────────────────────────────────►  MAX30102                ──►  heart rate
 clip + bite list in flash ──► firmware.py: STM32 plays audio, one timer fires the motor ──► DRV2605L + ERM ──► LIS3DH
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
| 12 presets | `python run.py --preset <name>` for every preset below | Does every check pass in each condition? |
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
| `lra_motor` | chewing | – | ✓ | a 170 Hz LRA instead of the ERM disc, for comparison |
| `noisy_conditions` | chewing | – | ✓ | hardware worst case; whatever fails is the weak spot |
| `with_ref_electrode` | chewing | – | ✓ | MyoWare REF electrode attached as well: **expected to fail** the EDA and REF-current checks |
| `eda_isolated` | chewing | – | ✓ | only if you get an ISO1540 isolator: REF attached, tinyGSR on its own isolated supply |
| `dry_skin`, `sweaty_skin` | chewing | – | ✓ | EDA at 1.5 µS and 20 µS, near the ends of the tinyGSR's range |

In a muted trial, the clip's bite rhythm is still used: the vibration follows it, or a visual cue does for the participant.

**About the SCR results:** comparing SCR size across conditions only gives back what you set in `eda.condition_factor` and `eda.scr_no_audio_uS`. The defaults are 1.0, meaning no effect. The simulator can't know the real answer; the experiment finds that out. What the simulator does check is that the hardware measures each condition's SCR correctly.

## One run, your own settings

```bash
python run.py --preset listen --set emg.involuntary_uVrms=4
python run.py --preset haptic_only --set emg.reflex_uV=0          # should report "no reflex" and still pass
python run.py --preset listen_haptic --set trigger.audio_latency_sd_ms=15
python run.py --preset dry_skin --set eda.scl_uS=1.2 --set hardware.tinygsr.baseline_V=0.35
python run.py --preset listen_mimic --set "eda.condition_factor={haptic: 1.0, mimic: 0.7}"   # your hypothesis
python run.py --list
```

Each run writes these files to `runs/<name>_<time>/`:
- `dashboard.png`
- `report.md`
- `metrics.json`
- `config_used.json`
- `spice/`, holding the netlist and the ngspice log. The large waveform files (about 100 MB) are deleted unless you set `run.keep_spice_data=true`.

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
| `hardware.haptic.vib_freq_hz`, `rise_ms` | 150, 35 | | ERM vibration frequency and spin-up time (assumptions: measure them with the LIS3DH) |
| `hardware.haptic.start_jitter_ms` | 2 | 0–5 | pulse-to-pulse variation of motor start-up (measure it on the bench) |
| `hardware.myoware.ref_connected` | false | true / false | MyoWare REF electrode attached or left off (off = the build) |
| `hardware.myoware.ref_V` | 1.65 | | voltage the MyoWare holds its REF electrode at, when attached (assumption) |
| `hardware.tinygsr.isolated` | false | true / false | tinyGSR on the main ground (as ordered) or behind an ISO1540 with its own supply |
| `hardware.tinygsr.baseline_V` | 0.30 | 0–0.82 | baseline pot setting; 0.30 V covers about 1.2–22 µS |
| `hardware.tinygsr.fsr_V` | auto | 0.512 / 1.024 / 2.048 / auto | TLA2022 range; auto = firmware picks it at session start |
| `trigger.audio_latency_sd_ms` | 4 | 0–15 | laptop mode only: how much the laptop's audio delay changes per playback |
| `body.mains_coupling_pF` | 3 | 0.5–15 | body-to-mains coupling |

## What the checks mean

| Check | Pass if | How |
|---|---|---|
| EMG noise floor | ≤ 3 µV | Device output minus a noise-free copy through the same chip model, in quiet stretches. |
| 60 Hz hum before the notch | ≤ 10 µV | Mains pickup only. The digital notch removes it afterwards. |
| Jaw activity in trial > baseline = expected | matches the truth | 250 ms RMS windows inside the trial vs the quiet baseline. Windows touching a motor pulse (0–130 ms) are skipped, and mimic trials are excluded. It should say **True** for `listen`/`listen_haptic` and **False** for `rest`/`haptic_only`. At p < 0.05 about 1 run in 20 is a false alarm by design, so judge from the sweep. |
| Vibration reflex detected = present | matches the truth | Motor interference is removed using the accelerometer as a reference. Then each pulse window is compared with the window before it: p < 0.05 **and** at least 0.5 µV larger. |
| Chewing bursts found | F1 ≥ 0.9 | Mimic trials: found bursts vs the participant's true bites. |
| EMG never clipped | 0 % | MyoWare RAW stays inside its output swing and the ADC range. |
| MyoWare inputs vs its reference | info | With REF off the MyoWare inputs sit about 1.2 V below its midpoint. Whether it is happy there isn't published: do the bench test on the EMG sheet. |
| Skin conductance error | ≤ 3 % | tinyGSR reading converted to µS with the resistor calibration, vs the true conductance. |
| tinyGSR reading inside the TLA2022 range | 0.015 V to the range | The reading heads to 0 V near the top of the range (about 22 µS with the pot at 0.30 V) and to the range limit near the bottom (about 1.2 µS). |
| Stimulus SCRs found; SCR size per trial | ≥ 90 %, 0 false; ≤ 0.02 µS | The SCR detector, and the per-trial amplitude the experiment compares. |
| Every motor pulse seen by the accelerometer | all | Confirms the motor fired. |
| 50 % vibration vs sound at the ear | median within ±10 ms, 90 % within 20 ms | Includes the audio buffer delay, motor start-up variation and, in laptop mode, laptop audio delay error and USB jitter. |
| Heart rate error | ≤ 3 bpm | MAX30102 PPG. |
| DC current through the EMG REF electrode | < 1 µA | 0 with REF off. More means the sensors are fighting over the body. |
| Largest DC current through any electrode | < 10 µA | Includes the tinyGSR's own measuring current (about 4 µA at 5 µS; at most 8.25 µA on 3.3 V). |

## Findings so far

1. **Only one electrode may set the body's voltage.** The tinyGSR holds one palm electrode at ground. If the MyoWare's REF electrode is also attached, it holds the body at its own reference voltage, and the two fight. The sim gives a 61 % skin conductance error, an SCR of 0.14 µS measured for 0.30 µS true, and 7.2 µA DC through the body (33 % error if the REF sat at 0 V instead). With the REF electrode left off: 0.04 % error and no extra current. The one open question is whether the MyoWare works with its inputs about 1.2 V below its midpoint; that isn't published, so do the 5-minute bench test on the EMG sheet. If it fails, the options are an ISO1540 I²C isolator with the tinyGSR on the second battery module (preset `eda_isolated`), or EDA and EMG in separate sessions.
2. **The tinyGSR on 3.3 V is accurate and safe.** It drives about 4 µA through the skin at 5 µS and never more than 8.25 µA. With the baseline pot set once to 0.30 V and the firmware choosing the TLA2022 range at session start, it covers dry skin (1.5 µS, reading at 1.85 V of 2.048 V) to sweaty skin (20 µS, reading at 0.04 V, just above the floor). A 4-resistor calibration gets the error under 0.2 % and per-trial SCRs within 0.004 µS.
3. **The MyoWare EMG is quieter than the old design:** 0.72 µV noise and under 0.6 µV of 60 Hz hum even in the worst-case preset. Its input noise and input capacitance aren't published, so these are assumptions: measure the resting noise with the electrodes on. At 2 kHz storage the EMG band is now 20–450 Hz.
4. **ERM timing is fine if you measure the motor.** The vibration lands a median of 0.4 ms from the sound, with 90 % of pulses within 2.5 ms (worst case: 6.3 ms). An LRA would be about twice as tight. The ERM's spin-up time and frequency are assumptions: record a few pulses with the LIS3DH and put the numbers in `hardware.haptic`.
5. **Motor interference is removed to 23–27 dB** using the accelerometer. Reflexes of 4 µV and up are detected, and none are reported when there is none. In `listen_*` conditions the involuntary response overlaps the pulse window, so test the reflex in `haptic_only`.
6. **Standalone timing still beats a laptop:** if a laptop played the sound with ±5 ms of playback jitter, 90 % of pulses would land within 6.8 ms; with ±20 ms it fails (21 ms).

## Files

```
run.py, run_all.py, sweep.py, check_setup.py      what you run
flake.nix, .envrc, requirements.txt               setup
scenarios/default.yaml, scenarios/presets/        settings and conditions (every unpublished number is marked ASSUMPTION)
sim/physio.py      truth: EMG parts, participant chewing, SCRs, PPG, ERM / LRA vibration
sim/firmware.py    haptic timing: STM32 plays the clip and fires the motor (or the laptop-trigger variant)
sim/spice.py       ngspice netlist: body, mains, EMG electrodes + MyoWare inputs + REF, the tinyGSR circuit
sim/chips.py       MyoWare RAW, STM32 ADC + decimation, TLA2022 + calibration, MAX30102, LIS3DH
sim/analysis.py    scoring against the truth
sim/report.py      dashboard and report
docs/schematics/   Mimicry_Hardware_Schematics.pdf: overview, power, buttons/audio, EMG, EDA, PPG, haptics
                   (python docs/schematics/draw_all.py redraws them)
```
