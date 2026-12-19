"""EXE strings from script/exe.en.tsv, written in place over the Japanese (capacity checked against the original).
Library: apply(exe, data, ent, errors); encode(text) -> bytes"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK = re.compile(r'\{p(\d)\}|\\n|@|([^\x00-\x7f…é♪]+)')


def encode(text):
    """Runs of font characters become whole 2-byte cells; controls and Shift-JIS runs pass through between them."""
    out, pos = bytearray(), 0
    for m in TOK.finditer(text):
        out += font.encode_line(text[pos:m.start()]) if text[pos:m.start()].strip(' ') else _blank(text[pos:m.start()])
        if m.group(1): out += b'p' + m.group(1).encode()
        elif m.group(0) == '\\n': out += b'\n'
        elif m.group(0) == '@': out += b'@'
        else: out += m.group(0).encode('cp932')
        pos = m.end()
    tail = text[pos:]
    return bytes(out + (font.encode_line(tail) if tail.strip(' ') else b''))


def _blank(s):   # spaces before a control/Shift-JIS run keep their width (indent)
    return bytes([0x5f]) * (len(s) + (len(s) & 1))


def rows():
    for l in open(f'{ROOT}/script/exe.en.tsv', encoding='utf8'):
        l = l.rstrip('\n')
        if not l or l.startswith('#'): continue
        o, cap, t = l.split('\t')
        yield int(o, 16), int(cap), t


def apply(exe, data, ent, errors, disc=None):
    for o, cap, t in rows():
        # the slot must be this string's own: NUL (or a table) before it, NULs up to its capacity after its text
        end = exe.index(b'\0', o)
        if any(exe[end:o + cap]) or end - o >= cap:
            errors.append(f'exe {o:#x}: capacity {cap} does not match the original'); continue
        try: b = encode(t)
        except ValueError as e: errors.append(f'exe {o:#x}: {e}'); continue
        if len(b) > cap - 1: errors.append(f'exe {o:#x}: {len(b)} bytes > {cap - 1}: {t}'); continue
        exe[o:o + cap] = b.ljust(cap, b'\0')
