"""Check script/en/*.tsv against script/jp/*.tsv: same keys in the same order, lines <= 32, only font characters.
usage: lint_story.py [CHAPTER..]   exit 1 on any error"""
import os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
for jp in sorted(glob.glob(f'{ROOT}/script/jp/*.tsv')):
    ch = os.path.basename(jp)[:-4]
    if sys.argv[1:] and ch not in sys.argv[1:]: continue
    en = f'{ROOT}/script/en/{ch}.tsv'
    if not os.path.exists(en): print(f'{ch}: missing'); bad += 1; continue
    J = [l.rstrip('\n').split('\t') for l in open(jp, encoding='utf8') if l.strip()]
    E = [l.rstrip('\n').split('\t') for l in open(en, encoding='utf8') if l.strip()]
    if [r[:3] for r in J] != [r[:3] for r in E]: print(f'{ch}: keys differ from the Japanese file ({len(J)} vs {len(E)} rows)'); bad += 1; continue
    for r in E:
        if len(r) != 4 or not r[3].strip(): print(f'{ch} {r[:3]}: need 4 tab-separated fields, text not empty'); bad += 1; continue
        lines = r[3].split('\\n')
        if len(lines) > 4: print(f'{ch} {r[:3]}: {len(lines)} lines (max 4)'); bad += 1
        for l in lines:
            if len(l) > 32: print(f'{ch} {r[:3]}: {len(l)} chars: {l}'); bad += 1
            try: font.encode_line(l)
            except ValueError as e: print(f'{ch} {r[:3]}: {e}'); bad += 1
print('errors:', bad); sys.exit(1 if bad else 0)
