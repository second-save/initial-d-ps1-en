"""List TIM images packed in a file. usage: timscan.py FILE -> offset bpp x y w h size"""
import struct, sys

def tims(d, start=0):
    o = start; n = len(d)
    while o + 20 <= n:
        if d[o:o+4] == b'\x10\0\0\0' and d[o+4] in (0, 1, 2, 3, 8, 9, 10) and d[o+5:o+8] == b'\0\0\0':
            fl = d[o+4]; p = o + 8; clut = None
            if fl & 8:
                cl, cx, cy, cw, ch = struct.unpack_from('<IHHHH', d, p)
                if cl != 12 + cw * ch * 2 or cl > 0x10000: o += 4; continue
                clut = (p, cx, cy, cw, ch); p += cl
            il, x, y, w, h = struct.unpack_from('<IHHHH', d, p)
            if il != 12 + w * h * 2 or il > 0x200000 or w == 0: o += 4; continue
            yield o, fl, clut, (p, x, y, w, h), p + il - o
            o = p + il
        else:
            o += 4

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    last = 0
    for o, fl, clut, (p, x, y, w, h), size in tims(d):
        if o != last: print(f'  gap {last:#x}-{o:#x} ({o-last})')
        bpp = [4, 8, 16, 24][fl & 3]
        print(f'{o:#09x} {bpp:2}bpp vram {x},{y} {w * 16 // bpp}x{h} size {size}' + (f' clut {clut[1]},{clut[2]} {clut[3]}x{clut[4]}' if clut else ''))
        last = o + size
    if last != len(d): print(f'  gap {last:#x}-{len(d):#x}')
