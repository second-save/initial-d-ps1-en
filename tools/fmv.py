"""English burned into the movies: story subtitles and location cards (script/fmv.tsv), staff roll (script/credits.txt).

fmv.py frames [NAME..]   paint the changed frames -> work/fmv/out/NAME/NNNN.png (original frames: tools/fmvdump.sh)
fmv.py render            frames + jPSXdec whole-frame replace on a copy of the disc -> work/fmv/base.bin (cached);
                         build.py builds on that copy when it is current
fmv.py check NAME F..    decode frames back from base.bin: original | patched pairs -> work/fmv/check_NAME.png
Japanese text is erased by a masked blur of its own pixels (static white mask voted over the cue), then the
English is drawn in the same place and style. jPSXdec: tools/jpsxdec -> ~/develop/tools/jpsxdec (shared).
"""
import glob, hashlib, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fmvcues import band_mask, FRAME

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = f'{R}/work/fmv'
JAR = f'{R}/tools/jpsxdec/jpsxdec_v2.1-beta/jpsxdec.jar'
BASE = f'{W}/base.bin'
ITEM = {'END1ST': 9720, 'END2ND': 9723, 'END3RD': 9726, 'STORY1': 9735, 'STORY4': 9738, 'STORY5': 9741}
# shortcut: macOS system font, bundle a TTF if someone builds elsewhere
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
SS = 4


def load(name, n): return np.asarray(Image.open(FRAME(name, n)).convert('RGB')).astype(float)
def count(name): return len(glob.glob(f'{W}/{name}/MOV/*.png'))


def dilate(m, r):
    return np.asarray(Image.fromarray((m * 255).astype('u1')).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def blur(a, r):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(r)), float)


def erode(m, r):
    return np.asarray(Image.fromarray((m * 255).astype('u1')).filter(ImageFilter.MinFilter(2 * r + 1))) > 0


def erase(a, m):
    """Replace masked pixels by a blur of the unmasked ones around them (a wider blur where few are near)."""
    keep = (~m).astype(float)
    out = a.copy()
    w5, w12 = blur(keep * 255, 5) / 255, blur(keep * 255, 12) / 255
    for c in range(3):
        f5 = blur(a[..., c] * keep, 5) / np.maximum(w5, 0.02)
        f12 = blur(a[..., c] * keep, 12) / np.maximum(w12, 0.02)
        out[..., c][m] = np.where(w5 > 0.15, f5, f12)[m]
    return out


def text_layer(lines, size, cy, w=320, h=208, cx=160, lead=13):
    """(ink coverage, outline coverage) of centred lines; cy = centre row of the block."""
    f = ImageFont.truetype(FONT, size * SS)
    ink = Image.new('L', (w * SS, h * SS), 0); edge = Image.new('L', (w * SS, h * SS), 0)
    y = (cy - lead * len(lines) / 2) * SS
    for l in lines:
        x = cx * SS - ImageDraw.Draw(ink).textlength(l, font=f) / 2
        ImageDraw.Draw(ink).text((x, y), l, font=f, fill=255)
        ImageDraw.Draw(edge).text((x, y), l, font=f, fill=255, stroke_width=int(1.4 * SS), stroke_fill=255)
        y += lead * SS
    g = lambda im: np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255
    return g(ink), g(edge)


def draw(a, layer, alpha=1.0, ink=(240, 240, 240), edge=(8, 8, 8)):
    i, e = layer
    for cov, col in ((e * alpha, edge), (i * alpha, ink)):
        a = a * (1 - cov[..., None]) + np.array(col, float) * cov[..., None]
    return a


# ---------- story movies ----------
def rows(name):
    for l in open(f'{R}/script/fmv.tsv', encoding='utf8'):
        p = l.rstrip('\n').split('\t')
        if len(p) == 4 and p[0] == name: yield int(p[1]), int(p[2]), p[3]


