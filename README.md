# Initial D: English translation (PS1, SLPS-01793)

A fan translation of *Initial D* (頭文字D, Kodansha / JAM 1999) for the PlayStation: the story mode of the first
stage, from the exchange race with the RedSuns to Emperor, told with pre-rendered scenes and movies between races.

![Initial D in English](docs/media/initial-d-en.gif)

| | | |
|---|---|---|
| ![](docs/media/01_story.png) | ![](docs/media/02_card.png) | ![](docs/media/03_movie.png) |
| ![](docs/media/04_practice.png) | ![](docs/media/05_course.png) | ![](docs/media/06_credits.png) |

## Translation status

| Part | Status |
|---|---|
| Story dialogue (12 chapters, 516 text blocks) | English |
| Practice missions and Bunta's comments, D-check results, memory card and controller messages | English |
| Story movie subtitles (3 movies) and their location cards | English, burned into the frames |
| Staff roll (3 ending movies) | English, burned into the frames |
| Location cards, warning screen, loading-screen speech bubbles, course names, practice labels, key config, title copyright line | English (redrawn) |
| Title menu, options, race HUD and pause menu | Already English in the original |
| Title logo, kanji names on the VS portraits (captioned in romaji by the game), signs inside the movies | Japanese |
| Opening and ending songs | Not subtitled |

No honorifics. Names follow the usual romanisations of the series (Takumi Fujiwara, Itsuki, Iketani, Ryosuke and
Keisuke Takahashi, Akina SpeedStars, Akagi RedSuns, Myogi NightKids, Eight-Six).

## Applying the patch
You need your own copy of the game: Redump *Initial D (Japan)*, single track, MODE2/2352.

| | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Original `.bin` | 537,457,872 | `74c166eb` | `bc0b10868c2ec6900a21bb6c43fb2994` | `8ce1e804177ca4b5f67400833d09f8c885ce34b8` |
| Patched `.bin` | 537,457,872 | `f3219eb8` | `a9b06969e260d7da61d96378e358749d` | `cd8be0b552e7583f7bddd61a929a7d5d2d55c7ce` |

Download `initial-d-en.xdelta` from the Releases page and apply it with [xdelta3](https://github.com/jmacd/xdelta)
or [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher):

```
xdelta3 -d -B 537457872 -s "Initial D (Japan).bin" initial-d-en.xdelta "Initial D (English).bin"
```

Then point your `.cue` at the new `.bin` (`TRACK 01 MODE2/2352`). The patch is large (about 99 MB) because the subtitled movies are re-encoded. Savestates made with the Japanese disc
will not work with the English one; memory card saves should (the save format is unchanged), but this was not tested.

Tested in PCSX-Redux (movies checked by decoding them back with jPSXdec). It should run anywhere the original runs.

## Known issues
- The story text was checked in the emulator chapter by chapter with a debug build that plays each chapter without
  its races. Chapter 1 was also played for real up to losing the race; no race was won in testing, so the
  post-win scenes were only seen through the debug build. If a box overflows or reads wrong, please open an issue
  with a screenshot.
- Staff-roll name readings are best guesses from the kanji.
- In the movies, the Japanese subtitle is erased under the English one: a soft blurred band stays behind the text,
  with faint specks where it crossed something white (a shirt collar).

## Building from source
Python 3.14 with `capstone pillow numpy`, Java and [jPSXdec](https://github.com/m35/jpsxdec) for the movies; your
own disc as `rom/initiald.bin` + `rom/initiald.cue`.

```
python3.14 -m venv .venv && .venv/bin/pip install capstone pillow numpy
tools/fmvdump.sh                                  # decode the movies once (work/fmv)
.venv/bin/python -X utf8 tools/build.py           # -> build/initiald-en.bin (+ .cue)
.venv/bin/python -X utf8 tools/lint_story.py      # line lengths, alphabet
tools/debug/chapter.sh 3                          # QA build: chapter 3 without its race, shots in work/run/ch3
```

- `script/en/NNN.tsv`: the story script per chapter (Japanese in `script/jp/`); `script/exe.en.tsv`: system strings;
  `script/fmv.tsv`: movie subtitles; `script/credits.txt`: staff roll. `glossary.md`: names, terms, style.
- `docs/re/text.md`: the script format, text renderer and half-width font hook; `docs/decisions.md`: what was
  changed and why.
- `tools/`: disc and archive tools, the font hook (`engine.py`), string, graphics (`gfx.py`) and movie (`fmv.py`) stages.

Unofficial fan work, not affiliated with Kodansha, JAM or Shuichi Shigeno. No game data is included in this
repository; do not ask for ROMs or pre-patched images. Translated with AI assistance (Claude) and checked in the emulator.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
