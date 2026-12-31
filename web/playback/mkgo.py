#!/usr/bin/env python3
# mkgo.py GO OUT SYMBOLS: the demo disc's GO, the product's loader (main/loader.6502, the Supervisor's F0 runs it at ld_run) with
# one change: ld_run's last JMP ld_go goes through 37 bytes of its own, in the loader's two unused file names (ld_f0, ld_f1:
# "LOAD PF", "LOAD SP" are the first stage's, never ld_run's) and its 16 free bytes at the end:
#   if the hook page says the timer started this game (HK_SIG = &A5 and hk_arm = 0: web/playback/boot.6502), the reader's 23 bytes
#   (HK_PATCH) over lw_kbd's place in LOW's image at LOAD_BUF, HK_SIG unmarked (so a later new game is the player's); then ld_go.
# The harness's way in (ld_go) and every other byte are the product's.
import sys, re
go = bytearray(open(sys.argv[1], 'rb').read()); S = {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)L?", open(sys.argv[3]).read())}
ORG = S['ld_start']; GO = S['ld_go']; HK = 0x0A00; PATCH = HK + 2; DST = 0x1D00 + S['lw_kbd'] - S['low_start']
lo, hi = lambda v: v & 255, lambda v: v >> 8
jmp = bytes([0x4C, lo(GO), hi(GO)])
at = S['ld_px'] + 3 - ORG                     # ld_px: JSR ld_back : JMP ld_go
assert go[at:at + 3] == jmp and go.count(jmp) == 1, 'ld_run does not end as expected'
A = S['ld_f0']; B = S['ld_end']
assert S['ld_f2'] - A >= 21 and B == ORG + len(go) and B + 14 <= 0x6000
assert bytes(go[A - ORG:S['ld_f2'] - ORG]) == b'LOAD PF 1D00\rLOAD SP 1D00\r'
a = bytes([0xAD, 0x00, hi(HK), 0xC9, 0xA5, 0xD0, 0x0B, 0xAD, 0x01, hi(HK), 0xD0, 0x06, 0xCE, 0x00, hi(HK), 0x4C, lo(B), hi(B)]) + jmp
b = bytes([0xA2, 22, 0xBD, lo(PATCH), hi(PATCH), 0x9D, lo(DST), hi(DST), 0xCA, 0x10, 0xF7]) + jmp
go[A - ORG:A - ORG + len(a)] = a; go += b; go[at:at + 3] = bytes([0x4C, lo(A), hi(A)])
open(sys.argv[2], 'wb').write(go)
print('GO: ld_run -> &%04X (%d bytes) -> &%04X (%d bytes) -> ld_go &%04X; %d bytes (the product\'s %d)' % (A, len(a), B, len(b), GO, len(go), len(go) - len(b)))
