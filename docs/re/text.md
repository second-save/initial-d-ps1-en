# Initial D (PS1, SLPS-01793) – reverse-engineering notes

Disc: `rom/initiald.bin` (sha1 in `rom.sha1`). Two EXEs, both at 0x80012000 (file offset + 0x80011800):
`SLPS_017.93` (menus, story, practice; unoptimised game code + SDK) and `GAME.PXE` (the race; no Japanese text,
HUD and pause menu already English). No earlier English patch exists (searched 2026-12-19).

## DATA.BIN archive
- 554 entries. Table in the EXE at 80078fd0: `u32 start sector, u32 sector count`; name pointers at 8007a128, same
  order. Files are found by name (80027c3c), so entries can be rewritten in place up to their sector count.
- `tools/databin.py list|png`. Entries 505-516 `STORYnn.DCM` are the story scripts; `*.TIM` are images
  (some TIM length fields leave out their 12-byte header).

## Story scripts (`tools/script.py`)
- `u32` offset per command, table ends with FFFFFFFF; commands are `op F0 args FF FF`.
- op 01 text: `u16 len`, then `"\n[speaker]:0:x:y\nline\nline\n@\n"` blocks, NUL padded to even. The speaker tag is
  not drawn (keep it byte-identical); `@` waits for a button and clears. Two lines show, more scroll.
- Other ops: 02 load image (name), 0b show image, 0c wait, 0d BGM, 0f movie (STORYn.STR), 08 VS portraits,
  10 race, 11 jump if "WIN" (arg = offset into the command table), 14 entry points, 15 next chapter, 1b end.
- Loaded into an 8 KB buffer at 800e4a88: a script must stay under 0x2000 bytes and its sector count.
- Text box: 256-px texture at VRAM (896,0) = 16 full-width or 32 half-width characters a line.

## Text renderer
- 8001a444 `glyph(colour, x, y, ptr)`: Shift-JIS code from 2 bytes, `Krom2RawAdd` (8005f898, BIOS kanji font),
  shadow + ink through two remap tables into a 16x16 4bpp cell, `LoadImage` 16x15. x is in VRAM words (4 px).
- Callers, all stepping 2 bytes / 16 px per glyph:
  - 80058b14 story parser: `@` page, `\n` line, `p<digit>` colour, space = half advance, `[` speaker tag.
  - 8001a990 `drawstr(x, y, s)`: `p<digit>`, space, `\n`.
  - 8003b5e8 one line until `\n`/NUL.
  - 8003f940 results text: `@` = line break (+20 px), `\n`/NUL = end, `￥` (81 8F) = the time, drawn from the
    template `００分００秒００` whose digit bytes the code bumps in place (so it stays full-width).
- **English hook (`tools/engine.py`)**: the `jal Krom2RawAdd` at 8001a54c goes to a stub; first byte < 0x80 means
  "two half-width glyphs in this cell" from our 8x12 font. Parsers are untouched, so text is written in whole cells:
  space is byte 0x5f (blank glyph), `p` is 0x7f, `@` and `[` are never used as letters (`tools/font.py`).
- Font + stub sit in two unreferenced functions (`tools/deadcode.py`): 80019b8c (844 bytes), 80060e74 (1052 bytes).

## EXE strings (`tools/exestr.py`)
Shift-JIS in rodata, file 0x2600-0x4000 and 0x6a928; replaced in place (capacity = up to the next string).

## Graphics with Japanese (DATA.BIN TIMs unless noted)
| image | what | plan |
|---|---|---|
| 007-009 TITLE2_x | title logo 頭文字D + © line with しげの秀一 / 講談社 | keep logo, redraw © line |
| 004-006 TITLE1_x, 000 DEMO00, 001 SHOWSTOP, 002 WARNING0 | trial-version leftovers | unused, left |
| 018 GRCONF | key config: ○ボタン ... | redraw |
| 020 GRPR_MJ | practice: 基本項目1-6, クリア, リトライ, キャンセル | redraw |
| 060-065 COS_* | course names in brush kanji (秋名 妙義 碓氷 周回壱/弐/参) | redraw |
| 139 STRY_VS | VS screen names in kanji, romaji captions under each | keep (already captioned) |
| 237, 259, 331, 363, 375, 401, 425, 441, 449 | "PM 10:00 SAT ── 秋名 ──" location cards | redraw |
| 474 THANK00 | WARNING + fiction disclaimer | redraw |
| 038, 041, 042 LOADnn (+ DATA00/LOADnn.TIM copies on disc) | loading art with speech bubbles / vertical line | redraw |
| 035, 039 LOADnn | tofu-shop livery, graffiti art | keep |

## Movies (MOV/*.STR, 320x208, 15 fps, jPSXdec items in `tools/fmvdump.sh`)
- STORY1 / STORY4 / STORY5: story scenes with **burned-in Japanese subtitles** and a location card.
- END1ST / END2ND / END3RD: three endings, the same **staff roll** burned in.
- OPEN, ID_LOGO: no Japanese. ZDMY.STR: dummy copy of STORY5.
