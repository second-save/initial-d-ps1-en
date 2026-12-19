# Decisions

User rulings (2026-12-19, the request that started the project):
- English, no honorifics.
- Staff roll translated (it is burned into the three ending movies).
- Text drawn as graphics is in scope.
- Everything pre-approved: no checkpoints, report at the end. Publishing still needs the user's say-so.

Choices made under that approval (options considered, and why):
- **Half-width text through the game's own 16x16 cell renderer** (two 8x12 glyphs per cell) rather than a VWF:
  every text routine advances one cell per 2 bytes, so one hook at the font call gives 32 characters a line
  everywhere with no per-routine patch. A VWF would read nicer but needs each of the four callers rewritten.
- **Story scripts moved into DATA.BIN entry 0** (unused trial-version screen): English is longer than the
  sector-padded originals and the disc has no slack between files.
- **System strings in place**, inside each string's own padding; a few are tighter than the story text for that reason.
- **Location cards, course names**: romanised place names (AKINA, MYOGI, USUI), same layout and colours.
  Course-select kanji 周回 壱/弐/参 -> CIRCUIT 1/2/3.
- **Key config**: the kana ボタン after each pad symbol is erased, the symbols stay (no room for "button").
- **Title logo, VS portraits' kanji names (already captioned in romaji), tofu shop sign in the intro movie**: left.
- **Story movie subtitles**: the Japanese is erased from the frames (masked blur) and English drawn in the same
  place and style, rather than a box over it.
- **Staff roll**: each card gets a dimmed panel (the lettering is removed by a morphological opening) with the
  English centred on it; it follows the card's scroll and fade. Erasing the thin lettering alone left remnants
  over the bright video.
- **Name readings in the staff roll** are best guesses from the kanji (no romanised credits were found).
- **Songs**: the opening and ending songs are not subtitled (no lyrics shown in the original either).
