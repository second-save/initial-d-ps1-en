#!/bin/sh
# usage: tools/mash.sh SESSION STEPS [BUTTON] [PRESSES]   STEPS play.py steps of PRESSES presses (default 30 x circle), then a sheet
s=$1; n=$2; b=${3:-circle}; k=${4:-30}
P=$(printf "$b %.0s" $(seq $k))
first=$(ls work/play/$s/[0-9]*.png 2>/dev/null | grep -v sheet | wc -l | tr -d ' ')
for i in $(seq $n); do "$(dirname "$0")/play.sh" $s $P --gap 40 --wait 60 2>&1 | tail -1 >/dev/null; done
files=""; for i in $(seq 0 $((n-1))); do files="$files work/play/$s/$(printf %04d $((first+i))).png"; done
"$(dirname "$0")/../.venv/bin/python" "$(dirname "$0")/montage.py" work/play/$s/m$first 4 2 0.5 $files
