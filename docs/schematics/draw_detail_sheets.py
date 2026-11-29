"""Detail sheets, one per subsystem, every connection drawn as a wire (parts as ordered).

  python docs/schematics/draw_detail_sheets.py  ->  3_emg.png, 4_eda.png, 5_ppg.png, 6_haptics.png
"""
import os

import matplotlib
matplotlib.use('Agg')
import schemdraw
import schemdraw.elements as elm

OUT = os.path.dirname(os.path.abspath(__file__))
FS = 13
INK, BLUE, ORANGE, GREEN, RED, GREY, PURPLE, ISO = ('#1f1f1e', '#2a78d6', '#d0571f', '#1b8f63', '#c0392b', '#6b6a66',
                                                     '#7b4fb0', '#b8336a')


class Sheet:
    def __init__(self):
        self.d = schemdraw.Drawing(show=False)
        self.d.config(unit=2.0, fontsize=FS, lw=1.2)

    def T(self, xy, text, color=INK, size=FS, ha='center', va='center'):
        self.d.add(elm.Label().at(xy).label(text, color=color, fontsize=size, halign=ha, valign=va))

    def W(self, *pts, color=INK, ls='-'):
        for a, b in zip(pts[:-1], pts[1:]):
            self.d.add(elm.Line().at(a).to(b).color(color).linestyle(ls))

    def rect(self, x0, y0, x1, y1, color=BLUE, ls='-', lw=1.6):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            self.d.add(elm.Line().at(a).to(b).color(color).linestyle(ls).linewidth(lw))

    def box(self, x0, y0, x1, y1, title, color, sub=None, body=None):
        self.rect(x0, y0, x1, y1, color)
        self.T(((x0 + x1) / 2, y1 - 0.5), title, color, FS + 2)
        if sub:
            self.T(((x0 + x1) / 2, y1 - 1.15), sub, GREY, FS - 2)
        if body:
            self.T(body[0], body[1], INK, FS - 3)

    def pin(self, x, y, name, side, color):
        """Pin label just inside a box edge at x; side = which edge ('L' or 'R')."""
        self.T((x + 0.15, y) if side == 'L' else (x - 0.15, y), name, color, FS - 2, ha='left' if side == 'L' else 'right')

    def dot(self, xy, color=INK):
        self.d.add(elm.Dot().at(xy).color(color))

    def gnd(self, xy):
        self.d.add(elm.Ground().at(xy))

    def giso(self, xy):
        self.d.add(elm.Ground().at(xy).color(ISO))
        self.T((xy[0] + 0.35, xy[1] - 0.45), 'ISO', ISO, FS - 4, ha='left')

    def R(self, a, b, name, color=INK, loc='top'):
        self.d.add(elm.Resistor().at(a).to(b).color(color).label(name, loc=loc, fontsize=FS - 2, color=color))

    def C(self, a, b, name, color=INK, gnd=True, iso=False):
        self.d.add(elm.Capacitor().at(a).to(b).color(color))
        self.T((a[0] + 0.35, (a[1] + b[1]) / 2), name, color, FS - 3, ha='left')
        if iso:
            self.giso(b)
        elif gnd:
            self.gnd(b)

    def elec(self, xy, text, color=ORANGE):
        self.d.add(elm.Dot(open=True).at(xy).color(color))
        self.T((xy[0] + 0.4, xy[1]), text, color, FS - 1, ha='left')

    def nucleo(self, x0, y0, x1, y1, pins):
        """pins: list of (y, label) on the right edge."""
        self.box(x0, y0, x1, y1, 'NUCLEO-H723ZG', BLUE)
        for y, name in pins:
            self.pin(x1, y, name, 'R', BLUE)

    def save(self, name):
        self.d.save(os.path.join(OUT, name), dpi=150)


