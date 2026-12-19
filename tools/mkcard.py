"""Blank formatted PS1 memory card (128 KB) for save-screen tests. usage: mkcard.py OUT.mcd"""
import sys
f0 = bytearray(128); f0[0:2] = b'MC'; f0[127] = 0x0E
d = bytearray(128); d[0] = 0xA0; d[8:10] = b'\xff\xff'; d[127] = 0xA0
b = bytearray(128); b[0:4] = b'\xff' * 4
card = f0 + d * 15 + b * 20 + bytes(128 * 27) + f0 + bytes(128 * 1024 - 128 * 64)
assert len(card) == 131072
open(sys.argv[1], 'wb').write(card)
