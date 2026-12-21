#!/usr/bin/env python3
"""mkdisc.py ORIG.ssd BUILD OUT.ssd -- the port's disc: the original disc with $.ExileMC
replaced by the port's loader (build/EXMC.bin, load and run at &7000) and the port's
images added: EXH (bank H), EXC (bank C: the common area, from EXH, then the cold area)
and EXL (the low area).  The other files keep their sectors; the new ones go after the
last used sector."""
import re
import sys

orig, build, out = sys.argv[1:4]
d = bytearray(open(orig, 'rb').read())
d += bytes(max(0, 80 * 10 * 256 - len(d)))
syms = open(f'{build}/symbols.txt').read()


def sym(name):
    m = re.search(r"'" + name + r"':(\d+)", syms)
    if not m:
        raise SystemExit(f'mkdisc: no {name} in the symbols')
    return int(m.group(1))


exh = open(f'{build}/EXH.bin', 'rb').read()
common_len = sym('COMMON_END') - 0x8000
exc = exh[:common_len] + open(f'{build}/EXC.bin', 'rb').read()
exl = open(f'{build}/EXL.bin', 'rb').read()
mc = open(f'{build}/EXMC.bin', 'rb').read()
open(f'{build}/EXC_full.bin', 'wb').write(exc)

n = d[0x105] // 8
files = []
for i in range(n):
    e0 = d[8 + 8 * i:16 + 8 * i]
    e1 = d[0x108 + 8 * i:0x110 + 8 * i]
    name = e0[:7].decode('latin1').rstrip()
    dr = chr(e0[7] & 0x7F)
    load = e1[0] | e1[1] << 8 | ((e1[6] >> 2) & 3) << 16
    exe = e1[2] | e1[3] << 8 | ((e1[6] >> 6) & 3) << 16
    ln = e1[4] | e1[5] << 8 | ((e1[6] >> 4) & 3) << 16
    sec = e1[7] | (e1[6] & 3) << 8
    files.append(dict(name=name, dir=dr, load=load, exe=exe, len=ln, sec=sec, lock=e0[7] & 0x80))
end = max(f['sec'] + (f['len'] + 255) // 256 for f in files)
for f in files:
    if f['name'].upper() == 'EXILEMC':
        assert len(mc) <= f['len']
        d[f['sec'] * 256:f['sec'] * 256 + len(mc)] = mc
        f.update(load=0x37000, exe=0x37000, len=len(mc))
for name, data in (('EXH', exh), ('EXC', exc), ('EXL', exl)):
    d[end * 256:end * 256 + len(data)] = data
    files.append(dict(name=name, dir='$', load=0x31900, exe=0x31900, len=len(data), sec=end, lock=0))
    end += (len(data) + 255) // 256
assert end <= 800 and len(files) <= 31
files.sort(key=lambda f: -f['sec'])
for i, f in enumerate(files):
    e0 = (f['name'].encode('latin1') + b' ' * 7)[:7] + bytes([ord(f['dir']) | f['lock']])
    hi = ((f['exe'] >> 16) & 3) << 6 | ((f['len'] >> 16) & 3) << 4 | ((f['load'] >> 16) & 3) << 2 | ((f['sec'] >> 8) & 3)
    e1 = bytes([f['load'] & 255, (f['load'] >> 8) & 255, f['exe'] & 255, (f['exe'] >> 8) & 255,
                f['len'] & 255, (f['len'] >> 8) & 255, hi, f['sec'] & 255])
    d[8 + 8 * i:16 + 8 * i] = e0
    d[0x108 + 8 * i:0x110 + 8 * i] = e1
d[0x105] = len(files) * 8
open(out, 'wb').write(bytes(d[:end * 256 if end * 256 > len(open(orig, 'rb').read()) else len(open(orig, 'rb').read())]))
print(f'mkdisc: {out}: {len(files)} files, {end} sectors; EXH {len(exh)}, EXC {len(exc)}, EXL {len(exl)}, loader {len(mc)}')
