import schemdraw
import schemdraw.elements as elm
import matplotlib
matplotlib.use('Agg')
OUT = __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/'
FS = 11
BLUE, ORANGE, GREEN, GREY, INK, RED = '#2a78d6', '#d0571f', '#1b8f63', '#6b6a66', '#1f1f1e', '#c0392b'


def T(d, xy, text, color=INK, size=FS - 1, ha='center', va='center'):
    d.add(elm.Label().at(xy).label(text, color=color, fontsize=size, halign=ha, valign=va))


def W(d, *pts, color=INK, ls='-'):
    for a, b in zip(pts[:-1], pts[1:]):
        d.add(elm.Line().at(a).to(b).color(color).linestyle(ls))


def R(d, a, b, name, color=INK, side='top'):
    d.add(elm.Resistor().at(a).to(b).color(color).label(name, loc=side, fontsize=FS - 1, color=color))


def C(d, a, b, name, color=INK, side='top'):
    d.add(elm.Capacitor().at(a).to(b).color(color).label(name, loc=side, fontsize=FS - 1, color=color))


def dot(d, xy, color=INK):
    d.add(elm.Dot().at(xy).color(color))


def box(d, x0, y0, x1, y1, color=BLUE, ls='-'):
    W(d, (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), color=color, ls=ls)


def gnd(d, xy):
    d.add(elm.Ground().at(xy))


# ======================================================================= power path
d = schemdraw.Drawing(show=False); d.config(unit=2.5, fontsize=FS)
T(d, (-4, 15.2), '1. Battery and power circuit (standalone: nothing connects to a laptop during a session)', size=FS + 5, ha='left')
T(d, (-4, 14.4), 'The STM32 plays the clips from flash, fires the motor and logs everything; buttons start the trials (fig. 2).  '
  'Every part shown is on the parts list.', GREY, FS - 1, ha='left')

