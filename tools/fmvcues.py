"""Find the burned-in subtitle cues of a story movie (white text in the bottom band of the decoded frames).
usage: fmvcues.py NAME   -> work/fmv/cues_NAME.tsv (first frame, last frame, x0, y0, x1, y1) and
                            work/fmv/cues_NAME_N.png strips (2x, 20 per sheet, labelled with the row number) to transcribe
Library: band_mask(rgb array) -> bool mask of subtitle-white pixels (whole frame, False above the band)"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAND = 168          # subtitles live below this row
FRAME = lambda name, n: f'{ROOT}/work/fmv/{name}/MOV/{name}.STR[0][{n:04d}].png'


def band_mask(a):
    m = np.zeros(a.shape[:2], bool)
    b = a[BAND:].astype(int)
    m[BAND:] = (b.min(2) > 185) & (b.max(2) - b.min(2) < 40)
    return m


def cues(name):
    n = len(glob.glob(f'{ROOT}/work/fmv/{name}/MOV/*.png'))
    out, cur = [], None    # cur = [first, last, votes, count]
    for f in range(n):
        m = band_mask(np.asarray(Image.open(FRAME(name, f)).convert('RGB')))
        if cur is not None:
            ref = cur[2] / cur[3] > 0.5
            inter = (m & ref).sum(); union = (m | ref).sum()
            if union and inter / union > 0.55:
                cur[1] = f; cur[2] += m; cur[3] += 1; continue
            out.append(cur); cur = None
        if m.sum() > 60: cur = [f, f, m.astype(int), 1]
    if cur: out.append(cur)
    res = []
    for a, b, votes, cnt in out:
        if b - a < 6: continue
        ref = votes / cnt > 0.7
        ys, xs = np.where(ref)
        if len(ys) < 60: continue
        res.append((a, b, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return res


if __name__ == '__main__':
    name = sys.argv[1]; res = cues(name)
    with open(f'{ROOT}/work/fmv/cues_{name}.tsv', 'w') as f:
        for r in res: f.write('\t'.join(map(str, r)) + '\n')
    for p in range(0, len(res), 20):
        part = res[p:p + 20]
        sheet = Image.new('RGB', (2 * 640 + 60, 10 * 84), (40, 0, 60)); d = ImageDraw.Draw(sheet)
        for k, r in enumerate(part):
            im = Image.open(FRAME(name, (r[0] + r[1]) // 2)).crop((0, BAND, 320, 208)).resize((640, 80), Image.LANCZOS)
            x, y = (k % 2) * 670, (k // 2) * 84
            sheet.paste(im, (x + 30, y)); d.text((x + 2, y + 30), str(p + k), fill=(255, 255, 0))
        sheet.save(f'{ROOT}/work/fmv/cues_{name}_{p // 20}.png')
    print(name, len(res), 'cues', [(r[0], r[1]) for r in res[:6]])
