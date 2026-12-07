// sptb.mjs -- the two banks' check on the emulated Electron (port/sp; SPR=1 node harness/sptb.mjs FIELDS): the
// playfield's checks (pftb.mjs) with the sprites taken off the ring first: every field in which no sprite job is
// part-done, each slot's image (read from the sprite bank, where the bank says it is on the screen) is
// exclusive-ored out of the ring's bytes whose top bit is clear: what is left must be the playfield's.  Also
// each field: whether sprite work was still owed when the window was shown.  The leak byte (&7E07) is let be:
// elkx's "leak" audit is reported, and fails nothing.  env also: MODE (0: the keys: the
// test's own random walk; 1: the driver's bouncing), PACE (fields a loop).
// At the end of every field's pf_frame (the window shown, the tail done): the ring's cells of the window and
// of the invariant region (each column's twenty rows) against the map (map/world.bin), the gap cells against
// zero; every PICEVERY-th field (default 5) the emulator's displayed picture of the field before against the
// map; and the raster timing of every field.
//   env: SEED, KMASK (allowed moves: 1 left, 2 right, 4 up, 8 down), KFIX (hold these keys throughout), SHOW,
//        PICEVERY (0: none), PICTMP (directory for the frame dump)
import { ELK } from "./elk.mjs"; import fs from "fs";
const FIELDS = +(process.argv[2] || 2000), SHOW = +(process.env.SHOW || 5), PICEVERY = +(process.env.PICEVERY ?? 0);
const W = fs.readFileSync("/Users/ebenupton/exile/map/world.bin"), MW = 4096, MH = 8192;
const h = (n) => n.toString(16);
const C = await ELK.create({}); const P = C.P; await C.cmd("fields 60"); const EB = (await C.mem(P.d_bank, 1))[0], SB = (await C.mem(P.d_spb, 1))[0], S = C.S; let hot = null; let skipped = 0, owed = 0, armed = 0, sprbytes = 0, sprn = 0, stale = 0; const imgc = new Map();
let seed = +(process.env.SEED || 12345); const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) >> 8;
const KMASK = +(process.env.KMASK || 15), KFIX = process.env.KFIX;
if (process.env.FPGA) { await C.cmd("realula 0"); await C.cmd(`romput ${EB} ${h(P.ENG_SCHED)} 00`); }   // (the FPGA ULA's lead-in phase, and the engine's schedule for it)
await C.cmd(`bp ${h(P.pf_fr_end)} ${EB}`); await C.cmd("run 5"); await C.cmd("run 5"); await C.cmd("run 5"); await C.cmd("timing"); await C.cmd("lockr"); await C.cmd("leak");   // (from the third frame: the first field's lock is start-up's own, boot_sync's)
const phys = (b) => [(((b >> 7) & 1) << 3 | ((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)) & 7, (((b >> 6) & 1) << 3 | ((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)) & 7];
const okpix = (p, e) => p === e || (e === 4 && p === 0);   // (the map's render shows colour 0 as 4 under water)
const exp = (c, line) => { const y = ((line % MH) + MH) % MH, x = (((2 * c) % MW) + MW) % MW; return [W[y * MW + x], W[y * MW + x + 1]]; };
let tda = 0, tdb = 0; let kleft = 0, kf = 0, bad = 0, shown = 0, picn = 0, picbad = 0, prev = null; const moves = [0, 0, 0, 0, 0]; let both = 0; const hist = []; const t0 = Date.now(); let idle0 = null, idleN = 0;
const pf = `${process.env.PICTMP || "/tmp"}/pftb-pic.ppm`;
for (let f = 0; f < FIELDS; f++) {
  if (--kleft <= 0) { kleft = [1, 3, 8, 20, 40, 90, 200][rnd() % 7]; kf = KFIX !== undefined ? +KFIX : [0, 1, 2, 4, 8, 5, 6, 9, 10, 1, 2, 4, 8][rnd() % 13] & KMASK; await C.cmd(`put ${h(P.d_kforce)} ${kf.toString(16).padStart(2, "0")}`); }
  const r = await C.cmd("run 5"); if (!r.startsWith("@hit")) { console.log(`field ${f}: no frame (${r})`); break; }
  const v = await C.romm(EB, P.pf_x, 4), e = await C.romm(EB, P.ENG_PA0, 2), w = await C.romm(EB, P.pf_last, 3); const x = v[0] | v[1] << 8, y = v[2] | v[3] << 8, last = w[0], done = w[1], pa0 = e[0] | e[1] << 8; const tvc = w[2];   // (pf_last, pf_done, pf_tv)
  if (!done) moves[0]++; if (done & 2) moves[1]++; if (done & 1) moves[2]++; if (done & 8) moves[3]++; if (done & 4) moves[4]++; if ((done & 3) && tvc) both++;
  const tv = tvc === 3 ? 2 : tvc === 4 ? -2 : 0;   // (a vertical step made in the tail: after the window, so the field just shown had the line before it)
  const ring = Buffer.from(await C.snap(0x3000, 0x5000));
  // the sprites: when the driver says all are on the screen where its tables say, and the ring is empty, each is
  // taken off the ring: every byte of its runs whose cell the clip allowed (a cell is all or nothing)
  { const sv = await C.romm(SB, S.sp_bank, S.iq - S.sp_bank), g = (n, k = 0) => sv[S[n] - S.sp_bank + k], g2 = (n) => g(n) | g(n, 1) << 8;
    const set = (await C.mem(P.d_set, 1))[0], ns = ((await C.mem(P.g_nspr + 1, 1))[0] + 1) & 255;
    if (!set || g("q_h") !== g("q_t")) { skipped++; continue; }
    const wx = g2("w_x"), wy = g2("w_y"), wpa = g2("w_pa");
    if (!g("mv_code") && !tvc && (wx !== x || wy !== y || wpa !== pa0)) { console.log(`field ${f}: the sprite bank has the window at ${wx},${wy} (${h(wpa)}), the playfield ${x},${y} (${h(pa0)})`); bad++; }
    const D = P.g_on, dn = P.g_dy + ns - D, dv = await C.mem(D, dn), d = (n, i) => dv[P[n] - D + i];
    if (!hot) hot = { sw: await C.romm(SB, S.sp_sw, 0x7d), sht: await C.romm(SB, S.sp_sht, 0x7d), sl: await C.romm(SB, S.sp_sl, 0xfa), sh: await C.romm(SB, S.sp_sh, 0xfa), ptv: await C.romm(SB, S.sp_ptv, 16), pvv: await C.romm(SB, S.sp_pvv, 16) };
    for (let i = 0; i < ns; i++) { if (!d("g_on", i)) continue; const s = d("g_s", i), pal = d("g_p", i), px = d("g_xl", i) | d("g_xh", i) << 8, py = d("g_yl", i) | d("g_yh", i) << 8, across = d("g_dx", i) >> 7, ud = d("g_dy", i) >> 7, odd = px & 1;
      // the sprite's pixels, from the bank's sheet (alignment 0); its screen bytes this way round at this pixel
      const W = hot.sw[s], hh = hot.sht[s], wb = (W + odd + 1) >> 1, c0 = px >> 1; let pix = imgc.get(s);
      if (!pix) { const nc = (W + 3) >> 2, ad = hot.sl[2 * s] | hot.sh[2 * s] << 8, hd = await C.romm(SB, ad, 2 * nc); let at = ad + 2 * nc; pix = []; for (let r = 0; r < hh; r++) pix.push(new Array(4 * nc).fill(0));
        for (let q = 0; q < nc; q++) { const top = hd[2 * q], len = hd[2 * q + 1]; if ((at & 255) + len > 256) at = (at | 255) + 1; const dt = len ? await C.romm(SB, at, len) : []; for (let r = 0; r < len; r++) { const e = (m) => (m & 1) | (m >> 1 & 2) | (m >> 2 & 4) | (m >> 3 & 8), A = e(dt[r]), Bb = e(dt[r] >> 1); pix[top + r][4 * q] = A >> 2; pix[top + r][4 * q + 1] = A & 3; pix[top + r][4 * q + 2] = Bb >> 2; pix[top + r][4 * q + 3] = Bb & 3; } at += len; } imgc.set(s, pix); }
      const v = hot.pvv[pal & 15] & 0x3f, col = [0, v & 0x55, (v & 0xaa) >> 1, hot.ptv[(pal >> 4) & 15] & 0x55];
      if ((((c0 - wx + 1024) & 2047) - 1024) < -16 || (((c0 - wx + 1024) & 2047) - 1024) >= 64 || (((py - wy + 4096) & 8191) - 4096) < -40 || (((py - wy + 4096) & 8191) - 4096) >= 136) continue;
      sprn++;
      for (let r = 0; r < hh; r++) { const row = pix[ud ? hh - 1 - r : r].slice(0, W), ln = new Array(odd).fill(0).concat(across ? row.reverse() : row, [0, 0]);
        for (let c = 0; c < wb; c++) { const b = (col[ln[2 * c]] << 1) | col[ln[2 * c + 1]]; if (!b) continue; const line = (py + r) & 8191, dc = ((c0 + c - wx + 1024) & 2047) - 1024, dr = (((line >> 3) - (wy >> 3) + 512) & 1023) - 512;
          if (dc < 0 || dc >= 56 || dr < 0 || dr > ((wy + 127) >> 3) - (wy >> 3)) continue;
          const ra = ((wpa - 0x3000 + 8 * dc + 576 * dr + (line & 7)) % 0x5000 + 0x5000) % 0x5000; if (!(ring[ra] & 0x80) !== !!(P.pf_bg8 !== undefined)) { ring[ra] ^= b; sprbytes++; } } } } }
  const at = (dc, dr) => ((pa0 - 0x3000 + 8 * dc + 576 * dr) % 0x5000 + 0x5000) % 0x5000;
  const top = y >> 3, H = y >> 4, k = (y & 15) >> 1; const errs = [];
  for (let dc = 0; dc < 56; dc++) { const c = x + dc, cls = (c >> 3) & 7, rb = cls < k ? 2 * H : 2 * H - 2;
    for (let r2 = rb; r2 < rb + 20; r2++) { const a = at(dc, r2 - top); for (let l = 0; l < 8; l++) { const p = phys(ring[a + l]), q = exp(c, 8 * r2 + l); if (!okpix(p[0], q[0]) || !okpix(p[1], q[1])) errs.push(`${8 * r2 + l >= y && 8 * r2 + l < y + 128 ? "WINDOW" : "region"} col ${dc} row ${r2 - top} line ${l}: ${h(ring[a + l])} want ${q}`); } } }
  const bot = (y + 127) >> 3;
  for (let r2 = top - 1; r2 <= bot; r2++) for (let g = 0; g < 16; g++) { const a = at(56 + g, r2 - top); for (let l = 0; l < 8; l++) if (ring[a + l]) { errs.push(`gap cell ${g} row ${r2 - top}: ${h(ring[a + l])}`); break; } }
  for (const [r2, lo, hi] of [[2 * H + 18, 0, Math.min(k, 4)], [2 * H + 19, 0, Math.max(k - 4, 0)], [2 * H - 1, Math.max(k - 4, 0), 4], [2 * H - 2, k < 4 ? k : 4, 4]]) for (let g = 0; g < 16; g++) { const c = x + 56 + g; if (lo <= ((c >> 2) & 3) && ((c >> 2) & 3) < hi) { const a = at(56 + g, r2 - top); for (let l = 0; l < 8; l++) if (ring[a + l]) { errs.push(`gap cell ${g} row ${r2 - top} (due): ${h(ring[a + l])}`); break; } } }
  if (errs.length) { bad++; if (shown++ < SHOW) console.log(`field ${f} (move ${last}): x ${x} y ${y}: ${errs.length} wrong: ${errs.slice(0, 4).join("; ")}`); }
  if (PICEVERY && f % PICEVERY === 0 && prev) {   // the picture of the field before: the window where it then was
    await C.cmd(`screen ${pf}`); const d = fs.readFileSync(pf), px = d.subarray(d.length - 1024 * 313 * 3);
    const col = (X, Y) => { const i = (Y * 1024 + X) * 3; return (px[i] ? 4 : 0) | (px[i + 1] ? 2 : 0) | (px[i + 2] ? 1 : 0); };   // (the dump's red and blue are swapped)
    let pb = 0, outside = 0;
    for (let l = 0; l < 128; l++) for (let q = 0; q < 112; q++) { const ee = W[((prev.y + l) % MH) * MW + (2 * prev.x + q) % MW]; if (!okpix(col(127 + 4 * q + 1, 30 + l), ee)) pb++; }
    for (let Y = 0; Y < 313; Y += 2) for (let X = 0; X < 1024; X += 4) if (!(Y >= 30 && Y < 158 && X >= 127 && X < 127 + 448) && (px[(Y * 1024 + X) * 3] || px[(Y * 1024 + X) * 3 + 1] || px[(Y * 1024 + X) * 3 + 2])) outside++;
    if (pb && process.env.PICDIAG) { let best = [1e9]; for (let dy = -6; dy <= 6; dy += 2) for (let dx = -2; dx <= 2; dx++) { let b2 = 0; for (let l = 0; l < 128; l += 3) for (let q = 0; q < 112; q += 3) { const ee = W[((prev.y + dy + l) % MH + MH) % MH * MW + ((2 * (prev.x + dx) + q) % MW + MW) % MW]; if (!okpix(col(127 + 4 * q + 1, 30 + l), ee)) b2++; } if (b2 < best[0]) best = [b2, dx, dy]; }
      let lit = 0; for (let l = 0; l < 128; l++) for (let q = 0; q < 112; q++) if (col(127 + 4 * q + 1, 30 + l)) lit++;
      console.log(`   field ${f}: nearest match ${best[1]} columns ${best[2]} lines off (${best[0]} of 1634 sampled differ); lit pixels in the picture ${lit}; now x ${x} y ${y} last ${last} done ${done}; history ${JSON.stringify(hist)}`); }
    picn++; if (pb || outside) { picbad++; if (shown++ < SHOW) console.log(`field ${f}: picture of the field before (x ${prev.x} y ${prev.y}): ${pb} window pixels differ from the map, ${outside} lit samples outside the window`); }
  }
  { const ys = ((y - tv) % MH + MH) % MH, drow = tv > 0 ? ((y & 7) < 2 ? 1 : 0) : tv < 0 ? ((y & 7) >= 6 ? -1 : 0) : 0; prev = { x, y: ys, pa0: 0x3000 + ((pa0 - 0x3000 - 576 * drow) % 0x5000 + 0x5000) % 0x5000 }; }   // (as the next picture shows it: before the tail's vertical step) hist.push([x, y, last, done]); if (hist.length > 4) hist.shift();
  if (f === 100 || f === FIELDS - 1) { const m = await C.mem(P.d_idle, 3); const n = m[0] | m[1] << 8 | m[2] << 16; if (idle0 === null) idle0 = [f, n]; else idleN = ((n - idle0[1]) & 0xffffff) / (f - idle0[0]); }
}
const tim = await C.cmd("timing"), lockr = (await C.cmd("lockr")).split(" "), leak = await C.cmd("leak"); const lk = /shown (\d+) stores (\d+) checked (\d+)/.exec(leak);
{ const m = await C.mem(P.d_loops, 2); console.log(`sptb: fields not checked (sprites being redrawn, or records on the ring) ${skipped}; sprites taken off the ring ${sprn} (${sprbytes} bytes); game loops ${m[0] | m[1] << 8}`); }
console.log(`sptb: ${FIELDS} fields: ${bad} with ring errors; picture: ${picn} compared, ${picbad} wrong; moves none ${moves[0]} right ${moves[1]} left ${moves[2]} down ${moves[3]} up ${moves[4]} (both axes in one field ${both}); foreground count ${idleN.toFixed(1)} a field; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
console.log(`timing: ${tim}`);
console.log(`lock: the marker read at h ${lockr[1]}-${lockr[2]} of line 0 in ${lockr[3]} fields (the lock read 48 on: ${+lockr[1] + 48}-${+lockr[2] + 48} of the fetches' 0-648), ${lockr[4]} not on line 0; line 0's mode written at h ${lockr[5]}-${lockr[6]} of the line before (of 1024)`);
console.log(`leak byte (reported only): of ${lk[3]} mode writes in the window's lines' fetches, ${lk[1]} made with &7E07 non-zero`);
C.close(); process.exit(bad || picbad || +lockr[4] ? 1 : 0);
