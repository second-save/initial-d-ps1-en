# Status

Started 2026-12-19. User rulings: no honorifics, staff roll translated, graphics text in scope, all pre-approved
(docs/decisions.md). **Not published**: no remote repo, no release upload; both need the user's say-so.

## Done (v1.0 build, 2026-12-19)
- Story dialogue, 12 chapters / 516 blocks (script/en, lint 0 errors), half-width font hook, scripts relocated to DATA.BIN entry 0.
- System strings (script/exe.en.tsv), save titles (full-width, repacked: exetext.save_labels).
- Graphics (tools/gfx.py): location cards, warning screen, loading bubbles, title © line, key config, practice
  labels, course names.
- Movies (tools/fmv.py): subtitles + cards of STORY1/4/5, staff roll of END1ST/2ND/3RD; `work/fmv/base.bin` cache.
- Patch: dist/initial-d-en.xdelta (re-applied and compared), release/initial-d-en-v1.0.zip (patch + README.txt).
  Patched .bin sha1 3a47b135569daecb53c7f4bd89d469986a5b508a.

## Checked in the emulator (PCSX-Redux headless)
- Smoke boot; title, options, key config, practice mission select, free-running car/tuning/course select.
- Chapter 1 for real: story -> subtitled movie -> loading -> race -> Retire (START confirms) -> lose scene -> YOU LOST.
- Every chapter through `tools/debug/chapter.sh N` (text sheets in work/qa); save prompt after a win branch (ch4).
- Memory card save + slot list from Options (blank card: tools/mkcard.py).
- Movies decoded back from the patched disc with jPSXdec (`fmv.py check`).

## Not checked
- No race was won: post-win flow only through the debug build. Endings (END*.STR) only decoded back, not reached in game.
- D-check result screen (Ryosuke's comments with the time template) and Bunta's practice comments: translated in
  place, not seen in game.
- Controller/neGcon/vibration and memory-card error messages: not triggered.
- Real hardware / DuckStation.

## Notes for next time
- Editing tools/fmv.py, fmvcues.py, gfx.py, script/fmv.tsv or credits.txt invalidates the movie cache: the next
  build re-renders for about 5 minutes. Do not run two builds at once while it does.
- Debug chapter build: the strip of garbage under the picture after the VS screen is a debug-build artifact
  (the race that resets the display is removed); it does not show in the normal flow.