# ============================================================================ 3. EMG
s = Sheet()
s.T((-1, 21.6), '3. Jaw EMG: MyoWare 2.0 + Cable Shield → STM32 ADC', INK, FS + 6, ha='left')
s.T((-1, 20.8), 'Every wire drawn.  The MyoWare does the amplifying and filtering; the Nucleo only samples RAW.', GREY, FS, ha='left')
s.nucleo(0, 3, 6.5, 19, [(16, '3V3 (out)'), (14, 'GND'), (10.5, 'ADC1_INPx'), (7, 'ADC1_INPy')])
s.T((3.25, 9.2), 'EMG_RAW', BLUE, FS - 2); s.T((3.25, 5.7), 'EMG_ENV\n(optional)', BLUE, FS - 2)
# supply filter
s.W((6.5, 16), (8.5, 16), color=GREEN); s.R((8.5, 16), (11.5, 16), 'R3 10 Ω'); s.W((11.5, 16), (16, 16), color=GREEN)
s.dot((12.8, 16)); s.C((12.8, 16), (12.8, 14.4), 'C5 10 µF')
s.T((9.5, 17.2), '+3V3', GREEN, FS - 1)
s.W((6.5, 14), (7.4, 14)); s.gnd((7.4, 14))
# ADC filters
for y, rn, cn, pn in ((10.5, 'R1 1 kΩ', 'C1 10 nF', 'RAW'), (7, 'R2 1 kΩ', 'C2 10 nF', 'ENV')):
    s.W((16, y), (13.6, y)); s.R((13.6, y), (10.6, y), rn); s.W((10.6, y), (6.5, y)); s.dot((9.4, y))
    s.C((9.4, y), (9.4, y - 1.6), cn)
s.T((11.6, 4.6), 'R1/C1, R2/C2 right at the Nucleo pins:\nlimit pin current if miswired, ~16 kHz cutoff', GREY, FS - 3)
# MyoWare
s.box(16, 4.5, 24.5, 18.6, 'MyoWare 2.0', ORANGE, sub='Muscle Sensor',
      body=((21.0, 11.6), 'instrumentation amp\nG = 200\n20.8-498 Hz band-pass\n\nRAW centred at VIN/2\nENV: rectified +\nsmoothed, gain pot'))
for y, nm in ((16, '+'), (13, '−'), (10.5, 'RAW'), (7, 'ENV')):
    s.pin(16, y, nm, 'L', ORANGE)
s.W((16, 13), (15.2, 13)); s.gnd((15.2, 13))
# Cable Shield
s.box(24.5, 9.0, 29.0, 18.6, 'Cable Shield', ORANGE, sub='snaps on', body=((26.75, 12.3), '3.5 mm\nTRS jack'))
for y, nm, txt in ((16.5, 'MID (tip)', 'E1 MID: masseter, middle of the muscle belly'),
                   (14.0, 'END (ring)', 'E2 END: 2 cm along the fibres, toward the jaw angle'),
                   (11.5, 'REF (sleeve)', 'REF: LEAVE OFF (no electrode on this lead)')):
    col = RED if nm.startswith('REF') else ORANGE
    s.pin(29.0, y, nm, 'R', ORANGE); s.W((29.0, y), (31.5, y), color=col); s.elec((31.5, y), txt, col)
s.T((31.4, 9.6), '3M Red Dot 2560 Ag/AgCl snap electrodes on the cable\'s snap leads.\n'
    'Clean the skin with alcohol and let it dry; same side of the face as the motor pod.', GREY, FS - 2, ha='left')
s.rect(-1, -2.4, 47, 2.2, GREY, ls='--', lw=1.0)
s.T((-0.6, 1.8),
    'Numbers\n'
    '• Rest ≈ 3 µV, chewing 100-1000 µV at the skin → × 200 → 0.6-200 mV around 1.65 V at RAW. Clips only beyond ± 8.25 mV at the skin.\n'
    '• ADC1: 16 bit, 3.3 V reference → 1 LSB = 50 µV at RAW = 0.25 µV at the skin.\n'
    '• Firmware: ADC1 triggered by the shared timer at 8 kHz → FIR low-pass (800 Hz, 63 taps) → keep every 4th sample → 2 kHz stored (4 kB/s).\n'
    '• REF stays off: the tinyGSR\'s grounded palm electrode already sets the body\'s voltage, and a second anchor at a different voltage\n'
    '   would fight it (sheet 4). The MyoWare inputs then sit about 1.2 V below its midpoint.\n'
    '• Bench test, once: tinyGSR electrodes on the palm, MyoWare MID/END on the jaw, REF off. Clench: clean bursts on RAW, centred near 1.65 V\n'
    '   at rest = fine. RAW stuck at a rail, or no bursts = the MyoWare needs its REF; then see the EDA sheet for the options.',
    INK, FS - 2, ha='left', va='top')
s.save('3_emg.png')

# ============================================================================ 4. EDA
s = Sheet()
s.T((-1, 21.6), '4. Skin conductance (EDA): ProtoCentral tinyGSR (I²C)', INK, FS + 6, ha='left')
s.T((-1, 20.8), 'Every wire drawn.  One palm electrode sits on GND: it is the only electrode that sets the body\'s voltage.',
    GREY, FS, ha='left')
