"""etoracle.py -- the edge-thrash test's oracle: what the screen should hold at each field's window exit, two ways, against
what it holds (gate/edgetest/README.md has the definitions).

IDEAL  the map's picture of the window (exact bytes: the harvest's map cache), with every object's image at the state of
       its last completed plot put on (exclusive-or, not over a background byte: bit 7) wherever it falls in the window;
       zero in every gap cell (the margins, and the gap rows the next steps bring in).
DESIGN what the documented rules intend: an object's image is there only where (a) the plot that drew it could draw:
       inside the view it was clipped to at that plot (P_V*: the window's columns as it was and after a step the
       playfield had prepared; the 18 or 16 cell rows), and (b) the playfield has not rewritten that byte since that plot
       began (a column that entered, or left and came back, shows the map until the object's next plot); an object whose
       plot is under way at the snapshot may be half done (each byte of its old and new images either way); a column's
       three wholly hidden rows are not yet copied at the snapshot of the field in which it entered.  Gap cells zero.
Checked at every field (from 3 fields after the start or a jump): the 56 x 128 displayed window bytes (W), the held but
hidden rows of every window column (H: the ring areas that a vertical step will show without redrawing), the gap cells of
the displayed rows (G: shown in the margins) and of the row above and the rows due by the vertical steps (g)."""
import numpy as np, collections, json, os
import etlib as L
NEG = -(1 << 62)
REG = {'W': 0, 'H': 1, 'G': 2, 'g': 3}
REGN = 'WHGg'

def clip_of(d):
    """the new image's view from plot_sprite's P_V* (index 0 across, 2 down): first byte column, columns, first line, lines"""
    VL, VH, AL, AH = d[0:4], d[4:8], d[8:12], d[12:16]
    c0 = (VH[0] * 8 + (VL[0] >> 5)) & 2047; cw = (AH[0] * 256 + AL[0]) >> 5
    l0 = (VH[2] * 32 + (VL[2] >> 3)) & 8191; lh = (AH[2] * 256 + AL[2]) >> 3
    return (c0, cw, l0, lh)

