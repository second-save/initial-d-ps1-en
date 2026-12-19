"""TIM <-> PNG. Library: decode(d, off) -> PIL image (RGBA, clut row `pal`); usage: tim.py dump FILE OUTDIR [--min-w N]"""
import struct, sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from timscan import tims

def c15(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, 0 if v == 0 else 255)

def decode(d, o, pal=0):
    fl = d[o + 4]; p = o + 8; clut = None
    if fl & 8:
        cl, cx, cy, cw, ch = struct.unpack_from('<IHHHH', d, p)
        clut = struct.unpack_from(f'<{cw * ch}H', d, p + 12); p += cl
    il, x, y, w, h = struct.unpack_from('<IHHHH', d, p); px = d[p + 12:p + 12 + w * h * 2]   # some files' length field leaves out its 12-byte header
    bpp = [4, 8, 16, 24][fl & 3]
    if bpp == 16:
        W = w; data = [c15(v) for v in struct.unpack(f'<{w * h}H', px)]
    elif bpp == 8:
        W = w * 2; n = 256
        cl_ = clut[pal * n:pal * n + n] if clut else [i * 0x421 // 8 for i in range(256)]
        data = [c15(cl_[b]) for b in px]
    elif bpp == 4:
        W = w * 4; n = 16
        cl_ = clut[pal * n:pal * n + n] if clut else [i * 0x842 for i in range(16)]
        data = []
        for b in px: data.append(c15(cl_[b & 15])); data.append(c15(cl_[b >> 4]))
    else:
        raise ValueError('24bpp')
    im = Image.new('RGBA', (W, h)); im.putdata(data[:W * h]); return im

if __name__ == '__main__':
    f, out = sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
    d = open(f, 'rb').read()
    for i, (o, fl, clut, img, size) in enumerate(tims(d)):
        im = decode(d, o)
        bg = Image.new('RGBA', im.size, (40, 0, 60, 255)); bg.alpha_composite(im)
        bg.convert('RGB').save(f'{out}/{i:04d}_{o:07x}.png')