def card_frames(name, a, b, place):
    import gfx
    fr = {n: load(name, n) for n in range(a, b + 1)}
    key = max(fr, key=lambda n: fr[n].sum())
    class T: pass
    t = T(); t.w, t.h = 320, 208
    t.px = gfx.c555([fr[key][..., 0], fr[key][..., 1], fr[key][..., 2]])
    t.rgb = lambda pal=0: np.stack([(t.px & 31) << 3, (t.px >> 5 & 31) << 3, (t.px >> 10 & 31) << 3], -1).astype('u1')
    gfx.card(place)(t)
    eng = t.rgb().astype(float); tot = fr[key].sum()
    for n, a_ in fr.items():
        f = a_.sum() / tot
        if f > 0.02 and a_[150:].max() < 12: yield n, eng * f


def sub_frames(name, a, b, text, lo, hi):
    """Frames a..b carry the cue; lo..hi is how far a fade may reach (to the neighbouring cues)."""
    votes = sum(band_mask(load(name, n)) for n in range(a, b + 1))
    m = votes > (b - a + 1) * 0.5
    ys = np.where(m.any(1))[0]
    # white areas thicker than a glyph stroke are picture (a shirt), not text: erasing them left dark smears
    thick = dilate(erode(m, 2), 2) & m
    hole = dilate(m & ~thick, 3) & ~erode(thick, 1); ring = dilate(m, 2) & ~dilate(m, 1)
    layer = text_layer(text.split('|'), 12, (ys.min() + ys.max() + 1) / 2 - 0.5)
    lum = lambda x: x.sum(2) / 3
    con = {n: lum(load(name, n))[m].mean() - lum(load(name, n))[ring].mean() for n in range(lo, hi + 1)}
    ref = np.median(sorted(con[n] for n in range(a, b + 1))[(b - a + 1) // 2:])
    for n in range(lo, hi + 1):
        alpha = min(1.0, max(0.0, con[n] / ref))
        if a <= n <= b and alpha > 0.7: alpha = 1.0
        if alpha < 0.03: continue
        yield n, draw(erase(load(name, n), hole), layer, alpha)


def story(name):
    rs = list(rows(name)); total = count(name)
    for k, (a, b, text) in enumerate(rs):
        if text.startswith('CARD:'):
            yield from card_frames(name, a, b, text[5:]); continue
        # a fade may reach into the gap to the neighbouring cue: each side gets half of it
        lo = max(a - 10, (rs[k - 1][1] + a) // 2 + 1 if k else 0)
        hi = min(b + 10, (b + rs[k + 1][0]) // 2 if k + 1 < len(rs) else total - 1)
        yield from sub_frames(name, a, b, text, lo, hi)


# ---------- ending movies: staff roll ----------
TOP, BOT = 28, 184     # picture window rows (letterbox bars outside); the cards are clipped to it
ROLE, NAME = '/System/Library/Fonts/Supplemental/Arial Italic.ttf', FONT


def cards():
    out = []
    for l in open(f'{R}/script/credits.txt', encoding='utf8'):
        l = l.rstrip('\n')
        if not l or l.startswith('# '): continue
        if l.startswith('card '): out.append((list(map(int, l.split()[1:])), []))
        else: out[-1][1].append(l)
    return out


def tophat(a):
    """Thin bright strokes (the credits lettering): luminance minus its 5x5 opening."""
    lum = Image.fromarray(np.clip(a, 0, 255).astype('u1')).convert('L')
    op = lum.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    return np.clip(np.asarray(lum, float) - np.asarray(op, float) - 16, 0, None)


def card_art(box, lines):
    """English card: (ink coverage, outline coverage, panel box) on a 320x208 canvas at the hold position."""
    _, x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    spec = [(ROLE, 10, 12, l[1:]) if l.startswith('#') else (NAME, 10 if len(l) > 44 else 11, 13, l) for l in lines]
    gaps = [4 if k and sp[0] == ROLE else 0 for k, sp in enumerate(spec)]
    total = sum(sp[2] for sp in spec) + sum(gaps)
    y = min(max(cy - total / 2, TOP + 2), BOT - 2 - total)
    ink = Image.new('L', (320 * SS, 208 * SS), 0); edge = Image.new('L', (320 * SS, 208 * SS), 0)
    wmax = 0
    for (font, size, lead, text), gap in zip(spec, gaps):
        y += gap
        f = ImageFont.truetype(font, size * SS)
        tw = ImageDraw.Draw(ink).textlength(text, font=f); wmax = max(wmax, tw / SS)
        x = min(max(cx * SS - tw / 2, 4 * SS), 316 * SS - tw)
        ImageDraw.Draw(ink).text((x, y * SS), text, font=f, fill=255)
        ImageDraw.Draw(edge).text((x, y * SS), text, font=f, fill=255, stroke_width=int(1.3 * SS), stroke_fill=255)
        y += lead
    g = lambda im: np.asarray(im.resize((320, 208), Image.LANCZOS), float) / 255
    ink, edge = g(ink), g(edge)
    ys, xs = np.where(edge > 0.05)
    panel = (max(0, min(x0, xs.min()) - 5), max(TOP, min(y0, ys.min()) - 4), min(320, max(x1, xs.max()) + 5), min(BOT, max(y1, ys.max()) + 4))
    return ink, edge, panel


def track(th, tpl, box, n):
    """Where a card is in each frame: {frame: (rows it sits below its hold position, opacity)}.
    tpl = lettering template (tophat of the END1ST hold frame inside box); th = tophat of every frame."""
    _, x0, y0, x1, y1 = box
    tt = (tpl * tpl).sum()

    def score(f, s):
        a, b = max(TOP, y0 + s), min(BOT, y1 + s)
        if b - a < 5: return 0.0, 0.0
        t = tpl[a - s - y0:b - s - y0]; v = th[f][a:b, x0:x1].astype(float)
        den = np.sqrt((t * t).sum() * (v * v).sum())
        return ((t * v).sum() / den if den else 0.0), (t * v).sum() / max((t * t).sum(), tt * 0.15)

    hold = max(range(n), key=lambda f: score(f, 0)[0])
    assert score(hold, 0)[0] > 0.5, f'card {box[0]}: not found (best match {score(hold, 0)[0]:.2f})'
    pos = {hold: (0, score(hold, 0)[1])}
    for step, lo, hi in ((-1, 0, 14), (1, -14, 0)):     # earlier frames: lower on screen; later: higher
        s, f, miss = 0, hold + step, 0
        while 0 <= f < n and miss < 4:
            c = max(range(s + lo, s + hi + 1), key=lambda k: (round(score(f, k)[0], 2), -abs(k - s)))
            ncc, a = score(f, c)
            if ncc < 0.22 or a < 0.05: miss += 1
            else: miss = 0; s = c; pos[f] = (s, a)
            f += step
    ref = np.percentile([a for _, a in pos.values()], 80)
    return {f: (s, min(1.0, a / ref)) for f, (s, a) in pos.items()}


def roll(name):
    n = count(name)
    th = [tophat(load(name, f)).astype('f4') for f in range(n)]
    plan = {}
    for box, lines in cards():
        _, x0, y0, x1, y1 = box
        tpl = tophat(load('END1ST', box[0]))[y0:y1, x0:x1]
        art = card_art(box, lines)
        for f, (s, a) in track(th, tpl, box, n).items():
            if a > 0.05: plan.setdefault(f, []).append((s, a, art))
    for f in sorted(plan):
        img = load(name, f)
        for s, a, (ink, edge, (x0, y0, x1, y1)) in plan[f]:
            ya, yb = max(TOP, y0 + s), min(BOT, y1 + s)
            if yb <= ya: continue
            # panel: the lettering is thin, a 5x5 opening removes it; dimmed so the English reads
            reg = Image.fromarray(np.clip(img[ya:yb, x0:x1], 0, 255).astype('u1'))
            clean = np.asarray(reg.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
                               .filter(ImageFilter.GaussianBlur(1.5)), float)
            # the Japanese goes at any opacity (a half-erased fade would show both texts); only the dimming fades
            img[ya:yb, x0:x1] = clean * (1 - 0.4 * min(1.0, a * 1.6))
            sh = lambda m: np.roll(m, s, 0) * (np.arange(208)[:, None] >= ya) * (np.arange(208)[:, None] < yb)
            img = draw(img, (sh(ink), sh(edge)), a)
        yield f, img


PAINT = {'STORY1': story, 'STORY4': story, 'STORY5': story, 'END1ST': roll, 'END2ND': roll, 'END3RD': roll}


def frames(name):
    d = f'{W}/out/{name}'
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    done = []
    for n, a in PAINT[name](name):
        Image.fromarray(np.clip(a + 0.5, 0, 255).astype('u1')).save(f'{d}/{n:04d}.png'); done.append(n)
    assert len(done) == len(set(done)), f'{name}: a frame painted twice'
    xml = ['<?xml version="1.0"?>', '<str-replace version="0.3">']
    # whole-frame replace: partial replace keeps the frame's quantisation, too coarse for small text
    xml += [f'<replace frame="{n}">{d}/{n:04d}.png</replace>' for n in sorted(done)] + ['</str-replace>']
    open(f'{d}.xml', 'w').write('\n'.join(xml) + '\n')
    print(f'{name}: {len(done)} frames')


def jpsxdec(*args):
    r = subprocess.run(['java', '-jar', JAR, *args], capture_output=True, text=True, cwd=W)   # its *.log files
    if r.returncode: raise SystemExit(f'jpsxdec {" ".join(args)}: {r.stdout[-500:]}{r.stderr[-500:]}')
    return r.stdout


def stamp():
    h = hashlib.sha1()
    for f in (__file__, f'{R}/tools/fmvcues.py', f'{R}/tools/gfx.py', f'{R}/script/fmv.tsv', f'{R}/script/credits.txt'):
        if os.path.exists(f): h.update(open(f, 'rb').read())
    return h.hexdigest()


def current():
    return os.path.exists(BASE) and os.path.exists(f'{BASE}.stamp') and open(f'{BASE}.stamp').read() == stamp()


def render():
    if current(): return BASE
    for name in PAINT: frames(name)
    shutil.copyfile(f'{R}/rom/initiald.bin', f'{BASE}.tmp')
    idx = open(f'{W}/orig.idx', encoding='utf8').read().replace('Filename:rom/initiald.bin', f'Filename:{BASE}.tmp')
    assert f'{BASE}.tmp' in idx
    open(f'{W}/base.idx', 'w', encoding='utf8').write(idx)
    for name in PAINT:
        out = jpsxdec('-x', f'{W}/base.idx', '-i', str(ITEM[name]), '-replaceframes', f'{W}/out/{name}.xml')
        open(f'{W}/out/{name}.log', 'w').write(out)
    os.replace(f'{BASE}.tmp', BASE)
    open(f'{W}/base.idx', 'w', encoding='utf8').write(idx.replace(f'{BASE}.tmp', BASE))
    open(f'{BASE}.stamp', 'w').write(stamp())
    return BASE


def check(name, picks):
    d = f'{W}/check/{name}'; shutil.rmtree(d, ignore_errors=True)
    jpsxdec('-x', f'{W}/base.idx', '-i', str(ITEM[name]), '-vf', 'png', '-noaud', '-dir', d)
    sheet = Image.new('RGB', (640, 208 * len(picks)))
    for k, n in enumerate(picks):
        sheet.paste(Image.open(FRAME(name, n)), (0, 208 * k))
        sheet.paste(Image.open(f'{d}/MOV/{name}.STR[0][{n:04d}].png'), (320, 208 * k))
    sheet.save(f'{W}/check_{name}.png'); print(f'{W}/check_{name}.png')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'frames':
        for n in sys.argv[2:] or PAINT: frames(n)
    elif cmd == 'render': print(render())
    elif cmd == 'check': check(sys.argv[2], [int(x) for x in sys.argv[3:]])
    else: sys.exit(__doc__)
