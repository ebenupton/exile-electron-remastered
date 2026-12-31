#!/usr/bin/env python3
"""latch.py SETDIR...: if the ULA took the display start at tick H of the field's last line, not at 1023: the fields whose start would be neither the old nor the new one (the pair torn), and those with the old one whole, by the displacement seen (characters of 8 bytes left, lines down); from elkx-g's log"""
import sys, collections; from margin import rows, shift
for d in sys.argv[1:]:
    R = list(rows(d)); n = sum(len(r) for _, r in R); print(d.split('/')[-1], n, 'fields (%.1f minutes)' % (n / 3000))
    for H in (640, 704, 736, 760, 768, 776, 784, 800, 816, 832, 1023):
        T = collections.Counter(); O = collections.Counter()
        for l, r in R:
            for i in range(1, len(r) - 1):
                o, p = r[i - 1], r[i]          # p: this field's end writes; o: the ones before
                if min(o[4], o[7], p[4], p[7]) < 0: continue
                last = 311 + int(p[1]); at = lambda v, h: (v, h) < (last, H); a, b = at(p[2], p[3]), at(p[5], p[6]); st = lambda lo, hi: (hi & 63) << 9 | (lo & 0xE0) << 1; new = st(p[4], p[7]); got = st(p[4] if a else o[4], p[7] if b else o[7])
                if got != new: (T if a != b else O)[shift(got, new)] += 1
        print(f'  latch at {H:4d}: torn {sum(T.values()):5d} ({3000 * sum(T.values()) / n:.2f} a minute) {dict(T.most_common(5))}   old one whole {sum(O.values())} {dict(O.most_common(3))}')
