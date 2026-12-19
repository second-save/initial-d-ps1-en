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


DEBUG_CH = None   # --debug-chapter N: slot 505 ("New Game") plays chapter N straight through, no race, both endings


def linear(cmds):
    """Chapter without its race (10), result branch (11), next-chapter (15), movie (0f) and inner ends (1b), so one
    run shows every text block: intro, lose branch, win branch. Entry-point rows (14) are re-indexed."""
    keep = [k for k, c in enumerate(cmds) if c[0] not in (0x10, 0x11, 0x15, 0x0f, 0x1b) and not (c[0] == 0x14 and k > 4)]
    idx = {}
    for new_k, k in enumerate(keep): idx[k] = new_k
    out = []
    for k in keep:
        c = cmds[k]
        if c[0] == 0x14:
            t = struct.unpack_from('<H', c, 2)[0]          # entry point = command index
            while t not in idx and t < len(cmds): t += 1
            c = c[:2] + struct.pack('<H', idx.get(t, len(keep))) + c[4:]
        out.append(c)
    return out + [cmds[-1]]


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
        if DEBUG_CH == i: dbg = linear(cmds)
        nb = script.build(cmds)
        if len(nb) > script.BUFSIZE: errors.append(f'script {i}: {len(nb)} bytes > {script.BUFSIZE}')
        new.append(nb)
    if DEBUG_CH: new[0] = script.build(dbg)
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
    global DEBUG_CH
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else f'{ROOT}/build/initiald-en.bin'
    if '--debug-chapter' in sys.argv:
        DEBUG_CH = 504 + int(sys.argv[sys.argv.index('--debug-chapter') + 1])
        out = f'{ROOT}/build/debug-ch{DEBUG_CH - 504}.bin'
    import fmv
    src = fmv.render()   # copy of rom/initiald.bin with the English movie frames (cached in work/fmv)
    disc = psxdisc.Disc(src)
    exe = bytearray(disc.read('/SLPS_017.93')); data = bytearray(disc.read('/DATA.BIN'))
    assert hashlib.sha1(exe).hexdigest() == SHA1_EXE, 'wrong SLPS_017.93: rom/initiald.bin is not the expected dump'
    ent = databin.entries(exe)
    errors = []
    engine.patch(exe)
    story(exe, data, ent, errors)
    files = {}   # other disc files a stage rewrites
    for mod in ('exetext', 'gfx'):   # optional stages, present once written
        if os.path.exists(f'{ROOT}/tools/{mod}.py'):
            files.update(__import__(mod).apply(exe, data, ent, errors, disc) or {})
    if errors:
        print('\n'.join(errors)); sys.exit(f'{len(errors)} errors')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    disc.patch(out, {'/SLPS_017.93': bytes(exe), '/DATA.BIN': bytes(data), **files})
    cue = out[:-4] + '.cue'
    open(cue, 'w').write(f'FILE "{os.path.basename(out)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    print('built', out)


SHA1_EXE = 'f9a0ca066a0fd1b5fa247790d36abe00b699f367'  # sha1 of the original SLPS_017.93
if __name__ == '__main__':
    main()
