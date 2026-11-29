import schemdraw
import schemdraw.elements as elm
import matplotlib
matplotlib.use('Agg')
OUT = __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/'
FS = 11
BLUE, ORANGE, GREEN, GREY, INK = '#2a78d6', '#d0571f', '#1b8f63', '#6b6a66', '#1f1f1e'


def T(d, xy, text, color=INK, size=FS - 1, ha='center', va='center'):
    d.add(elm.Label().at(xy).label(text, color=color, fontsize=size, halign=ha, valign=va))


def W(d, *pts, color=INK):
    for a, b in zip(pts[:-1], pts[1:]):
        d.add(elm.Line().at(a).to(b).color(color))


def R(d, a, b, name, color=INK, side='top'):
    d.add(elm.Resistor().at(a).to(b).color(color).label(name, loc=side, fontsize=FS - 1, color=color))


def C(d, a, b, name, color=INK, side='top'):
    d.add(elm.Capacitor().at(a).to(b).color(color).label(name, loc=side, fontsize=FS - 1, color=color))


def RC_h(d, x0, x1, y, rname, cname, color, h=1.0):
    """R || C, horizontal between x0 and x1 at height y, C drawn above."""
    R(d, (x0, y), (x1, y), rname, color, side='bottom')
    W(d, (x0, y), (x0, y + h), color=color); W(d, (x1, y), (x1, y + h), color=color)
    C(d, (x0, y + h), (x1, y + h), cname, color)


def RC_v(d, x, y0, y1, rname, cname, color, w=1.4):
    """R || C, vertical between y0 (top) and y1 at x, C drawn to the right."""
    R(d, (x, y0), (x, y1), rname, color, side='top')      # 'top' = left side for a downward element
    W(d, (x, y0), (x + w, y0), color=color); W(d, (x, y1), (x + w, y1), color=color)
    C(d, (x + w, y0), (x + w, y1), cname, color, side='bottom')


def dot(d, xy, color=INK):
    d.add(elm.Dot().at(xy).color(color))


def box(d, x0, y0, x1, y1, color=BLUE):
    W(d, (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), color=color)


# ======================================================================= 1. EMG
d = schemdraw.Drawing(show=False); d.config(unit=2.5, fontsize=FS)
T(d, (-5.5, 8.6), '1. Jaw EMG input → MAX30001G ECG channel', size=FS + 4, ha='left')
T(d, (-5.5, 7.8), 'netlist: sim/spice.py   values: scenarios/default.yaml   (orange = electrode/skin models, green = signals from physio.py)',
  color=GREY, size=FS - 2, ha='left')
