"""One-sheet schematic of the wearable as ordered (parts list Mimicry_Parts_List_PlanB, Nov 29 version).

Hardware: Nucleo-H723ZG, MyoWare 2.0 + Cable Shield (jaw EMG, analog), ProtoCentral tinyGSR (EDA, I2C),
MAX30102 module (PPG, I2C), LIS3DH, DRV2605L + ERM disc motor, MAX98357A + speaker, W25Q128 flash,
LiPo battery module (USB-C charging, 5 V output), PTC fuse, buttons.
The MyoWare REF electrode is left OFF: the tinyGSR holds one palm electrode at ground, and two electrodes
holding the body at different voltages would fight (EDA error + DC current through the body). With REF off,
the tinyGSR's palm electrode is the body's only reference. The simulator (sim/) models exactly this circuit.

Wires inside a block are drawn; connections between blocks use net labels (same name = connected).
Run:  python docs/schematics/draw_unified_schematic.py   ->  Mimicry_Unified_Schematic.png / .pdf
"""
import os

import matplotlib
matplotlib.use('Agg')
import schemdraw
import schemdraw.elements as elm

OUT = os.path.dirname(os.path.abspath(__file__))
FS = 15
INK, BLUE, ORANGE, GREEN, RED, GREY, PURPLE = '#1f1f1e', '#2a78d6', '#d0571f', '#1b8f63', '#c0392b', '#6b6a66', '#7b4fb0'
ISO = '#b8336a'
NET_COL = {'+5V': RED, '+3V3': GREEN, 'GND': INK, '+3V3_ISO': ISO, 'GND_ISO': ISO, 'SCL_ISO': ISO,
           'SDA_ISO': ISO, '5V_ISO': ISO}

d = schemdraw.Drawing(show=False)
d.config(unit=2.0, fontsize=FS, lw=1.1)


def T(xy, text, color=INK, size=FS, ha='center', va='center'):
    d.add(elm.Label().at(xy).label(text, color=color, fontsize=size, halign=ha, valign=va))


def W(*pts, color=INK, ls='-'):
    for a, b in zip(pts[:-1], pts[1:]):
        d.add(elm.Line().at(a).to(b).color(color).linestyle(ls))


def rect(x0, y0, x1, y1, color=BLUE, ls='-', lw=None):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        e = elm.Line().at(a).to(b).color(color).linestyle(ls)
        if lw:
            e = e.linewidth(lw)
        d.add(e)


def dot(xy, color=INK):
    d.add(elm.Dot().at(xy).color(color))


def gnd(xy):
    d.add(elm.Ground().at(xy))


def net(xy, name, side):
    """Net label at the end of a stub; side 'L' or 'R' = which way the text extends."""
    if name == 'GND':
        gnd(xy)
        return
    T((xy[0] + (0.15 if side == 'R' else -0.15), xy[1]), name, NET_COL.get(name, PURPLE), FS - 1,
      ha='left' if side == 'R' else 'right')


def block(x0, y_top, w, title, left=(), right=(), color=ORANGE, sub=None, pitch=0.85, stub=1.1):
    """Box with pins; left/right are lists of (pin, net or None). Returns ({pin: stub end}, bottom y)."""
    rows = max(len(left), len(right))
    h = 1.6 + rows * pitch + (0.7 if sub else 0)
    y0 = y_top - h
    rect(x0, y0, x0 + w, y_top, color, lw=1.6)
    T((x0 + w / 2, y_top - 0.45), title, color, FS + 1)
    if sub:
        T((x0 + w / 2, y_top - 1.0), sub, GREY, FS - 2)
    ends = {}
    top = y_top - (1.5 if sub else 1.0) - 0.35
    for side, pins in (('L', left), ('R', right)):
        for i, (pin, n) in enumerate(pins):
            y = top - i * pitch
            xe = x0 - stub if side == 'L' else x0 + w + stub
            W((x0 if side == 'L' else x0 + w, y), (xe, y), color=color)
            T((x0 + 0.15, y) if side == 'L' else (x0 + w - 0.15, y), pin, color, FS - 2, ha='left' if side == 'L' else 'right')
            ends[pin] = (xe, y)
            if n:
                net((xe, y), n, side)
    return ends, y0


# =========================================================================== title
T((-1, 47.6), 'Mimicry wearable: unified schematic', INK, FS + 8, ha='left')
T((-1, 46.6), 'Battery powered; nothing connects to a laptop during a session.  Same net name = connected.  '
  'Nucleo pins are labeled by function: assign the actual pins in STM32CubeMX (suggestions in the notes).',
  GREY, FS, ha='left')

