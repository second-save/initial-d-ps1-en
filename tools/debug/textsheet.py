"""Text-band sheet of a debug run: crop the dialogue band of every shot, drop repeats, stack in columns.
usage: textsheet.py RUNDIR OUTPREFIX [--band y0,y1] [--cols 3] [--rows 22]  -> OUTPREFIX_N.png (prints paths)"""
import sys, glob, os
from PIL import Image, ImageChops, ImageDraw
a = sys.argv
def opt(n, d): return a[a.index(n) + 1] if n in a else d
y0, y1 = map(int, opt('--band', '170,222').split(','))
cols, rows = int(opt('--cols', 3)), int(opt('--rows', 22))
keep, last = [], None
for f in sorted(glob.glob(os.path.join(a[1], 'f*.png'))):
    im = Image.open(f).convert('RGB'); band = im.crop((0, y0, im.width, y1))
    ink = band.convert('L').point(lambda v: 255 if v > 236 else 0)
    if sum(ink.histogram()[255:]) < 40: last = None; continue   # no text (or a fade)
    if last is not None and ImageChops.difference(ink, last).getbbox() is None: continue
    last = ink; keep.append((os.path.basename(f)[1:7], band))
h = y1 - y0 + 2
for p in range(0, len(keep), cols * rows):
    part = keep[p:p + cols * rows]
    sheet = Image.new('RGB', (cols * 322, rows * h), (60, 0, 80)); d = ImageDraw.Draw(sheet)
    for k, (name, band) in enumerate(part):
        x, y = (k // rows) * 322, (k % rows) * h
        sheet.paste(band, (x, y)); d.text((x + 290, y), name[2:], fill=(255, 255, 0))
    out = f'{a[2]}_{p // (cols * rows)}.png'; sheet.save(out); print(out, len(part))
