"""VRAM dump (1 MB, 1024x512 16bpp) -> PNG. usage: vram.py V.vram.bin OUT.png [x,y,w,h] [--4bpp] [--scale N]
--4bpp views the rect as 4bpp greyscale texture data (w in VRAM words, so the image is 4x wider)."""
import sys, struct
from PIL import Image
a = [x for x in sys.argv[1:] if not x.startswith('--')]
d = open(a[0], 'rb').read()
x, y, w, h = map(int, a[2].split(',')) if len(a) > 2 else (0, 0, 1024, 512)
if '--4bpp' in sys.argv:
    im = Image.new('L', (w * 4, h))
    for j in range(h):
        row = d[((y + j) * 1024 + x) * 2:((y + j) * 1024 + x + w) * 2]
        for i, b in enumerate(row):
            im.putpixel((i * 2, j), (b & 15) * 17); im.putpixel((i * 2 + 1, j), (b >> 4) * 17)
else:
    im = Image.new('RGB', (w, h))
    for j in range(h):
        row = struct.unpack_from(f'<{w}H', d, ((y + j) * 1024 + x) * 2)
        im.putdata([((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3) for v in row], 1, 0) if False else None
        for i, v in enumerate(row): im.putpixel((i, j), ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
if '--scale' in sys.argv:
    n = int(sys.argv[sys.argv.index('--scale') + 1]); im = im.resize((im.width * n, im.height * n), Image.NEAREST)
im.save(a[1])
