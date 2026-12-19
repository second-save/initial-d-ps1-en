"""Staff roll analysis of an ending movie (END1ST/2ND/3RD): the credits come as sheets of thin white text that
scroll up into the letterboxed picture, pause, scroll on or fade out.
A sheet = one stretch of frames with text on screen. For every frame of it: its scroll offset (registration of
consecutive text masks) and its opacity; and the sheet's text mask in scroll space (voted over its frames).
usage: fmvroll.py NAME   -> work/fmv/roll_NAME.npz (cached analysis), work/fmv/roll_NAME_N.png (2x pictures of every
                            sheet with its text segments boxed and numbered, to transcribe) and the segment list
Library: analyse(name) -> list of sheets {first, offs[], alpha[], mask (H, 320) bool, segs [(x0, y0, x1, y1)]}"""
import glob, os, pickle, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = f'{ROOT}/work/fmv'
FRAME = lambda name, n: f'{W}/{name}/MOV/{name}.STR[0][{n:04d}].png'
TOP, BOT = 28, 184      # picture window rows (letterbox bars outside)


def tophat(a):
    """Thin bright strokes: luminance minus its 5x5 opening, inside the picture window."""
    lum = Image.fromarray(a.astype('u1')).convert('L')
    op = lum.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    t = np.asarray(lum, float) - np.asarray(op, float)
    sat = a.max(2).astype(float) - a.min(2)
    t[sat > 36] = 0; t[:TOP] = 0; t[BOT:] = 0
    return t


def shift_of(m0, m1):
    """Rows the text moved up between two masks (0..14)."""
    best, bs = 0, -1
    for s in range(0, 15):
        v = (m0[s:] & m1[:m1.shape[0] - s]).sum()
        if v > bs * 1.02: best, bs = s, v
    return best


def analyse(name, force=False):
    cache = f'{W}/roll_{name}.pkl'
    if os.path.exists(cache) and not force: return pickle.load(open(cache, 'rb'))
    n = len(glob.glob(f'{W}/{name}/MOV/*.png'))
    th = [tophat(np.asarray(Image.open(FRAME(name, f)).convert('RGB')).astype(int)) for f in range(n)]
    cnt = np.array([(t > 40).sum() for t in th])
    on = cnt > 25
    # close 3-frame gaps, then runs
    sheets, f = [], 0
    while f < n:
        if not on[f]: f += 1; continue
        g = f
        while g + 1 < n and (on[g + 1] or on[g + 1:g + 5].any()): g += 1
        if g - f > 12: sheets.append((f, g))
        f = g + 1
    out = []
    for a, b in sheets:
        offs = [0]
        for f in range(a, b):
            m0, m1 = th[f] > 40, th[f + 1] > 40
            offs.append(offs[-1] + (shift_of(m0, m1) if m0.sum() > 25 and m1.sum() > 25 else 0))
        H = 208 + offs[-1]
        votes = np.zeros((H, 320)); seen = np.zeros((H, 1))
        for k, f in enumerate(range(a, b + 1)):
            votes[offs[k]:offs[k] + 208] += th[f] > 24
            seen[offs[k] + TOP:offs[k] + BOT] += 1
        # a pixel is text when it shows in most of the frames that had it on screen while the sheet was opaque
        peak = np.percentile(votes[votes > 0], 90) if (votes > 0).any() else 1
        mask = votes > np.maximum(seen * 0.35, 3)
        alpha = []
        for k, f in enumerate(range(a, b + 1)):
            vis = mask[offs[k]:offs[k] + 208]
            alpha.append(float(th[f][vis].mean()) if vis.sum() > 20 else 0.0)
        ref = np.percentile(alpha, 85) or 1.0
        alpha = [min(1.0, x / ref) for x in alpha]
        out.append({'first': a, 'offs': offs, 'alpha': alpha, 'mask': mask, 'segs': segments(mask)})
    pickle.dump(out, open(cache, 'wb'))
    return out


def segments(m):
    """Text boxes (x0, y0, x1, y1) in reading order: row bands, split at column gaps over 14 px."""
    out = []
    rows = np.flatnonzero(m.sum(1) > 1)
    if not len(rows): return out
    for band in np.split(rows, np.flatnonzero(np.diff(rows) > 2) + 1):
        y0, y1 = band[0], band[-1] + 1
        if y1 - y0 < 5: continue
        cols = np.flatnonzero(m[y0:y1].any(0))
        for c in np.split(cols, np.flatnonzero(np.diff(cols) > 14) + 1):
            if len(c) > 3: out.append((int(c[0]), int(y0), int(c[-1]) + 1, int(y1)))
    return out


def picture(name, sh):
    """The sheet as it looks: every scroll-space row taken from the most opaque frame that shows it."""
    H = sh['mask'].shape[0]
    img = np.zeros((H, 320, 3), 'u1'); best = np.zeros(H)
    for k, off in enumerate(sh['offs']):
        if sh['alpha'][k] < 0.5: continue
        a = np.asarray(Image.open(FRAME(name, sh['first'] + k)).convert('RGB'))
        rows = np.arange(off + TOP + 6, off + BOT - 6)
        new = rows[best[rows] < sh['alpha'][k]]
        img[new] = a[new - off]; best[new] = sh['alpha'][k]
    return Image.fromarray(img)


if __name__ == '__main__':
    name = sys.argv[1]
    sheets = analyse(name, force=True)
    for i, sh in enumerate(sheets):
        im = picture(name, sh)
        ys = [s[1] for s in sh['segs']] + [s[3] for s in sh['segs']]
        y0, y1 = max(0, min(ys) - 4), min(im.height, max(ys) + 4)
        im = im.crop((0, y0, 320, y1)).resize((960, (y1 - y0) * 3), Image.LANCZOS); d = ImageDraw.Draw(im)
        for k, (a, b, c, e) in enumerate(sh['segs']):
            d.rectangle((a * 3 - 2, (b - y0) * 3 - 2, c * 3 + 1, (e - y0) * 3 + 1), outline=(255, 0, 255))
            d.text((a * 3 - 14, (b - y0) * 3), str(k), fill=(255, 255, 0))
        im.save(f'{W}/roll_{name}_{i:02d}.png')
        print(i, sh['first'], len(sh['offs']), 'scroll', sh['offs'][-1], 'segs', len(sh['segs']))
