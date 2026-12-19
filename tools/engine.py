"""EXE code patch: half-width English in the BIOS-kanji text renderer (docs/re/text.md).

The glyph routine 8001a444 turns two text bytes into a Shift-JIS code and calls Krom2RawAdd (8005f898) for a 16x15
1bpp glyph. The call is redirected to a stub: when the first byte is < 0x80 it builds a cell from two 8x12 glyphs of
our font (left byte | right byte) in a static buffer and returns that instead. Callers still step two bytes and
16 pixels per cell, so no parser changes.
Font and stub live in two functions nothing calls (tools/deadcode.py): 80019b8c (844 bytes) and 80060e74 (1052 bytes).
Library: patch(exe bytearray) -> list of (file offset, length) written."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mips, font

BASE = 0x80012000 - 0x800          # file offset -> address
FONT_A, SIZE_A = 0x80019b8c, 844   # glyphs 0x20-0x5f
REG_B, SIZE_B = 0x80060e74, 1052   # glyphs 0x60-0x7f, then the cell buffer, then the stub
FONT_B = REG_B
BUF = FONT_B + 32 * font.ROWS      # 32 bytes: 16 rows of (left byte, right byte); rows 0-2 and 15 stay zero
STUB = BUF + 32
CALL = 0x8001a54c                  # jal Krom2RawAdd inside the glyph routine
KROM = 0x8005f898
TOP = 3                            # font row 0 lands on cell row 3 (baseline on row 12, like the kanji)


def hi(a): return (a + 0x8000) >> 16
def lo(a): return a & 0xFFFF


def stub_src():
    return f"""
    srl   t0, a0, 8
    sltiu t1, t0, 0x80
    bnez  t1, ascii
    nop
    j     {KROM:#x}
    nop
ascii:
    move  t9, ra
    jal   gptr
    move  a1, t0
    move  t2, v1
    jal   gptr
    andi  a1, a0, 0xff
    move  t3, v1
    lui   v0, {hi(BUF):#x}
    addiu v0, v0, {lo(BUF):#x}
    addiu t4, zero, {font.ROWS}
    addiu t5, v0, {TOP * 2}
loop:
    lbu   t6, 0(t2)
    lbu   t7, 0(t3)
    addiu t2, t2, 1
    sb    t6, 0(t5)
    sb    t7, 1(t5)
    addiu t3, t3, 1
    addiu t4, t4, -1
    bnez  t4, loop
    addiu t5, t5, 2
    jr    t9
    nop
gptr:
    sltiu t1, a1, 0x20
    beqz  t1, g1
    nop
    addiu a1, zero, 0x20
g1:
    sltiu t1, a1, 0x60
    bnez  t1, g2
    lui   v1, {hi(FONT_A):#x}
    lui   v1, {hi(FONT_B):#x}
    addiu v1, v1, {lo(FONT_B):#x}
    j     g3
    addiu a1, a1, -0x60
g2:
    addiu v1, v1, {lo(FONT_A):#x}
    addiu a1, a1, -0x20
g3:
    sll   t1, a1, 3
    sll   a1, a1, 2
    addu  t1, t1, a1
    jr    ra
    addu  v1, v1, t1
"""


def patch(exe):
    g = font.G
    a = b''.join(g.get(c, bytes(font.ROWS)) for c in range(0x20, 0x60))
    b = b''.join(g.get(c, bytes(font.ROWS)) for c in range(0x60, 0x80))
    code = mips.asm(stub_src(), STUB)
    assert len(a) <= SIZE_A and STUB - REG_B + len(code) <= SIZE_B
    call = mips.asm(f'jal {STUB:#x}', CALL)
    assert exe[CALL - BASE:CALL - BASE + 4] == mips.asm(f'jal {KROM:#x}', CALL)
    writes = [(FONT_A, a.ljust(SIZE_A, b'\0')), (REG_B, (b + bytes(32) + code).ljust(SIZE_B, b'\0')), (CALL, call)]
    for addr, data in writes: exe[addr - BASE:addr - BASE + len(data)] = data
    return [(addr - BASE, len(data)) for addr, data in writes]
