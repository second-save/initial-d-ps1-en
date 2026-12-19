"""Japanese strings of SLPS_017.93 (rodata 0x2600-0x4000 and 0x6a900-0x6aa00, file offsets).
Library: strings(exe) -> [(file offset, capacity incl. NUL padding, text)]
usage: exestr.py dump OUT.tsv   offset<TAB>capacity<TAB>text (newline as \\n)"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANGES = [(0x2600, 0x4000), (0x6a900, 0x6aa00)]
JP = re.compile(r'[぀-ヿ一-鿿＀-￯　-〿]')


def strings(exe):
    out = []
    for lo, hi in RANGES:
        o = lo
        while o < hi:
            if exe[o] == 0: o += 1; continue
            e = exe.index(b'\0', o)
            n = e
            while n < hi and exe[n] == 0: n += 1
            try: t = exe[o:e].decode('cp932')
            except UnicodeDecodeError: t = None
            if t and JP.search(t): out.append((o, n - o, t))
            o = n
    return out


if __name__ == '__main__':
    exe = open(f'{ROOT}/work/orig/SLPS_017.93', 'rb').read()
    rows = [f'{o:#x}\t{c}\t' + t.replace('\n', '\\n') for o, c, t in strings(exe)]
    open(sys.argv[2], 'w', encoding='utf8').write('\n'.join(rows) + '\n'); print(len(rows))
