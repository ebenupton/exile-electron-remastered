#!/usr/bin/env python3
"""fin.py: SVA0.bin padded to AUX_HI - AUX_LO - 2 bytes and its checksum appended (a Fletcher sum mod 256: the sum, then the sum
of sums; sv.6502's ov_sum) -> SVA.bin"""
import sys
D = sys.argv[1]; LO, HI = 0x8A67, 0xB000
a = bytearray(open(D + '/SVA0.bin', 'rb').read()); a += bytes(HI - LO - 2 - len(a))
s1, s2 = 0x5A, 0xA5
for b in a: s1 = (s1 + b) & 255; s2 = (s2 + s1) & 255
a += bytes([s1, s2]); open(D + '/SVA.bin', 'wb').write(a)
print('SVA %d bytes, checksum %02X %02X' % (len(a), s1, s2))
