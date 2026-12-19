"""MIPS recon over the EXE (or a RAM dump): find immediates, xrefs, disassemble.
usage: re.py imm VALUE [--ram DUMP]      instructions whose 16-bit immediate == VALUE
       re.py dis ADDR [N] [--ram DUMP]   disassemble N instructions at ADDR
       re.py xref ADDR [--ram DUMP]      lui/addiu|ori|load pairs building ADDR, jal ADDR, and data words == ADDR
       re.py func ADDR [--ram DUMP]      disassemble the function containing ADDR (back to the previous jr ra)
EXE is loaded at 0x80012000 (0x800 header stripped; --exe GAME.PXE for the race EXE); a RAM dump covers 0x80000000-0x801FFFFF."""
import sys, os, struct
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)

def load(args):
    if '--ram' in args:
        i = args.index('--ram'); data = open(args[i + 1], 'rb').read(); base = 0x80000000; del args[i:i + 2]
    else:
        name = 'SLPS_017.93'
        if '--exe' in args: i = args.index('--exe'); name = args[i + 1]; del args[i:i + 2]
        p = name if os.path.exists(name) else os.path.join(ROOT, 'work/orig', name)
        data = open(p, 'rb').read()[0x800:]; base = 0x80012000
    return data, base

def dis(data, base, addr, n):
    off = addr - base
    for k in range(n):
        w = data[off + 4 * k:off + 4 * k + 4]; a = addr + 4 * k
        ins = next(md.disasm(w, a), None)
        print(f'{a:08x}: {ins.mnemonic} {ins.op_str}' if ins else f'{a:08x}: .word {int.from_bytes(w, "little"):#010x}')

def xref(data, base, target):
    out = []
    words = struct.unpack(f'<{len(data) // 4}I', data[:len(data) // 4 * 4])
    hi = {}
    for i, w in enumerate(words):
        a = base + 4 * i; op = w >> 26
        if w == target: out.append((a, 'data'))
        if op == 3 and ((a & 0xF0000000) | (w & 0x3FFFFFF) << 2) == target: out.append((a, 'jal'))
        if op == 15: hi[w >> 16 & 31] = (w & 0xFFFF, i)
        elif op in (9, 13) or 32 <= op <= 46:
            rs = w >> 21 & 31
            if rs in hi and i - hi[rs][1] < 12:
                imm = w & 0xFFFF
                v = (hi[rs][0] << 16) + (imm - 0x10000 if imm & 0x8000 and op != 13 else imm)
                if v & 0xFFFFFFFF == target: out.append((a, 'ref'))
    return out

if __name__ == '__main__':
    args = sys.argv[1:]; data, base = load(args)
    if args[0] == 'imm':
        val = int(args[1], 0) & 0xFFFF
        for off in range(0, len(data) - 3, 4):
            w = int.from_bytes(data[off:off + 4], 'little')
            if (w >> 26) in (8, 9, 10, 11, 12, 13, 14, 15) and (w & 0xFFFF) == val: dis(data, base, base + off, 1)
    elif args[0] == 'dis':
        dis(data, base, int(args[1], 16), int(args[2]) if len(args) > 2 else 40)
    elif args[0] == 'xref':
        for a, k in xref(data, base, int(args[1], 16)): print(f'{a:08x} {k}')
    elif args[0] == 'func':
        a = int(args[1], 16) & ~3; off = a - base
        s = off
        while s > 0 and int.from_bytes(data[s - 8:s - 4], 'little') != 0x03E00008: s -= 4
        e = off
        while int.from_bytes(data[e:e + 4], 'little') != 0x03E00008: e += 4
        dis(data, base, base + s, (e + 8 - s) // 4)
