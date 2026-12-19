"""PS1 raw (MODE2/2352) disc: list / extract / replace files in place, with EDC/ECC rebuilt.
usage: psxdisc.py list BIN | psxdisc.py x BIN OUTDIR | psxdisc.py selftest BIN
Library: Disc(path).files -> {path: (lba, size)}; read(path); patch(out_bin, {path: bytes})
A replacement must fit the file's old sector count (no relocation: we have no mkpsxiso)."""
import struct, sys, os, shutil

SEC = 2352

# --- EDC / ECC (CD-ROM Mode 2 Form 1), standard tables ---
EDC = []
for i in range(256):
    e = i
    for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC.append(e)
F = [0] * 256; B = [0] * 256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0); F[i] = j; B[i ^ j] = i

def edc(data):
    e = 0
    for c in data: e = EDC[(e ^ c) & 0xFF] ^ (e >> 8)
    return e

def _ecc_pq(sec, major_count, minor_count, major_mult, minor_inc, out_off):
    # operates on sec[12:] (address + data), header zeroed for mode 2 as the caller arranges
    size = major_count * minor_count
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = b = 0
        for _ in range(minor_count):
            t = sec[12 + index]
            index += minor_inc
            if index >= size: index -= size
            a ^= t; b ^= t; a = F[a]
        a = B[F[a] ^ b]
        sec[12 + out_off + major] = a
        sec[12 + out_off + major + major_count] = a ^ b

def fix_form1(sec):
    """Recompute EDC and ECC of a Mode 2 Form 1 sector (bytearray of 2352) in place."""
    struct.pack_into('<I', sec, 0x818, edc(sec[0x10:0x818]))
    hdr = bytes(sec[12:16]); sec[12:16] = b'\0\0\0\0'   # mode 2: ECC computed with a zero address
    _ecc_pq(sec, 86, 24, 2, 86, 0x81C - 12)
    _ecc_pq(sec, 52, 43, 86, 88, 0x8C8 - 12)
    sec[12:16] = hdr

def is_form2(sec): return sec[0x12] & 0x20

class Disc:
    def __init__(self, path):
        self.path = path; self.f = open(path, 'rb')
        self.files = {}; self.recs = {}
        pvd = self.sector(16); root = pvd[156:190]
        self._dir(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')

    def sector(self, lba):
        self.f.seek(lba * SEC); s = self.f.read(SEC); return s[24:24 + 2048]

    def _dir(self, lba, size, path):
        data = b''.join(self.sector(lba + i) for i in range(-(-size // 2048)))
        i = 0
        while i < size:
            n = data[i]
            if n == 0: i = (i // 2048 + 1) * 2048; continue
            rec = data[i:i + n]; pos = (lba + i // 2048, i % 2048); i += n
            loc, ln = struct.unpack_from('<I', rec, 2)[0], struct.unpack_from('<I', rec, 10)[0]
            name = rec[33:33 + rec[32]]
            if name in (b'\x00', b'\x01'): continue
            p = path + '/' + name.decode('latin1').split(';')[0]
            if rec[25] & 2: self._dir(loc, ln, p)
            else: self.files[p] = (loc, ln); self.recs[p] = pos

    def read(self, p):
        lba, ln = self.files[p]
        return b''.join(self.sector(lba + i) for i in range(-(-ln // 2048)))[:ln]

    def patch(self, out, repl):
        if os.path.abspath(out) != os.path.abspath(self.path): shutil.copyfile(self.path, out)
        with open(out, 'r+b') as g:
            for p, data in repl.items():
                lba, ln = self.files[p]
                n0 = -(-ln // 2048)
                n = max(n0, -(-len(data) // 2048))   # growing: only into blank Form 2 padding sectors
                data = data + b'\0' * (n * 2048 - len(data))
                for i in range(n):
                    g.seek((lba + i) * SEC); sec = bytearray(g.read(SEC))
                    if i >= n0:
                        assert sec[16:24] == bytes.fromhex('0000200000002000') and not any(sec[24:SEC - 4]), \
                            f'{p}: sector {lba + i} is not blank padding, cannot grow'
                    elif n == n0 and sec[24:24 + 2048] == data[i * 2048:(i + 1) * 2048]:
                        continue   # unchanged sector: skip the EDC/ECC work
                    elif is_form2(sec):   # XA audio interleaved in an STR: 2048-byte copies can only leave it alone
                        assert data[i * 2048:(i + 1) * 2048] == sec[24:24 + 2048], f'{p}: form 2 sector {lba + i} changed'
                        continue
                    if n != n0:   # submode: data, EOR|EOF on the (new) last sector only
                        sm = 0x89 if i == n - 1 else 0x08
                        sec[16:24] = bytes((0, 0, sm, 0, 0, 0, sm, 0))
                    sec[24:24 + 2048] = data[i * 2048:(i + 1) * 2048]; fix_form1(sec)
                    g.seek((lba + i) * SEC); g.write(sec)
                if len(data.rstrip(b'\0')) != ln and len(repl[p]) != ln:   # update the size in the dir record
                    rl, ro = self.recs[p]
                    g.seek(rl * SEC); sec = bytearray(g.read(SEC))
                    sec[24 + ro + 10:24 + ro + 18] = struct.pack('<I', len(repl[p])) + struct.pack('>I', len(repl[p]))
                    fix_form1(sec); g.seek(rl * SEC); g.write(sec)

def selftest(path):
    """Every Form 1 sector of the first 2000 must survive a fix_form1 unchanged."""
    with open(path, 'rb') as f:
        for lba in range(16, 2000):
            f.seek(lba * SEC); s = bytearray(f.read(SEC))
            if is_form2(s): continue
            t = bytearray(s); fix_form1(t)
            assert t == s, f'EDC/ECC mismatch at LBA {lba}'
    print('selftest ok')

if __name__ == '__main__':
    cmd, binp = sys.argv[1], sys.argv[2]
    if cmd == 'selftest': selftest(binp); sys.exit()
    d = Disc(binp)
    if cmd == 'list':
        for p, (lba, ln) in sorted(d.files.items(), key=lambda x: x[1]): print(f'{lba:7d} {ln:10d} {p}')
    elif cmd == 'x':
        for p in d.files:
            o = os.path.join(sys.argv[3], p.lstrip('/'))
            os.makedirs(os.path.dirname(o), exist_ok=True)
            open(o, 'wb').write(d.read(p))
