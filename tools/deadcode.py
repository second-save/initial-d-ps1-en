"""List functions in the EXE that nothing references (no jal/j target, no data word, no lui+addiu pair): candidate free space.
usage: deadcode.py [EXE]  -> addr size, merged runs of adjacent dead functions"""
import sys, struct, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = open(sys.argv[1] if len(sys.argv) > 1 else f'{ROOT}/work/orig/SLPS_017.93', 'rb').read()[0x800:]
base = 0x80012000
W = struct.unpack(f'<{len(d) // 4}I', d)
# text section: from entry area to first long rodata; take words until the name-pointer table
TEXT_LO, TEXT_HI = 0x80018000, 0x80078000
refs = set()
brs = []
hi = {}
for i, w in enumerate(W):
    op = w >> 26
    if op == 3: refs.add(0x80000000 | (w & 0x3FFFFFF) << 2)
    if TEXT_LO <= w < TEXT_HI: refs.add(w)
    if op == 15: hi[w >> 16 & 31] = w & 0xFFFF
    elif op in (9, 13):
        rs = w >> 21 & 31
        if rs in hi:
            imm = w & 0xFFFF
            refs.add(((hi[rs] << 16) + (imm - 0x10000 if imm & 0x8000 and op == 9 else imm)) & 0xFFFFFFFF)
    if op in (1, 4, 5, 6, 7):  # branches: (source, target), ignored when both lie in one function
        off = w & 0xFFFF; off -= 0x10000 if off & 0x8000 else 0
        brs.append((i, i + 1 + off))
    if op == 2: brs.append((i, ((w & 0x3FFFFFF) << 2 & 0x1FFFFF) // 4 - (base & 0x1FFFFF) // 4))
starts = []
lo, hi_ = (TEXT_LO - base) // 4, (TEXT_HI - base) // 4
for i in range(lo, hi_):
    if W[i - 2] == 0x03E00008: starts.append(i)
import bisect
bad = set()
for src, tgt in brs:
    k = bisect.bisect(starts, tgt) - 1
    if k >= 0 and not (starts[k] <= src < (starts[k + 1] if k + 1 < len(starts) else 1 << 30)): bad.add(starts[k])
runs = []
for k, s in enumerate(starts[:-1]):
    e = starts[k + 1]
    if not any((base + 4 * j) in refs for j in range(s, e)) and s not in bad:
        if runs and runs[-1][1] == s: runs[-1][1] = e
        else: runs.append([s, e])
for s, e in sorted(runs, key=lambda r: r[0] - r[1])[:25]:
    print(f'{base + 4 * s:08x} {(e - s) * 4}')
