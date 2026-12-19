# Skill gotchas (Initial D PS1)

- references/platform-ps1.md: jPSXdec `-replaceframes` works straight on a copy of the 2352-byte disc image (edit the
  `Filename:` line of the index to point at the copy); no need to extract the STR, and the XA audio stays interleaved.
- references/platform-ps1.md: a game that draws text through the BIOS kanji font (Krom2RawAdd) at -O0 can be made
  half-width with one hook on that call: return a static 16x16 cell built from two 8x12 glyphs when the first byte is ASCII.
- references/platform-ps1.md: some TIM length fields omit the 12-byte block header; slice pixels by w*h*2, not by the field.
- references/emulator-qa.md: play.py single presses at this game's title screen were unreliable (first Start only
  wakes the screen); emu.py `--route-str` with explicit waits was repeatable.
- references/graphics.md: for burned-in scrolling credits over video, tracking each card against a template of its
  hold frame (normalised correlation of a top-hat filter) was far more robust than building a text mask in scroll space.
- zsh: `$VAR` holding several words is not split; build argument lists with `$(...)` or pass them quoted to a helper.
- references/platform-ps1.md (FMV subtitles): a white-pixel vote mask also catches white clothing; erase only the parts thinner than a glyph stroke (mask minus its opening), and paint fade frames down to ~3% contrast or one faint Japanese frame survives each fade-in.
- references/emulator-qa.md: killing emu.py right after a PCSX-Redux run ends leaves unconverted `.psx` shots; wait for its exit line.