s.nucleo(0, 7.5, 6, 19, [(16, '3V3 (out)'), (14, 'GND'), (11, 'I2C1_SCL'), (9.5, 'I2C1_SDA')])
s.box(16, 7.5, 24.5, 19, 'ProtoCentral tinyGSR', ORANGE, sub='Qwiic, I²C 0x49',
      body=((20.9, 10.6), 'VCC/2 → 200 kΩ → skin → GND\nLMV324 buffers +\ngain-2 difference amp\nbaseline pot (set once)\n'
                          '1 MΩ / 100 nF → TLA2022\n12 bit, 128 sps'))
cols = {16: GREEN, 14: INK, 11: PURPLE, 9.5: PURPLE}
for y, nm, lab in ((16, 'VCC', '+3V3'), (14, 'GND', None), (11, 'SCL', 'SCL'), (9.5, 'SDA', 'SDA')):
    s.pin(16, y, nm, 'L', ORANGE); s.W((6, y), (16, y), color=cols[y])
    if lab:
        s.T((11, y + 0.4), lab, cols[y], FS - 2)
s.dot((8.5, 14)); s.gnd((8.5, 14))
s.T((11, 17.4), 'Qwiic cable, or wires to its header', GREY, FS - 2)
for y, nm, txt in ((16, 'lead (200 kΩ node)', 'palm site 1: thenar (base of the thumb)'),
                   (13, 'lead (GND)', 'palm site 2: hypothenar (little-finger side)')):
    s.pin(24.5, y, nm, 'R', ORANGE); s.W((24.5, y), (27.0, y), color=ORANGE); s.elec((27.0, y), txt)
s.T((26.8, 11.0), 'Same (non-dominant) hand, 3M 2560 Ag/AgCl electrodes.\nWhich lead goes on which site does not matter.\n'
    'Do NOT attach the MyoWare REF electrode (EMG sheet).', GREY, FS - 2, ha='left')
# why
s.rect(-1, -3.2, 22.4, 6.4, RED, ls=':', lw=1.0)
s.T((-0.6, 6.0), 'Why only one body reference', RED, FS, ha='left')
s.T((-0.6, 5.2),
    'Your body is one conductor (a few hundred Ω inside); each electrode\n'
    'connects it to the circuit through ~100 kΩ of skin.\n'
    'The tinyGSR pushes current from 1.65 V through 200 kΩ into site 1,\n'
    'through you, out of site 2 to GND, and reads the voltage at site 1.\n'
    'At 5 µS (200 kΩ): 1.65 × 200k / 400k = 0.825 V → 5 µS. Correct.\n\n'
    'If the MyoWare REF electrode also holds you at 1.65 V, a second\n'
    'current flows: mastoid → you → site 2 → GND. Site 1 then reads\n'
    '1.18 V → the tinyGSR computes 500 kΩ → 2 µS (60 % wrong), and\n'
    '7 µA DC flows through you all session. With REF off there is only\n'
    'one loop, and the reading is right (sim: 0.04 % error).',
    INK, FS - 2, ha='left', va='top')
# bench checks
s.rect(23.4, -3.2, 50, 6.4, ORANGE, ls=':', lw=1.0)
s.T((23.8, 6.0), 'Bench checks (before anyone wears it)', ORANGE, FS, ha='left')
s.d.add(elm.Dot(open=True).at((24.8, 3.6)).color(ORANGE)); s.T((24.8, 4.3), 'lead 1', ORANGE, FS - 2)
s.d.add(elm.MeterA().at((24.8, 3.6)).right().length(3.4).label('meter, µA DC', loc='bottom', fontsize=FS - 2))
s.R((28.2, 3.6), (31.4, 3.6), '200 kΩ')
s.d.add(elm.Dot(open=True).at((31.4, 3.6)).color(ORANGE)); s.T((31.4, 4.3), 'lead 2', ORANGE, FS - 2)
s.T((32.4, 3.6), '200 kΩ stands in for skin (5 µS): expect ≈ 4.1 µA\n(1.65 V / 400 kΩ). Must be under 10 µA.\n'
    'Leads shorted: ≈ 8.3 µA, the most it can ever drive.', INK, FS - 2, ha='left')
s.T((23.8, 0.6),
    '1. Baseline pot, once: with a 47 kΩ resistor (21 µS) across the leads, turn it until the\n'
    '    reading is about 0.03 V (FSR 0.512 V). That covers roughly 1.2 to 22 µS. Leave it alone.\n'
    '2. Calibration: 68k, 100k, 200k, 470k across the leads, 2 s each. The firmware fits\n'
    '    V = a / (1 + R3·G) − b (a, b, R3) and converts readings to µS. Redo it if the pot moves.\n'
    '3. Firmware picks the TLA2022 range at session start: the smallest of 0.512 / 1.024 /\n'
    '    2.048 V that keeps the reading under 80 % (a sweat response lowers the reading).\n'
    '4. If the MyoWare turns out to need its REF electrode (EMG sheet bench test): either\n'
    '    get an ISO1540 I²C isolator and power the tinyGSR from your second battery module,\n'
    '    or record EDA and EMG in separate sessions.',
    INK, FS - 2, ha='left', va='top')
