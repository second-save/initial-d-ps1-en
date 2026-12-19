"""Build build/initiald-en.bin from rom/initiald.bin: EXE hook + font, EXE strings, story scripts, graphics.
usage: build.py [--out build/initiald-en.bin]"""
import os, sys, hashlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psxdisc, engine, databin, script, font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHA1 = open(f'{ROOT}/rom.sha1').read().split()[0]
WRAP = 32   # half-width characters per story line (256-px text texture)


def story_en():
    """script/en/NNN.tsv rows: script, command, block, English (lines joined by a literal \\n)."""
    out = {}
    for i in script.SCRIPTS:
        p = f'{ROOT}/script/en/{i}.tsv'
        if not os.path.exists(p): continue
        for l in open(p, encoding='utf8'):
            f = l.rstrip('\n').split('\t')
            if len(f) == 4: out[tuple(f[:3])] = f[3]
    return out


def story(exe, data, ent, errors):
    en = story_en()
    new = []
    for i in script.SCRIPTS:
        s, c = ent[i]
        b = data[s * 2048:(s + c) * 2048]
        cmds = script.parse(b)
        for k, cmd in enumerate(cmds):
            t = script.text_of(cmd)
            if t is None: continue
            raw = b'\n'
            for j, (tag, lines) in enumerate(script.blocks(t)):
                e = en.get((str(i), str(k), str(j)))
                if tag: raw += tag.encode('cp932') + b'\n'
                if e is None:
                    raw += b''.join(l.encode('cp932') + b'\n' for l in lines)
                else:
                    for l in e.split('\\n'):
                        if len(l) > WRAP: errors.append(f'story {i}/{k}/{j}: line over {WRAP}: {l!r}')
                        try: raw += font.encode_line(l, skip_space=True) + b'\n'
                        except ValueError as x: errors.append(f'story {i}/{k}/{j}: {x}')
                raw += b'@\n'
            cmds[k] = script.text_cmd(raw)
        nb = script.build(cmds)
        if len(nb) > script.BUFSIZE: errors.append(f'script {i}: {len(nb)} bytes > {script.BUFSIZE}')
        new.append(nb)
    # English runs one sector over the scripts' own span, so they move into DEMO00.TIM (entry 0, 66 sectors): a
    # trial-version screen that only the name table mentions. Their table rows in the EXE are rewritten.
    first, span = ent[0]
    pos = first
    data[first * 2048:(first + span) * 2048] = bytes(span * 2048)
    for i, nb in zip(script.SCRIPTS, new):
        n = -(-len(nb) // 2048)
        data[pos * 2048:pos * 2048 + len(nb)] = nb
        struct.pack_into('<II', exe, databin.TAB + 8 * i, pos, n)
        pos += n
    assert pos <= first + span


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else f'{ROOT}/build/initiald-en.bin'
    src = f'{ROOT}/rom/initiald.bin'
    disc = psxdisc.Disc(src)
    exe = bytearray(disc.read('/SLPS_017.93')); data = bytearray(disc.read('/DATA.BIN'))
    assert hashlib.sha1(exe).hexdigest() == SHA1_EXE, 'wrong SLPS_017.93: rom/initiald.bin is not the expected dump'
    ent = databin.entries(exe)
    errors = []
    engine.patch(exe)
    story(exe, data, ent, errors)
    for mod in ('exetext', 'gfx'):   # optional stages, present once written
        if os.path.exists(f'{ROOT}/tools/{mod}.py'):
            __import__(mod).apply(exe, data, ent, errors)
    if errors:
        print('\n'.join(errors)); sys.exit(f'{len(errors)} errors')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    disc.patch(out, {'/SLPS_017.93': bytes(exe), '/DATA.BIN': bytes(data)})
    cue = out[:-4] + '.cue'
    open(cue, 'w').write(f'FILE "{os.path.basename(out)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    print('built', out)


SHA1_EXE = 'f9a0ca066a0fd1b5fa247790d36abe00b699f367'  # sha1 of the original SLPS_017.93
if __name__ == '__main__':
    main()
