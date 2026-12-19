"""DATA.BIN archive: sector table in SLPS_017.93 at 80078fd0 (file 0x677d0), 554 x (u32 start_sector, u32 sector_count);
name pointers at 8007a128 (same order; the game looks files up by name, 80027c3c).
Library: entries(exe) -> [(start, count)]; names(exe) -> [str]; get(data, ent, i) -> bytes
usage: databin.py list | databin.py png OUTDIR   (every TIM as OUTDIR/NNN_NAME.png)"""
import struct, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB, N = 0x677d0, 554

def entries(exe):
    return [struct.unpack_from('<II', exe, TAB + 8 * i) for i in range(N)]

def names(exe):
    out = []
    for i in range(N):
        o = struct.unpack_from('<I', exe, 0x68928 + 4 * i)[0] - 0x80012000 + 0x800
        out.append(exe[o:exe.index(b'\0', o)].decode())
    return out

def get(data, ent, i):
    s, c = ent[i]; return data[s * 2048:(s + c) * 2048]

def kind(b):
    if b[:4] == b'\x10\0\0\0': return 'TIM'
    if b[:4] == b'pBAV' or b[:4] == b'VABp': return 'VAB'
    n = struct.unpack_from('<I', b, 0)[0]
    if 0 < n < len(b) and n % 4 == 0 and b[n-4:n] == b'\xff\xff\xff\xff': return 'SCR'
    return b[:8].hex()

if __name__ == '__main__':
    exe = open(f'{ROOT}/work/orig/SLPS_017.93', 'rb').read(); d = open(f'{ROOT}/work/orig/DATA.BIN', 'rb').read()
    import sys
    nm = names(exe)
    if sys.argv[1] == 'png':
        sys.path.insert(0, os.path.dirname(__file__)); import tim
        from PIL import Image
        os.makedirs(sys.argv[2], exist_ok=True)
        for i, (s, c) in enumerate(entries(exe)):
            if not nm[i].endswith('.TIM'): continue
            try: im = tim.decode(d, s * 2048)
            except Exception as e: print('bad', i, nm[i], d[s * 2048:s * 2048 + 24].hex()); continue
            if 0 in im.size: print('empty', i, nm[i]); continue
            bg = Image.new('RGBA', im.size, (40, 0, 60, 255)); bg.alpha_composite(im)
            bg.convert('RGB').save(f'{sys.argv[2]}/{i:03d}_{nm[i][:-4]}.png')
        sys.exit()
    for i, (s, c) in enumerate(entries(exe)):
        b = d[s * 2048:(s + c) * 2048]; used = len(b.rstrip(b'\0'))
        print(i, nm[i], s, c, kind(b), used, c * 2048 - used)
