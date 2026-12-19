"""Half-width English font for the pair-cell hook: tools/font/latin12.txt -> 8x12 bitmaps, one byte per row (bit 7 = left).
Library: glyphs() -> {byte code: 12 bytes}; CODE maps a text character to its byte code; encode(text, skip_space) -> bytes.
usage: font.py sheet OUT.png   (every glyph, for a look)

The game's text parsers read the first byte of each 2-byte cell as a control code, so:
  'p' (0x70, colour code) is stored as 0x7f, '@' and '[' are never emitted, and each line is padded to whole cells.
Parsers that skip a space at a cell start by one byte (story text, 8001a990) need skip_space=True."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = 12
# characters outside ASCII (or unsafe at a cell start) and the byte that draws them
ALIAS = {'p': 0x7f, '…': 0x5e, 'é': 0x60, '♪': 0x7c, '“': 0x22, '”': 0x22, '‘': 0x27, '’': 0x27}


def _load():
    g, cur = {}, None
    for l in open(os.path.join(HERE, 'font/latin12.txt'), encoding='utf8'):
        l = l.rstrip('\n')
        if not l or l.startswith('#'): continue
        m = re.match(r'^(\S+) (\d+)$', l)
        if m and not re.match(r'^\d+(-\d+)?:', l):
            cur = {'<sp>': ' ', '<pad>': None}.get(m.group(1), m.group(1)); g[cur] = (int(m.group(2)), {}); continue
        r, p = l.split(':', 1)
        a, _, b = r.partition('-')
        for i in range(int(a), int(b or a) + 1): g[cur][1][i] = p
    return g


def glyphs():
    """{code: bytes(12)}; ink centred in columns 0-6 of the 8-px cell (column 7 stays clear for the drop shadow)."""
    src, out = _load(), {}
    for ch, (adv, rows) in src.items():
        if ch is None: continue
        code = ALIAS.get(ch, ord(ch) if len(ch) == 1 and ord(ch) < 0x7f else None)
        if code is None or ch in '@[“”‘’': continue
        w = max((len(p.rstrip('.')) for p in rows.values()), default=0)
        assert w <= 7, ch
        off = (7 - w) // 2
        b = bytearray(ROWS)
        for r, p in rows.items():
            for x, c in enumerate(p):
                if c == '#': b[r] |= 0x80 >> (x + off)
        out[code] = bytes(b)
        if ch == 'p': out[0x70] = bytes(b)
    out[0x20] = bytes(ROWS)
    return out


G = glyphs()


def code(ch):
    c = ALIAS.get(ch, ord(ch))
    if c not in G or ch in '@[': raise ValueError(f'no glyph for {ch!r}')
    return c


def encode_line(text, skip_space=False):
    """One line (no newline) as whole cells. With skip_space, a space at a cell start is one byte, as the parser eats it."""
    out, i = bytearray(), 0
    text = text.rstrip(' ')
    while i < len(text):
        if skip_space and text[i] == ' ':
            out.append(0x20); i += 1; continue
        a = code(text[i]); b = code(text[i + 1]) if i + 1 < len(text) else 0x20
        out += bytes((a, b)); i += 2
    return bytes(out)


def width(text):
    return 8 * len(text.rstrip(' '))


if __name__ == '__main__':
    from PIL import Image
    im = Image.new('L', (16 * 9, 6 * 14), 255)
    for c, b in G.items():
        x0, y0 = (c & 15) * 9, (c - 0x20 >> 4) * 14
        for r in range(ROWS):
            for x in range(8):
                if b[r] & (0x80 >> x): im.putpixel((x0 + x, y0 + r), 0)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[2])
    print(sorted(chr(c) for c in G))
