// pftb.mjs -- the playfield bank's check on the emulated Electron (port/pf; PF=1 node harness/pftb.mjs FIELDS).
// At the end of every field's pf_frame (the window shown, the tail done): the ring's cells of the window and
// of the invariant region (each column's twenty rows) against the map (map/world.bin), the gap cells against
// zero; every PICEVERY-th field (default 5) the emulator's displayed picture of the field before against the
// map; and the raster timing of every field.
//   env: SEED, KMASK (allowed moves: 1 left, 2 right, 4 up, 8 down), KFIX (hold these keys throughout), SHOW,
//        PICEVERY (0: none), PICTMP (directory for the frame dump)
import { ELK } from "./elk.mjs"; import fs from "fs";
const FIELDS = +(process.argv[2] || 2000), SHOW = +(process.env.SHOW || 5), PICEVERY = +(process.env.PICEVERY ?? 5);
const W = fs.readFileSync("/Users/ebenupton/exile/map/world.bin"), MW = 4096, MH = 8192;
const h = (n) => n.toString(16);
const C = await ELK.create({}); const P = C.P; await C.cmd("fields 60"); const EB = (await C.mem(P.d_bank, 1))[0];
let seed = +(process.env.SEED || 12345); const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) >> 8;
const KMASK = +(process.env.KMASK || 15), KFIX = process.env.KFIX;
if (process.env.FPGA) { await C.cmd("realula 0"); await C.cmd(`romput ${EB} ${h(P.ENG_SCHED)} 00`); }   // (the FPGA ULA's lead-in phase, and the engine's schedule for it)
await C.cmd(`bp ${h(P.pf_fr_end)} ${EB}`); await C.cmd("run 5"); await C.cmd("timing");
const phys = (b) => [(((b >> 7) & 1) << 3 | ((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)) & 7, (((b >> 6) & 1) << 3 | ((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)) & 7];
const okpix = (p, e) => p === e || (e === 4 && p === 0);   // (the map's render shows colour 0 as 4 under water)
const exp = (c, line) => { const y = ((line % MH) + MH) % MH, x = (((2 * c) % MW) + MW) % MW; return [W[y * MW + x], W[y * MW + x + 1]]; };
let kleft = 0, kf = 0, bad = 0, shown = 0, picn = 0, picbad = 0, prev = null; const moves = [0, 0, 0, 0, 0]; let both = 0; const hist = []; const t0 = Date.now(); let idle0 = null, idleN = 0;
const pf = `${process.env.PICTMP || "/tmp"}/pftb-pic.ppm`;
for (let f = 0; f < FIELDS; f++) {
  if (--kleft <= 0) { kleft = [1, 3, 8, 20, 40, 90, 200][rnd() % 7]; kf = KFIX !== undefined ? +KFIX : [0, 1, 2, 4, 8, 5, 6, 9, 10, 1, 2, 4, 8][rnd() % 13] & KMASK; await C.cmd(`put ${h(P.d_kforce)} ${kf.toString(16).padStart(2, "0")}`); }
  const r = await C.cmd("run 5"); if (!r.startsWith("@hit")) { console.log(`field ${f}: no frame (${r})`); break; }
  const v = await C.romm(EB, P.pf_x, 9), e = await C.romm(EB, P.ENG_PA0, 2); const x = v[0] | v[1] << 8, y = v[2] | v[3] << 8, last = v[6], done = v[7], pa0 = e[0] | e[1] << 8;
  if (!done) moves[0]++; if (done & 2) moves[1]++; if (done & 1) moves[2]++; if (done & 8) moves[3]++; if (done & 4) moves[4]++; if ((done & 3) && v[8]) both++;
  const tv = v[8] === 3 ? 2 : v[8] === 4 ? -2 : 0;   // (a vertical step made in the tail: after the window, so the field just shown had the line before it)
  const ring = await C.snap(0x3000, 0x5000); const at = (dc, dr) => ((pa0 - 0x3000 + 8 * dc + 576 * dr) % 0x5000 + 0x5000) % 0x5000;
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
    for (let l = 0; l < 128; l++) for (let q = 0; q < 112; q++) { const ee = W[((prev.y + l) % MH) * MW + (2 * prev.x + q) % MW]; if (!okpix(col(119 + 4 * q + 1, 30 + l), ee)) pb++; }
    for (let Y = 0; Y < 313; Y += 2) for (let X = 0; X < 1024; X += 4) if (!(Y >= 30 && Y < 158 && X >= 119 && X < 119 + 448) && (px[(Y * 1024 + X) * 3] || px[(Y * 1024 + X) * 3 + 1] || px[(Y * 1024 + X) * 3 + 2])) outside++;
    if (pb && process.env.PICDIAG) { let best = [1e9]; for (let dy = -6; dy <= 6; dy += 2) for (let dx = -2; dx <= 2; dx++) { let b2 = 0; for (let l = 0; l < 128; l += 3) for (let q = 0; q < 112; q += 3) { const ee = W[((prev.y + dy + l) % MH + MH) % MH * MW + ((2 * (prev.x + dx) + q) % MW + MW) % MW]; if (!okpix(col(119 + 4 * q + 1, 30 + l), ee)) b2++; } if (b2 < best[0]) best = [b2, dx, dy]; }
      let lit = 0; for (let l = 0; l < 128; l++) for (let q = 0; q < 112; q++) if (col(119 + 4 * q + 1, 30 + l)) lit++;
      console.log(`   field ${f}: nearest match ${best[1]} columns ${best[2]} lines off (${best[0]} of 1634 sampled differ); lit pixels in the picture ${lit}; now x ${x} y ${y} last ${last} done ${done}; history ${JSON.stringify(hist)}`); }
    picn++; if (pb || outside) { picbad++; if (shown++ < SHOW) console.log(`field ${f}: picture of the field before (x ${prev.x} y ${prev.y}): ${pb} window pixels differ from the map, ${outside} lit samples outside the window`); }
  }
  prev = { x, y: ((y - tv) % MH + MH) % MH }; hist.push([x, y, last, done]); if (hist.length > 4) hist.shift();
  if (f === 100 || f === FIELDS - 1) { const m = await C.mem(P.d_idle, 3); const n = m[0] | m[1] << 8 | m[2] << 16; if (idle0 === null) idle0 = [f, n]; else idleN = ((n - idle0[1]) & 0xffffff) / (f - idle0[0]); }
}
const tim = await C.cmd("timing");
console.log(`pftb: ${FIELDS} fields: ${bad} with ring errors; picture: ${picn} compared, ${picbad} wrong; moves none ${moves[0]} right ${moves[1]} left ${moves[2]} down ${moves[3]} up ${moves[4]} (both axes in one field ${both}); foreground count ${idleN.toFixed(1)} a field; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
console.log(`timing: ${tim}`);
C.close(); process.exit(bad || picbad ? 1 : 0);
