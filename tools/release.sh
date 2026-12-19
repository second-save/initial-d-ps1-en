#!/bin/sh
# usage: tools/release.sh VERSION   patch + re-apply check + zip (patch and README.txt only) from build/initiald-en.bin
# Prints the patched image's hashes: put them in README.md and dist/README.txt before running it for a release.
set -e
cd "$(dirname "$0")/.."
v=${1:?version, e.g. 1.0}; B=537457872
xdelta3 -e -9 -f -B $B -s rom/initiald.bin build/initiald-en.bin dist/initial-d-en.xdelta
xdelta3 -d -f -B $B -s rom/initiald.bin dist/initial-d-en.xdelta work/reapply.bin
cmp work/reapply.bin build/initiald-en.bin && echo REAPPLY_OK && rm work/reapply.bin
sha=$(shasum build/initiald-en.bin | cut -d' ' -f1)
echo "patched: crc32 $(crc32 build/initiald-en.bin) md5 $(md5 -q build/initiald-en.bin) sha1 $sha"
grep -q "$sha" README.md && grep -q "$sha" dist/README.txt || { echo "README hashes are stale"; exit 1; }
mkdir -p release && rm -f release/initial-d-en-v$v.zip
(cd dist && zip -q ../release/initial-d-en-v$v.zip initial-d-en.xdelta README.txt)
echo "release/initial-d-en-v$v.zip  patch sha1 $(shasum dist/initial-d-en.xdelta | cut -d' ' -f1)"