# =========================================================================== 1. power
rect(-1, 26.5, 21, 45.6, GREY, ls='--')
T((0, 45.1), '1  Power', GREY, FS + 3, ha='left')
bm, bm_y0 = block(1.0, 41.0, 8.4, 'LiPo battery module', left=[],
                  right=[('5V out', None), ('3.3V out', None), ('GND', 'GND')],
                  sub='1200 mAh, USB-C charging, on/off switch', pitch=1.0)
T((5.2, bm_y0 + 0.8), 'USB-C (charging only)', ORANGE, FS - 2)
x5 = bm['5V out'][0]
d.add(elm.Fuse().at(bm['5V out']).to((x5 + 3.0, bm['5V out'][1])).color(ORANGE)
      .label('F1  PTC 0.5 A', fontsize=FS - 1, color=ORANGE))
W((x5 + 3.0, bm['5V out'][1]), (x5 + 3.6, bm['5V out'][1])); net((x5 + 3.6, bm['5V out'][1]), '+5V', 'R')
T((bm['3.3V out'][0] + 0.2, bm['3.3V out'][1]), 'not used (sensors run from the\nNucleo\'s 3V3 = ADC reference)',
  GREY, FS - 3, ha='left')
rect(0, 27.0, 20.2, 32.6, ORANGE, ls=':')
T((10.1, 32.0), 'Charging, OFF the participant only', ORANGE, FS)
T((10.1, 29.8), 'Unplug the module from the wearable (or switch it off and remove it)\n'
  'before plugging in USB-C. Never charge while electrodes are on.\n'
  'Check its charge LEDs before every session; the design has no\n'
  'battery-voltage sense line. Verify the module\'s real pinout first.', INK, FS - 2)
T((0.2, 43.9), 'Rails:', INK, FS, ha='left')
T((2.0, 43.9), '+5V  (module, through F1) → Nucleo 5V_EXT, DRV2605L, MAX98357A', RED, FS - 1, ha='left')
T((2.0, 43.0), '+3V3 (Nucleo regulator) → MyoWare, tinyGSR, MAX30102, LIS3DH, W25Q', GREEN, FS - 1, ha='left')
T((2.0, 42.1), 'GND  common, one star point at the Nucleo', INK, FS - 1, ha='left')

# =========================================================================== 2. MCU
rect(22, 1.0, 39.0, 45.6, GREY, ls='--')
T((23, 45.1), '2  Microcontroller', GREY, FS + 3, ha='left')
left = [('5V_EXT', '+5V'), ('GND', 'GND'), ('3V3 out', '+3V3'), (None, None),
        ('ADC1 in (8 kHz)', 'EMG_RAW'), ('ADC1 in', 'EMG_ENV'), (None, None),
        ('GPIO in, pull-up', 'BTN_START'), ('GPIO in, pull-up', 'BTN_STOP'), ('GPIO in, pull-up', 'BTN_MARK')]
right = [('I2C1_SCL', 'SCL'), ('I2C1_SDA', 'SDA'), ('EXTI', 'PPG_INT'), ('GPIO out', 'HAPTIC_TRIG'), (None, None),
         ('SPI1_SCK', 'FL_SCK'), ('SPI1_MISO', 'FL_MISO'), ('SPI1_MOSI', 'FL_MOSI'), ('GPIO out', 'FL_CS'), (None, None),
         ('SAI1_SCK_A', 'I2S_BCLK'), ('SAI1_FS_A', 'I2S_LRC'), ('SAI1_SD_A', 'I2S_DIN')]
x0, ytop, w, pitch = 26.5, 43.5, 8.0, 1.05
h = 2.2 + max(len(left), len(right)) * pitch
rect(x0, ytop - h, x0 + w, ytop, BLUE, lw=1.8)
T((x0 + w / 2, ytop - 0.55), 'NUCLEO-H723ZG', BLUE, FS + 3)
T((x0 + w / 2, ytop - 1.25), 'STM32H723ZG, 550 MHz', GREY, FS - 1)
for side, pins in (('L', left), ('R', right)):
    for i, (pin, n) in enumerate(pins):
        if pin is None:
            continue
        y = ytop - 2.2 - i * pitch
        xe = x0 - 1.2 if side == 'L' else x0 + w + 1.2
        W((x0 if side == 'L' else x0 + w, y), (xe, y), color=BLUE)
        T((x0 + 0.15, y) if side == 'L' else (x0 + w - 0.15, y), pin, BLUE, FS - 2, ha='left' if side == 'L' else 'right')
        net((xe, y), n, side)