# body node and EMG source
dot(d, (0, 0), GREEN); T(d, (-0.3, -0.45), 'BODY', GREEN, FS + 1, ha='right')
W(d, (0, 0), (0, 0.6))
d.add(elm.SourceSin().at((0, 0.6)).to((0, 3.4)).color(GREEN))
W(d, (0, 3.4), (0, 4)); W(d, (0, 4), (1, 4))
T(d, (-0.9, 2.0), 'jaw EMG\n+ electrode offset and drift\n+ motor artifact\n(input file, from physio.py)', GREEN, ha='right')
# E+ electrode, protection
RC_h(d, 1, 4, 4, 'Re1 100k', 'Ce1 47n', ORANGE); T(d, (2.5, 6.0), 'E+ electrode on the masseter', ORANGE)
R(d, (4, 4), (7, 4), 'Rp1 47k')
# E- electrode
W(d, (0, 0), (1, 0))
RC_h(d, 1, 4, 0, 'Re2 150k', 'Ce2 31n', ORANGE); T(d, (1.0, 2.0), 'E- electrode (50 % worse contact)', ORANGE, ha='left')
R(d, (4, 0), (7, 0), 'Rp2 47k')
T(d, (5.5, 5.2), 'input protection +\nEMI filter', GREY)
# Cd, Cc
dot(d, (8, 4)); dot(d, (8, 0)); W(d, (7, 4), (8, 4)); W(d, (7, 0), (8, 0))
C(d, (8, 4), (8, 0), 'Cd 470p', side='top')
W(d, (8, 4), (10, 4)); W(d, (8, 0), (10, 0)); dot(d, (9.4, 4)); dot(d, (9.4, 0))
C(d, (9.4, 4), (9.4, 2.6), 'Cc1 47p', side='bottom'); d.add(elm.Ground().at((9.4, 2.6)))
C(d, (9.4, 0), (9.4, -1.4), 'Cc2 47p', side='bottom'); d.add(elm.Ground().at((9.4, -1.4)))
# chip
W(d, (10, 4), (11, 4), color=BLUE); W(d, (10, 0), (11, 0), color=BLUE)
box(d, 11, -1.6, 15.6, 5.4)
T(d, (11.2, 4), 'ECGP', BLUE, FS, ha='left'); T(d, (11.2, 0), 'ECGN', BLUE, FS, ha='left')
T(d, (13.3, 2.0), 'MAX30001G\nECG channel\n\ninputs: 1 GΩ to VCM, 5 pF\ngain, filters, ADC:\nchips.max30001_ecg', BLUE)
T(d, (14.6, -1.25), 'VCM', BLUE, FS)
# mastoid electrode + VCM bias
W(d, (0, 0), (0, -1))
RC_v(d, 0, -1, -3.8, 'Rer 100k', 'Cer 47n', ORANGE); T(d, (3.4, -2.4), 'mastoid\n(reference)\nelectrode', ORANGE, ha='left')
W(d, (0, -3.8), (0, -5.2), (1.5, -5.2))
R(d, (1.5, -5.2), (5, -5.2), 'Rvcm 200k (datasheet: ≥ 200k)')
dot(d, (6.5, -5.2), BLUE); W(d, (5, -5.2), (6.5, -5.2))
W(d, (6.5, -5.2), (14.6, -5.2), (14.6, -1.6), color=BLUE)
d.add(elm.SourceV().at((6.5, -7.4)).to((6.5, -5.2)).label('0.65 V', loc='bottom', fontsize=FS - 1))
d.add(elm.Ground().at((6.5, -7.4)))
T(d, (10.5, -4.8), 'VCM: the chip biases the body at 0.65 V', BLUE)
T(d, (-5.5, -8.8), 'Output: V(ECGP) - V(ECGN) every 98 µs → chips.max30001_ecg.  Currents into the body are also recorded for the safety check.',
  GREY, FS - 2, ha='left')
d.save(OUT + 'emg.png', dpi=160)

# ======================================================================= 2. EDA: Grove GSR
d = schemdraw.Drawing(show=False); d.config(unit=2.5, fontsize=FS)
T(d, (-5.5, 7.4), '2. Skin conductance (EDA) → Grove GSR board → STM32 ADC', size=FS + 4, ha='left')
T(d, (-5.5, 6.6), 'DC method: the board puts a small voltage across the two finger electrodes and outputs a voltage that depends on the '
  'skin resistance R between them', GREY, FS - 2, ha='left')
RC = lambda x, y0, y1, nm: R(d, (x, y0), (x, y1), nm, ORANGE, side='top')
T(d, (-4.6, 3.0), 'finger 1\n(nickel strap)', ORANGE, FS - 1)
T(d, (-4.6, -1.0), 'finger 2\n(nickel strap)', ORANGE, FS - 1)
dot(d, (-3.4, 3.0), ORANGE); dot(d, (-3.4, -1.0), ORANGE)
R(d, (-3.4, 3.0), (-3.4, -1.0), 'R skin = 1 / G', ORANGE, side='top')
W(d, (-3.4, 3.0), (0, 3.0)); W(d, (-3.4, -1.0), (0, -1.0))
box(d, 0, -2.4, 6.5, 4.6, BLUE)
T(d, (3.25, 4.1), 'Grove GSR (Seeed 101020052)', BLUE, FS)
T(d, (3.25, 1.4), 'LM324 op-amp circuit + calibration pot\n(schematic not published)\n\nmodelled from Seeed\'s own formula:\n'
  'V_out / V_cc = ½ · (R − R0) / (R + R0)\nR0 ≈ 20 kΩ (find it by calibrating)', INK, FS - 2)
