"""Redraw every hardware sheet and bundle them into one PDF.

  python docs/schematics/draw_all.py  ->  Mimicry_Hardware_Schematics.pdf (+ the PNG of each sheet)
"""
import os
import subprocess
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
for script in ('draw_unified_schematic.py', 'draw_power_controls.py', 'draw_detail_sheets.py'):
    subprocess.run([sys.executable, os.path.join(HERE, script)], check=True)
PAGES = ['Mimicry_Unified_Schematic.png', '1_power.png', '2_buttons_leds_audio.png', '3_emg.png', '4_eda.png', '5_ppg.png',
         '6_haptics.png']
with PdfPages(os.path.join(HERE, 'Mimicry_Hardware_Schematics.pdf')) as pdf:
    for name in PAGES:
        img = plt.imread(os.path.join(HERE, name))
        h, w = img.shape[:2]
        scale = 16.5 / max(w, h)                       # each page about 16.5 inches on its long side
        fig = plt.figure(figsize=(w * scale, h * scale))
        fig.add_axes([0, 0, 1, 1]).imshow(img, interpolation='lanczos')
        fig.axes[0].axis('off')
        pdf.savefig(fig, dpi=220)
        plt.close(fig)
print('saved Mimicry_Hardware_Schematics.pdf')
