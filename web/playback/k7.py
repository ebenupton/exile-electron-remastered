#!/usr/bin/env python3
# k7.py: the stream study's library (stream study helper K1, 30 Dec). Read-only on the key log; no emulator.
# The prototype's model (runs-pin5/playback-proto/mkstream.py, size.py) re-done with per-op attribution so that every stream byte
# has a loop; plus the levers' coders.  One read a loop is assumed, as size.py does (o_y30 loops have no read: 0 in 6,000 on pin7).
import collections, json, os
GAME = ["COPY","0","1","2","3","4","5","6","7","8","9","9","G","SPACE","I","LEFT","RIGHT","UP","DOWN","K","O","SEMICOLON","CONTROL","FUNC","Y","U","T","R","FULLSTOP","M","COMMA","S","V","Q","W","P","P","L","SHIFT"]
EK = dict(SPACE=0x08,COPY=0x02,RIGHT=0x01,DELETE=0x18,RETURN=0x14,DOWN=0x12,LEFT=0x11,COLON=0x24,UP=0x22,MINUS=0x21,SLASH=0x38,SEMICOLON=0x34,P=0x32,FULLSTOP=0x48,L=0x44,O=0x42,COMMA=0x58,K=0x54,I=0x52,M=0x68,J=0x64,U=0x62,N=0x78,H=0x74,Y=0x72,B=0x88,G=0x84,T=0x82,V=0x98,F=0x94,R=0x92,C=0xa8,D=0xa4,E=0xa2,X=0xb8,S=0xb4,W=0xb2,Z=0xc8,A=0xc4,Q=0xc2,SHIFT=0xd8,CONTROL=0xd4,FUNC=0xd2,ESCAPE=0xd1)
for i, c in enumerate("0987654321"): EK[c] = (3 + i) * 16 + 1
NONE = ()
KEYNAME = {}
for k, v in EK.items(): KEYNAME[(v >> 4, v & 15)] = k
def columns(rec):
    col = [0] * 14
    for k in range(39):
        if rec[k] & 0x80: col[EK[GAME[k]] >> 4] |= EK[GAME[k]] & 15
    return tuple(col)
def load_reads(path, n=None):
    b = open(path, 'rb').read(); N = len(b) // 39
    if n is not None: N = min(N, n)
    return [columns(b[39 * i:39 * i + 39]) for i in range(N)]
def tname(t):
    if not t: return '-'
    out = []
    for c, m in t:
        for bit in (1, 2, 4, 8):
            if m & bit: out.append(KEYNAME.get((c, bit), '?%d.%d' % (c, bit)))
    return '+'.join(out)
def ops_of(reads, split256=True):
    # as mkstream.ops_of; each op also carries the read at which it acts: (run, toggle, read)
    ops = []; cur = (0,) * 14; last = -1
    for k, m in enumerate(reads):
        if m != cur:
            t = tuple((c, cur[c] ^ m[c]) for c in range(14) if cur[c] != m[c])
            r = k - last; at = last
            while split256 and r > 256: at += 256; ops.append((256, NONE, at)); r -= 256
            ops.append((r, t, k)); cur = m; last = k
    t = tuple((c, cur[c]) for c in range(14) if cur[c]); r = len(reads) - last; at = last
    while split256 and r > 256: at += 256; ops.append((256, NONE, at)); r -= 256
    if t: ops.append((r, t, last + r))
    return ops
NN = [256, 64, 16, 4, 2, 1]
def enc_proto(body3, U=6, want_costs=False):
    # size.py's enc() exactly, on ops (run, toggle, read); returns (stream bytes incl. the final idle, toggle ids incl. NONE, per-op costs)
    body = [(r, t) for r, t, _ in body3]
    togs = collections.Counter(t for r, t in body); ids = {NONE: 0}
    for t, _ in togs.most_common():
        if t not in ids: ids[t] = len(ids)
    book = set((q, 0, None) for q in NN) | {(256, 0, 'self')} | set((1, ids[t], None) for t in ids if t != NONE)
    b = [(r, ids[t]) for r, t in body]; pairs = collections.Counter(b); dbl = collections.Counter(zip(b, b[1:])); room = 256 - len(book); nd = min(room // 3, 80)
    for p, _ in pairs.most_common(room - nd): book.add((p[0], p[1], None))
    for (p, q), _ in dbl.most_common():
        if len(book) >= 256: break
        if (q[0], q[1], None) in book: book.add((p[0], p[1], (q[0], q[1], None)))
    size = 0; i = 0; costs = [0.0] * len(b)
    while i < len(b):
        if i + 1 < len(b) and (b[i][0], b[i][1], (b[i + 1][0], b[i + 1][1], None)) in book: size += 1; costs[i] += 0.5; costs[i + 1] += 0.5; i += 2; continue
        r, t = b[i]
        if (r, t, None) in book: size += 1; costs[i] += 1; i += 1; continue
        rem = r - 1; c = 1
        for q in NN: c += rem // q; rem %= q
        size += c; costs[i] += c; i += 1
    return size + 1, len(ids), costs, ids, book
def bank_bytes(stream, nsets, U=6, reader=157, state=3, tables=768):
    return reader + state + tables + (1 + 2 * U) * (nsets + 1) + stream
def proto_split(ops, U=6):
    # size.py's search for the cut (the max of the two banks minimised)
    best = None
    for cut in range(len(ops) // 3, 2 * len(ops) // 3, max(1, len(ops) // 60)):
        a, ta, _, _, _ = enc_proto(ops[:cut], U); b, tb, _, _, _ = enc_proto(ops[cut:], U)
        fa = bank_bytes(a, ta, U); fb = bank_bytes(b, tb, U)
        if best is None or max(fa, fb) < max(best[0], best[1]): best = (fa, fb, a, b, ta, tb, cut)
    return best
def steps(path):
    """The playthrough's kept steps with their loop ranges (the stream study's steps.json)."""
    return json.load(open(path))