ybot = ytop - h
T((x0 + w / 2, ybot - 1.9), 'on board:\nB1 user button (PC13): 10 s electrode check\n'
  'LD1 green (PB0) = recording\nLD2 yellow (PE1) = signal check failed\nLD3 red (PB14) = error / flash full', INK, FS - 2)
T((x0 + w / 2, ybot - 4.4), 'ST-LINK USB: programming and data offload\nonly, never while electrodes are on', RED, FS - 2)
for k, (nm, nt) in enumerate([('SW1', 'BTN_START'), ('SW2', 'BTN_STOP'), ('SW3', 'BTN_MARK')]):
    y = 9.0 - 2.2 * k
    gnd((23.0, y - 0.6))
    d.add(elm.Button().at((23.0, y + 1.2)).to((23.0, y - 0.6)).color(ORANGE))
    W((23.0, y + 1.2), (23.6, y + 1.2)); net((23.6, y + 1.2), nt, 'R')
    T((22.7, y + 0.3), nm, ORANGE, FS - 2, ha='right')
T((25.6, 2.0), 'START/NEXT, STOP, MARK', ORANGE, FS - 3)
# ADC input filters, placed right at the Nucleo pins
T((30.5, 21.2), 'ADC input filters (at the Nucleo pins)', INK, FS - 1)
for k, (src, dst, rn, cn) in enumerate([('MYO_RAW', 'EMG_RAW', 'R1  1 kΩ', 'C1 10 nF'), ('MYO_ENV', 'EMG_ENV', 'R2  1 kΩ', 'C2 10 nF')]):
    y = 19.4 - 4.0 * k
    net((25.6, y), src, 'L')
    d.add(elm.Resistor().at((25.6, y)).to((28.6, y)).label(rn, fontsize=FS - 2))
    dot((29.4, y)); W((28.6, y), (31.2, y)); net((31.2, y), dst, 'R')
    d.add(elm.Capacitor().at((29.4, y)).to((29.4, y - 1.6)))
    gnd((29.4, y - 1.6)); T((29.8, y - 0.8), cn, INK, FS - 2, ha='left')
T((30.5, 11.6), 'limits pin current if miswired; ~16 kHz cutoff,\nso the 20-500 Hz EMG band is untouched', GREY, FS - 3)

# =========================================================================== 3. sensors
rect(40, 18.2, 84, 45.6, GREY, ls='--')
T((41, 45.1), '3  Sensors', GREY, FS + 3, ha='left')
# MyoWare 2.0 + Cable Shield
my, _ = block(44.5, 44.0, 8.2, 'MyoWare 2.0 + Cable Shield', left=[('+ (VIN)', 'MYO_VIN'), ('− (GND)', 'GND'), ('RAW', 'MYO_RAW'),
                                                                  ('ENV', 'MYO_ENV')],
              right=[('MID (tip)', None), ('END (ring)', None), ('REF (sleeve)', None)], sub='jaw EMG, analog outputs')
for k, nm in (('MID (tip)', 'masseter, middle'), ('END (ring)', 'masseter, end')):
    d.add(elm.Dot(open=True).at(my[k]).color(ORANGE)); T((my[k][0] + 0.4, my[k][1]), nm, ORANGE, FS - 1, ha='left')
d.add(elm.Dot(open=True).at(my['REF (sleeve)']).color(RED))
T((my['REF (sleeve)'][0] + 0.4, my['REF (sleeve)'][1]), 'LEAVE OFF (see notes)', RED, FS - 1, ha='left')
T((57.5, 36.2), '3.5 mm TRS cable to 3 Ag/AgCl snap electrodes.\nRAW is centered at about VIN/2: sample 8 kHz, store 2 kHz.\n'
  'ENV is the smoothed envelope (optional).', GREY, FS - 3)
# tinyGSR
tg, _ = block(44.5, 33.4, 8.2, 'ProtoCentral tinyGSR', left=[('VCC', '+3V3'), ('GND', 'GND'), ('SCL', 'SCL'), ('SDA', 'SDA')],
              right=[('RA', None), ('RL', None)], sub='EDA, TLA2022 ADC, I²C 0x49')
for k in ('RA', 'RL'):
    d.add(elm.Dot(open=True).at(tg[k]).color(ORANGE))
