#!/bin/sh
# Decode every movie's frames (PNG) and audio (WAV) with jPSXdec into work/fmv/<NAME>/. usage: tools/fmvdump.sh
cd "$(dirname "$0")/.." || exit 1
J=tools/jpsxdec/jpsxdec_v2.1-beta/jpsxdec.jar
[ -f work/fmv/orig.idx ] || java -jar $J -f rom/initiald.bin -x work/fmv/orig.idx >/dev/null
for it in 9720:END1ST 9723:END2ND 9726:END3RD 9729:ID_LOGO 9732:OPEN 9735:STORY1 9738:STORY4 9741:STORY5; do
  n=${it%%:*}; name=${it##*:}
  java -jar $J -x work/fmv/orig.idx -i $n -vf png -noaud -dir work/fmv/$name >/dev/null 2>&1
  java -jar $J -x work/fmv/orig.idx -i $((n+1)) -dir work/fmv/$name >/dev/null 2>&1
done
echo done