s.save('4_eda.png')

# ============================================================================ 5. PPG
s = Sheet()
s.T((-1, 21.6), '5. PPG / heart rate: MAX30102 module (I²C)', INK, FS + 6, ha='left')
s.T((-1, 20.8), 'Optical only: nothing electrical touches the skin.', GREY, FS, ha='left')
s.nucleo(0, 5, 6, 19, [(16, '3V3 (out)'), (14, 'GND'), (11.5, 'I2C1_SCL'), (10, 'I2C1_SDA'), (8, 'EXTI (pull-up)')])
s.box(16, 5, 25, 19, 'MAX30102 module', ORANGE, sub='Amazon heart-rate module',
      body=((21.2, 9.9), 'red + IR LEDs, photodiode\n18-bit ADC, ambient light\ncancellation (up to 200 µA)\nI²C 0x57\n\n'
                         'typical board: 1.8 V + 3.3 V\nregulators and I²C pull-ups'))
cols = {16: GREEN, 14: INK, 11.5: PURPLE, 10: PURPLE, 8: PURPLE}
for y, nm, lab in ((16, 'VIN', '+3V3'), (14, 'GND', None), (11.5, 'SCL', 'SCL'), (10, 'SDA', 'SDA'), (8, 'INT', 'PPG_INT')):
    s.pin(16, y, nm, 'L', ORANGE); s.W((6, y), (16, y), color=cols[y])
    if lab:
        s.T((11, y + 0.4), lab, cols[y], FS - 2)
s.dot((8.5, 14)); s.gnd((8.5, 14))
s.T((25.6, 17.6), 'Finger', ORANGE, FS + 1, ha='left')
s.T((25.6, 15.4), 'index fingertip of the non-dominant hand resting on the\nsensor window; strap just snug (pressing hard\n'
    'blanches the skin); black tape or cloth over it against\nroom light; hand still and at heart level.', INK, FS - 2, ha='left')
s.rect(25.4, 5.2, 46, 12.6, RED, ls=':', lw=1.0)
s.T((25.8, 12.1), 'Check before wiring: where do its I²C pull-ups go?', RED, FS, ha='left')
s.R((28.2, 10.6), (28.2, 8.0), '4.7 kΩ ?', RED, loc='bottom')
s.T((28.2, 11.0), 'module rail', RED, FS - 2); s.T((28.2, 7.6), 'SDA / SCL', RED, FS - 2)
s.T((30.0, 9.0), 'Power the module alone from 3.3 V and measure SDA to GND:\n'
    '• about 3.3 V: fine, wire it as drawn.\n'
    '• about 1.8 V: its pull-ups go to 1.8 V. Remove those two\n'
    '   resistors; the other breakouts\' pull-ups to 3.3 V take over.\n'
    '   (MAX30102 pins tolerate up to 6 V and read high above 1.26 V.)', INK, FS - 2, ha='left')
s.rect(-1, 0.6, 46, 3.6, GREY, ls='--', lw=1.0)
s.T((-0.6, 3.2),
    'Firmware settings\n'
    '• SpO2 mode (red + IR; heart-rate mode uses red only), 100 sps, pulse width 411 µs (18 bit), ADC range 16384 nA.\n'
    '• LED current about 7 mA to start; adjust so the DC level sits near mid-scale.\n'
    '• FIFO almost-full interrupt on INT → read in bursts; time-stamp with the shared timer. 6 bytes per sample = 600 B/s.',
    INK, FS - 2, ha='left', va='top')
s.save('5_ppg.png')

# ============================================================================ 6. haptics
s = Sheet()
s.T((-1, 21.6), '6. Haptics: DRV2605L + ERM disc, with the LIS3DH in the motor pod', INK, FS + 6, ha='left')
s.T((-1, 20.8), 'The DRV2605L stays on the main board; the pod (dashed) is taped on the masseter.', GREY, FS, ha='left')
s.nucleo(0, 8, 6, 19, [(14, 'I2C1_SCL'), (12.5, 'I2C1_SDA'), (11, 'GPIO out')])
s.T((3, 9.8), 'HAPTIC_TRIG', BLUE, FS - 2)
s.box(14, 9, 21, 19, 'DRV2605L', ORANGE, sub='Adafruit 2305, I²C 0x5A')
for y, nm in ((17.5, 'VIN'), (16, 'GND'), (14, 'SCL'), (12.5, 'SDA'), (11, 'IN/TRIG')):
    s.pin(14, y, nm, 'L', ORANGE)
