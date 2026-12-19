#!/bin/sh
# usage: tools/play.sh SESSION [play.py args]   (new session: add --rom DISC.cue --bios tools/redux/openbios.bin)
S=~/.claude/skills/translate-retro-game/scripts; R="$(cd "$(dirname "$0")" && pwd)/redux"
s=$1; shift
PCSX_REDUX=$R/pcsx-redux exec "$(dirname "$0")/../.venv/bin/python" $S/play.py work/play/$s "$@"
