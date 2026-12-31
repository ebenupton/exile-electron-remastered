#!/usr/bin/env python3
# dict7.py: a better code book for the prototype's reader, coder-only (the reader unchanged: one byte a code, 256 codes a bank,
# a code = "hold RT more reads, then toggle set TT, then (NX) the code that follows with no byte").  Two things change, both in
# the builder only: (1) the parse is optimal (dynamic programming over every read, holds split anywhere), (2) the book is grown
# greedily by merges of adjacent codes in the current parse (deep chains: a code may chain to a chain; a hold merged into the
# code after it), the most bytes saved first, re-parsed after each batch.  Base book as the prototype's: holds 256 64 16 4 2 1, the idle
# code, (1, T) for every toggle set (anything can be said; with ESC=k the sets used <= k times get no code: an escape says them).
import collections, sys
from k7 import *
INF = 10 ** 9
class Book:
    def __init__(self):
        self.codes = []; self.index = {}   # code: (r, u, nxt) ; nxt: code index or None ; u: set id (0 = none)
    def add(self, r, u, nxt):
        k = (r, u, nxt)
        if k in self.index: return self.index[k]
        self.codes.append(k); self.index[k] = len(self.codes) - 1; self._exp = None; return len(self.codes) - 1
    def exp(self, c):
        out = []
        while c is not None:
            r, u, n = self.codes[c]; out.append((r, u)); c = n
        return out
    def prepare(self):
        self.E = [tuple(self.exp(c)) for c in range(len(self.codes))]
        self.first_ev = collections.defaultdict(list); self.first_hold = collections.defaultdict(list)
        for c, e in enumerate(self.E):
            (self.first_hold if e[0][1] == 0 else self.first_ev)[e[0] if e[0][1] else e[0][0]].append(c)
        self.holds = sorted(self.first_hold)
def parse(R, T, book, esc=None, want_path=False):
    # R, T: ops (run >= 1, set id >= 1). Cost of the whole: min bytes; esc: a set of set ids said by escape (2 bytes: ESC code, id;
    # the escape is "hold 1 then toggle the id that follows": as (1, T) with a byte more) -- None: no escapes.
    book.prepare(); n = len(R); E = book.E; fe = book.first_ev; fh = book.first_hold; holds = book.holds
    best = [None] * n; choice = [None] * n
    def at(i, rem):   # cost from state (i, rem); i == n: the end
        return 0 if i == n else best[i][rem]
    for i in range(n - 1, -1, -1):
        Ri = R[i]; Ti = T[i]; b = [INF] * (Ri + 1); ch = [None] * (Ri + 1); best[i] = b; choice[i] = ch
        nxt0 = at(i + 1, R[i + 1]) if i + 1 < n else 0
        for rem in range(1, Ri + 1):
            bb = INF; cc = None
            # codes whose first terminal is the event itself
            for c in fe.get((rem, Ti), ()):
                e = E[c]; j = i + 1; ok = True; rr = R[j] if j < n else 0
                for (a, u) in e[1:]:
                    if j >= n: ok = False; break
                    if u == 0:
                        if a < rr: rr -= a
                        else: ok = False; break
                    elif a == rr and u == T[j]:
                        j += 1; rr = R[j] if j < n else 0
                    else: ok = False; break
                if ok:
                    v = 1 + at(j, rr)
                    if v < bb: bb = v; cc = c
            if esc is not None and rem == 1 and Ti in esc:
                v = 2 + nxt0
                if v < bb: bb = v; cc = -1
            # codes that begin with a hold
            for a in holds:
                if a >= rem: break
                for c in fh[a]:
                    e = E[c]; j = i; rr = rem - a; ok = True
                    for (a2, u) in e[1:]:
                        if j >= n: ok = False; break
                        if u == 0:
                            if a2 < rr: rr -= a2
                            else: ok = False; break
                        elif a2 == rr and u == T[j]:
                            j += 1; rr = R[j] if j < n else 0
                        else: ok = False; break
                    if ok:
                        v = 1 + at(j, rr)
                        if v < bb: bb = v; cc = c
            b[rem] = bb; ch[rem] = cc
    total = best[0][R[0]] + 1 if n else 1   # + the idle code at the end
    if not want_path: return total, None
    path = []; i = 0; rem = R[0]
    while i < n:
        c = choice[i][rem]; path.append((c, i, rem))
        if c == -1: i += 1; rem = R[i] if i < n else 0; continue
        for (a, u) in E[c]:
            if u == 0: rem -= a
            else: i += 1; rem = R[i] if i < n else 0
    return total, path
