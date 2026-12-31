#!/usr/bin/env python3
"""posmatch.py STATE.bin DISC NAME: the position in the file NAME (decrypted as the BBC Micro's Supervisor does, with this port's &100)
against the game's state at the save (elkrun SAVEAT's save-state.bin: the block, &383 bytes, then zero page &00-&DF): the same bytes?"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__)); from posfile import from_ssd, check
st = open(sys.argv[1], 'rb').read(); blk, zp = st[:0x383], st[0x383:0x383 + 0xE0]
f = from_ssd(open(sys.argv[2], 'rb').read(), sys.argv[3]); p, r = check(f); e = f[0x400:]
assert all(r.values()) and len(f) == 0x500, r
b = bytearray(blk)                       # what the Supervisor's F4 puts in AUX_P, kind 1 (min/super.6502 sv_g3 .. sv_gb)
for i in range(0x37E): b[2 + i] = p[i]
b[0:9] = e[0xE0:0xE9]; b[0x380:0x383] = e[0xE9:0xEC]; b[0x37] = e[0xEC]; b[0x35C] = e[0xED]; b[0x37F] = e[0xEE]
z = e[:0xE0]
db = [i for i in range(0x383) if b[i] != blk[i]]; dz = [i for i in range(0xE0) if z[i] != zp[i]]
print('posmatch: block %s, zero page %s; the original\'s part: zp &D9-&DF %s' % ('equal' if not db else 'DIFFERS at %s' % db[:10], 'equal' if not dz else 'DIFFERS at %s' % dz[:10],
      'equal' if bytes(p[:7]) == zp[0xD9:0xE0] else 'DIFFER'))
# (pan, section 54) the game bank's bytes the original leaves out, file &4F9-&4FD, against the game bank at the save (SAVEDUMP's save-bank.bin)
dx = []
bk = os.path.join(os.path.dirname(sys.argv[1]), 'save-bank.bin')
if os.path.exists(bk) and len(sys.argv) > 4:
    import re
    S = {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)", open(sys.argv[4]).read())}; bank = open(bk, 'rb').read()
    for i, n in enumerate(['scroll_offset_x', 'scroll_offset_y', 'autofire_timeout', 'player_east_of_76', 'door_data_pointer_store', 'retrieve_object_marker']):
        if e[0xF9 + i] ^ (0xFF if n == 'retrieve_object_marker' else 0) != bank[S[n] - 0x8000]: dx.append(n)
    print('posmatch: version %d; the game bank\'s extras (pan, autofire, east of &76, door pointer, retrieve marker EOR &FF) %s: %s' % (e[0xF8], 'equal' if not dx else 'DIFFER at %s' % dx, ' '.join('%02x' % b for b in e[0xF9:0xFF])))
sys.exit(1 if db or dz or dx else 0)