# battery + connector
d.add(elm.BatteryCell().at((0, 4.8)).to((0, 7.6)).color(ORANGE))
T(d, (0.6, 4.7), 'BT1  LiPo 3.7 V, 1200 mAh\n(Adafruit 258), built-in protection:\nover-charge, 3.0 V cut-off, short', ORANGE, FS - 2, ha='left')
W(d, (0, 7.6), (0, 8.5), (1.0, 8.5)); W(d, (0, 4.8), (0, 4.0)); gnd(d, (0, 4.0))
d.add(elm.Dot(open=True).at((1.0, 8.5)))
T(d, (1.0, 9.1), 'J1  JST-PH', INK, FS - 1)
W(d, (1.0, 8.5), (2.0, 8.5))
# charging note box
box(d, -3.6, 10.2, 3.0, 13.4, ORANGE, ls='--')
T(d, (-0.3, 12.95), 'To charge (off the participant):', ORANGE, FS - 1)
T(d, (-0.3, 11.7), 'unplug J1, plug the battery into the\nAdafruit Micro-LiPo USB-C charger\n(MCP73831, set to 500 mA).\nOne plug = it can never charge while worn.', INK, FS - 2)
# switch, fuse
d.add(elm.Switch().at((2.0, 8.5)).to((4.6, 8.5)).color(ORANGE).label('S1 ON/OFF\nE-Switch EG2201A', fontsize=FS - 1, color=ORANGE))
d.add(elm.Fuse().at((4.6, 8.5)).to((7.2, 8.5)).color(ORANGE).label('F1  PTC fuse\n0.5 A hold', fontsize=FS - 1, color=ORANGE))
W(d, (7.2, 8.5), (9.2, 8.5)); dot(d, (8.0, 8.5))
T(d, (8.0, 9.0), 'VBAT 3.0-4.2 V', INK, FS - 1)
# battery monitor
R(d, (8.0, 8.5), (8.0, 6.3), 'R1 100k', side='top')
dot(d, (8.0, 6.3)); R(d, (8.0, 6.3), (8.0, 4.1), 'R2 100k', side='top'); gnd(d, (8.0, 4.1))
W(d, (8.0, 6.3), (9.0, 6.3)); C(d, (9.0, 6.3), (9.0, 4.1), 'C1 100n', side='bottom'); gnd(d, (9.0, 4.1))
W(d, (8.0, 6.3), (7.0, 6.3))
T(d, (6.9, 6.3), 'VBAT ÷ 2 → STM32 ADC\n(record only above 3.4 V)', BLUE, FS - 2, ha='right')
# PowerBoost
box(d, 9.2, 6.6, 13.0, 10.2, ORANGE)
T(d, (11.1, 9.55), 'PowerBoost 500 Basic', ORANGE, FS)
T(d, (11.1, 7.85), '(TPS61090 boost)\n5.2 V, up to ~1 A\nfrom a LiPo', INK, FS - 2)
T(d, (9.35, 8.85), 'BAT', ORANGE, FS - 2, ha='left'); T(d, (12.85, 8.85), '5V', ORANGE, FS - 2, ha='right')
T(d, (10.0, 6.95), 'LB', ORANGE, FS - 2); T(d, (12.2, 6.95), 'GND', ORANGE, FS - 2)
W(d, (10.0, 6.6), (10.0, 4.2), (10.4, 4.2)); T(d, (10.5, 4.2), 'LB → STM32 GPIO\n(low = battery < 3.2 V)', BLUE, FS - 2, ha='left')
W(d, (12.2, 6.6), (12.2, 6.0)); gnd(d, (12.2, 6.0))
# +5 V rail
W(d, (13.0, 8.5), (14.2, 8.5), color=RED); dot(d, (14.2, 8.5), RED)
T(d, (13.7, 8.9), '+5V', RED, FS)
W(d, (14.2, 8.5), (14.2, 11.4), (15.4, 11.4), color=RED)
W(d, (14.2, 8.5), (14.2, 5.6), (15.4, 5.6), color=RED)
W(d, (14.2, 8.5), (15.4, 8.5), color=RED)
# Nucleo
box(d, 15.4, 10.2, 21.2, 13.0)
T(d, (18.3, 12.5), 'Nucleo-H723ZG', BLUE, FS)
T(d, (18.3, 11.35), '+5V → 5V_EXT pin, JP2 set to 5V_EXT\n(UM2408: 5 V, 500 mA max);\nits regulator makes +3V3', INK, FS - 2)
T(d, (21.05, 10.55), '3V3 out', BLUE, FS - 2, ha='right')
W(d, (21.2, 10.55), (22.4, 10.55), color=GREEN); dot(d, (22.4, 10.55), GREEN)
T(d, (22.6, 11.0), '+3V3', GREEN, FS, ha='left')
# DRV2605L + LRA
box(d, 15.4, 4.4, 21.2, 6.9)
T(d, (18.3, 6.4), 'DRV2605L breakout (Adafruit 2305)', ORANGE, FS - 1)
T(d, (18.3, 5.25), 'VIN = 5 V (headroom for the LRA)\nIN/TRIG ← STM32 GPIO,  I²C setup', INK, FS - 2)
W(d, (21.2, 5.6), (22.6, 5.6)); d.add(elm.Motor().at((22.6, 5.6)).to((22.6, 3.4)).color(ORANGE))
T(d, (23.2, 4.5), 'LRA Vybronics VG1040003D\n170 Hz, 10 mm, on the masseter', ORANGE, FS - 2, ha='left')
W(d, (22.6, 3.4), (21.6, 3.4), (21.6, 4.4))
# optional VLED
box(d, 15.4, 7.6, 21.2, 9.4, ORANGE)
T(d, (18.3, 8.95), 'I²S amp MAX98357A (Adafruit 3006)', ORANGE, FS - 1)
T(d, (18.3, 8.15), 'VIN 5 V, audio from STM32 SAI (fig. 2)\n→ 4 Ω speaker (Adafruit 3351)', INK, FS - 2)
# 3V3 loads
W(d, (22.4, 10.55), (22.4, 13.6), (24.0, 13.6), color=GREEN)
W(d, (22.4, 10.55), (24.0, 10.55), color=GREEN)
box(d, 24.0, 12.8, 30.0, 14.4, ORANGE)
T(d, (27.0, 13.6), 'ProtoCentral MAX30001 (jaw EMG, SPI)\nSparkFun MAX30101 (PPG, I²C)\nGrove GSR (EDA, analog → ADC)', ORANGE, FS - 2)
box(d, 24.0, 9.7, 30.0, 11.4)
T(d, (27.0, 10.55), 'LIS3DH (Adafruit 2809, in the motor pod),\nW25Q flash (clips + recorded data)', ORANGE, FS - 2)
# notes
T(d, (-4, 2.4), 'Power budget (estimate): Nucleo ≈ 150 mA, speaker amp ≈ 30 mA average at listening volume, LRA pulses ≈ 4 mA average,\n'
  'sensor boards + flash ≈ 15 mA → ≈ 200 mA at 5 V ≈ 1 W. At ~85 % boost efficiency that is ≈ 0.33 A from the LiPo, so 1200 mAh gives about 3 h. Grove GSR on +3V3 = the ADC reference.\n'
  'The Nucleo dominates: a lower CPU clock extends it.   Rules: no USB cable to the wearable while electrodes are on (offload data\n'
  'afterwards over USB, electrodes off); charge off the participant; stop recording below VBAT = 3.4 V.',
  GREY, FS - 2, ha='left', va='top')
d.save(OUT + 'power.png', dpi=160)

# ======================================================================= controls, indicators, audio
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
T(d, (-3.4, -0.2), 'on-board LEDs:\nLD1 green = recording\nLD2 yellow = electrode\n  off (MAX30001\n  lead-off detect)\nLD3 red = battery low', INK, FS - 2)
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
  'Calibrate the volume once with a phone sound-level app (about 65-70 dB at the ear). Electrode lead-off detection lights LD2 before you start.',
  GREY, FS - 2, ha='left', va='top')
d.save(OUT + 'controls.png', dpi=160)
print('ok')
