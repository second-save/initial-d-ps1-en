"""DATA.BIN archive: sector table in SLPS_017.93 at file offset 0x677d0, 554 x (u32 start_sector, u32 sector_count).
Library: entries(exe) -> [(start, count)]; usage: databin.py list"""
import struct, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB, N = 0x677d0, 554

def entries(exe):
    return [struct.unpack_from('<II', exe, TAB + 8 * i) for i in range(N)]

def kind(b):
    if b[:4] == b'\x10\0\0\0': return 'TIM'
    if b[:4] == b'pBAV' or b[:4] == b'VABp': return 'VAB'
    n = struct.unpack_from('<I', b, 0)[0]
    if 0 < n < len(b) and n % 4 == 0 and b[n-4:n] == b'\xff\xff\xff\xff': return 'SCR'
    return b[:8].hex()

if __name__ == '__main__':
    exe = open(f'{ROOT}/work/orig/SLPS_017.93', 'rb').read(); d = open(f'{ROOT}/work/orig/DATA.BIN', 'rb').read()
    for i, (s, c) in enumerate(entries(exe)):
        b = d[s * 2048:(s + c) * 2048]; used = len(b.rstrip(b'\0'))
        print(i, s, c, kind(b), used, c * 2048 - used)