T((tg['RA'][0] + 0.4, (tg['RA'][1] + tg['RL'][1]) / 2), '2 Ag/AgCl electrodes\n(palm, one hand)', ORANGE, FS - 1, ha='left')
T((48.6, 25.6), 'Qwiic. Powered from +3V3: skin current stays under 8.25 µA.\n'
  'One of its palm electrodes is on GND: that electrode is\nthe body\'s only reference (MyoWare REF left off).', GREY, FS - 3)
# MyoWare supply filter
T((58.6, 30.0), 'MyoWare supply filter', INK, FS - 1)
net((55.6, 28.6), '+3V3', 'L')
d.add(elm.Resistor().at((55.6, 28.6)).to((58.6, 28.6)).label('R3  10 Ω', fontsize=FS - 2))
dot((59.4, 28.6)); W((58.6, 28.6), (60.6, 28.6)); net((60.6, 28.6), 'MYO_VIN', 'R')
d.add(elm.Capacitor().at((59.4, 28.6)).to((59.4, 27.0)))
gnd((59.4, 27.0)); T((59.8, 27.8), 'C5 10 µF', INK, FS - 2, ha='left')
T((56.0, 26.6), 'keeps digital noise\noff the MyoWare', GREY, FS - 3)
T((61.5, 20.6), 'Why the MyoWare REF electrode stays off: the tinyGSR holds one palm electrode at 0 V; the REF\n'
  'electrode would hold the body at the MyoWare\'s reference. Two anchors at different voltages fight:\n'
  'sim gives 61 % EDA error and 7 µA DC through the body. One anchor: 0.04 % error, no extra current.',
  RED, FS - 3)
# W25Q
block(67.0, 44.0, 6.6, 'W25Q128 flash', left=[('VIN', '+3V3'), ('GND', 'GND'), ('SCK', 'FL_SCK'), ('MISO', 'FL_MISO'),
                                              ('MOSI', 'FL_MOSI'), ('CS', 'FL_CS')], sub='Adafruit 5634, 16 MB')
T((70.3, 36.0), 'clips, bite lists, session plan,\nrecorded data (littlefs + USB MSC)', GREY, FS - 2)
# MAX30102 module
block(67.0, 33.4, 6.6, 'MAX30102 module', left=[('VIN', '+3V3'), ('GND', 'GND'), ('SCL', 'SCL'), ('SDA', 'SDA'), ('INT', 'PPG_INT')],
      sub='PPG / heart rate, I²C 0x57')
T((74.4, 30.2), 'fingertip; check your\nmodule\'s chip and pin\nlabels (most are\nMAX30102)', GREY, FS - 3, ha='left')

# =========================================================================== 4. haptics + audio
rect(40, 1.0, 84, 17.6, GREY, ls='--')
T((41, 17.1), '4  Haptics and audio', GREY, FS + 3, ha='left')
dv, _ = block(44.5, 16.0, 7.0, 'DRV2605L', left=[('VIN', '+5V'), ('GND', 'GND'), ('SCL', 'SCL'), ('SDA', 'SDA'), ('IN/TRIG', 'HAPTIC_TRIG')],
              right=[('OUT+', None), ('OUT−', None)], sub='Adafruit 2305, ERM mode, I²C 0x5A')
xo = dv['OUT+'][0]
W(dv['OUT+'], (xo + 0.6, dv['OUT+'][1])); W(dv['OUT−'], (xo + 0.6, dv['OUT−'][1]))
d.add(elm.Motor().at((xo + 0.6, dv['OUT+'][1])).to((xo + 0.6, dv['OUT−'][1])).color(ORANGE))
T((xo + 1.4, (dv['OUT+'][1] + dv['OUT−'][1]) / 2), 'ERM vibration disc\n(Adafruit 1201)', ORANGE, FS - 1, ha='left')
# +5V bulk decoupling next to the DRV2605L / amp
T((58.6, 11.2), '+5V decoupling, at the DRV2605L', INK, FS - 1)
net((56.6, 10.0), '+5V', 'L')
W((56.6, 10.0), (60.4, 10.0)); dot((57.6, 10.0)); dot((59.6, 10.0))
for x, lab, ha in ((57.6, 'C3 100 µF', 'right'), (59.6, 'C4 100 nF', 'left')):
    d.add(elm.Capacitor().at((x, 10.0)).to((x, 8.4)))
    gnd((x, 8.4)); T((x + (-0.35 if ha == 'right' else 0.35), 9.2), lab, INK, FS - 2, ha=ha)
