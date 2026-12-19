"""Labelled contact sheets of PNGs. usage: montage.py OUTPREFIX COLS ROWS SCALE FILE...  -> OUTPREFIX_N.png"""
import sys, os
from PIL import Image, ImageDraw
out, cols, rows, scale = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
files = sys.argv[5:]
ims = [Image.open(f).convert('RGB') for f in files]
ims = [im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS if scale < 1 else Image.NEAREST) for im in ims]
cw, ch = max(i.width for i in ims), max(i.height for i in ims) + 10
for p in range(0, len(ims), cols * rows):
    sheet = Image.new('RGB', (cols * cw, rows * ch), (40, 0, 60)); dr = ImageDraw.Draw(sheet)
    for k, im in enumerate(ims[p:p + cols * rows]):
        x, y = (k % cols) * cw, (k // cols) * ch
        sheet.paste(im, (x, y + 10)); dr.text((x + 1, y - 1), os.path.basename(files[p + k])[:-4][:cw // 6], fill=(255, 255, 0))
    sheet.save(f'{out}_{p // (cols * rows)}.png')
    print(f'{out}_{p // (cols * rows)}.png')
