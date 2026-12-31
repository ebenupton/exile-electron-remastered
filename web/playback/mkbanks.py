#!/usr/bin/env python3
# mkdemo.py KEYS LOOPS N OUTDIR [options]: the automatic playthrough's two banks from a recording (docs/playback-plan.md).
#   KEYS: the key log (39 bytes a loop, bit 7 down); LOOPS: its record (record5.mjs: ten bytes a loop; byte 1 the matrix reads in
#   the loop); N: loops taken (0: all).  Writes OUTDIR/PB1, PB2 (16K each), OUTDIR/patch.bin (the 23 bytes the loader puts at
#   lw_kbd, the first bank's number 0 in its immediate), OUTDIR/layout.json (the symbols, the checks, the paths' labels).
#   --learn: enf 0 (a mismatch does not hand over; the learning run's banks).  --checks FILE: the check values (from learn.py).
#   --pads FILE: the paths' pads (json).  --cut READ: the bank switch near that read (default: the sizes balanced).
#   --period P: hold reads between checks (default 256).  --bad: the first check's values wrong (to force a mismatch).
# The coder is the stream study's lever A (dict7.py: an optimal parse, a book grown by merges, deep chains), the reader is
# web/playback/reader.6502 (the prototype's format without its next-bank table: the switch is a check's kind).
import sys, os, json, re, subprocess, collections, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from k7 import columns, NONE
from dict7 import Book, base_book, grow, parse
BEEBASM = subprocess.run(['sh', os.path.join(HERE, '..', '..', 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()   # (BEEBASM, else build/tools/beebasm, else PATH)
PADNAMES = ['PADH', 'PADP', 'PADS', 'PADTK', 'PADTM', 'PADTE', 'PADR1', 'PADR2', 'PADC', 'PADE']
UNITS = 6

def reads_of(keys, loops, n):
    out = []
    for i in range(n):
        r = loops[10 * i + 1]; assert r <= 1, 'loop %d: %d reads' % (i, r)
        if r: out.append(columns(keys[39 * i:39 * i + 39]))
    return out

def ops_of(reads):
    # (run, toggle, read): the toggle acts at `read`, `run` reads after the toggle before (the first: after read -1); the last
    # op lets every key go at the read after the last
    ops = []; cur = (0,) * 14; last = -1
    for k, m in enumerate(reads):
        if m != cur:
            t = tuple((c, cur[c] ^ m[c]) for c in range(14) if cur[c] != m[c]); assert len(t) <= UNITS, 'read %d: %d columns' % (k, len(t))
            ops.append((k - last, t, k)); cur = m; last = k
    t = tuple((c, cur[c]) for c in range(14) if cur[c]); k = len(reads)
    ops.append((k - last, t, k))   # (t may be empty: then only the end)
    return ops

class Bank:
    pass

def code_bank(ops, first_read, last):
    # one bank's book and stream for ops (their runs as given: the first op's run counts from first_read - 1)
    togs = collections.Counter(t for r, t, _ in ops if t); ids = {NONE: 0}
    for t, _ in togs.most_common(): ids[t] = len(ids)
    assert len(ids) <= 256, 'too many toggle sets: %d' % len(ids)
    R = [r for r, t, _ in ops]; T = [ids[t] for r, t, _ in ops]
    # dict7 wants set ids >= 1 on every op: an op that toggles nothing (only the end's, when no key is down) is a hold: fold it
    assert all(T[:-1]), 'a no-toggle op inside the bank'
    endhold = None
    if T[-1] == 0: endhold = R[-1]; R = R[:-1]; T = T[:-1]
    ns = len(ids) - 1; bk = base_book(ns, range(1, ns + 1)); cost, path = grow(R, T, bk)
    # the idle code: hold 256 then nothing, chained to itself
    idle = len(bk.codes); bk.codes.append((256, 0, 'self')); bk.index[(256, 0, 'self')] = idle
    seq = [c for c, i, rem in path]; assert -1 not in seq
    if endhold is not None:   # (the end's hold before the idle: holds from the book, as a parse would)
        rem = endhold
        for q in (256, 64, 16, 4, 2, 1):
            while rem >= q: seq.append(bk.index[(q, 0, None)]); rem -= q
    seq.append(idle)
    # code 0 must not be a chain target (NX 0: no chain): renumber so that a code no one chains to is 0
    targets = set(n for r, u, n in bk.codes if isinstance(n, int)) | {idle}
    z = next(c for c in range(len(bk.codes)) if c not in targets)
    perm = list(range(len(bk.codes))); perm[0], perm[z] = z, 0          # old -> new
    codes = [None] * len(bk.codes)
    for c, (r, u, n) in enumerate(bk.codes):
        codes[perm[c]] = (r, u, perm[n] if isinstance(n, int) else (perm[c] if n == 'self' else None))
    seq = [perm[c] for c in seq]
    assert len(codes) <= 256, 'book of %d codes' % len(codes)
    sets = {v: k for k, v in ids.items()}
    return dict(codes=codes, seq=seq, sets=sets, nsets=len(ids), idle=perm[idle])

def simulate(b, start_kb, nreads):
    # the reader exactly (run a byte: 0 is 256): every read's KB_BUF and whether it was a hold read
    codes, seq, sets = b['codes'], b['seq'], b['sets']
    kb = list(start_kb); out = []; holds = []
    cur = seq[0]; run = codes[cur][0] & 255; tog = codes[cur][1]; p = 1
    for k in range(nreads):
        run = (run - 1) & 255
        if run:
            holds.append(True)
        else:
            holds.append(False)
            for c, m in sets[tog]: kb[c] ^= m
            n = codes[cur][2]
            if n: cur = n
            else: cur = seq[p]; p += 1
            run = codes[cur][0] & 255; tog = codes[cur][1]
        out.append(tuple(kb))
    return out, holds, p

def layout(code_end, nsets, nchecks):
    # the code from &8000, the stream after it; the tables at the top of the bank: the codes' three (a page each), then the
    # toggle sets' twelve (nsets each) and the checks' four (nchecks each), each inside one page (no page crossed by an index)
    top = 0xC000; pages = []   # [base, used]
    sym = {}
    for name in ('RT', 'TT', 'NX'):
        top -= 0x100; sym[name] = top
    small = [('TC%d' % j, nsets) for j in range(UNITS)] + [('TM%d' % j, nsets) for j in range(UNITS)] + [(n, nchecks) for n in ('CKN', 'CKK', 'CKF', 'CKZ')]
    for name, ln in sorted(small, key=lambda x: -x[1]):
        for pg in pages:
            if pg[1] + ln <= 256: sym[name] = pg[0] + pg[1]; pg[1] += ln; break
        else:
            top -= 0x100; pages.append([top, ln]); sym[name] = top
    sym['STREAM'] = code_end
    return sym, top

def assemble(outdir, defs):
    args = [BEEBASM, '-i', os.path.join(HERE, 'reader.6502')]
    for k, v in defs.items(): args += ['-D', '%s=%d' % (k, v)]
    out = subprocess.run(args, cwd=outdir, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    lab = {m[0]: int(m[1], 16) for m in re.findall(r'(\w+)&([0-9A-F]+)', out.stdout)}
    return open(os.path.join(outdir, 'reader.bin'), 'rb').read(), lab

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keys'); ap.add_argument('loops'); ap.add_argument('n', type=int); ap.add_argument('outdir')
    ap.add_argument('--syms', default=os.path.join(HERE, '..', '..', 'build', 'min', 'e', 'symbols.txt'))
    ap.add_argument('--learn', action='store_true'); ap.add_argument('--checks'); ap.add_argument('--pads'); ap.add_argument('--cut', type=int)
    ap.add_argument('--period', type=int, default=256); ap.add_argument('--bad', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    S = {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)L?", open(a.syms).read())}
    keys = open(a.keys, 'rb').read(); loops = open(a.loops, 'rb').read()
    n = a.n or min(len(keys) // 39, len(loops) // 10)
    reads = reads_of(keys, loops, n); ops = ops_of(reads)
    pads = dict((p, 20) for p in PADNAMES)
    if a.pads: pads.update(json.load(open(a.pads)))
    # the cut: bank 1 takes ops[0..m] and its switch is the read after ops[m]'s (a hold read in bank 1: its idle code's first
    # event is 256 reads on); bank 2's first op runs from that read
    want = a.cut if a.cut is not None else len(reads) // 2
    cands = [m for m in range(len(ops) - 2) if ops[m + 1][2] - ops[m][2] >= 2 and ops[m][1]]
    m = min(cands, key=lambda m: abs(ops[m][2] - want))
    sw = ops[m][2] + 1
    ops1 = ops[:m + 1]; r2, t2, at2 = ops[m + 1]; ops2 = [(at2 - sw, t2, at2)] + ops[m + 2:]
    banks = []
    for bi, (bops, first, final) in enumerate(((ops1, 0, False), (ops2, sw + 1, True))):
        b = code_bank(bops, first, final); b['first'] = first
        b['nread'] = (sw + 1 - first) if not final else (len(reads) + 600 - first)   # (bank 2: on past the end, to its end check)
        start = (0,) * 14 if first == 0 else reads[first - 1]
        got, holds, p = simulate(b, start, b['nread'])
        upto = min(b['nread'], len(reads) - first)
        bad = [k for k in range(upto) if got[k] != reads[first + k]]
        assert not bad, 'bank %d: %d reads differ from the record, the first at read %d' % (bi + 1, len(bad), first + bad[0])
        if final: assert got[len(reads) - first] == (0,) * 14, 'the end does not let every key go'
        # the checks: every PERIOD hold reads; bank 1's last: the switch (at read sw, a hold read); bank 2's last: the end, at the
        # first hold read after the read that lets every key go
        hr = [first + k for k, h in enumerate(holds) if h]
        if not final:
            assert holds[sw - first], 'the switch read is not a hold read'
            hr = [x for x in hr if x <= sw]; last_read, kind = sw, 1
        else:
            last_read = next(x for x in hr if x > len(reads)); kind = 2
            hr = [x for x in hr if x <= last_read]
        idx = list(range(a.period - 1, len(hr) - 1, a.period))
        if idx and idx[-1] == len(hr) - 1: idx.pop()
        idx.append(len(hr) - 1)
        b['checks'] = [(hr[i], 0 if i != len(hr) - 1 else kind) for i in idx]
        b['hc0'] = idx[0] + 1
        b['ckn'] = [idx[j + 1] - idx[j] for j in range(len(idx) - 1)] + [1]
        assert all(1 <= x <= 256 for x in [b['hc0']] + b['ckn']) and len(idx) <= 256, (b['hc0'], max(b['ckn']), len(idx))
        b['stream'] = bytes(b['seq'][1:])
        banks.append(b)
    vals = json.load(open(a.checks)) if a.checks else None
    out = {}
    for bi, b in enumerate(banks):
        # assemble once to learn the code's length (it does not depend on the places), lay out, assemble again
        base = dict(LW_KBD=S['lw_kbd'], **pads)
        dummy = dict(base, **{k: 0x9000 for k in ['RT', 'TT', 'NX', 'STREAM', 'CKN', 'CKK', 'CKF', 'CKZ'] + ['TC%d' % j for j in range(6)] + ['TM%d' % j for j in range(6)]})
        code, lab = assemble(a.outdir, dummy)
        sym, top = layout(0x8000 + len(code), b['nsets'], len(b['checks']))
        code, lab = assemble(a.outdir, dict(base, **sym))
        assert 0x8000 + len(code) == sym['STREAM']
        img = bytearray(0x4000); img[:len(code)] = code
        at = lambda v: v - 0x8000
        for c, (r, u, nx) in enumerate(b['codes']):
            img[at(sym['RT']) + c] = r & 255; img[at(sym['TT']) + c] = u; img[at(sym['NX']) + c] = nx or 0
        for u, t in b['sets'].items():
            for j in range(UNITS):
                col, msk = t[j] if j < len(t) else (0, 0)
                img[at(sym['TC%d' % j]) + u] = col; img[at(sym['TM%d' % j]) + u] = msk
        for i, ((rd, kind), nn) in enumerate(zip(b['checks'], b['ckn'])):
            img[at(sym['CKN']) + i] = nn & 255; img[at(sym['CKK']) + i] = kind
            if vals:
                f, zz = vals['%d' % rd]; img[at(sym['CKF']) + i] = f; img[at(sym['CKZ']) + i] = zz
        if a.bad and vals is None: img[at(sym['CKF'])] = 0x55; img[at(sym['CKZ'])] = 0xAA
        elif a.bad: img[at(sym['CKF'])] ^= 0xFF
        assert sym['STREAM'] + len(b['stream']) <= top, 'bank %d: the stream does not fit (%d bytes over)' % (bi + 1, sym['STREAM'] + len(b['stream']) - top)
        img[at(sym['STREAM']):at(sym['STREAM']) + len(b['stream'])] = b['stream']
        c0 = b['seq'][0]; r0 = b['codes'][c0][0]
        st = dict(run=r0 & 255, tog=b['codes'][c0][1], cur=c0, mode=0, armed=0, hc=b['hc0'] & 255, ci=0, enf=0 if a.learn else 0xFF)
        for k, v in st.items(): img[at(lab[k]) if k in lab else at(0x8000 + ['obank', 'run', 'tog', 'cur', 'mode', 'armed', 'hc', 'ci', 'enf'].index(k))] = v
        open(os.path.join(a.outdir, 'PB%d' % (bi + 1)), 'wb').write(img)
        free = top - sym['STREAM'] - len(b['stream'])
        out['bank%d' % (bi + 1)] = dict(first_read=b['first'], reads=b['nread'], codes=len(b['codes']), sets=b['nsets'], stream=len(b['stream']), code=len(code),
            tables=0xC000 - top, free=free, checks=len(b['checks']), labels={k: v for k, v in lab.items()}, sym=sym,
            check_reads=[rd for rd, k in b['checks']])
        print('bank %d: reads %d.. (%d), %d codes, %d sets, stream %d, reader %d, tables %d, checks %d, free %d' % (bi + 1, b['first'], b['nread'], len(b['codes']), b['nsets'], len(b['stream']), len(code), 0xC000 - top, len(b['checks']), free))
    orig = bytes.fromhex('a9088d05feadfebf8d502fadfdbf8d512fadfbbf8d522f')
    L = S['lw_kbd']; kpeek = L + 22; tail = L + 89
    patch = bytes([0xA9, 0, 0x8D, 0x05, 0xFE, 0x4C, 0x2C, 0x80,
                   0xA9, 0x08, 0x8D, 0x05, 0xFE, 0xAD, 0x00, 0x80, 0x8D, kpeek & 255, kpeek >> 8, 0x4C, tail & 255, tail >> 8, 0])
    open(os.path.join(a.outdir, 'patch.bin'), 'wb').write(patch)
    out.update(loops=n, reads=len(reads), ops=len(ops), switch_read=sw, pads=pads, learn=a.learn, period=a.period, orig=orig.hex(), patch=patch.hex())
    json.dump(out, open(os.path.join(a.outdir, 'layout.json'), 'w'), indent=1)
    print('%d loops, %d reads, %d ops; the switch at read %d; both banks %d bytes used of 32768' % (n, len(reads), len(ops), sw, sum(16384 - out['bank%d' % i]['free'] for i in (1, 2))))

if __name__ == '__main__':
    main()
