#!/usr/bin/env python3
"""symtab.py TREE DUMP [OUT]: address -> label for each bank and main memory of TREE's build, from its assembler listings
(build/min/e/compile.txt, build/sp/compile.txt, build/pf/compile.txt, build/pf/aux.txt), each run of listed bytes placed in the
bank whose memory it matches in DUMP (an emulator `mdump`: main memory, then slots 4-7 as they were at run time).
Banks: M main memory (&0000-&7FFF, 1 MHz), 4 game, 5 hot, 6 tile, 7 spr; O the OS ROM (no labels).
OUT lines: BANK ADDR LABEL SOURCEFILE.  As a module: T = load(TREE, DUMP); T.find(bank, addr) -> (label, offset, file)."""
import sys, re, bisect, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
LINE = re.compile(r'^\s+([0-9A-F]{4})((?:\s+[0-9A-F]{2})*)(?:\s{2,}\S.*)?$')
def parse(listing):
    """-> segments: lists of (addr, bytes) contiguous; labels: (name, addr, file, segment index)"""
    segs, labels, pend, files, cur, nxt = [], [], [], [], None, None
    for ln in open(listing, errors='replace'):
        ln = ln.rstrip('\n')
        if ln.startswith('Including file '): files.append(ln[15:].strip()); continue
        if ln.startswith('Processed file '):
            if files: files.pop()
            continue
        if ln.startswith('.'):
            pend.append(ln[1:].strip()); continue
        m = LINE.match(ln)
        if not m:
            # a line of bytes only (a long EQUB's continuation) or text
            continue
        a = int(m.group(1), 16); b = bytes(int(x, 16) for x in m.group(2).split())
        if cur is None or a != nxt: cur = []; segs.append(cur)
        f = files[-1] if files else listing.split('/build/')[-1]
        for n in pend: labels.append((n, a, f, len(segs) - 1))
        pend = []
        cur.append((a, b)); nxt = a + len(b)
    return segs, labels
class Tab:
    def __init__(self): self.by = {}; self.rows = []
    def add(self, bank, addr, name, f): self.rows.append((bank, addr, name, f))
    def done(self):
        self.rows.sort(key=lambda r: (str(r[0]), r[1]))
        for b, a, n, f in self.rows: self.by.setdefault(str(b), []).append((a, n, f))
        self.keys = {b: [r[0] for r in v] for b, v in self.by.items()}
    def find(self, bank, addr):
        b = str(bank); k = self.keys.get(b)
        if not k: return None
        i = bisect.bisect_right(k, addr) - 1
        if i < 0: return None
        a, n, f = self.by[b][i]; return n, addr - a, f
    def addr(self, name, bank=None):
        for b, a, n, f in self.rows:
            if n == name and (bank is None or str(b) == str(bank)): return b, a
        return None
def bankof(pc, slot): return 'M' if pc < 0x8000 else 'O' if pc >= 0xC000 else str(slot)
def load(tree, dump):
    d = open(dump, 'rb').read(); ram = d[:0x8000]; rom = {k: d[0x8000 + 0x4000 * (k - 4):0x8000 + 0x4000 * (k - 3)] for k in (4, 5, 6, 7)}
    T = Tab(); B = tree + '/build'
    HOME = {'min/e/compile.txt': 4, 'sp/compile.txt': 5, 'pf/compile.txt': 6, 'pf/aux.txt': 7}
    for lst in ('min/e/compile.txt', 'sp/compile.txt', 'pf/compile.txt', 'pf/aux.txt'):
        if not os.path.exists(f'{B}/{lst}'): continue
        segs, labels = parse(f'{B}/{lst}'); where = []
        for s in segs:
            n = sum(len(b) for a, b in s); sc = {}
            for a, b in s:
                for k, v in enumerate(b):
                    x = a + k
                    if x < 0x8000: sc['M'] = sc.get('M', 0) + (ram[x] == v)
                    elif x < 0xC000:
                        for q in (4, 5, 6, 7): sc[q] = sc.get(q, 0) + (rom[q][x - 0x8000] == v)
            if not sc or n == 0: where.append(None); continue
            best = max(sc, key=lambda q: sc[q])
            home = HOME.get(lst)   # (the IPC area's bytes are the same in every bank, and small runs of variables match anywhere: the listing's own bank unless another matches better)
            if home in sc and (sc[home] == sc[best] or (n < 16 and sc[home] >= 0.5 * n)): best = home
            where.append(best if sc[best] >= 0.5 * n and (n >= 4 or sc[best] == n) else None)
        # a segment of variables only (no bytes) or too small to tell: the bank of the listing's segment before it, if its addresses allow
        last = None
        for i, s in enumerate(segs):
            if where[i] is None and s:
                a = s[0][0]
                if a < 0x8000: where[i] = None   # (main memory not as the listing has it: an overlay, the loader, a variable area: left out unless it matched)
                elif last not in (None, 'M'): where[i] = last
            if where[i] is not None: last = where[i]
        for n, a, f, si in labels:
            w = where[si]
            if w is None:
                if a < 0x100: w = 'M'    # (zero page)
                else: continue
            T.add(w, a, n, f)
    # the tile bank's engine (elkgame, &8000-&8CAC) has no listing in the tree's build: its labels from the live tree's last engine build,
    # used only if they agree with this build's banks.6502 (PF_FIRQ = the engine's frame_irq)
    try:
        E = ROOT + '/tile/ek/build/pfw/elk.lbl'; lb = {}
        for ln in open(E):
            f = ln.split()
            if len(f) == 3 and f[2].startswith('.') and not f[2].startswith('.@') and not f[2].startswith('.LOCAL'): lb[f[2][1:]] = int(f[1], 16)
        bk = dict(re.findall(r'^(\w+) = &([0-9A-F]+)', open(f'{B}/min/e/banks.6502').read(), re.M))
        if lb.get('frame_irq') == int(bk.get('PF_FIRQ', '0'), 16):
            for n, a in lb.items():
                if 0x8000 <= a < 0xC000: T.add(6, a, 'ek.' + n, 'tile/ek (elkgame)')
    except Exception as e: pass
    TOP = {'min/e/compile.txt': 'main/layout.6502', 'sp/compile.txt': 'hot/sp.6502', 'pf/compile.txt': 'tile/pf.6502', 'pf/aux.txt': 'spr/aux.6502'}
    T.rows = [(b_, a_, n_, TOP.get(f_, f_)) for b_, a_, n_, f_ in T.rows]
    T.done(); return T
if __name__ == '__main__':
    T = load(sys.argv[1], sys.argv[2]); o = open(sys.argv[3], 'w') if len(sys.argv) > 3 else sys.stdout
    o.write("# BANK ADDR LABEL SOURCE   (bank M main memory &0000-&7FFF (1 MHz); 4 game; 5 hot; 6 tile; 7 spr)\n")
    for b, a, n, f in T.rows: o.write(f"{b} {a:04X} {n} {f}\n")
