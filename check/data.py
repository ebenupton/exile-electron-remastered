#!/usr/bin/env python3
"""check/data.py [NAME...]: the reference data the full tier's gates compare against, unpacked from check/data/ into build/data/.

Each item is committed compressed (xz) under check/data/; check/data/MANIFEST.md says what each is, where it came from and how
to regenerate or verify it.  An item already in build/data/ with the right sha256 is left alone; otherwise it is unpacked
(and, for a delta, rebuilt from its base) and its sha256 checked.  With no NAME, every item.  Exit 1 if any is wrong.
  check/data.py --pack NAME SRC   (maintainers: SRC compressed into check/data/ as NAME's committed form; prints its sha256s)
"""
import hashlib, lzma, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C, D = os.path.join(R, 'check', 'data'), os.path.join(R, 'build', 'data')
# name: (committed file, how it is made from it, sha256 of the raw file)
#   ('xz', F): F unpacked;  ('xor', F, BASE): F unpacked, exclusive-ored with item BASE (the same length)
ITEMS = {
    'otrace.bin': (('xz', 'otrace.bin.xz'), '45faea120865d24c1db27ad998007bbb62f208df959e5d88f8a28b00a212c66d'),
    'loopkeys.bin': (('xz', 'loopkeys.bin.xz'), 'b22dae27393b81469a0458ad1ac214861b4b0664f1dd2aa599a93df4d4ffd2e2'),
    'world.bin': (('xz', 'world.bin.xz'), '2ce572e10bc4adebf3bd03b2750dc196975a764ac17d66bcd419ce613f8632de'),
    'tn-c12.trace': (('xz', 'tn-c12.trace.xz'), 'b0e516690883e09deaccbc480e86ddcaf730f7c8d3f800261db40ac1177fe396'),
    'tn-c12.symbols.txt': (('xz', 'tn-c12.symbols.txt.xz'), '772c129bce638395e9aa733592bf3b0df61158c4f6701417bed98b76d35c537e'),
    'otrace-eq.bin': (('xor', 'otrace-eq.xor.xz', 'tn-c12.trace'), '8fa3300864cad865247ad061ee9fbe590bb20e52673fbf8f59105c6505788842'),
    'tn-f5.gt.bin': (('xz', 'tn-f5.gt.bin.xz'), '2fda5eccf87d89d27281511e312377913d1333871c1c95931258e593f72a0459'),
    'sp-before/SP.bin': (('xz', 'sp-before.SP.bin.xz'), '5a7149ef2767ed2adcf9ab395de09daae8ab91d87472e9dc272b680cca9cd66a'),
    'sp-before/symbols.txt': (('xz', 'sp-before.symbols.txt.xz'), 'd7833302bc84c23e60cb3c87fb3c3743823d72440ea4e363f03f60f998212c6e'),
    'otrace-eq.symbols.txt': (('xz', 'otrace-eq.symbols.txt.xz'), '9ea2c53851d35c4c4f9bfe283109c170d1cf5c59dd4351d53954eb293b85747a'),
}
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
def make(n):
    how, want = ITEMS[n]; out = os.path.join(D, n)
    if os.path.exists(out) and sha(out) == want: return True
    if how[0] == 'xor' and not make(how[2]): return False
    tmp = out + '.part'; os.makedirs(os.path.dirname(out), exist_ok=True)
    with lzma.open(os.path.join(C, how[1])) as src, open(tmp, 'wb') as dst:
        base = open(os.path.join(D, how[2]), 'rb') if how[0] == 'xor' else None
        for b in iter(lambda: src.read(1 << 22), b''):
            if base: y = base.read(len(b)); b = (int.from_bytes(b, 'little') ^ int.from_bytes(y, 'little')).to_bytes(len(b), 'little')
            dst.write(b)
    got = sha(tmp)
    if got != want:
        os.remove(tmp); print('%s: sha256 %s, want %s: WRONG' % (n, got, want)); return False
    os.replace(tmp, out); print('%s: unpacked, sha256 right' % n); return True
def pack(n, src):
    how = ITEMS[n][0]; dst = os.path.join(C, how[1])
    with open(src, 'rb') as fs, lzma.open(dst, 'wb', preset=9 | lzma.PRESET_EXTREME) as fd:
        base = open(os.path.join(D, how[2]), 'rb') if how[0] == 'xor' else None
        for b in iter(lambda: fs.read(1 << 22), b''):
            if base: y = base.read(len(b)); b = (int.from_bytes(b, 'little') ^ int.from_bytes(y, 'little')).to_bytes(len(b), 'little')
            fd.write(b)
    print('%s: raw %s, %s %s (%d bytes)' % (n, sha(src), how[1], sha(dst), os.path.getsize(dst)))
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--pack']: os.makedirs(D, exist_ok=True); pack(a[1], a[2]); sys.exit(0)
    os.makedirs(D, exist_ok=True)
    bad = [n for n in (a or ITEMS) if n not in ITEMS or not make(n)]
    if bad: print('data: wrong or unknown:', ' '.join(bad)); sys.exit(1)
