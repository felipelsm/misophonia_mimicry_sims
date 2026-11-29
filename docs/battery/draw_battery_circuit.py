"""Power and controls drawings for the wearable as ordered (parts list Mimicry_Parts_List_PlanB, Nov 29 version).

  python docs/battery/draw_battery_circuit.py  ->  1_power.png, 2_buttons_leds_audio.png, Mimicry_Battery_Circuit_PlanB.pdf
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import schemdraw
import schemdraw.elements as elm

OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
FS = 11
BLUE, ORANGE, GREEN, GREY, INK, RED = '#2a78d6', '#d0571f', '#1b8f63', '#6b6a66', '#1f1f1e', '#c0392b'


def T(d, xy, text, color=INK, size=FS - 1, ha='center', va='center'):
    d.add(elm.Label().at(xy).label(text, color=color, fontsize=size, halign=ha, valign=va))


def W(d, *pts, color=INK, ls='-'):
    for a, b in zip(pts[:-1], pts[1:]):
        d.add(elm.Line().at(a).to(b).color(color).linestyle(ls))


def dot(d, xy, color=INK):
    d.add(elm.Dot().at(xy).color(color))


def box(d, x0, y0, x1, y1, color=BLUE, ls='-'):
    W(d, (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), color=color, ls=ls)


def gnd(d, xy):
    d.add(elm.Ground().at(xy))


# ======================================================================= 1. power path
d = schemdraw.Drawing(show=False); d.config(unit=2.5, fontsize=FS)
T(d, (-4, 15.2), '1. Battery and power circuit (standalone: nothing connects to a laptop during a session)', size=FS + 5, ha='left')
T(d, (-4, 14.4), 'The STM32 plays the clips from flash, fires the motor and logs everything; buttons start the trials (fig. 2).  '
  'Every part shown is on the parts list.', GREY, FS - 1, ha='left')

# battery module
box(d, -3.6, 5.2, 4.6, 10.6, ORANGE)
T(d, (0.5, 10.05), 'LiPo battery module', ORANGE, FS + 1)
T(d, (0.5, 8.3), '1200 mAh LiPo + protection,\nUSB-C charger, boost converter,\non/off switch, charge LEDs\n(Amazon 2-pack)', INK, FS - 2)
T(d, (4.45, 9.0), '5V out', ORANGE, FS - 2, ha='right')
T(d, (4.45, 7.0), '3.3V out', ORANGE, FS - 2, ha='right')
T(d, (4.45, 6.0), 'GND', ORANGE, FS - 2, ha='right')
T(d, (0.5, 5.6), 'USB-C (charging only)', ORANGE, FS - 2)
W(d, (4.6, 6.0), (5.4, 6.0), (5.4, 5.2)); gnd(d, (5.4, 5.2))
W(d, (4.6, 7.0), (5.4, 7.0)); T(d, (5.6, 7.0), 'not used', GREY, FS - 2, ha='left')
# charging note
box(d, -3.6, 10.9, 6.6, 13.6, ORANGE, ls='--')
T(d, (1.5, 13.15), 'To charge (off the participant):', ORANGE, FS - 1)
T(d, (1.5, 11.9), 'switch the module off, unplug it from the wearable,\nthen plug in USB-C. Never charge while electrodes are on.\n'
  'Check its charge LEDs before each session.', INK, FS - 2)
# fuse
d.add(elm.Fuse().at((4.6, 9.0)).to((8.2, 9.0)).color(ORANGE).label('F1  PTC fuse\n0.5 A hold', fontsize=FS - 1, color=ORANGE))
# +5 V rail
W(d, (8.2, 9.0), (14.2, 9.0), color=RED); dot(d, (14.2, 9.0), RED)
T(d, (11.0, 9.4), '+5V (about 5.0-5.2 V)', RED, FS)
W(d, (14.2, 9.0), (14.2, 11.4), (15.4, 11.4), color=RED)
W(d, (14.2, 9.0), (14.2, 5.6), (15.4, 5.6), color=RED)
W(d, (14.2, 8.5), (15.4, 8.5), color=RED)
dot(d, (12.8, 9.0), RED)
d.add(elm.Capacitor(polar=True).at((12.8, 9.0)).to((12.8, 7.4)))
gnd(d, (12.8, 7.4)); T(d, (12.2, 8.2), 'C3 100 µF\n+ C4 100 nF\n(at the DRV2605L)', INK, FS - 2, ha='right')
T(d, (10.4, 6.4), 'Verify the module\'s real outputs\nwith a meter before wiring:\n5V out must be 4.75-5.25 V\n(the Nucleo 5V_EXT limit).',
  GREY, FS - 2)
# Nucleo
box(d, 15.4, 10.2, 21.2, 13.0)
T(d, (18.3, 12.5), 'Nucleo-H723ZG', BLUE, FS)
T(d, (18.3, 11.35), '+5V → 5V_EXT pin, JP2 set to 5V_EXT\n(UM2408: 5 V, 500 mA max);\nits regulator makes +3V3', INK, FS - 2)
T(d, (21.05, 10.55), '3V3 out', BLUE, FS - 2, ha='right')
W(d, (21.2, 10.55), (22.4, 10.55), color=GREEN); dot(d, (22.4, 10.55), GREEN)
T(d, (22.6, 11.0), '+3V3', GREEN, FS, ha='left')
# amp
box(d, 15.4, 7.6, 21.2, 9.4, ORANGE)
T(d, (18.3, 8.95), 'I²S amp MAX98357A (Adafruit 3006)', ORANGE, FS - 1)
T(d, (18.3, 8.15), 'VIN 5 V, audio from STM32 SAI (fig. 2)\n→ 4 Ω speaker (Adafruit 3351)', INK, FS - 2)
# DRV2605L + ERM
box(d, 15.4, 4.4, 21.2, 6.9)
T(d, (18.3, 6.4), 'DRV2605L breakout (Adafruit 2305)', ORANGE, FS - 1)
T(d, (18.3, 5.25), 'VIN 5 V, ERM mode (library 1-5)\nIN/TRIG ← STM32 GPIO,  I²C setup', INK, FS - 2)
W(d, (21.2, 5.6), (22.6, 5.6)); d.add(elm.Motor().at((22.6, 5.6)).to((22.6, 3.4)).color(ORANGE))
T(d, (23.2, 4.5), 'ERM vibrating mini motor disc\n(Adafruit 1201), 10 mm, on the masseter', ORANGE, FS - 2, ha='left')
W(d, (22.6, 3.4), (21.6, 3.4), (21.6, 4.4))
# 3V3 loads
W(d, (22.4, 10.55), (22.4, 13.6), (24.0, 13.6), color=GREEN)
W(d, (22.4, 10.55), (24.0, 10.55), color=GREEN)
box(d, 24.0, 12.3, 32.4, 14.9, ORANGE)
T(d, (28.2, 13.6), 'MyoWare 2.0 + Cable Shield (jaw EMG, analog → ADC)\nvia a 10 Ω / 10 µF supply filter and 1 kΩ / 10 nF ADC filters\nProtoCentral tinyGSR (EDA, I²C)\nMAX30102 module (PPG, I²C)',
  ORANGE, FS - 2)
box(d, 24.0, 9.7, 31.0, 11.4)
T(d, (27.5, 10.55), 'LIS3DH (Adafruit 2809, in the motor pod),\nW25Q128 flash (clips + recorded data)', ORANGE, FS - 2)
T(d, (27.5, 8.9), 'MyoWare on +3V3 = the ADC reference,\nso its output is read ratiometrically', GREY, FS - 2)
# notes
T(d, (-4, 2.4), 'Power budget (estimate): Nucleo ≈ 150 mA, speaker amp ≈ 30 mA average at listening volume, ERM pulses ≈ 10 mA average,\n'
  'sensors + flash ≈ 20 mA → ≈ 210 mA at 5 V ≈ 1.05 W. At ~85 % boost efficiency that is ≈ 0.33 A from the cell, so 1200 mAh gives about 3 h.\n'
  'The Nucleo dominates: a lower CPU clock extends it.   Rules: no USB cable to the wearable while electrodes are on (offload data\n'
  'afterwards over USB, electrodes off); charge off the participant; start each session on a full charge (there is no battery-voltage sense line).',
  GREY, FS - 2, ha='left', va='top')
d.save(OUT + '1_power.png', dpi=160)
d1 = d

# ======================================================================= 2. controls, indicators, audio
d = schemdraw.Drawing(show=False); d.config(unit=2.5, fontsize=FS)
T(d, (-6.5, 8.4), '2. Buttons, status LEDs and audio (replaces the microphone and the laptop)', size=FS + 5, ha='left')
T(d, (-6.5, 7.6), 'Each clip and its bite list live in the W25Q flash. "Start" plays the next trial of the session plan; one timer runs the '
  'audio, the motor pulses and the sensor timestamps.', GREY, FS - 1, ha='left')
box(d, -6, -4.2, 0.6, 6.6)
T(d, (-2.7, 6.1), 'Nucleo-H723ZG', BLUE, FS)
names = [('START / NEXT', 'start the next trial'), ('STOP', 'abort the trial'), ('MARK', 'log a timestamp\n(e.g. discomfort)')]
for k, (nm, what) in enumerate(names):
    y = 4.6 - 1.9 * k
    T(d, (0.45, y), f'GPIO {k + 1}', BLUE, FS - 2, ha='right')
    W(d, (0.6, y), (2.2, y)); dot(d, (2.2, y))
    d.add(elm.Button().at((2.2, y)).to((4.6, y)).color(ORANGE).label(f'SW{k + 1} {nm}', fontsize=FS - 2, color=ORANGE))
    W(d, (4.6, y), (5.4, y)); gnd(d, (5.4, y))
    T(d, (6.0, y), what, GREY, FS - 2, ha='left')
T(d, (-3.4, 3.4), 'GPIO 1-3:\ninput, internal\npull-up, falling\nedge = pressed\n(debounce 20 ms)', INK, FS - 2)
T(d, (-3.4, -0.2), 'on-board LEDs:\nLD1 green = recording\nLD2 yellow = signal\n  check failed (EMG\n  flat/noisy, no pulse)\nLD3 red = error /\n  flash full', INK, FS - 2)
T(d, (-3.4, -3.3), 'B1 user button:\n10 s electrode check', INK, FS - 2)
# audio chain
T(d, (0.45, -2.3), 'SAI1 (I²S)', BLUE, FS - 2, ha='right')
W(d, (0.6, -2.3), (3.0, -2.3))
T(d, (1.8, -1.85), 'BCLK, LRCLK, DATA', INK, FS - 2)
box(d, 3.0, -3.6, 7.6, -1.0, ORANGE)
T(d, (5.3, -1.55), 'MAX98357A', ORANGE, FS); T(d, (5.3, -2.6), 'I²S class-D amp\n(Adafruit 3006), VIN +5V\nGAIN pin sets loudness', INK, FS - 2)
W(d, (7.6, -2.3), (8.6, -2.3))
sp = d.add(elm.Speaker().at((8.6, -2.3)).color(ORANGE).anchor('in1'))
W(d, sp.in2, (7.6, sp.in2[1]))
T(d, (11.2, -2.3), '4 Ω speaker\n(Adafruit 3351),\nfixed 1 m from\nthe participant', ORANGE, FS - 2, ha='left')
T(d, (-6.5, -4.8), 'Clips: 16 kHz, 16-bit mono = 32 kB/s, so a 20 s clip is about 640 kB and 12 clips fit in a 16 MB W25Q128 next to the recorded data.\n'
  'Calibrate the volume once with a phone sound-level app (about 65-70 dB at the ear). The MyoWare has no lead-off detection, so the B1\n'
  'electrode check looks at the signal itself (EMG baseline noise, a clench, a clean PPG pulse, a sensible skin conductance) and lights LD2 if one fails.',
  GREY, FS - 2, ha='left', va='top')
d.save(OUT + '2_buttons_leds_audio.png', dpi=160)

# ======================================================================= PDF with both pages
with PdfPages(OUT + 'Mimicry_Battery_Circuit_PlanB.pdf') as pdf:
    for name in ('1_power.png', '2_buttons_leds_audio.png'):
        img = plt.imread(OUT + name)
        h, w = img.shape[:2]
        fig = plt.figure(figsize=(w / 160, h / 160), dpi=160)
        fig.add_axes([0, 0, 1, 1]).imshow(img)
        fig.axes[0].axis('off')
        pdf.savefig(fig)
        plt.close(fig)
for stale in ('power.png', 'controls.png'):
    if os.path.exists(OUT + stale):
        os.remove(OUT + stale)
print('ok')
