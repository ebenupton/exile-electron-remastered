#!/usr/bin/env python3
# mkssd.py BASE.ssd OUT.ssd TITLE NAME=FILE[@LOAD,EXEC] ...: a copy of BASE's files (an Acorn DFS single-sided image) with the
# files given added or replacing those of the same name (LOAD and EXEC in hex; default: the old file's, or 1D00).  The
# product's files are carried over byte for byte (checked).
import sys
def read(img):
    n = img[256 + 5] // 8; out = []
    for i in range(n):
        e = 8 + 8 * i; name = img[e:e + 7].decode().rstrip(); d = img[e + 7] & 0x7F
        a = img[256 + e:256 + e + 8]
        load = a[0] | a[1] << 8 | ((a[6] >> 2) & 3) << 16; exe = a[2] | a[3] << 8 | ((a[6] >> 6) & 3) << 16
        ln = a[4] | a[5] << 8 | ((a[6] >> 4) & 3) << 16; sec = a[7] | (a[6] & 3) << 8
        out.append(dict(name=name, dir=chr(d), load=load, exe=exe, body=bytes(img[sec * 256:sec * 256 + ln])))
    return out
def write(files, title):
    sectors = 800; img = bytearray(sectors * 256); sec = 2; placed = []
    assert len(files) <= 31
    for f in files:
        img[sec * 256:sec * 256 + len(f['body'])] = f['body']; placed.append((f, sec)); sec += (len(f['body']) + 255) // 256
    assert sec <= sectors, 'the disc is full'
    t = title.ljust(12)[:12].encode(); img[0:8] = t[:8]; img[256:260] = t[8:12]
    img[256 + 5] = len(placed) * 8; img[256 + 6] = (3 << 4) | ((sectors >> 8) & 3); img[256 + 7] = sectors & 255
    for i, (f, start) in enumerate(sorted(placed, key=lambda p: -p[1])):
        e = 8 + 8 * i; img[e:e + 7] = f['name'].ljust(7).encode(); img[e + 7] = ord(f['dir']); ln = len(f['body'])
        ld, ex = f['load'], f['exe']
        img[256 + e:256 + e + 6] = bytes([ld & 255, ld >> 8 & 255, ex & 255, ex >> 8 & 255, ln & 255, ln >> 8 & 255])
        img[256 + e + 6] = ((start >> 8) & 3) | (((ex >> 16) & 3) << 6) | (((ln >> 16) & 3) << 4) | (((ld >> 16) & 3) << 2); img[256 + e + 7] = start & 255
    img[256 + 6] |= 3 << 4   # (*OPT 4,3: !BOOT is *EXECed)
    return bytes(img), sec
if __name__ == '__main__':
    base = open(sys.argv[1], 'rb').read(); files = read(base); title = sys.argv[3]
    for arg in sys.argv[4:]:
        name, rest = arg.split('=', 1); addr = None
        if '@' in rest: rest, addr = rest.split('@');
        body = open(rest, 'rb').read() if rest != '-' else b''
        old = next((f for f in files if f['name'] == name), None)
        if addr: ld, ex = [int(x, 16) for x in addr.split(',')]
        elif old: ld, ex = old['load'], old['exe']
        else: ld = ex = 0x1D00
        f = dict(name=name, dir='$', load=ld | 0x30000, exe=ex | 0x30000, body=body)
        if old: files[files.index(old)] = f
        else: files.append(f)
    img, used = write(files, title); open(sys.argv[2], 'wb').write(img)
    back = {f['name']: f for f in read(img)}
    for f in read(base):
        if f['name'] in [a.split('=')[0] for a in sys.argv[4:]]: continue
        assert back[f['name']]['body'] == f['body'] and back[f['name']]['load'] == f['load'] and back[f['name']]['exe'] == f['exe'], f['name']
    print('%s: %d files, %d of 800 sectors; the product\'s files unchanged: %s' % (sys.argv[2], len(files), used, ' '.join(f['name'] for f in read(base) if f['name'] not in [a.split('=')[0] for a in sys.argv[4:]])))