T(d, (0.15, 3.35), 'IN1', BLUE, FS - 2, ha='left'); T(d, (0.15, -0.65), 'IN2', BLUE, FS - 2, ha='left')
W(d, (6.5, 2.6), (9.0, 2.6)); T(d, (6.35, 2.6), 'SIG', BLUE, FS - 2, ha='right')
T(d, (9.2, 2.6), '→ STM32 ADC pin\n(16-bit ADC, sampled at 100 Hz)', BLUE, FS - 1, ha='left')
W(d, (6.5, 0.6), (8.0, 0.6), color=GREEN); T(d, (6.35, 0.6), 'VCC', BLUE, FS - 2, ha='right')
T(d, (8.2, 0.6), '+3V3, the same supply as the ADC reference\n(reading is ratiometric, supply drift cancels)', GREEN, FS - 1, ha='left')
W(d, (6.5, -1.4), (7.4, -1.4)); T(d, (6.35, -1.4), 'GND', BLUE, FS - 2, ha='right'); d.add(elm.Ground().at((7.4, -1.4)))
T(d, (-5.5, -3.4), 'Worked example: G = 5 µS → R = 200 kΩ → V_out = ½ · 180/220 · 3.3 V = 1.35 V.  A 0.3 µS SCR moves it by about 16 mV.\n'
  'Calibrate: put 100 kΩ, 200 kΩ and 470 kΩ resistors across the electrode leads, record the readings, fit R0.  '
  'Very sweaty skin (≈ 50 µS) drives the output to 0 V.\nAlso measure the DC current through a 200 kΩ resistor in place of the fingers: keep it under 10 µA.',
  GREY, FS - 2, ha='left', va='top')
d.save(OUT + 'eda_grove.png', dpi=160)

# ======================================================================= 3. mains / isolation
d = schemdraw.Drawing(show=False); d.config(unit=2.5, fontsize=FS)
T(d, (-4.5, 5.6), '3. Body, mains pickup and the battery-powered device', size=FS + 4, ha='left')
T(d, (-4.5, 4.8), 'where the 60 Hz hum comes from: the body is capacitively coupled to the wiring in the walls', GREY, FS - 2, ha='left')
W(d, (0, 0), (0, 0.4)); d.add(elm.SourceSin().at((0, 0.4)).to((0, 3)).color(ORANGE))
T(d, (-0.8, 1.7), 'mains\n120 V rms, 60 Hz', ORANGE, ha='right')
W(d, (0, 3), (0.5, 3)); C(d, (0.5, 3), (3.5, 3), 'Cmains 3p (1-10 pF)', ORANGE)
W(d, (3.5, 3), (5.5, 3), color=GREEN); dot(d, (5.5, 3), GREEN)
T(d, (5.5, 3.45), 'BODY', GREEN, FS + 1)
C(d, (5.5, 3), (5.5, 0), 'Cbody 200p', side='bottom')
W(d, (5.5, 3), (8, 3), color=GREEN); T(d, (8.2, 3), 'to the EMG electrodes\n(fig. 1)', GREEN, FS - 1, ha='left')
# device ground
dot(d, (12, 3)); T(d, (12, 3.45), 'device GND (0 V)', INK, FS)
C(d, (12, 3), (12, 0), 'Ciso 50p', side='top')
W(d, (12, 3), (14.4, 3)); R(d, (14.4, 3), (14.4, 0), 'Rleak 1 TΩ', side='bottom')
W(d, (14.4, 0), (12, 0))
T(d, (16.6, 1.6), 'battery powered:\nonly stray capacitance\nto earth, no wired\nground', INK, FS - 1, ha='left')
W(d, (0, 0), (12, 0)); d.add(elm.Ground().at((6, 0)))
T(d, (6.4, -0.9), 'earth', GREY, FS - 1, ha='left')
d.save(OUT + 'mains.png', dpi=160)
print('ok')
