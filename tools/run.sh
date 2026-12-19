#!/bin/sh
# usage: tools/run.sh DISC.cue OUTNAME [emu.py args...]   headless PCSX-Redux run into work/run/OUTNAME
S=~/.claude/skills/translate-retro-game/scripts; R="$(cd "$(dirname "$0")" && pwd)/redux"
cue=$1; out=$2; shift 2
exec "$(dirname "$0")/../.venv/bin/python" $S/emu.py "$cue" --out work/run/$out --emu $R/pcsx-redux --bios $R/openbios.bin "$@"
