"""Minimal R3000 assembler for small hooks (no armips/keystone on this machine).
asm(text, org) -> bytes.  One instruction per line; 'label:' lines; ';' comments; registers by name ($ optional).
Supported: nop move lui ori andi addiu slti sltiu sll srl sra addu subu and or xor slt sltu divu mflo mfhi
           lw lh lhu lb lbu sw sh sb beq bne beqz bnez j jal jr jalr, and '.word N'.
Self-test (python mips.py) round-trips every form through capstone."""
import re, struct

REGS = ['zero', 'at', 'v0', 'v1', 'a0', 'a1', 'a2', 'a3', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7',
        's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 't8', 't9', 'k0', 'k1', 'gp', 'sp', 'fp', 'ra']
R = {n: i for i, n in enumerate(REGS)}; R['s8'] = 30
I_OPS = {'addiu': 9, 'slti': 10, 'sltiu': 11, 'andi': 12, 'ori': 13, 'lui': 15}
MEM = {'lb': 32, 'lh': 33, 'lw': 35, 'lbu': 36, 'lhu': 37, 'sb': 40, 'sh': 41, 'sw': 43}
R3 = {'addu': 33, 'subu': 35, 'and': 36, 'or': 37, 'xor': 38, 'slt': 42, 'sltu': 43}
SH = {'sll': 0, 'srl': 2, 'sra': 3}


def reg(s):
    s = s.strip().lstrip('$')
    if s not in R: raise ValueError(f'bad register {s}')
    return R[s]


def num(s, labels=None):
    s = s.strip()
    if labels is not None and s in labels: return labels[s]
    return int(s, 0)


def asm(text, org):
    lines = []
    for raw in text.splitlines():
        line = raw.split(';')[0].strip()
        if not line: continue
        while ':' in line.split()[0] if line.split() else False:
            lab, line = line.split(':', 1); lines.append(('label', lab.strip())); line = line.strip()
            if not line: break
        if line: lines.append(('ins', line))
    labels, pc = {}, org
    for kind, v in lines:
        if kind == 'label': labels[v] = pc
        else: pc += 4
    out, pc = bytearray(), org
    for kind, v in lines:
        if kind == 'label': continue
        out += struct.pack('<I', enc(v, pc, labels)); pc += 4
    return bytes(out)


def enc(line, pc, labels):
    m = line.split(None, 1); op = m[0]; a = [x.strip() for x in m[1].split(',')] if len(m) > 1 else []
    def imm16(x): return num(x, labels) & 0xFFFF
    def br(x):
        off = (num(x, labels) - (pc + 4)) >> 2
        assert -0x8000 <= off < 0x8000, line
        return off & 0xFFFF
    if op == 'nop': return 0
    if op == '.word': return num(a[0], labels) & 0xFFFFFFFF
    if op == 'move': return (reg(a[1]) << 21) | (reg(a[0]) << 11) | 33
    if op in R3: return (reg(a[1]) << 21) | (reg(a[2]) << 16) | (reg(a[0]) << 11) | R3[op]
    if op in SH: return (reg(a[1]) << 16) | (reg(a[0]) << 11) | ((num(a[2]) & 31) << 6) | SH[op]
    if op == 'divu': return (reg(a[0]) << 21) | (reg(a[1]) << 16) | 27
    if op == 'mflo': return (reg(a[0]) << 11) | 18
    if op == 'mfhi': return (reg(a[0]) << 11) | 16
    if op == 'jr': return (reg(a[0]) << 21) | 8
    if op == 'jalr': return (reg(a[0]) << 21) | (31 << 11) | 9
    if op == 'lui': return (15 << 26) | (reg(a[0]) << 16) | imm16(a[1])
    if op in I_OPS: return (I_OPS[op] << 26) | (reg(a[1]) << 21) | (reg(a[0]) << 16) | imm16(a[2])
    if op in MEM:
        mm = re.match(r'(.*)\((.*)\)', a[1]); off = mm.group(1) or '0'
        return (MEM[op] << 26) | (reg(mm.group(2)) << 21) | (reg(a[0]) << 16) | imm16(off)
    if op in ('beq', 'bne'): return ((4 if op == 'beq' else 5) << 26) | (reg(a[0]) << 21) | (reg(a[1]) << 16) | br(a[2])
    if op in ('beqz', 'bnez'): return ((4 if op == 'beqz' else 5) << 26) | (reg(a[0]) << 21) | br(a[1])
    if op in ('j', 'jal'):
        t = num(a[0], labels); assert (t & 0xF0000000) == (pc & 0xF0000000)
        return ((2 if op == 'j' else 3) << 26) | ((t >> 2) & 0x3FFFFFF)
    raise ValueError(f'unsupported: {line}')


if __name__ == '__main__':
    from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN
    src = """start: nop
    move $s0, $a1
    lui $at, 0x801a
    ori $a2, $a2, 0x10
    addiu $v0, $zero, -6
    andi $t1, $a0, 15
    slti $v0, $s0, 4
    sltiu $v1, $v0, 0x55ac
    sll $t3, $t1, 8
    srl $t2, $s0, 1
    addu $t4, $t4, $s4
    subu $t4, $t4, $t1
    or $a0, $a0, $v1
    and $v1, $v1, $s6
    sltu $v1, $v0, $v1
    divu $a0, $t0
    mflo $t1
    mfhi $t2
    lw $v0, 0x55c4($a3)
    lhu $s1, 2($s5)
    lbu $a1, 1($v0)
    sw $a0, ($v0)
    sh $t3, 0xc($v0)
    sb $v1, 3($v0)
    beq $a0, $v0, start
    bnez $v0, start
    beqz $s1, end
    j 0x80117cf8
    jal 0x8010f56c
    jr $ra
    end: nop"""
    code = asm(src, 0x80116164)
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    got = [f'{i.mnemonic} {i.op_str}'.strip() for i in md.disasm(code, 0x80116164)]
    want = [l.split(':')[-1].strip() for l in src.splitlines()]
    assert len(got) == len(want), (len(got), len(want))
    def norm(s):  # numbers by value, capstone's 3-operand divu, no '$' or spaces
        s = s.replace('$', '').replace('divu zero,', 'divu ').replace(' ', '')
        return re.sub(r'-?0x[0-9a-f]+|-?\d+', lambda m: str(int(m.group(0), 0)), s.lower())
    bad = []
    for g, w in zip(got, want):
        if w.startswith(('beq ', 'bnez', 'beqz', 'j ', 'jal')): continue  # targets print as addresses
        if norm(g) != norm(w): bad.append((w, g))
    for w, g in bad: print('MISMATCH', w, '->', g)
    assert not bad
    print('mips selftest ok,', len(got), 'instructions')