T((58.6, 6.9), 'covers the ERM start-up surge', GREY, FS - 3)
block(44.5, 8.2, 7.0, 'LIS3DH', left=[('VIN', '+3V3'), ('GND', 'GND'), ('SCL', 'SCL'), ('SDA', 'SDA')], sub='Adafruit 2809, I²C 0x18')
T((55.2, 4.4), 'motor pod: disc motor stuck to the LIS3DH,\n30 AWG wires, taped on the masseter', ORANGE, FS - 2, ha='left')
amp, _ = block(67.0, 16.0, 7.0, 'MAX98357A amp', left=[('VIN', '+5V'), ('GND', 'GND'), ('BCLK', 'I2S_BCLK'), ('LRC', 'I2S_LRC'),
                                                     ('DIN', 'I2S_DIN'), ('GAIN', None), ('SD', None)],
               right=[('OUT+', None), ('OUT−', None)], sub='Adafruit 3006 (I²S)')
T((amp['GAIN'][0] - 0.15, amp['GAIN'][1]), 'open = 9 dB', GREY, FS - 3, ha='right')
T((amp['SD'][0] - 0.15, amp['SD'][1]), 'open = on (mono)', GREY, FS - 3, ha='right')
xa = amp['OUT+'][0]
sp = d.add(elm.Speaker().at((xa + 0.4, amp['OUT+'][1])).anchor('in1').color(ORANGE))
W(amp['OUT+'], (xa + 0.4, amp['OUT+'][1])); W(amp['OUT−'], (sp.in2[0], amp['OUT−'][1]), sp.in2)
T((xa + 2.6, amp['OUT+'][1] - 1.6), '4 Ω speaker\n(Adafruit 3351)\n~1 m from the ear', ORANGE, FS - 2, ha='left')

# =========================================================================== notes
rect(-1, 1.0, 21, 25.8, GREY, ls='--')
T((0, 25.3), 'Notes', GREY, FS + 3, ha='left')
T((0, 24.3),
  'Buses\n'
  '• I²C1 (400 kHz): DRV2605L 0x5A, LIS3DH 0x18, tinyGSR\n'
  '   0x49, MAX30102 0x57: no address clashes. The breakouts\n'
  '   already have I²C pull-ups.\n'
  '• ADC1: MyoWare RAW (8 kHz, stored at 2 kHz) and ENV,\n'
  '   through R1/C1 and R2/C2, 3.3 V reference.\n'
  '• SPI1: W25Q flash (or the OCTOSPI port, if your flash\n'
  '   driver uses it).\n'
  '• SAI1 block A in I²S mode, 16 kHz, 16-bit mono → amp.\n'
  '• One hardware timer drives the audio DMA, HAPTIC_TRIG,\n'
  '   the ADC trigger and all I²C sensor timestamps.\n\n'
  'Pins: fixed on the Nucleo are PC13 = B1 and PB0/PE1/PB14\n'
  '= LD1/LD2/LD3. Everything else: any free pin with that\n'
  'function (verify in CubeMX / UM2407).\n\n'
  'Safety\n'
  '• Battery only; no USB cable (charging or ST-LINK) while\n'
  '   electrodes are on.\n'
  '• tinyGSR on +3.3 V: skin current ≤ 8.25 µA even with the\n'
  '   leads shorted (bench check on the EDA detail sheet).\n'
  '• MyoWare REF electrode off; test the EMG once without it\n'
  '   (EMG detail sheet).\n'
  '• Insulate the motor pod: no bare metal on the skin.\n\n'
  'Check before first power-up\n'
  '• Some cheap MAX30102 boards pull SDA/SCL up to 1.8 V.\n'
  '   If yours does, remove those pull-ups (3.3 V bus only).\n'
  '• All I²C pull-ups in parallel: ≥ 1.5 kΩ (meter from\n'
  '   SDA to 3V3, power off).\n'
  '• No flyback diode on the motor: the DRV2605L H-bridge\n'
  '   handles it.\n'
  '• MyoWare: sample RAW at 8 kHz, low-pass in software,\n'
  '   keep every 4th sample (2 kHz stored).\n'
  '• C3: any 47-220 µF electrolytic rated ≥ 10 V.',
  INK, FS - 1, ha='left', va='top')

d.save(os.path.join(OUT, 'Mimicry_Unified_Schematic.png'), dpi=170)
d.save(os.path.join(OUT, 'Mimicry_Unified_Schematic.pdf'))
print('saved')
