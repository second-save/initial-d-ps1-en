# Status

Started 2026-12-19. User rulings: no honorifics, staff roll translated, graphics text in scope, all pre-approved,
work non-stop until playable in English.

## Done
- Recon (docs/re/text.md), disc tools, half-width font hook (works in game), story script rebuild.
- Story dialogue handed to two translator agents: script/en/505-516.tsv (lint: tools/lint_story.py).

## Next
1. EXE strings: script/exe.en.tsv + tools/exetext.py (in place).
2. Graphics: tools/gfx.py (list in docs/re/text.md).
3. Movies: subtitles (STORY1/4/5) and staff roll (END1ST/2ND/3RD), jPSXdec frame replace (see twinbee-rpg tools/fmv.py).
4. Debug tool (tools/debug): per-chapter linear script in slot 505 to view every line; QA sheets.
5. README, xdelta patch, release zip.

## Open
- Race pause menu "Retire" did not confirm with circle/cross in a headless run (not looked into).
