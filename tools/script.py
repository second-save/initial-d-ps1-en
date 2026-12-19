"""Story scripts (DATA.BIN entries 505-516), see docs/re/text.md.
File: u32 offset table (one per command, last entry 0xFFFFFFFF), then commands `op F0 args... FF FF`.
Text command (op 01): u16 byte length, then Shift-JIS text padded to an even length with NULs:
    "\\n[speaker]:0:x:y\\nline\\nline\\n@\\n" repeated ('@' = wait for a button and clear; ':0:x:y' optional).
Library: parse(b) -> [command bytes]; build(cmds) -> bytes; text_of(cmd) -> str or None; text_cmd(str bytes) -> cmd
usage: script.py dump OUT.tsv    every text block of every script: script<TAB>cmd<TAB>block<TAB>speaker tag<TAB>text"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import databin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = range(505, 517)
BUFSIZE = 0x2000   # RAM buffer at 800e4a88: a script must stay under this


def parse(b):
    n = struct.unpack_from('<I', b, 0)[0] // 4
    offs = list(struct.unpack_from(f'<{n}I', b, 0))
    assert offs[-1] == 0xFFFFFFFF
    offs = offs[:-1]
    end = len(b.rstrip(b'\0'))
    cmds = []
    for i, o in enumerate(offs):
        e = offs[i + 1] if i + 1 < len(offs) else None
        if e is None: e = end + (end & 1)
        assert b[o + 1] == 0xf0 and b[e - 2:e] == b'\xff\xff', hex(o)
        cmds.append(bytes(b[o:e]))
    return cmds


def build(cmds):
    n = len(cmds) + 1
    out = bytearray(); offs = []
    pos = n * 4
    for c in cmds:
        offs.append(pos); out += c; pos += len(c)
    return struct.pack(f'<{n}I', *offs, 0xFFFFFFFF) + bytes(out)


def text_of(cmd):
    if cmd[0] != 1: return None
    ln = struct.unpack_from('<H', cmd, 2)[0]
    assert ln == len(cmd) - 6, (ln, len(cmd))
    return cmd[4:-2].rstrip(b'\0')


def text_cmd(raw):
    raw = raw + b'\0'
    if len(raw) & 1: raw += b'\0'
    return b'\x01\xf0' + struct.pack('<H', len(raw)) + raw + b'\xff\xff'


def blocks(raw):
    """Text bytes -> [(tag, [lines])]: one per '@'-terminated block. tag is '[name]' or '[name]:0:x:y' or ''."""
    out = []
    lines = raw.decode('cp932').split('\n')
    assert lines[0] == '' and lines[-1] == '', lines
    cur = None
    for l in lines[1:-1]:
        if cur is None:
            cur = [l if l.startswith('[') else '', [] if l.startswith('[') else [l]]
        elif l == '@':
            out.append(tuple(cur)); cur = None
        else:
            cur[1].append(l)
    assert cur is None, lines
    return out


def load_all():
    exe = open(f'{ROOT}/work/orig/SLPS_017.93', 'rb').read(); d = open(f'{ROOT}/work/orig/DATA.BIN', 'rb').read()
    ent = databin.entries(exe)
    return {i: d[ent[i][0] * 2048:(ent[i][0] + ent[i][1]) * 2048] for i in SCRIPTS}


if __name__ == '__main__':
    rows = []
    for i, b in load_all().items():
        cmds = parse(b)
        assert build(cmds) == b[:len(build(cmds))] and not any(b[len(build(cmds)):]), i   # roundtrip
        for k, c in enumerate(cmds):
            t = text_of(c)
            if t is None: continue
            assert text_cmd(t) == c, (i, k)
            for j, (tag, lines) in enumerate(blocks(t)):
                rows.append(f'{i}\t{k}\t{j}\t{tag}\t' + '\\n'.join(lines))
    open(sys.argv[2], 'w', encoding='utf8').write('\n'.join(rows) + '\n')
    print(len(rows), 'blocks')
