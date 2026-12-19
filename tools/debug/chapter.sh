#!/bin/sh
# View every text block of story chapter N (1-12) in game: builds build/debug-chN.bin (chapter N linearised into the
# "New Game" slot, see build.py linear()), boots it, mashes circle, shoots every 60 frames into work/qa/chN/.
# usage: tools/debug/chapter.sh N [FRAMES]
cd "$(dirname "$0")/../.." || exit 1
n=$1; frames=${2:-16000}
.venv/bin/python -X utf8 tools/build.py --debug-chapter $n >/dev/null || exit 1
rm -rf work/run/ch$n
tools/run.sh build/debug-ch$n.cue ch$n --route-str "1900 -;6 start;200 -;6 start;200 -;6 circle;500 -" --frames $frames --mash 45 --mash-key circle --shot-every 44 --sav work/blank.mcd 2>&1 | tail -1