s.pin(21, 15.5, 'OUT+', 'R', ORANGE); s.pin(21, 13.5, 'OUT−', 'R', ORANGE)
# +5V and decoupling
s.W((8.4, 17.5), (14, 17.5), color=RED); s.T((8.1, 17.5), '+5V', RED, FS - 1, ha='right')
s.dot((10.4, 17.5), RED); s.C((10.4, 17.5), (10.4, 15.9), 'C3\n100 µF')
s.dot((12.2, 17.5), RED); s.C((12.2, 17.5), (12.2, 15.9), 'C4\n100 nF')
s.W((14, 16), (13.5, 16)); s.gnd((13.5, 16))
# I2C bus and trigger
s.W((6, 14), (14, 14), color=PURPLE); s.dot((9.0, 14), PURPLE); s.W((9.0, 14), (9.0, 4.4), (30, 4.4), color=PURPLE)
s.W((6, 12.5), (14, 12.5), color=PURPLE); s.dot((10.4, 12.5), PURPLE); s.W((10.4, 12.5), (10.4, 3.0), (30, 3.0), color=PURPLE)
s.W((6, 11), (14, 11), color=BLUE)
s.T((7.5, 14.4), 'SCL', PURPLE, FS - 2); s.T((7.5, 12.9), 'SDA', PURPLE, FS - 2)
# pod
s.rect(26, 0.6, 44, 18.6, ORANGE, ls='--', lw=1.0)
s.T((35, 18.1), 'motor pod (on the masseter)', ORANGE, FS + 1)
s.W((21, 15.5), (31, 15.5), color=ORANGE); s.W((21, 13.5), (31, 13.5), color=ORANGE)
s.d.add(elm.Motor().at((31, 15.5)).to((31, 13.5)).color(ORANGE))
s.T((32.0, 14.5), 'ERM disc (Adafruit 1201)\nred → OUT+, blue → OUT−', ORANGE, FS - 1, ha='left')
s.box(30, 1.2, 37, 7.8, 'LIS3DH', ORANGE, sub='Adafruit 2809, I²C 0x18')
for y, nm in ((5.8, 'VIN'), (5.1, 'GND'), (4.4, 'SCL'), (3.0, 'SDA')):
    pass
s.pin(30, 6.0, 'VIN', 'L', ORANGE); s.pin(30, 5.2, 'GND', 'L', ORANGE); s.pin(30, 4.4, 'SCL', 'L', ORANGE); s.pin(30, 3.0, 'SDA', 'L', ORANGE)
s.W((30, 6.0), (27.6, 6.0), color=GREEN); s.T((27.4, 6.0), '+3V3', GREEN, FS - 2, ha='right')
s.W((30, 5.2), (28.6, 5.2)); s.gnd((28.6, 5.2))
s.T((37.6, 5.4), 'glued to the back of\nthe disc: it feels the\nsame vibration', GREY, FS - 2, ha='left')
s.T((35, 10.6), '6 wires to the pod (30 AWG, ~50 cm): +3V3, GND, SCL, SDA,\nOUT+, OUT−.  Twist SCL and SDA each with a GND or\n'
    'keep them apart from OUT±.  Heat-shrink / tape: no bare\nmetal on the skin.', INK, FS - 2)
s.rect(-1, -3.8, 44, 0.2, GREY, ls='--', lw=1.0)
s.T((-0.6, -0.2),
    'Settings\n'
    '• DRV2605L: ERM library (1-5), rated / overdrive voltage for the 1201 (runs 2-5 V), auto-calibrate once with the motor mounted.\n'
    '• Mode: external trigger, level: HAPTIC_TRIG high = drive, so the pulse lasts as long as the GPIO is high (60 ms). Load a long buzz effect.\n'
    '• The firmware fires each pulse early by the trigger → 50 % vibration delay you measure on the bench, so the vibration lands on the sound.\n'
    '• LIS3DH: 1344 Hz, ± 2 g, FIFO read in bursts. It confirms every pulse, times it, and is the reference for removing motor interference.\n'
    '• I²C over ~50 cm of thin wire: if you see errors, drop the bus to 100 kHz.',
    INK, FS - 2, ha='left', va='top')
s.save('6_haptics.png')
print('saved')
