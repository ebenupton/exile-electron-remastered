#!/usr/bin/env python3
"""test.py [N] [SEED]: the OLD scan of determine_what_supporting (old_scan.inc: the game's source text, lines
6728-6761 of port4/game/exile.6502) against the NEW one (new_scan.inc: the text of PATCH.md), on py65.

Both are assembled with beebasm at the game's table addresses.  The body after the x, y and self tests is played by
the harness (trap at `rest`): it records the slot (Y), then at random clobbers A, X and the flags, clobbers and
restores Y, writes &AB, moves this_object_x / this_object_y (as the real body's move does), rewrites x or y of
other slots, and returns through consider_next_support.  The same decisions are made for both scans (same seed,
drawn in the order of the slots reaching the body), so any difference in which slots reach the body, or in what
order, shows either as a different sequence or as different memory at the end.

A case is a SEQUENCE of scans (one per "object") on one machine per version, so that the new scan's code
patches (the own-slot BIT, the reload immediates) carry from one scan to the next as in the game, with wrap-mode
scans mixed in.  After every scan: the sequence of slots, zero page &00-&FF, the two tables, the stack pointer
and the stack above S are compared (the new scan's JSR leaves two dead bytes below S); the registers and flags at the exit are tallied (they are dead there: PATCH.md).
"""
import sys, random, subprocess, re, os, collections
from py65.devices.mpu6502 import MPU
HERE = os.path.dirname(os.path.abspath(__file__))
ASM = subprocess.run(['sh', os.path.join(HERE, '..', '..', 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()
def build(name):
    out = subprocess.run([ASM, '-i', name + '.6502'], cwd=HERE, capture_output=True, text=True)
    if out.returncode: sys.exit(out.stdout + out.stderr)
    sym = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'SYM (\w+)&([0-9A-F]+)', out.stdout)}
    return open(os.path.join(HERE, name + '.bin'), 'rb').read(), sym
X0, Y0 = 0x841E, 0x8441
TX, TY, CUR, AB = 0x53, 0x55, 0xAA, 0xAB
class M:
    def __init__(self, name):
        self.name = name; self.img, self.s = build(name)
        self.mpu = MPU(); self.mem = self.mpu.memory
        for i, b in enumerate(self.img): self.mem[0xA000 + i] = b
        self.code0 = list(self.img)
    def scan(self, rng, limit=20000):
        """one scan; returns (slots that reached the body, cycles, per-slot classes are not needed)"""
        m = self.mpu; s = self.s; seq = []
        m.pc = s['determine_what_supporting']; c0 = m.processorCycles; steps = 0
        while m.pc != s['leave']:
            if m.pc == s['rest']:
                k = m.y
                seq.append(k)
                assert 0xF0 <= k <= 0xFF, (self.name, 'Y at the body', hex(k))
                act = rng.random()
                m.a = rng.randrange(256); m.x = rng.randrange(256)
                m.p = (m.p & 0x3C) | rng.choice([0, 1, 2, 3, 0x40, 0x41, 0x80, 0x81, 0xC0, 0xC1, 0x42, 0x43])
                if act < 0.45:                      # the full way: &AB, the move, Y gone and back
                    self.mem[AB] = k
                    if rng.random() < 0.6: self.mem[TX] = (self.mem[TX] + rng.choice([-1, 1])) & 255
                    if rng.random() < 0.6: self.mem[TY] = (self.mem[TY] + rng.choice([-1, 1])) & 255
                    self.mem[0xD9 + rng.randrange(4)] = rng.randrange(256)      # the timers
                    m.y = self.mem[AB]
                if rng.random() < 0.3:              # another slot's place changes under the scan
                    j = rng.randrange(16)
                    self.mem[(X0 if rng.random() < 0.5 else Y0) + j] = rng.choice(
                        [self.mem[TX], self.mem[TY], (self.mem[TX] + rng.randrange(-3, 4)) & 255, rng.randrange(256)])
                m.pc = s['consider_next_support']
                continue
            m.step(); steps += 1
            assert steps < limit, (self.name, 'runaway')
        return seq, m.processorCycles - c0
    def snap(self):
        return (bytes(self.mem[0:0x100]), bytes(self.mem[X0 - 0x40:Y0 + 0x40]), bytes(self.mem[0x101 + self.mpu.sp:0x200]), self.mpu.sp)
    def regs(self):
        m = self.mpu; return m.a, m.x, m.y, m.p & 0xC3

def near(rng, v):
    return (v + rng.choice([-3, -2, -2, -1, -1, -1, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3])) & 255
WRAPX = [0, 1, 2, 3, 0xFC, 0xFD, 0xFE, 0xFF]
def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    old, new = M('old'), M('new'); R = random.Random(seed)
    print('old scan: %d bytes; new scan: %d bytes (both less the harness JMP rest): +%d' % (
        old.s['scan_end'] - old.s['scan_start'] - 3, new.s['scan_end'] - new.s['scan_start'] - 3,
        new.s['scan_end'] - new.s['scan_start'] - (old.s['scan_end'] - old.s['scan_start'])))
    scans = fails = 0; byx = collections.Counter(); reach = collections.Counter(); regdiff = collections.Counter()
    cyc = collections.defaultdict(lambda: [0, 0, 0]); seqlen = collections.Counter(); selfreach = 0
    chain = new.s['dws_chain']
    for case in range(n):
        # one machine state for both: zero page, stack page and tables random
        zp = [R.randrange(256) for _ in range(256)]; st = [R.randrange(256) for _ in range(256)]
        style = R.randrange(6)
        for mm in (old, new):
            for i in range(256): mm.mem[i] = zp[i]; mm.mem[0x100 + i] = st[i]
            mm.mpu.sp = 0xF0; mm.mpu.p = 0x34
        base_x = R.choice(WRAPX) if R.random() < 0.5 else R.randrange(256); base_y = R.choice(WRAPX) if R.random() < 0.3 else R.randrange(256)
        tab = {}
        for a in range(X0 - 0x40, Y0 + 0x40): tab[a] = R.randrange(256)
        for j in range(16):
            if style == 0: xx, yy = R.randrange(256), R.randrange(256)
            elif style == 1: xx, yy = near(R, base_x), near(R, base_y)
            elif style == 2: xx, yy = base_x, base_y                      # everything on one square
            elif style == 3: xx, yy = near(R, base_x), (0 if R.random() < 0.5 else near(R, base_y))  # empty slots: y = 0
            elif style == 4: xx, yy = R.choice([0, 1, 2, 0xFE, 0xFF, base_x]), near(R, base_y)
            else: xx, yy = (base_x + R.choice([-2, -1, 1, 2])) & 255, base_y   # the edges of the range exactly
            tab[X0 + j] = xx; tab[Y0 + j] = yy
        for mm in (old, new):
            for a, v in tab.items(): mm.mem[a] = v
        for obj in range(R.randrange(1, 9)):                # successive objects' scans on the same machines
            cur = R.randrange(16)
            r = R.random()
            if r < 0.5: tx, ty = old.mem[X0 + cur], old.mem[Y0 + cur]              # the object where its slot says
            elif r < 0.8: tx, ty = near(R, old.mem[X0 + cur]), near(R, old.mem[Y0 + cur])  # moved since
            elif r < 0.9: tx, ty = R.choice(WRAPX), near(R, old.mem[Y0 + cur])
            else: tx, ty = R.randrange(256), R.randrange(256)
            a0, x0, y0, p0 = R.randrange(256), R.randrange(256), R.randrange(256), R.choice([0x34, 0x35, 0xB4, 0x36, 0x77, 0xF5])
            sd = R.randrange(1 << 30); res = []
            for mm in (old, new):
                mm.mem[TX] = tx; mm.mem[TY] = ty; mm.mem[CUR] = cur
                mm.mpu.a, mm.mpu.x, mm.mpu.y, mm.mpu.p = a0, x0, y0, p0
                res.append(mm.scan(random.Random(sd)))
            (so, co), (sn, cn) = res
            scans += 1; ok = True
            if so != sn: ok = False; why = 'slots reaching the body: old %s new %s' % ([hex(v) for v in so], [hex(v) for v in sn])
            elif old.snap() != new.snap():
                ok = False; a, b = old.snap(), new.snap()
                why = 'memory: ' + '; '.join('%s differs' % nm for nm, u, v in zip(('zero page', 'tables', 'the stack above S', 'S'), a, b) if u != v)
            if not ok:
                fails += 1
                if fails <= 10: print('FAIL case %d object %d: x=%02x y=%02x cur=%d: %s' % (case, obj, tx, ty, cur, why))
            if (0xF0 + cur) in sn: selfreach += 1
            ro, rn = old.regs(), new.regs()
            for nm, u, v in zip('AXY', ro, rn):
                if u != v: regdiff[nm] += 1
            for bit, nm in ((0x80, 'N'), (0x40, 'V'), (0x02, 'Z'), (0x01, 'C')):
                if (ro[3] ^ rn[3]) & bit: regdiff[nm] += 1
            kind = 'x=%02x' % tx if tx in (0, 1, 0xFE, 0xFF) else 'x=02..fd'
            byx[kind] += 1; reach[kind] += len(so); seqlen[len(so)] += 1
            c = cyc[(kind, min(len(so), 4))]; c[0] += 1; c[1] += co; c[2] += cn
            # the new scan's code: only the documented operands may differ from the image, and the chain must hold
            # exactly one BIT, in the last normal-mode object's own slot
            code = [new.mem[0xA000 + i] for i in range(len(new.code0))]
            s = new.s; allowed = {s['L2A81'] + 1, s['L2A85'] + 1, s['L2A8C'] + 1, s['dws_unp'] + 1, s['dws_ra'] + 1, s['dws_rx'] + 1}
            allowed |= {chain + 5 + 15 * j for j in range(16)}
            bad = [0xA000 + i for i, (u, v) in enumerate(zip(code, new.code0)) if u != v and 0xA000 + i not in allowed]
            ops = [new.mem[chain + 5 + 15 * j] for j in range(16)]
            if bad or sorted(set(ops)) not in ([0xCD], [0x2C, 0xCD]) or ops.count(0x2C) > 1 or (
                    kind == 'x=02..fd' and (ops[cur] != 0x2C or new.mem[s['dws_unp'] + 1] != 5 + 15 * cur)):
                fails += 1; print('FAIL case %d: the new scan\'s code: %s %s' % (case, [hex(v) for v in bad], [hex(v) for v in ops]))
            if kind == 'x=02..fd' and (new.mem[s['L2A8C'] + 1] != (ty - 1) & 255 or new.mem[s['dws_ra'] + 1] != (tx + 1) & 255 or new.mem[s['dws_rx'] + 1] != (tx - 2) & 255):
                fails += 1; print('FAIL case %d: operands' % case)
    print('%d cases, %d scans (seed %d): %d FAILED' % (n, scans, seed, fails))
    print('scans by this_object_x, and slots that reached the body in them (same in old and new):')
    for k in sorted(byx): print('  %-9s %7d scans, %7d slots reached the body' % (k, byx[k], reach[k]))
    print('slots reaching the body per scan: ' + ', '.join('%d:%d' % (k, seqlen[k]) for k in sorted(seqlen)))
    print('scans in which the object\'s own slot reached the body (must be 0: the self test): %d' % selfreach)
    print('exit registers that differed, in scans (dead at do_object_wall_collisions, see PATCH.md): ' +
          ', '.join('%s %d' % (k, regdiff[k]) for k in 'AXYNVZC'))
    print('mean cycles a scan (the harness body costs nothing), by mode and slots reaching the body (4 = 4 or more):')
    for k in sorted(cyc):
        nn, a, b = cyc[k]; print('  %-9s %d: %6d scans  old %7.1f  new %7.1f' % (k[0], k[1], nn, a / nn, b / nn))
    return fails
def directed():
    """exhaustive on the x test: every this_object_x against every other x in slot 0 (and in slot 15), y in range,
    the object's own slot elsewhere: does the slot reach the body?"""
    old, new = M('old'), M('new'); bad = 0; acc = collections.defaultdict(set)
    for slot in (0, 7, 15):
        for tx in range(256):
            for ox in range(256):
                r = []
                for mm in (old, new):
                    for j in range(16): mm.mem[X0 + j] = (tx + 0x80) & 255; mm.mem[Y0 + j] = 0x40
                    mm.mem[X0 + slot] = ox; mm.mem[TX] = tx; mm.mem[TY] = 0x40; mm.mem[CUR] = (slot + 1) & 15
                    mm.mpu.sp = 0xF0; mm.mpu.p = 0x34
                    r.append(mm.scan(random.Random(1))[0])
                if r[0] != r[1]: bad += 1
                if r[0]: acc[tx].add(ox)
    print('directed x test: 3 slots x 256 this_object_x x 256 other x: %d differences' % bad)
    for tx in (0, 1, 2, 3, 0x80, 0xFC, 0xFD, 0xFE, 0xFF):
        print('  this_object_x = %02x accepts other x in {%s}' % (tx, ', '.join('%02x' % v for v in sorted(acc[tx]))))
    # the y test and the self test, exhaustively: this y against other y; own slot in range
    bad = 0
    for ty in range(256):
        for oy in range(256):
            r = []
            for mm in (old, new):
                for j in range(16): mm.mem[X0 + j] = 0x50; mm.mem[Y0 + j] = oy
                mm.mem[TX] = 0x50 if ty & 1 else 1; mm.mem[TY] = ty; mm.mem[CUR] = oy & 15
                mm.mpu.sp = 0xF0; mm.mpu.p = 0x34
                r.append(mm.scan(random.Random(ty * 256 + oy))[0])
            if r[0] != r[1] or (0xF0 + (oy & 15)) in r[1]: bad += 1
    print('directed y and self test: 256 this_object_y x 256 other y, all sixteen slots in x range (normal and x = 1 modes): %d differences' % bad)
    return bad
if __name__ == '__main__':
    f = directed(); f += main()
    print('RESULT: ' + ('PASS' if not f else 'FAIL'))
    sys.exit(1 if f else 0)