class Oracle:
    def __init__(self, emu, outdir, ndump=6, keepring=8):
        self.emu = emu; self.out = outdir; os.makedirs(f'{outdir}/dumps', exist_ok=True)
        self.mc = L.MapCache()
        self.ring = np.zeros(0x5000, np.uint8)
        self.pf_t = np.full(0x5000, NEG, np.int64); self.pf_v = np.zeros(0x5000, np.uint8); self.pf_pc = np.zeros(0x5000, np.uint16)
        self.sp_t = np.full(0x5000, NEG, np.int64); self.sp_pc = np.zeros(0x5000, np.uint16)
        self.pt_t = np.full(0x5000, NEG, np.int64)
        self.loop = -1; self.disp = [None] * 16; self.prog = [None] * 16; self.prev = [None] * 16; self.hist = [collections.deque(maxlen=6) for _ in range(16)]
        self.jumping = True; self.check_from = 1 << 30; self.px = None; self.py = None
        self.steps = collections.deque(maxlen=64)       # (t, kind 'c'/'v', +-1) steps shown (pf_x / pf_y changes) by field
        self.spf = collections.deque(maxlen=64)         # (t, X, Y) sp_field calls: the move prepared, the tail's step
        self.open = {}; self.episodes = []; self.nep = 0
        self.stats = collections.Counter(); self.regbad = collections.Counter(); self.firsts = {}
        self.ringhist = collections.deque(maxlen=keepring); self.pending = []; self.ndump = ndump; self.dumped = collections.Counter()
        self.epf = open(f'{outdir}/episodes.jsonl', 'w'); self.ff = open(f'{outdir}/fields.csv', 'w')
        self.ff.write('field,loop,x,y,W,H,G,g,ideal_only,tear,inprog,border_lit,disp_bad,unknown\n')
        self.irq_in_plot = collections.Counter(); self.late = []
        self.kpmask = np.zeros(0x5000, np.uint8); self.chkmask = np.zeros(0x5000, bool)
        # per field geometry constants
        self.dc = np.arange(56); self.rr = np.arange(20); self.ll = np.arange(8)
        self.qs_ranges = (L.S['qu_ld'] & 0xFF00, (L.S['qu_ld'] & 0xFF00) + 0x100)   # the line loops' page (hot/loops.6502)

    # ---- events
    def on_events(self, r):
        recs = self.emu.recs
        for e in r.ev:
            ty = int(e['type']); t = int(e['t'])
            if ty == L.EV['LOOP']:
                self.loop = int(e['d'][0]) | int(e['d'][1]) << 8 | int(e['d'][2]) << 16 | int(e['d'][3]) << 24
                self.loop -= 1
                for k in [k for k in list(recs.keys()) if k < self.loop - 64]: recs.pop(k, None)
            elif ty == L.EV['PRE']:
                s = int(e['x']); rec = recs.get(self.loop); o = rec.objs[s] if rec and s < len(rec.objs) else None
                st = (o['s'], o['p'], o['x'], o['xl'], o['y'], o['yl'], o['ctl'] & 0xC0) if o else None
                self.prog[s] = dict(t_pre=t, loop=self.loop, st=st, inv=bool(o['ctl'] & 1) if o else False, t0=None, clip=None, skip=None, field=r.field)
            elif ty == L.EV['SPPO']:
                s = int(e['x'])
                if s >= 16: continue    # (o4: gfx_sync's call, X = &80: the sprite bank's sp_dr, not a plot)
                p = self.prog[s]
                if p is not None: p['t0'] = t
            elif ty == L.EV['PS']:
                s = int(e['d'][37]); p = self.prog[s] if s < 16 else None
                if p is not None: p['clip'] = clip_of([int(q) for q in e['d'][:26]]); p['skip'] = int(e['d'][26]); p['psx'] = int(e['d'][24]); p['psy'] = int(e['d'][25]); p['t_po'] = p['t0']; p['t0'] = t
            elif ty == L.EV['POST']:
                s = int(e['x']); p = self.prog[s]; self.prog[s] = None
                if p is None: continue
                p['t_end'] = t
                if p['t0'] is not None:
                    self.stats['plots'] += 1
                    self.disp[s] = None if (p['inv'] or p['st'] is None or p['clip'] is None) else dict(st=p['st'], clip=p['clip'], t0=p['t0'], t_end=t, loop=p['loop'])
                    self.hist[s].append(p)
                else:
                    if p['st'] == self.prev[s] and not p['inv']: self.stats['skips'] += 1           # (the game's skip of an unchanged object)
                    else:
                        self.stats['dry'] += 1
                        if self.disp[s] is not None: self.stats['dry_after_drawn_state'] += 1
                        self.disp[s] = None
                self.prev[s] = p['st'] if not p['inv'] else None
            elif ty == L.EV['JUMP']:
                self.disp = [None] * 16; self.jumping = True; self.stats['jumps'] += 1
            elif ty == L.EV['SYNCED']:
                if self.jumping: self.jumping = False; self.check_from = r.field + 3
            elif ty == L.EV['SPF']:
                self.spf.append((t, int(e['x']), int(e['y']) & 0x7F))
            elif ty == L.EV['IRQ']:
                ra = int(e['d'][0]) | int(e['d'][1]) << 8; sl = int(e['d'][3])
                if any(p is not None for p in self.prog):
                    self.stats['irq_in_plot'] += 1
                    if 0x8000 <= ra < 0xC000 and int(e['slot']) == L.SPB:
                        self.stats['irq_in_sp'] += 1
                        if self.qs_ranges[0] <= ra < self.qs_ranges[1]: self.stats['irq_in_lineloop'] += 1
            elif ty == L.EV['RW']: self.stats['rewinds'] += 1
            elif ty == L.EV['IMG']: self.stats['images'] += 1
            elif ty == L.EV['PQ']: self.stats['pq'] += 1

    # ---- an object's bytes in the checked arrays
    def contrib(self, st, x, H2, IDX, n):
        b = L.obj_bytes(*st[:2], st[2], st[3], st[4], st[5], st[6]) if st else None
        if b is None: return None
        a, c0, l0 = b; h, w = a.shape
        cols = (c0 + np.arange(w)) & 2047; lines = (l0 + np.arange(h)) & 8191
        lc = (cols - x) & 2047; lo = (lines - 8 * H2) & 8191
        okc = lc < 56; okl = lo < 176
        if not okc.any() or not okl.any(): return None
        ii, jj = np.nonzero(okl[:, None] & okc[None, :] & (a != 0))
        if len(ii) == 0: return None
        idx = IDX[lc[jj], lo[ii]]; m = idx >= 0
        return idx[m], a[ii[m], jj[m]], cols[jj[m]], lines[ii[m]]

    def field(self, r):
        self.ring[r.delta['a'].astype(np.int64) - 0x3000] = r.delta['v']
        if len(r.pfw):
            a = r.pfw['a'].astype(np.int64) - 0x3000; self.pf_t[a] = r.pfw['t']; self.pf_v[a] = r.pfw['v']; self.pf_pc[a] = r.pfw['pc']
        if len(r.st):
            st = r.st; a = st['a'].astype(np.int64) - 0x3000
            part = (st['slot'] == L.SPB) & (st['pc'] >= L.S['kp_tbeg'])
            sp = (st['slot'] == L.SPB) & ~part
            part &= st['v'] != st['o']          # (a particle's store that leaves the byte as it was is no write)
            self.sp_t[a[sp]] = st['t'][sp]; self.sp_pc[a[sp]] = st['pc'][sp]; self.pt_t[a[part]] = st['t'][part]
            self.stats['sp_stores'] += int(sp.sum()); self.stats['part_stores'] += int(part.sum())
        self.on_events(r)
        v = L.fvars(r); x, y, pa = v['pf_x'], v['pf_y'], v['pa0']
        if (v['w_x'], v['w_y'], v['w_pa']) != (x, y, pa) and not self.jumping and r.field >= self.check_from: self.stats['bank_windows_differ'] += 1
        if self.px is not None:
            ddx = ((x - self.px + 1024) % 2048) - 1024; ddy = ((y - self.py + 4096) % 8192) - 4096
            if ddx: self.steps.append((r.t, 'c', ddx))
            if ddy: self.steps.append((r.t, 'v', ddy))
        else: ddx = ddy = 0
        self.px, self.py = x, y
        self.stats['fields'] += 1
        if r.pal_line is not None and r.disp_field >= 0 and r.field > self.check_from and not self.jumping and (r.pal_line, r.exit_line) != (29, 158):
            self.stats['late_fields'] += 1; self.late.append((r.disp_field, r.pal_line, r.exit_line, r.disp_bad, r.bord_lit))
        if r.disp_field >= 0 and r.field > self.check_from and not self.jumping: self.stats['disp_checked'] += 1; self.stats['disp_bad_fields'] += int(r.disp_bad > 0); self.stats['disp_bad_px'] += r.disp_bad
        if self.jumping or r.field < self.check_from:
            self.ringhist.append((r.field, self.ring.copy(), x, y, pa)); return
        self.stats['checked'] += 1
        # geometry: the window's columns' held rows (56 x 20 x 8), the gap cells
        top = y >> 3; H = y >> 4; k = (y & 15) >> 1; bot = (y + 127) >> 3
        c = (x + self.dc) & 2047; cls = (c >> 3) & 7; rb = np.where(cls < k, 2 * H, 2 * H - 2)
        R = rb[:, None] + self.rr[None, :]
        addr = (((pa - 0x3000 + 8 * self.dc[:, None] + 576 * (R - top)) % 0x5000)[:, :, None] + self.ll[None, None, :]).reshape(-1)
        lines = (((8 * R)[:, :, None] + self.ll[None, None, :]) % 8192).reshape(-1)
        cols = np.broadcast_to(c[:, None, None], (56, 20, 8)).reshape(-1)
        vis = ((lines - y) % 8192) < 128
        reg = np.where(vis, 0, 1).astype(np.int8)
        valid = (0x3000 + addr) != L.LEAK
        if ddx:   # the column that entered with this window: its three wholly hidden rows come with the tail, after this snapshot
            ent = 55 if ddx > 0 else 0; sl = slice(ent * 160, ent * 160 + 160); valid[sl] &= vis[sl]
        # object lookup: local column 0..55, local line from row 2H-2: 0..175
        H2 = 2 * H - 2
        IDX = np.full((56, 176), -1, np.int64)
        lo = ((lines - 8 * H2) % 8192); lcol = np.repeat(self.dc, 160)
        IDX[lcol, lo] = np.arange(8960)
        mp, known = self.mc.get(cols, lines)
        # the particles' kept pixels, taken off
        act = self.ring[addr].copy()
        if L.BG8: act ^= 0xC0   # (section 50: the background colour 8, every pixel's bit 3 flipped: the oracle's terms are the map's, background 0)
        kp = np.frombuffer(r.kpc, np.uint8).reshape(32, 8); n = (v['kp_n'] + 1) & 255
        self.kpmask[:] = 0
        if n <= 32:
            for q in range(n):
                m = kp[q, 2]
                if m: aa = (int(kp[q, 0]) | int(kp[q, 1]) << 8) - 0x3000
                if m and 0 <= aa < 0x5000: self.kpmask[aa] ^= m
        act ^= self.kpmask[addr]
        b7 = (mp & 0x80) != 0
        ed = mp.copy(); ei = mp.copy(); inprog = np.zeros(8960, bool); acc = []; self.cov = []   # (accepted alternatives for in-progress objects)
        for s in range(16):
            d = self.disp[s]; p = self.prog[s]
            if d is not None:
                cb = self.contrib(d['st'], x, H2, IDX, 8960)
                if cb is not None:
                    idx, by, cc, ln = cb; ok = ~b7[idx]
                    ci, cw, li, lh = d['clip']
                    dm = ok & (((cc - ci) & 2047) < cw) & (((ln - li) & 8191) < lh) & (self.pf_t[addr[idx]] < d['t0'])
                    im = ok & vis[idx]
                    self.cov.append((s, addr[idx[dm]], addr[idx[ok & ~dm]]))
                    if p is None:
                        np.bitwise_xor.at(ed, idx[dm], by[dm]); np.bitwise_xor.at(ei, idx[im], by[im])
                    else:
                        o = np.zeros(8960, np.uint8); np.bitwise_xor.at(o, idx[dm], by[dm]); oi = np.zeros(8960, np.uint8); np.bitwise_xor.at(oi, idx[im], by[im])
                        acc.append(['o', o, oi])
            if p is not None:
                nn = np.zeros(8960, np.uint8)
                if p['t0'] is not None and p['st'] is not None and not p['inv']:
                    cb = self.contrib(p['st'], x, H2, IDX, 8960)
                    if cb is not None:
                        idx, by, cc, ln = cb; ok = ~b7[idx]
                        if p['clip'] is not None:
                            ci, cw, li, lh = p['clip']; ok &= (((cc - ci) & 2047) < cw) & (((ln - li) & 8191) < lh)
                        ok &= self.pf_t[addr[idx]] < p['t0']
                        np.bitwise_xor.at(nn, idx[ok], by[ok])
                acc.append(['n', nn, None])
                self.stats['inprog'] += 1
        # in-progress objects: each byte of the old image (o) and the new (n) present or not
        if acc:
            O_ = np.zeros(8960, np.uint8); N_ = np.zeros(8960, np.uint8); OI = np.zeros(8960, np.uint8)
            for kind, a_, ai in acc:
                if kind == 'o': O_ ^= a_; OI ^= ai
                else: N_ ^= a_
            inprog = (O_ | N_ | OI) != 0
            ei ^= OI
            dmis = ~((act == ed) | (act == ed ^ O_) | (act == ed ^ N_) | (act == ed ^ O_ ^ N_))
        else:
            dmis = act != ed
        imis = act != ei
        chk = valid & known
        dmis &= chk; imis &= chk & vis
        self.stats['unknown'] += int((valid & ~known).sum())
        # gap cells: the rows shown (G) and the row above and the due ones (g): zero
        G16 = np.arange(16)
        grows = np.arange(top - 1, bot + 1)
        gbase = (pa - 0x3000 + 576 * (grows - top)) % 0x5000
        ga = ((gbase[:, None] + 8 * (56 + G16)[None, :]) % 0x5000).reshape(-1)
        gr = np.repeat(np.where((grows >= top) & (grows <= bot), 2, 3), 16)
        dl = []; dr_ = []
        gcls = ((x + 56 + G16) >> 2) & 3
        for r2, lo_, hi_ in ((2 * H + 18, 0, min(k, 4)), (2 * H + 19, 0, max(k - 4, 0)), (2 * H - 1, max(k - 4, 0), 4), (2 * H - 2, k if k < 4 else 4, 4)):
            if top - 1 <= r2 <= bot: continue
            sel = (gcls >= lo_) & (gcls < hi_)
            if sel.any():
                base = (pa - 0x3000 + 576 * (r2 - top)) % 0x5000
                dl.append((base + 8 * (56 + G16[sel])) % 0x5000)
        if dl: ga = np.concatenate([ga] + dl); gr = np.concatenate([gr] + [np.full(len(q), 3) for q in dl])
        gaddr = (ga[:, None] + self.ll[None, :]).reshape(-1); greg = np.repeat(gr.astype(np.int8), 8)
        gact = self.ring[gaddr] ^ self.kpmask[gaddr]
        gmis = (gact != 0) & ((0x3000 + gaddr) != L.LEAK)
        # tallies
        ideal_only = int((imis & ~dmis).sum()); tear = int((imis & ~dmis & inprog).sum())
        nW = int((dmis & vis).sum()); nH = int((dmis & ~vis).sum()); nG = int((gmis & (greg == 2)).sum()); ng = int((gmis & (greg == 3)).sum())
        self.regbad['W'] += nW; self.regbad['H'] += nH; self.regbad['G'] += nG; self.regbad['g'] += ng
        self.stats['ideal_only_bytes'] += ideal_only; self.stats['tear_bytes'] += tear
        if ideal_only: self.stats['ideal_only_fields'] += 1
        if r.bord_lit: self.stats['border_lit_fields'] += 1; self.stats['border_lit_px'] += r.bord_lit
        if nW or nH or nG or ng or ideal_only or r.bord_lit or r.disp_bad:
            self.ff.write(f'{r.field},{self.loop},{x},{y},{nW},{nH},{nG},{ng},{ideal_only},{tear},{int(inprog.sum())},{r.bord_lit},{r.disp_bad},{int((valid & ~known).sum())}\n')
        self.ringhist.append((r.field, self.ring.copy(), x, y, pa))
        # episodes, by ring address
        badA = {}
        if self.open:
            self.chkmask[:] = False; self.chkmask[addr[chk]] = True; self.chkmask[gaddr] = True
        for i in np.nonzero(dmis)[0]: badA[int(addr[i])] = ('W' if vis[i] else 'H', int(act[i]), int(ed[i]), int(cols[i]), int(lines[i]), bool(inprog[i]))
        for i in np.nonzero(gmis)[0]: badA[int(gaddr[i])] = ('G' if greg[i] == 2 else 'g', int(gact[i]), 0, -1, -1, False)
        for a_, ep in list(self.open.items()):
            if a_ in badA:
                ep['last'] = r.field; ep['n'] += 1; ep['regs'].add(badA[a_][0])
            elif self.chkmask[a_]:
                ep['cleared'] = r.field; self.close(a_, ep)
            else: ep['outview'] = ep.get('outview', 0) + 1
        newb = [a_ for a_ in badA if a_ not in self.open]
        if newb:
            for a_ in newb:
                rg, av, ev_, cc_, ln_, ip = badA[a_]
                ep = dict(id=self.nep, addr=0x3000 + a_, first=r.field, last=r.field, n=1, regs={rg}, reg0=rg, act=av, exp=ev_, col=cc_, line=ln_, inprog=ip,
                          loop=self.loop, x=x, y=y, ctx=self.context(a_, r))
                self.nep += 1; self.open[a_] = ep
            self.dump_check(r, newb)
        for pd in [q for q in self.pending if q[0] == r.field]:
            self.save_dump(pd[1], pd[2], r.field); self.pending.remove(pd)

    def context(self, a, r):
        """what wrote this byte last, and around which plot and steps"""
        tp, ts, tq = int(self.pf_t[a]), int(self.sp_t[a]), int(self.pt_t[a])
        c = dict(pf_t=tp, pf_v=int(self.pf_v[a]), pf_pc=int(self.pf_pc[a]), sp_t=ts, sp_pc=int(self.sp_pc[a]), pt_t=tq, snap_t=int(r.t))
        # the plot (any slot) under way at the sprite store, and the one before it of the same slot
        best = None
        for s in range(16):
            hs = list(self.hist[s]) + ([self.prog[s]] if self.prog[s] is not None else [])
            for j, p in enumerate(hs):
                t0 = p.get('t0'); te = p.get('t_end', r.t)
                if t0 is not None and t0 <= ts <= te:
                    prevp = hs[j - 1] if j > 0 else None
                    best = dict(slot=s, t0=t0, t_end=te if 't_end' in p else None, clip=p['clip'], st=p['st'], loop=p['loop'], skip=p.get('skip'),
                                psx=p.get('psx'), psy=p.get('psy'), prev_t0=prevp.get('t0') if prevp else None, prev_end=prevp.get('t_end') if prevp else None)
        c['plot'] = best
        if best:
            t0 = best['t0']; c['csteps_in_plot'] = sum(1 for (t, kk, d) in self.steps if kk == 'c' and t0 < t <= ts)
            c['vsteps_in_plot'] = sum(1 for (t, kk, d) in self.steps if kk == 'v' and t0 < t <= ts)
        # the objects whose image the design expects here (or excludes here), with their last plots
        c['cover'] = []
        for s, yes, no in getattr(self, 'cov', []):
            inn = bool((yes == a).any()); out = bool((no == a).any())
            if inn or out:
                hs = list(self.hist[s]); last = hs[-1] if hs else None; prevp = hs[-2] if len(hs) > 1 else None; d = self.disp[s]
                c['cover'].append(dict(slot=s, expected=inn, t0=d['t0'] if d else None, clip=d['clip'] if d else None, st=d['st'] if d else None,
                                       last_t0=last.get('t0') if last else None, last_end=last.get('t_end') if last else None, psx=last.get('psx') if last else None,
                                       psy=last.get('psy') if last else None, prev_t0=prevp.get('t0') if prevp else None, prev_end=prevp.get('t_end') if prevp else None,
                                       skipped_since=bool(d and last and last.get('t0') != d['t0'])))
        c['steps_recent'] = [(int(t), kk, int(d)) for (t, kk, d) in list(self.steps)[-12:]]
        c['spf_recent'] = [(int(t), int(X), int(Y)) for (t, X, Y) in list(self.spf)[-6:]]
        return c

    def close(self, a, ep):
        self.open.pop(a, None); self.write_ep(ep)
    def write_ep(self, ep):
        e = dict(ep); e['regs'] = ''.join(sorted(ep['regs'])); e['persist'] = ep['last'] - ep['first'] + 1
        self.epf.write(json.dumps(e) + '\n')
    def dump_check(self, r, newb):
        key = (min(self.open[a]['reg0'] for a in newb))
        if self.dumped[key] < self.ndump:
            self.dumped[key] += 1
            tag = f'{key}{self.dumped[key]}-f{r.field}'
            self.pending.append((r.field + 4, tag, [0x3000 + a for a in newb]))
            self.save_dump(tag + '-before', [0x3000 + a for a in newb], r.field)
    def save_dump(self, tag, addrs, field):
        rings = list(self.ringhist)
        np.savez_compressed(f'{self.out}/dumps/{tag}.npz', fields=np.array([q[0] for q in rings]), rings=np.array([q[1] for q in rings]),
                            geo=np.array([q[2:] for q in rings]), addrs=np.array(addrs))
    def finish(self):
        for a, ep in list(self.open.items()): ep['cleared'] = None; self.close(a, ep)
        self.epf.close(); self.ff.close()
        s = dict(self.stats); s['regbad'] = dict(self.regbad); s['episodes'] = self.nep; s['late'] = self.late[:200]
        json.dump(s, open(f'{self.out}/summary.json', 'w'), indent=1)
        return s
