// world/worldtb.mjs -- the world scroller's check (harness/worldtb.mjs, kept as it was, brought up to elkgame's contract of
// 21-22 November: docs/world-repair.md): window at frame x 127 (WIN_C 16), &7E07 zero/black, colour 4 may show 0 or 4,
// the exit status counts wrong pictures, timing/lock/leak counted from field TIMEFROM (300).
//   world/build.sh && WORLD=1 KMASK=15 PICEVERY=5 PICTMP=dir [SEED=n] node world/worldtb.mjs 20000
// scrolltb.mjs -- the scrolling testbed's check (TESTBED=1 builds: src/testbed.6502, docs/scroll-elkgame.md 14).
// No oracle: the Electron alone, from the game's start (the oracle's decrypted state, as harness/elkloop.mjs
// gives it), then the testbed's camera.  At every field's host slot (elk_slot: the window just shown, the
// ring as it showed it) every cell of the window is checked against map/world.bin, the game's own render of
// the whole map (harness/mkmap.mjs), and the ring's gap cells against zero.
//   node harness/scrolltb.mjs FIELDS   (env: SHOW=n mismatching fields to describe; LAGLOG=file)
import { ELK } from "../harness/elk.mjs"; import fs from "fs";
const FIELDS = +(process.argv[2] || 2000), SHOW = +(process.env.SHOW || 5);
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const ENG = Object.fromEntries(fs.readFileSync(`${ROOT}/build/world/engine.6502`, "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
const W = fs.readFileSync("/Users/ebenupton/exile/map/world.bin"), MW = 4096, MH = 8192;
const h = (n) => n.toString(16);
const C = await ELK.create({}); const P = C.P; await C.cmd("run 100"); const EB = (await C.mem(P.w_bank, 1))[0];
let kf = 0, kleft = 0, seed = +(process.env.SEED || 12345); const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) >> 8;
const KMASK = +(process.env.KMASK || 15);
if (P.tb_ready === undefined) { console.log("not a TESTBED=1 build"); process.exit(2); }
const WX0 = +(process.env.WX0 || 127);   // the window's left edge in the dump: elkgame's WIN_C = 16 (it was 15: 119)
const VH = 128, VC = +(process.env.VC || 56);   // the window: 128 lines, VC columns checked
const LP = [0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3, 4, 5, 6, 7];   // logical colour -> physical: 1-7 themselves, 8 + c shows as c
const PH = (b) => { const L = LP[((b >> 4) & 8) | ((b >> 3) & 4) | ((b >> 2) & 2) | ((b >> 1) & 1)], R = LP[((b >> 3) & 8) | ((b >> 2) & 4) | ((b >> 1) & 2) | (b & 1)]; return L < 0 || R < 0 ? -1 : enc(L, R); };   // (world.bin is physical colours)
const enc = (l, r) => ((l & 8) << 4) | ((l & 4) << 3) | ((l & 2) << 2) | ((l & 1) << 1) | ((r & 8) << 3) | ((r & 4) << 2) | ((r & 2) << 1) | (r & 1);
await C.cmd(`bp ${h(P.w_slot)} 99`);
let f = 0, checked = 0, bad = 0, shown = 0, maxlag = 0; const lags = new Map(); const t0 = Date.now();
const s16 = (v) => (v << 16) >> 16, s8 = (v) => (v << 24) >> 24;
if (process.env.LEAKWW) await C.cmd('ww 7e07 7e08 8400 85ff');   // (the strip's stores to the leak byte: wwlog at the end)
for (; f < FIELDS; f++) {
  if (f === +(process.env.TIMEFROM || 300)) { await C.cmd('timing'); await C.cmd('lockr'); await C.cmd('leak'); }   // (the boot's fields left out of the timing, lock and leak counts: post-boot only)
  if (process.env.LEAKWW && f % 500 === 0) { const g = await C.regs(); console.log(`  (harness field ${f} = emulator field ${g.fields})`); }
  const r = await C.cmd("run 5"); if (!r.startsWith("@hit")) { console.log(`field ${f}: no host slot (${r})`); process.exit(3); }
  if (process.env.STATELOG) { const g = await C.regs(); const st = await C.romm(EB, 0x27B4, 1); const k = await C.romm(EB, P.ej_k & 0x3fff, 1); const nb = await C.romm(EB, P.ej_need & 0x3fff, 2); const sm = await C.romm(EB, ENG.ENG_SMODE & 0x3fff, 1); const wxb = await C.romm(EB, ENG.ENG_WX & 0x3fff, 4); fs.appendFileSync(process.env.STATELOG, `${g.fields} s${st[0]} k${k[0]} need${nb[0]} bnd${nb[1]} sm${sm[0]} wx${wxb[0] | wxb[1] << 8} wy${wxb[2] | wxb[3] << 8}\n`); }
  if (--kleft <= 0) { kleft = 20 + rnd() % 200; kf = [1, 2, 4, 8, 5, 6, 9, 10, 0, 1, 2, 4, 8][rnd() % 13] & KMASK; await C.cmd(`put ${h(P.w_kforce)} 0${kf}`); }
  const e = await C.romm(EB, ENG.ENG_WX & 0x3fff, 4); const wx = e[0] | e[1] << 8, wyNow = e[2] | e[3] << 8;
  const m = await C.mem(P.elk_mx, 4); const mx = m[0] | m[1] << 8, my = m[2] | m[3] << 8;
  const sh = globalThis.PREV; globalThis.PREV = { my, wy: wyNow };   // the window just shown: set up last field
  const ready = (P.tb_ready < 0x8000 ? await C.mem(P.tb_ready, 1) : await C.romm(5, P.tb_ready & 0x3fff, 1))[0]; if (!ready || !sh) continue;
  const lo = await C.mem(P.elk_ox, 2), ox = s8(lo[0]), oy = s8(lo[1]);
  const zw = await C.mem(0xe5, 2), vwx = zw[0] | zw[1] << 8;   // elk_wx: the view's tape column
  let dc = ((wx - vwx) % 2560 + 2560) % 2560; if (dc >= 1280) dc -= 2560;   // the window's columns from the view's
  lags.set(dc, (lags.get(dc) || 0) + 1); maxlag = Math.max(maxlag, Math.abs(dc));
  let swy = sh.wy % 2560; if (swy >= 1280) swy -= 2560;
  const ytop = 8 * s16(sh.my) + swy;   // the window's first map line
  globalThis.VL = globalThis.VL || new Map(); VL.set(swy, (VL.get(swy) || 0) + 1);
  if (globalThis.YT !== undefined && globalThis.YT !== ytop) globalThis.VS = (globalThis.VS || 0) + 1; globalThis.YT = ytop;   // the window's vertical steps
  if (Math.abs(swy) >= 16 || Math.abs(dc) >= 15) globalThis.CL = (globalThis.CL || 0) + 1;   // at a clamp
  if (process.env.LAGLOG) fs.appendFileSync(process.env.LAGLOG, `${f} ${dc} ${ox} ${oy} ${swy}\n`);
  globalThis.NCOM = (globalThis.NCOM || 0) + ((await C.romm(EB, ENG.ENG_SMODE & 0x3fff, 1))[0] === 1 ? 1 : 0);
  const ring = await C.mem(0x3000, 0x5000);
  const wmc = s16(mx) + dc;   // the window's map column
  const addr = (r, c) => ((((vwx + dc + c + 72 * Math.floor(r / 8)) * 8 + (((r % 8) + 8) % 8)) % 0x5000) + 0x5000) % 0x5000;
  let n = 0, g = 0; const cols = new Set(); const bySq = new Map();
  for (let j = 0; j < VH; j++) {
    const Y = ytop + j, r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096,   /* (round the map's 8,192 lines: the view's row wraps) */ y = ((Y % MH) + MH) % MH;
    for (let c = 0; c < VC; c++) {
      const x = ((2 * (wmc + c)) % MW + MW) % MW, a = addr(r, c);
      const want = enc(W[y * MW + x], W[y * MW + x + 1]);
      if (a === 0x4E07 ? ring[a] !== 0 : PH(ring[a]) !== want && !(PH(ring[a]) === enc(W[y * MW + x] === 4 ? 0 : W[y * MW + x], W[y * MW + x + 1] === 4 ? 0 : W[y * MW + x + 1]))) { n++; cols.add(c); const k = `${(wmc + c) >> 3},${Y >> 5}`; bySq.set(k, (bySq.get(k) || 0) + 1);
        if (process.env.DETAIL && shown < SHOW && n <= +process.env.DETAIL) console.log(`   c${c} j${j} (map ${wmc + c},${Y}): ring ${h(ring[a])} at &${h(0x3000 + a)} world ${h(want)}`); }
    }
    for (let c = +(process.env.WINW || 56); c < 72; c++) if (ring[addr(r, c)]) g++;
  }
  if (process.env.ERRLOG && (n || g)) fs.appendFileSync(process.env.ERRLOG, `${f} ${[...bySq.entries()].map(([k, v]) => k + ':' + v).join(' ')}\n`);
  if (process.env.TRAT && f >= +process.env.TRAT) { if (process.env.TRX) { const gp = await C.mem(P.gr_p, 128), gt = await C.mem(P.gr_t, 128); console.log(`   tl ${(await C.mem(0x210, 20)).toString('hex')} th ${(await C.mem(0x224, 20)).toString('hex')} n ${(await C.mem(0x260, 20)).toString('hex')} | grid row7 p ${gp.subarray(112, 128).toString('hex')} t ${gt.subarray(112, 128).toString('hex')} | row0 p ${gp.subarray(0, 16).toString('hex')} tb_sy ${(await C.mem(P.tb_sy, 1))[0]} tb_lo ${(await C.mem(P.tb_lo, 1))[0]} fj ${(await C.mem(P.fj_t, 4)).toString('hex')}`); } const V = await C.romm(EB, (ENG.ENG_HBUF + 160) & 0x3fff, 90); console.log(`t${f} oy ${oy} my ${my} wy ${wyNow} vmode ${(await C.mem(P.w_vmode, 1))[0]} ve ${(await C.mem(P.w_ve, 1))[0].toString(16)} vval ${(await C.mem(P.w_vval, 1))[0]} job ${V[3]} ab ${(await C.mem(P.w_ab, 1))[0]} wbe ${(await C.mem(P.wb_e, 4)).toString('hex')} rq/rqe/pend/busy ${(await C.mem(P.w_rq, 4)).toString('hex')} ah ${(await C.mem(P.w_ah, 2)).toString('hex')} vt_d ${V[81]} vz_c ${V[85]} blk ${(await C.mem(P.w_blk, 1))[0]} wpe ${(await C.mem(P.wp_e, 1))[0].toString(16)} keys ${kf}`); }
  if (process.env.DUMPAT && f >= +process.env.DUMPAT && f < +process.env.DUMPAT + 3) { const gt = await C.mem(P.gr_t, 128), gp = await C.mem(P.gr_p, 128); const t = await C.mem(P.tb_mx, 4); const sy = (await C.mem(P.tb_sy, 1))[0], lo2 = (await C.mem(P.tb_lo, 1))[0]; { const D = fs.readFileSync(`${ROOT}/tools/scroll/squares.bin`), T = JSON.parse(fs.readFileSync(`${ROOT}/world/tiles.json`)); let bad = []; for (let r = 0; r < 8; r++) for (let c = 0; c < 14; c++) { const x = (lo2 + c - 3) & 255, y = (sy + r) & 255, o = (y * 256 + x) * 5; const [spr, pal, flp, xl, yl] = D.subarray(o, o + 5); let wt = 51; if (spr !== 0xff) { const s2 = spr & 0x7f, fl = (T.sprite_flips[s2] ^ flp) & 0xc0; wt = (T.sprite_tile[s2] + ((T.two.includes(s2) ? 1 : 0) & (((yl >> 7) ^ (fl >> 6)) & 1))) | fl; } if (gt[(y & 7) * 16 + (x & 15)] !== wt) bad.push(`${x},${y}:${gt[(y & 7) * 16 + (x & 15)].toString(16)}!=${wt.toString(16)}`); } console.log('grid mismatches:', bad.join(' ')); } console.log(`f${f} tb_mx ${t[0] | t[1] << 8} tb_my ${t[2] | t[3] << 8} elk_my ${my} tb_sy ${sy} tb_lo ${lo2} fj ${(await C.mem(P.fj_t, 4)).toString('hex')} ve ${(await C.mem(P.w_ve, 1))[0]} wbe ${(await C.mem(P.wb_e, 4)).toString('hex')} col9: ${[0,1,2,3,4,5,6,7].map((r) => gt[r * 16 + 9].toString(16) + '/' + gp[r * 16 + 9].toString(16)).join(' ')}`); }
  if (process.env.INV) {   // the whole maintained region (docs/notch-design.md): each window column's twenty rows; the borders of rows 2H .. 2H+17
    const H = Math.floor(ytop / 16), k = (((ytop % 16) + 16) % 16) >> 1; let ni = 0, gi = 0; const badc = new Set(), badr = new Set();
    for (let c = 0; c < VC; c++) { const X = wmc + c, cls = (X >> 3) & 7, rb = 2 * H - (cls >= k ? 2 : 0);
      for (let j = 0; j < 160; j++) { const Y = 8 * rb + j, r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096, y = ((Y % MH) + MH) % MH, x = ((2 * X) % MW + MW) % MW, a = addr(r, c);
        const w0 = W[y * MW + x], w1 = W[y * MW + x + 1], got = PH(ring[a]);
        if (a === 0x4E07 ? ring[a] !== 0 : got !== enc(w0, w1) && got !== enc(w0 === 4 ? 0 : w0, w1 === 4 ? 0 : w1)) { ni++; badc.add(c); badr.add(Math.floor(j / 8)); } } }
    for (let rr = 2 * H; rr < 2 * H + 18; rr++) for (let l = 0; l < 8; l++) { const Y = 8 * rr + l, r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096; for (let c = VC; c < 72; c++) if (ring[addr(r, c)]) gi++; }
    if (ni || gi) { globalThis.INVBAD = (globalThis.INVBAD || 0) + 1; if ((globalThis.INVSH = (globalThis.INVSH || 0) + 1) <= SHOW) console.log(`field ${f}: region: ${ni} bytes wrong (columns ${[...badc].slice(0, 12).join(",")}; rows of the twenty ${[...badr].sort((p, q) => p - q).join(",")}), ${gi} border bytes non-zero; k ${k}, first line ${ytop}, map column ${wmc}`); }
  }
  if (process.env.LEAKDBG && f >= +process.env.LEAKDBG && f < +process.env.LEAKDBG + 40) {   // (the leak guard's state, world/world.6502 w_hta)
    if (f === +process.env.LEAKDBG) await C.cmd('ww 7e07 7e08 0 ffff');
    const wv = await C.mem(P.wh_d, 7), st1 = await C.romm(EB, (P.es_st1 + 1) & 0x3fff, 2), m3 = await C.romm(EB, (P.es_m3 + 2) & 0x3fff, 1), sm = await C.romm(EB, ENG.ENG_SMODE & 0x3fff, 1), hr = await C.romm(EB, ENG.ENG_HROW & 0x3fff, 1);
    console.log(`  leakdbg f${f}: smode ${sm[0]} cell ${h(st1[0] | st1[1] << 8)} page ${h(m3[0])} hrow ${hr[0]} wh d ${h(wv[0] | wv[1] << 8)} t ${h(wv[2])} r ${wv[3]} ix ${wv[4]} sv ${h(wv[5])} ring7e07 ${h((await C.mem(0x7e07, 1))[0])} oy ${oy} ox ${ox}`);
    if (f === +process.env.LEAKDBG + 39) { C.send('wwlog'); for (;;) { const l = await C.reply(); if (l.startsWith('@ok')) break; console.log(l); } } }
  if (process.env.IODUMP && f >= +process.env.IODUMP && f < +process.env.IODUMP + 3) {   // (the completed field's ULA accesses on lines IOL0-IOL1, and the ring's window record)
    const io = (await C.cmd('io')).split(' ').slice(1).filter((t) => { const v = +t.split('/')[0]; return v >= +(process.env.IOL0 || 128) && v <= +(process.env.IOL1 || 138); });
    console.log(`  io f${f} (window ${JSON.stringify(WH)} ox ${ox} oy ${oy}): ${io.join(' ')}`); }
  if (process.env.WWAT && f === +process.env.WWAT) { const [cx, cr, cl] = process.env.CELL.split(',').map(Number); const Y = 8 * cr + cl, r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096; const ad = 0x3000 + addr(r, cx - wmc); console.log('watch', h(ad), 'now', h(ring[ad - 0x3000])); await C.cmd(`ww ${h(ad)} ${h(ad)} 0 ffff`); }
  if (process.env.WWAT && f === +process.env.WWAT + 12) { C.send('wwlog'); for (;;) { const l = await C.reply(); if (l.startsWith('@ok')) break; console.log(l); } }
  if (process.env.CELLAT && f === +process.env.CELLAT) { const [cx, cr] = process.env.CELL.split(',').map(Number); for (let rr = cr - 1; rr <= cr + 1; rr++) { let o = `row ${rr}: `; for (let l = 0; l < 8; l++) { let a1 = '', b1 = ''; for (let X = cx - 6; X <= cx + 3; X++) { const Y = 8 * rr + l, r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096, y = ((Y % MH) + MH) % MH, x = ((2 * X) % MW + MW) % MW; a1 += h(ring[addr(r, X - wmc)]).padStart(2, '0') + ' '; b1 += h(enc(W[y * MW + x], W[y * MW + x + 1])).padStart(2, '0') + ' '; } console.log(`  l${l} ring ${a1}| world ${b1}`); } } }
  // the picture itself (env PICEVERY=n): the emulator's last completed field against the map, for the window as it was
  // shown then (one of the last few fields' windows: the dump is a field or two behind the ring)
  globalThis.WH = globalThis.WH || []; WH.push([ytop, wmc]); if (WH.length > 4) WH.shift();
  // (elkgame keeps &7E07 zero: the byte column of window line Y, for a window at map column wc, that is &7E07 under this field's tape: -1 if none)
  const leakq = (Y, wc) => { const r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096; if ((r % 8 + 8) % 8 !== 7) return -1; const cr = (((2496 - (vwx + dc + 72 * Math.floor(r / 8))) % 2560) + 2560) % 2560 - (wc - wmc); return cr >= 0 && cr < VC ? cr : -1; };
  if (process.env.PICEVERY && f % +process.env.PICEVERY === 0) {
    const pf = `${process.env.PICTMP || '/tmp'}/wtb-pic.ppm`; await C.cmd(`screen ${pf}`); const d = fs.readFileSync(pf), px = d.subarray(d.length - 1024 * 313 * 3);
    const colr = (x, y) => { const i = (y * 1024 + x) * 3; return (px[i] ? 4 : 0) | (px[i + 1] ? 2 : 0) | (px[i + 2] ? 1 : 0); };   // (the dump's red and blue are swapped)
    let bestBad = 1e9, bestC = null;
    const LW = WH[WH.length - 1], CAND = [...WH, [LW[0] + 2, LW[1]], [LW[0] - 2, LW[1]], [LW[0], LW[1] + 1], [LW[0], LW[1] - 1]];   // (the picture may be a step ahead of the ring's record: the step taken in this field's slot)
    for (const [yt, wc] of CAND) { let b = 0; for (let l = 0; l < 128; l++) { const y = ((yt + l) % MH + MH) % MH; const lq = leakq(yt + l, wc); for (let q = 0; q < 2 * VC; q++) { if ((q >> 1) === lq && colr(WX0 + 4 * q + 1, 30 + l) === 0) continue; const x = ((2 * wc + q) % MW + MW) % MW; const w0 = W[y * MW + x]; if (colr(WX0 + 4 * q + 1, 30 + l) !== (w0 === 4 && colr(WX0 + 4 * q + 1, 30 + l) === 0 ? 0 : w0)) b++; } } if (b < bestBad) { bestBad = b; bestC = [yt, wc]; } }
    let outside = 0; for (let y = 0; y < 313; y += 2) for (let x = 0; x < 1024; x += 4) if (!(y >= 30 && y < 158 && x >= WX0 && x < WX0 + 8 * VC) && (px[(y * 1024 + x) * 3] || px[(y * 1024 + x) * 3 + 1] || px[(y * 1024 + x) * 3 + 2])) outside++;
    if (bestBad && process.env.PICDIAG) { const [yt0, wc0] = WH[WH.length - 1]; let bb = [1e9]; for (let dy = -18; dy <= 18; dy += 2) for (let dx = -3; dx <= 3; dx++) { let b = 0; for (let l = 0; l < 128; l++) { const y = ((yt0 + dy + l) % MH + MH) % MH; for (let q = 0; q < 2 * VC; q += 1) { const x = ((2 * (wc0 + dx) + q) % MW + MW) % MW; const w0 = W[y * MW + x]; if (colr(WX0 + 4 * q + 1, 30 + l) !== (w0 === 4 && colr(WX0 + 4 * q + 1, 30 + l) === 0 ? 0 : w0)) b++; } } if (b < bb[0]) bb = [b, dy, dx]; }
      let rowsBad = []; const [ , dy, dx] = bb; for (let r = 0; r < 16; r++) { let b = 0; for (let l = 8 * r; l < 8 * r + 8; l++) { const y = ((yt0 + dy + l) % MH + MH) % MH; for (let q = 0; q < 2 * VC; q++) { const x = ((2 * (wc0 + dx) + q) % MW + MW) % MW; const w0 = W[y * MW + x]; if (colr(WX0 + 4 * q + 1, 30 + l) !== (w0 === 4 && colr(WX0 + 4 * q + 1, 30 + l) === 0 ? 0 : w0)) b++; } } rowsBad.push(b); }
      console.log(`   field ${f}: nearest window: ${bb[1]} lines, ${bb[2]} columns from the latest (${bb[0]} pixels differ); by 8-line band: ${rowsBad.join(' ')}; history ${JSON.stringify(WH)} ox ${ox} oy ${oy}`); }
    if (bestBad && process.env.PICDUMP) { const [yt, wc] = bestC; console.log(`   best candidate ${yt},${wc}; leak column at its lines: ${[...Array(128).keys()].map((l) => leakq(yt + l, wc)).filter((q) => q >= 0).join(',')}`); const o = []; for (let l = 0; l < 128; l++) { const y = ((yt + l) % MH + MH) % MH; for (let q = 0; q < 2 * VC; q++) { const x = ((2 * wc + q) % MW + MW) % MW; const w0 = W[y * MW + x]; const g = colr(WX0 + 4 * q + 1, 30 + l); if (g !== (w0 === 4 && colr(WX0 + 4 * q + 1, 30 + l) === 0 ? 0 : w0)) { const Y = yt + l, r = ((Y - 8 * s16(my) + 4096) % 8192 + 8192) % 8192 - 4096, b = ring[addr(r, wc - wmc + (q >> 1))]; const lg = (q & 1) ? ((b >> 3) & 8) | ((b >> 2) & 4) | ((b >> 1) & 2) | (b & 1) : ((b >> 4) & 8) | ((b >> 3) & 4) | ((b >> 2) & 2) | ((b >> 1) & 1); o.push(`l${l}q${q}:${g}/${w0}/L${lg}`); } } } console.log(`   field ${f} diffs (${o.length}): ${o.slice(0, +process.env.PICDUMP).join(' ')}`); }
    globalThis.PICN = (globalThis.PICN || 0) + 1; if (bestBad || outside) { globalThis.PICBAD = (globalThis.PICBAD || 0) + 1; if ((globalThis.PICSH = (globalThis.PICSH || 0) + 1) <= SHOW) console.log(`field ${f}: picture: ${bestBad} window pixels differ from the map, ${outside} lit samples outside the window`); }
  }
  checked++;
  if (n || g) { bad++; if (shown++ < SHOW) console.log(`field ${f}: ${n} window bytes wrong (columns ${[...cols].sort((p, q) => p - q).join(",")}), ${g} gap bytes non-zero; window ${dc} columns from the view (ox ${ox}, oy ${oy}, shown wy ${swy}), map column ${wmc}, first line ${ytop}`); }
}
if (process.env.PICEVERY) console.log(`picture: ${globalThis.PICN || 0} frames compared, ${globalThis.PICBAD || 0} wrong`);
if (process.env.INV) console.log(`region: ${globalThis.INVBAD || 0} fields wrong`);
console.log(`${checked} fields checked, ${bad} wrong; ${globalThis.NCOM || 0} commits (${((globalThis.NCOM || 0) / Math.max(1, checked)).toFixed(3)} a field); ${globalThis.VS || 0} vertical steps (${((globalThis.VS || 0) / Math.max(1, checked)).toFixed(3)} a field); ${globalThis.CL || 0} fields at a clamp; lag (window - view, columns): ${[...lags.entries()].sort((p, q) => p[0] - q[0]).map(([k, v]) => `${k}:${v}`).join(" ")}; max ${maxlag}; shown wy: ${[...(globalThis.VL||new Map()).entries()].sort((p,q)=>p[0]-q[0]).map(([k,v])=>k+':'+v).join(' ')}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (process.env.TIMING !== '0') { const t = await C.cmd('timing'); const parts = (t.match(/\[lock[^\]]*\]x\d+/g) || []); const tot = parts.reduce((a, p) => a + +p.split('x').pop(), 0); const std = parts.filter((p) => p.includes(process.env.STDT || 'pal 29/712 exit 158/8')).reduce((a, p) => a + +p.split('x').pop(), 0); console.log(`timing (post-boot, from field ${process.env.TIMEFROM || 300}): ${std} of ${tot} fields standard; others: ${parts.filter((p) => !p.includes(process.env.STDT || 'pal 29/712 exit 158/8')).sort((a, b) => +b.split('x').pop() - +a.split('x').pop()).slice(0, 5).join(' ')}`); }
{ const lockr = (await C.cmd('lockr')).split(' '), leak = await C.cmd('leak'); console.log(`lock: the marker read at h ${lockr[1]}-${lockr[2]} of line 0 in ${lockr[3]} fields, ${lockr[4]} not on line 0; line 0's mode written at h ${lockr[5]}-${lockr[6]} of the line before; leak: ${leak}`); }
if (process.env.LEAKWW) { C.send('wwlog'); for (;;) { const l = await C.reply(); if (l.startsWith('@ok')) { console.log(l); break; } if (!/00->00|->00 /.test(l)) console.log(l); } }
if (process.env.COLMAP) console.log('logical>physical:', [...globalThis.CM.entries()].sort().map(([k, v]) => k + ' x' + v).join(', '));
C.close(); process.exit(bad || globalThis.PICBAD ? 1 : 0);
