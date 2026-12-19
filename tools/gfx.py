"""English redraws of the images that carry Japanese text (list and reasons: docs/re/text.md).
Each edit works on the TIM's own pixel words / palette indices, so untouched pixels stay byte-identical.
Library: apply(exe, data, ent, errors) for build.py; edited(name, tim bytes) -> tim bytes
usage: gfx.py preview OUTDIR    original | English PNG pairs of every edited image"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import databin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# shortcut: macOS system fonts (rendered into the images, not shipped); bundle TTFs to build elsewhere
FD = '/System/Library/Fonts/Supplemental/'
BOLD, SERIF, HAND, SANS = FD + 'Arial Bold.ttf', FD + 'Times New Roman.ttf', FD + 'Comic Sans MS Bold.ttf', FD + 'Arial.ttf'
ITAL = FD + 'Arial Bold Italic.ttf'


# ---------- TIM access ----------
class Tim:
    def __init__(self, b):
        self.b = bytearray(b); fl = b[4]; p = 8; self.bpp = [4, 8, 16][fl & 3]; self.clut = None
        if fl & 8:
            cl, _, _, cw, ch = struct.unpack_from('<IHHHH', b, p)
            self.clut = np.frombuffer(b, '<u2', cw * ch, p + 12).copy(); p += cl
        _, _, _, w, h = struct.unpack_from('<IHHHH', b, p)
        self.off, self.h, self.words = p + 12, h, w
        raw = np.frombuffer(b, '<u2' if self.bpp == 16 else 'u1', w * h * (1 if self.bpp == 16 else 2), self.off)
        if self.bpp == 16: self.px = raw.reshape(h, w).copy()
        elif self.bpp == 8: self.px = raw.reshape(h, w * 2).copy()
        else:
            self.px = np.empty((h, w * 4), 'u1'); r = raw.reshape(h, w * 2)
            self.px[:, 0::2] = r & 15; self.px[:, 1::2] = r >> 4
        self.w = self.px.shape[1]

    def bytes(self):
        if self.bpp == 4: raw = (self.px[:, 0::2] | (self.px[:, 1::2] << 4)).astype('u1')
        else: raw = self.px
        out = bytearray(self.b); d = raw.astype('<u2' if self.bpp == 16 else 'u1').tobytes()
        out[self.off:self.off + len(d)] = d
        return bytes(out)

    def rgb(self, pal=0):
        """(h, w, 3) uint8 view of the image, for analysis and previews."""
        v = self.px if self.bpp == 16 else self.clut[pal * (1 << self.bpp):][self.px]
        return np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3], -1).astype('u1')


def c555(rgb):
    r, g, b = [np.clip(np.asarray(c, float) / 8 + 0.5, 0, 31).astype('<u2') for c in rgb]
    return r | g << 5 | b << 10


def text_mask(lines, font, size, w, h, cx, cy, spacing=2, align='c', ss=4, stroke=0):
    """Antialiased coverage (h, w) float 0..1 of text lines centred on (cx, cy) (align 'l': cx is the left edge)."""
    f = ImageFont.truetype(font, size * ss)
    im = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(im)
    lh = (f.getbbox('Ag')[3] + spacing * ss)
    y = cy * ss - lh * len(lines) / 2
    for l in lines:
        tw = d.textlength(l, font=f)
        x = cx * ss - tw / 2 if align == 'c' else cx * ss
        d.text((x, y), l, font=f, fill=255, stroke_width=stroke * ss, stroke_fill=255); y += lh
    return np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255


def blend16(t, cov, rgb):
    """Blend colour rgb over a 16bpp image by coverage; only pixels with coverage change."""
    base = t.rgb().astype(float); m = cov[..., None]
    out = base * (1 - m) + np.array(rgb, float) * m
    new = c555([out[..., 0], out[..., 1], out[..., 2]]) | (t.px & 0x8000)
    t.px = np.where(cov > 0.02, new, t.px).astype('<u2')


def blur(cov, r):
    return np.asarray(Image.fromarray((cov * 255).astype('u1')).filter(ImageFilter.GaussianBlur(r)), float) / 255


# ---------- 16bpp full-screen images ----------
def card(place):
    """'PM 10:00 SAT / -- kanji --' location cards: the kanji between the dashes becomes the romanised name."""
    def f(t):
        rgb = t.rgb().astype(int)
        dash = rgb[110:125, 60:115].reshape(-1, 3); lum = dash.sum(1)
        glow = dash[(lum > 150) & (lum < 500)].mean(0) if ((lum > 150) & (lum < 500)).any() else np.array([200, 40, 40])
        glow = glow / max(glow.max(), 1) * 255
        t.px[94:140, 118:202] = t.px[90, 10]
        core = text_mask([place], BOLD, 25, t.w, t.h, 160, 116)
        blend16(t, np.clip(blur(core, 2.2) * 1.6, 0, 1), glow * 0.75)
        blend16(t, np.clip(blur(core, 0.8) * 1.3, 0, 1), glow)
        blend16(t, core, (248, 248, 248))
    return f


def warning(t):
    t.px[96:204, 20:300] = t.px[100, 4]
    lines = ['This is a work of fiction. The people,', 'places and other names that appear in it',
             'have no connection to real ones.', 'When you drive, obey the traffic rules,',
             'be considerate of others and drive safely.']
    blend16(t, text_mask(lines, SANS, 13, t.w, t.h, 160, 150, spacing=3), (248, 248, 248))


def inpaint16(t, reg, mask, rounds=40):
    """Fill masked pixels of a 16bpp region from their unmasked neighbours, growing inwards."""
    rgb = t.rgb()[reg].astype(float); m = mask.copy()
    for _ in range(rounds):
        if not m.any(): break
        ok = ~m; acc = np.zeros_like(rgb); cnt = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(rgb * ok[..., None], (dy, dx), (0, 1)); cnt += np.roll(ok, (dy, dx), (0, 1))
        new = m & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]; m &= ~new
    px = t.px[reg]; px[mask] = (c555([rgb[..., 0], rgb[..., 1], rgb[..., 2]]) | (px & 0x8000))[mask]; t.px[reg] = px


def load11(t):
    # vertical white lines "No regrets... on our pride as the fastest locals" between the two girls
    reg = (slice(0, 192), slice(108, 190))
    rgb = t.rgb().astype(int)[reg]
    ink = (rgb.min(2) > 110) & (rgb.max(2) - rgb.min(2) < 50)
    ink[156:] &= rgb[156:].min(2) > 215   # below: only the two '!!' tails, not the pink logo lettering
    ink = np.asarray(Image.fromarray((ink * 255).astype('u1')).filter(ImageFilter.MaxFilter(5))) > 0
    inpaint16(t, reg, ink)
    cov = text_mask(['No regrets,', "that's all.", '', 'We stake', 'our pride', 'as the', 'fastest', 'locals!'], HAND, 11, t.w, t.h, 149, 72, spacing=1)
    blend16(t, np.clip(blur(cov, 1.2) * 2.5, 0, 1), (0, 0, 0))
    blend16(t, cov, (248, 248, 248))


def bubble(box, lines, size, centre, keep_pink=True):
    """Speech bubble: dark lettering inside box (x0, y0, x1, y1) is whitened, then the English is written."""
    def f(t):
        x0, y0, x1, y1 = box
        rgb = t.rgb().astype(int)[y0:y1, x0:x1]
        white = rgb.min(2) > 200
        # bubble interior = white pixels' filled area: lettering is the dark pixels enclosed by it, row by row
        ink = np.zeros_like(white)
        for y in range(white.shape[0]):
            xs = np.where(white[y])[0]
            if len(xs) > 8: ink[y, xs[0]:xs[-1]] = True
        if keep_pink: ink &= ~((rgb[..., 0] > 180) & (rgb[..., 1] < 190) & (rgb[..., 0] - rgb[..., 1] > 30))
        px = t.px[y0:y1, x0:x1]; px[ink] = c555((248, 248, 248)) | (px[ink] & 0x8000); t.px[y0:y1, x0:x1] = px
        blend16(t, text_mask(lines, HAND, size, t.w, t.h, *centre, spacing=0), (24, 24, 24))
    return f


def title(t):
    # (c) line: "(c)1999 Shuichi Shigeno  (c)1999 Kodansha/JAM" over the road texture
    rgb = t.rgb().astype(int)
    y0, y1 = 176, 204
    ink = rgb[y0:y1].min(2) > 110
    ink = np.asarray(Image.fromarray((ink * 255).astype('u1')).filter(ImageFilter.MaxFilter(5))) > 0
    inpaint16(t, (slice(y0, y1), slice(0, t.w)), ink)
    cov = text_mask(['©1999 Shuichi Shigeno   ©1999 Kodansha/JAM'], SERIF, 13, t.w, t.h, 160, 191)
    blend16(t, np.clip(blur(cov, 1.0) * 1.5, 0, 1), (0, 0, 0))
    blend16(t, cov, (232, 232, 232))


# ---------- paletted textures ----------
def nearest(t, rgb, pal=0, skip=(0,)):
    n = 1 << t.bpp; c = t.clut[pal * n:pal * n + n].astype(int)
    p = np.stack([(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3], -1)
    d = ((p - np.array(rgb)) ** 2).sum(1).astype(float)
    for s in skip: d[s] = 1e9
    return int(d.argmin())


def put_text(t, lines, font, size, cx, cy, ink, edge=None, spacing=1, align='c', stroke=1):
    """Paletted text: `edge` index under a stroked copy, then `ink` where coverage > 0.5."""
    if edge is not None:
        m = text_mask(lines, font, size, t.w, t.h, cx, cy, spacing, align, stroke=stroke) > 0.4
        t.px[m] = edge
    m = text_mask(lines, font, size, t.w, t.h, cx, cy, spacing, align) > 0.45
    t.px[m] = ink


def pix_text(t, text, cx, y, ink, edge=None):
    """Crisp small labels with the 12-row pixel font (proportional), centred on cx, top row y."""
    import font
    src = font._load()
    w = sum(src[c][0] for c in text) - 1
    x = int(round(cx - w / 2)); pts = []
    for c in text:
        adv, rows = src[c]
        for r, pat in rows.items():
            pts += [(x + i, y + r) for i, ch in enumerate(pat) if ch == '#']
        x += adv
    if edge is not None:
        for px_, py in pts:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)): t.px[py + dy, px_ + dx] = edge
    for px_, py in pts: t.px[py, px_] = ink


def grconf(t):
    """Key config labels: the kana ボタン ("button") after each pad symbol is erased; the symbols say it all."""
    bg = int(np.bincount(t.px[:12].ravel()).argmax())
    tpl = t.px[12:25, 9:40] != bg          # "ボタン" of the first cell (after the circle symbol)
    ys, xs = np.where(tpl); tpl = tpl[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    th, tw = tpl.shape; n = 0
    ink = t.px != bg
    for y in range(t.h - th):
        for x in range(t.w - tw):
            if (ink[y:y + th, x:x + tw] == tpl).all():
                t.px[y:y + th, x:x + tw][tpl] = bg; n += 1
    assert n >= 14, f'GRCONF: {n} button labels found'


def grpr_mj(t):
    white = int(t.px[9, 9]); edge = int(t.px[9, 8])
    # six "基本項目 N" pills (vertical gradient): kanji -> "BASIC", the digit stays
    for k in range(6):
        y = k * 16
        for r in range(y + 2, y + 13): t.px[r, 7:53] = t.px[r, 5]
        pix_text(t, 'BASIC', 31, y + 1, white, nearest(t, (0, 0, 96)))
    # stamps (クリア / リトライ / キャンセル): bright lettering is filled from the pixel to its left, then rewritten
    rgb = t.rgb().astype(int)
    for (x0, y0, x1, y1), s_, size, test, col in (
            ((84, 4, 108, 14), 'OK', 10, lambda c: (c[..., 0] > 150) & (c[..., 1] < 90), (248, 0, 0)),
            ((84, 19, 150, 31), 'RETRY', 11, lambda c: c.sum(-1) > 330, (200, 248, 248)),
            ((84, 35, 150, 47), 'CANCEL', 11, lambda c: c.sum(-1) > 330, (200, 248, 248))):
        ink = test(rgb[y0:y1, x0:x1])
        ink = np.asarray(Image.fromarray((ink * 255).astype('u1')).filter(ImageFilter.MaxFilter(3))) > 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                if ink[y - y0, x - x0]: t.px[y, x] = t.px[y, x - 1]
        pix_text(t, s_, (x0 + x1) / 2, y0 + (0 if s_ != 'OK' else -1), nearest(t, col))


def course(name):
    """Course select art: the brush kanji on the left become the name, written down the same column in the same whites."""
    def f(t):
        bg = int(np.bincount(t.px.ravel()).argmax())
        rgb = t.rgb().astype(int)
        whiteish = (t.px != bg) & ~(rgb[..., 1] > rgb[..., 0] + 16)   # everything but the green wireframe
        left = np.zeros_like(whiteish); left[:, :122] = True
        t.px[whiteish & left] = bg
        # top to bottom, in the upper 3/4 of the column: the Goal marker is drawn over the bottom of it
        L = 178
        f_ = ImageFont.truetype(ITAL, 46 * 4)
        tw = ImageDraw.Draw(Image.new('L', (8, 8))).textlength(name, font=f_)
        if tw > L * 4: f_ = ImageFont.truetype(ITAL, int(46 * 4 * L * 4 / tw))
        im = Image.new('L', (L * 4, 60 * 4), 0); d = ImageDraw.Draw(im)
        tw = d.textlength(name, font=f_); d.text(((L * 4 - tw) / 2, 30 * 4), name, font=f_, fill=255, anchor='lm')
        cov = np.asarray(im.resize((L, 60), Image.LANCZOS).rotate(-90, expand=True), float) / 255   # (L, 60)
        sh = np.zeros((t.h, t.w)); sh[8:8 + L, 42:102] = cov
        shadow = np.roll(np.roll(sh, 2, 0), 2, 1)
        t.px[(shadow > 0.5) & (t.px == bg)] = nearest(t, (64, 64, 64), skip=(bg,))
        t.px[sh > 0.3] = nearest(t, (150, 150, 150), skip=(bg,)); t.px[sh > 0.6] = nearest(t, (248, 248, 248), skip=(bg,))
    return f


CARDS = {'B014': 'AKINA', 'C008': 'MYOGI', 'F012': 'AKINA', 'G016': 'MYOGI', 'H001': 'AKINA', 'H027': 'USUI',
         'I001': 'AKINA', 'J005': 'AKINA', 'K005': 'AKINA'}
EDITS = {f'{k}.TIM': card(v) for k, v in CARDS.items()}
EDITS.update({
    'THANK00.TIM': warning,
    'LOAD11.TIM': load11,
    'LOAD14.TIM': bubble((8, 14, 112, 170), ['Takumi'], 17, (58, 82)),
    'LOAD15.TIM': bubble((8, 4, 132, 150), ['Taaa-', 'kumiii~!'], 17, (66, 64), keep_pink=False),
    'TITLE2_0.TIM': title, 'TITLE2_1.TIM': title, 'TITLE2_2.TIM': title,
    'GRCONF.TIM': grconf, 'GRPR_MJ.TIM': grpr_mj,
    'COS_AKIN.TIM': course('AKINA'), 'COS_MYOG.TIM': course('MYOGI'), 'COS_USUI.TIM': course('USUI'),
    'COS_RANK.TIM': course('CIRCUIT 1'), 'COS_SHRT.TIM': course('CIRCUIT 2'), 'COS_PRSN.TIM': course('CIRCUIT 3'),
})


def edited(name, b):
    t = Tim(b); EDITS[name](t); return t.bytes()


def apply(exe, data, ent, errors, disc=None):
    """Edits DATA.BIN in place; returns the loose /DATA00 copies (the race program's loading screens) to rewrite."""
    files = {}
    for i, n in enumerate(databin.names(exe)):
        if n in EDITS:
            s, c = ent[i]
            b = bytes(data[s * 2048:(s + c) * 2048])
            try: data[s * 2048:(s + c) * 2048] = edited(n, b)
            except Exception as e: errors.append(f'gfx {n}: {e!r}'); continue
            if disc and n.startswith('LOAD'):
                loose = disc.read(f'/DATA00/{n}')
                assert loose == b[:len(loose)], n
                files[f'/DATA00/{n}'] = bytes(data[s * 2048:s * 2048 + len(loose)])
    return files


if __name__ == '__main__':
    exe = open(f'{ROOT}/work/orig/SLPS_017.93', 'rb').read(); d = open(f'{ROOT}/work/orig/DATA.BIN', 'rb').read()
    ent = databin.entries(exe); os.makedirs(sys.argv[2], exist_ok=True)
    only = sys.argv[3:]
    for i, n in enumerate(databin.names(exe)):
        if n not in EDITS or (only and n[:-4] not in only): continue
        b = databin.get(d, ent, i); a = Tim(b).rgb(); z = Tim(edited(n, b)).rgb()
        Image.fromarray(np.hstack([a, z])).save(f'{sys.argv[2]}/{n[:-4]}.png')
        print(n)
