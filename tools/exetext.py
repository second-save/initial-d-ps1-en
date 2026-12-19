"""EXE strings from script/exe.en.tsv, written in place over the Japanese (capacity checked against the original).
Library: apply(exe, data, ent, errors); encode(text) -> bytes"""
import os, re, struct, sys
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


# Save titles: "頭文字Ｄ　" + chapter label (+ clear count) + block number, built by 8004e970 for the memory card
# header and the load list, so they stay full-width Shift-JIS (the BIOS card manager shows nothing else).
# The labels are repacked into their own region and their pointer tables rewritten.
BASE = 0x80011800
REGION = (0x3dbc, 0x3f14)
FW = str.maketrans({chr(c): chr(c + 0xfee0) for c in range(0x21, 0x7f)} | {' ': '\u3000', 'x': '×'})
TABLES = [
    (0x8007c560, '～啓介～クリア前', ['Start', 'Keisuke', 'Nakazato', 'Kenta', 'Ryosuke', 'Sileighty', 'Seiji', 'Kyoichi',
                                 'Keisuke2', 'Bunta', 'Iketani', 'Kenji', 'Itsuki', 'Itsuki']),
    (0x8007c5c4, '～全クリア～', ['Cleared'] + [f'Clearx{n}' for n in range(1, 10)] + ['Thanks', 'Thanks']),
]


def save_labels(exe, errors):
    pos, placed = REGION[0], {}
    for table, first, texts in TABLES:
        for k, t in enumerate(texts):
            ptr = struct.unpack_from('<I', exe, table - BASE + 4 * k)[0] - BASE
            if not REGION[0] <= ptr < REGION[1] or (k == 0 and not exe[ptr:].startswith(first.encode('cp932'))):
                errors.append(f'save label table {table:#x}[{k}] is not where expected'); return
            if t not in placed:
                b = (t.translate(FW) if t != 'Clearx' else t).encode('cp932') + b'\0'
                placed[t] = (pos, b); pos += len(b)
            struct.pack_into('<I', exe, table - BASE + 4 * k, placed[t][0] + BASE)
    if pos > REGION[1]: errors.append(f'save labels: {pos - REGION[1]} bytes over'); return
    exe[REGION[0]:REGION[1]] = bytes(REGION[1] - REGION[0])
    for o, b in placed.values(): exe[o:o + len(b)] = b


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
    save_labels(exe, errors)
