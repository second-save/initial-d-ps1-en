"""Release trailer and README GIF: title cards + docs/media stills + captured clips, silent.
Clips come from an emu.py shot run of build/initiald-en.cue (gitignored, re-make it first):
  tools/run.sh build/initiald-en.cue media --route tools/routes/ch1.txt --sav work/blank.mcd --shot-every 4
and from the painted staff-roll frames of tools/fmv.py (work/fmv/out/END1ST).
Usage: .venv/bin/python tools/trailer.py [gif]   -> dist/initial-d-en-trailer.mp4 | docs/media/initial-d-en.gif
(needs ffmpeg; gif also needs gifsicle)"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MEDIA, RUN, ROLL = ROOT / "docs/media", ROOT / "work/run/media", ROOT / "work/fmv/out/END1ST"
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
W, H, FPS, FADE = 1280, 720, 30, 10  # FADE in frames


def card(*lines):
    """lines: (text, size, grey) tuples, centred as a block on black."""
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    fonts = [ImageFont.truetype(FONT, s) for _, s, _ in lines]
    hs = [d.textbbox((0, 0), t or " ", font=f)[3] + s // 2 for (t, s, _), f in zip(lines, fonts)]
    y = (H - sum(hs)) // 2
    for (t, s, g), f, h in zip(lines, fonts, hs):
        d.text((W // 2, y), t, font=f, fill=g if isinstance(g, tuple) else (g, g, g), anchor="mt")
        y += h
    return im


def fit(im, zoom=1.0):
    """Any frame to 4:3 960x720, pillarboxed (PS1 modes are 320/640 wide; 320x208 movie frames get their bars back)."""
    im = im.convert("RGB")
    if im.size == (320, 208):
        c = Image.new("RGB", (320, 240)); c.paste(im, (0, 16)); im = c
    im = im.resize((round(960 * zoom), round(720 * zoom)), Image.LANCZOS)
    if zoom > 1: im = im.crop(((im.width - 960) // 2, (im.height - 720) // 2, (im.width + 960) // 2, (im.height + 720) // 2))
    out = Image.new("RGB", (W, H))
    out.paste(im, ((W - 960) // 2, 0))
    return out


def still(name, sec):  # slow push-in so stills are not dead frames
    im = Image.open(MEDIA / f"{name}.png")
    n = int(sec * FPS)
    return [fit(im, 1 + 0.05 * i / n) for i in range(n)]


def clip(first, last, step=4, d=RUN, fmt="f{:06d}.png", src_fps=15):
    """Frames first..last every step, at real speed (emu shots every 4 frames and the movies are both 15 fps)."""
    frames = []
    for k, n in enumerate(range(first, last + 1, step)):
        if (d / fmt.format(n)).exists(): f = fit(Image.open(d / fmt.format(n)))  # a missed shot repeats the last
        frames += [f] * (round((k + 1) * FPS / src_fps) - round(k * FPS / src_fps))
    return frames


def hold(im, sec):
    return [im] * int(sec * FPS)


def encode(shots, out):
    out.parent.mkdir(exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H))
    for frames in shots:
        for i, f in enumerate(frames):  # fade each shot in and out through black
            a = min(1, (i + 1) / FADE, (len(frames) - i) / FADE)
            ff.stdin.write(Image.blend(black, f, a).tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg failed"
    print(out)


def gif(ranges, out, limit=1_000_000):
    """README GIF under `limit` bytes: capture ranges at 7.5 fps, 448 px wide, lossier until it fits."""
    tmp = ROOT / "work/gif"; tmp.mkdir(parents=True, exist_ok=True)
    for old in tmp.glob("*.png"): old.unlink()
    k = 0
    for first, last in ranges:
        for n in range(first, last + 1, 8):
            if (RUN / f"f{n:06d}.png").exists(): im = Image.open(RUN / f"f{n:06d}.png")
            im.convert("RGB").resize((448, 336), Image.LANCZOS).save(tmp / f"{k:04d}.png"); k += 1
    raw = tmp / "raw.gif"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "7.5", "-i", str(tmp / "%04d.png"), "-vf",
                    "split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                    str(raw)], check=True)
    for lossy in (20, 40, 60, 80, 120, 160, 200):
        subprocess.run(["gifsicle", "-O3", f"--lossy={lossy}", str(raw), "-o", str(out)], check=True)
        if out.stat().st_size <= limit: break
    assert out.stat().st_size <= limit, f"gif is {out.stat().st_size} bytes: shorten the ranges"
    print(out, out.stat().st_size, f"lossy={lossy}", k, "frames")


T = lambda t, s=40, g=255: (t, s, g)  # noqa: E731
YEL = (255, 214, 64)

MOV = lambda n: 7804 + 4 * n  # noqa: E731  capture frame of STORY1 movie frame n
GIF = [(3560, 4100), (MOV(244), MOV(305)), (MOV(1603), MOV(1644))]


def SHOTS():
    return [
        hold(card(T("Kodansha / JAM – PlayStation – 1999", 30, 170), T("Initial D", 110, YEL),
                  T("Now in English", 48)), 3.5),
        clip(2080, 2280),
        hold(card(T("The whole story mode in English"), T("12 chapters, from the RedSuns to Emperor", 30, 170)), 2.5),
        clip(3440, 4300),
        hold(card(T("Movies subtitled"), T("and their location cards redrawn", 30, 170)), 2.2),
        clip(MOV(20), MOV(88)), clip(MOV(244), MOV(310)), clip(MOV(1169), MOV(1345)), clip(MOV(1603), MOV(1644)),
        hold(card(T("Practice, saves and menus too"), T("plus course names and loading screens", 30, 170)), 2.2),
        still("04_practice", 2.2), still("05_course", 2.2),
        clip(19400, 20100),
        hold(card(T("Staff roll translated")), 1.8),
        clip(150, 330, 1, ROLL, "{:04d}.png"),
        hold(card(T("Initial D – English patch v1.0", 40, YEL), T("github.com/second-save/initial-d-ps1-en", 32, 220),
                  T("", 16), T("Fan translation by second-save", 28, 170),
                  T("Patch only: bring your own copy of the game", 24, 140)), 5),
    ]


if __name__ == "__main__":
    if sys.argv[1:] == ["gif"]:
        gif(GIF, MEDIA / "initial-d-en.gif")
    else:
        encode(SHOTS(), ROOT / "dist/initial-d-en-trailer.mp4")