def base_book(nsets, ids_with_codes, holds=(256, 64, 16, 4, 2, 1)):
    bk = Book()
    for q in holds: bk.add(q, 0, None)
    for u in ids_with_codes: bk.add(1, u, None)
    return bk
def grow(R, T, bk, limit=255, esc=None, batch=6, verbose=False):
    cost, path = parse(R, T, bk, esc, True)
    while len(bk.codes) < limit:
        cand = collections.Counter(); lastpos = {}
        seq = [p[0] for p in path]
        for k in range(len(seq) - 1):
            c1, c2 = seq[k], seq[k + 1]
            if c1 == -1 or c2 == -1: continue
            r1, u1, n1 = bk.codes[c1]
            if n1 is None:   # c1 a single terminal: chain it to c2
                key = ('chain', r1, u1, c2)
                if lastpos.get(key, -2) != k - 1: cand[key] += 1; lastpos[key] = k
            if u1 == 0 and n1 is None:   # a hold then c2: merge the hold into c2's first terminal
                r2, u2, n2 = bk.codes[c2]
                key = ('merge', r1 + r2, u2, n2)
                if lastpos.get(key, -2) != k - 1: cand[key] += 1; lastpos[key] = k
        added = 0
        for key, cnt in cand.most_common():
            if cnt < 2 or len(bk.codes) >= limit or added >= batch: break
            _, r, u, nx = key
            if (r, u, nx) in bk.index: continue
            if r > 256: continue
            bk.add(r, u, nx); added += 1
        if not added: break
        cost, path = parse(R, T, bk, esc, True)
        if verbose: print('  codes', len(bk.codes), 'stream', cost, flush=True)
    return cost, path
# ---- the proof: the stream as reader.6502 would play it (DEC run; at 0: XOR the set, next code = NX or the stream's next byte)
ESCAPE = 'ESC'
def emit(book, path, esc_ids=None):
    # the stream: one byte a code (the code's number in the book); an escape: (ESC, the set id)
    out = []
    for c, i, rem in path:
        if c == -1: out.append(ESCAPE); out.append(('id', None, i))
        else: out.append(c)
    return out
def simulate(book, stream, T_of_op, sets, start_state, nreads, R=None):
    # sets: set id -> tuple of (column, mask); returns the KB_BUF states read by read (the matrix as the game would see it)
    kb = list(start_state); out = []; p = 0
    def fetch():
        nonlocal p
        x = stream[p]; p += 1
        if x == ESCAPE:
            _, _, i = stream[p]; p += 1; return None, 1, T_of_op[i]
        r, u, n = book.codes[x]; return x, r, u
    cur, run, tog = fetch()
    for k in range(nreads):
        run -= 1
        if run == 0:
            for c, m in sets.get(tog, ()): kb[c] ^= m
            n = book.codes[cur][2] if cur is not None else None
            if n is not None: cur = n; run, tog = book.codes[n][0], book.codes[n][1]
            elif p < len(stream): cur, run, tog = fetch()
            else: cur, run, tog = None, 10 ** 9, 0
        out.append(tuple(kb))
    return out
def attribute(book, path, nops):
    # each stream byte of the parse spread over the ops whose events its code carries (a pure hold: the op it lies in)
    cost = [0.0] * nops
    for c, i, rem in path:
        if c == -1: cost[i] += 2; continue
        evs = [k for k, (a, u) in enumerate(book.E[c]) if u]
        if not evs: cost[i] += 1; continue
        for k in range(len(evs)): cost[min(i + k, nops - 1)] += 1.0 / len(evs)
    return cost
