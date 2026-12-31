// jcal.mjs [TRIALS] (rq): the long slot's queue of images (hot/part.6502 rq_go, sj_go, the ledger) on elkx.  Before a field's interrupt the queue (jq_*) is written with random images (1-9 columns, 1-32 lines, any
// first line of a cell, upright or up-down, anywhere in the window's cell rows, round the ring's end, over pages' ends), as many as fill the slot's room or fewer, with 0, 1 or 5 of the sound tick's items
// (SQ_N) and the particles' state forced to a way of theirs (pcases.mjs); then the field runs.  Checked: the slot's length (espan) 6,821 whatever was in it, slots 6 to 8's theirs; every byte of the ring's
// rows it drew as the model says (exclusive-or the image's, kept if bit 7 of the result is set, else as it was); the queue empty (jq_n 0, jq_rd on by the images), SQ_N 0.
// (hot/rqtest.py, on a bus-exact model, has every shape, every number of quanta left and both ends' times.)  Exit 0: all so.
import { boot, h, Rn } from "./plib.mjs"; import { gen, WAYS } from "./pcases.mjs"; import fs from "fs";
const N = +(process.argv[2] || 300); const C = await boot(), S = C.S, P = C.P; await C.cmd("fields 300");
const RQ0 = +/^RQ0 = (\d+)/m.exec(fs.readFileSync(new URL("../../hot/costs.6502", import.meta.url), "utf8"))[1], PGQ = 6, JQN = 8, SQ_N = 0x2F03, ring = (a) => (a - 0x3000 + 5 * 0x5000) % 0x5000 + 0x3000;
await C.espan([S.rq_go, S.eu_pg, S.sr_b, S.sq_in, S.kt_step].filter((x) => x !== undefined)); const lens = {}; let bad = 0, wrong = 0, skipped = 0, checked = 0, qbad = 0, images = 0, pe = 0, most = 0, slots = 0; const lo = S.sp_data & 0xFF00, hi = S.sp_dend;
for (let t = 0; t < N; t++) {
  const w = await C.win(), L = (await C.mem(0x2f72, 1))[0];
  await C.cmd(`bp ${h(P.lw_de)} 99`); { const r = await C.cmd("run 50"); if (!r.startsWith("@hit")) throw new Error("no interrupt: " + r); }
  if (t % 3) await C.force(gen(WAYS[Rn(WAYS.length)], C, w, L));
  const sq = [0, 0, 1, 5][Rn(4)]; let g = RQ0 - 28 * sq; const ents = [], K = 1 + Rn(12);
  for (let k = 0; k < K && ents.length < JQN; k++) for (let y = 0; y < 30; y++) {
    const n = 1 + Rn(9), cnt = 1 + Rn(32), ph = Rn(8), ud = Rn(2), H = cnt + [0, 0, 1, 5][Rn(4)], rows = (ph + cnt + 7) >> 3; if (n * H > 256 || rows > 4) continue;
    const cell = ring(w.pa + 576 * Rn(17 - rows) + 8 * Rn(57 - n)) & ~7; let x = 0; for (let r = 0; r < rows; r++) x += ((cell + 576 * r) & 255) + 8 * n > 256; const q = n * (cnt + rows) + 9 * rows + 9; if (q > 255 || q + PGQ * x > g) continue;
    const page = lo + 256 * Rn(((hi - lo) >> 8)), off = Rn(257 - n * H), r0 = Rn(H - cnt + 1); if ((ud && off + r0 + (ph + cnt <= 8 ? cnt : ((ph + cnt - 1) & 7) + 1) < 8) || page + off < S.sp_data || page + off + n * H > hi) continue;
    g -= q + PGQ * x; pe += x; ents.push({ n, cnt, ph, ud, H, cell, page, off, r0, q }); break; }
  const r0 = Rn(JQN), cur = {}; for (const k of ["jq_sl", "jq_sh", "jq_il", "jq_ih", "jq_h", "jq_w", "jq_l", "jq_q"]) cur[k] = [...await C.sp(S[k], JQN)];
  ents.forEach((e, k) => { const i = (r0 + k) % JQN; cur.jq_sl[i] = e.cell & 255 | e.ph; cur.jq_sh[i] = e.cell >> 8; cur.jq_il[i] = e.off + e.r0 + (e.ud ? e.cnt - 8 : 0); cur.jq_ih[i] = e.page >> 8; cur.jq_h[i] = e.H; cur.jq_w[i] = 8 * e.n; cur.jq_l[i] = e.cnt - 1 | (e.ud ? 0 : 0x80); cur.jq_q[i] = e.q; });
  for (const k in cur) await C.spw(S[k], cur[k]); await C.spw(S.jq_rd, [r0]); await C.spw(S.jq_n, [ents.length]); await C.memw(SQ_N, [sq]); images += ents.length; most = Math.max(most, ents.length);
  const bank = await C.sp(lo, hi - lo), scr = [...await C.mem(0x3000, 0x5000)], touched = new Set();
  for (const e of ents) for (let c = 0; c < e.n; c++) for (let y = 0; y < e.cnt; y++) { const l = e.ph + y, a = ring(e.cell + 576 * (l >> 3) + 8 * c) + (l & 7) - 0x3000, v = scr[a] ^ bank[e.page + e.off + c * e.H + e.r0 + (e.ud ? e.cnt - 1 - y : y) - lo]; touched.add(a); if (v & 0x80) scr[a] = v; }
  const kb = await C.pa(S.kp_c, 256), px = new Set(); for (let k = 0; k < 32; k++) px.add((kb[8 * k] | kb[8 * k + 1] << 8) - 0x3000); const b4 = await C.espanlog(); await C.cmd(`bp ${h(S.ss_6)} 5`); await C.cmd("run 50");   // (slot 6's start: the long slot is done, no particle of the slots above has moved)
  const now = await C.mem(0x3000, 0x5000), kp = await C.pa(S.kp_c, 256); for (let k = 0; k < 32; k++) px.add((kp[8 * k] | kp[8 * k + 1] << 8) - 0x3000);
  for (const a of touched) { if (px.has(a)) { skipped++; continue; } checked++; if (now[a] !== scr[a] && !(t % 3)) { if (wrong++ < 8) console.log(`trial ${t}: &${h(a + 0x3000)} = &${h(now[a])}, model &${h(scr[a])}`); } }
  const q = await C.sp(S.jq_n, 2), sn = (await C.mem(SQ_N, 1))[0]; if (q[0] !== 0 || q[1] !== (r0 + ents.length) % JQN || sn) { if (qbad++ < 5) console.log(`trial ${t}: jq_n ${q[0]} jq_rd ${q[1]} SQ_N ${sn}`); }
  await C.slot(); const af = await C.espanlog();
  for (const k in af) { const d = af[k] - (b4[k] || 0); if (!d) continue; const [sp, , len] = k.split(":"), want = [6821, 1171, 1273, 1235][+sp]; const key = `span ${sp}${+sp ? "" : ents.length ? " images" : " none"}`; (lens[key] ??= {})[len] = (lens[key][len] || 0) + d; slots += d; if (+len !== want) { if (bad++ < 5) console.log(`trial ${t}: span ${sp}: ${len} cycles, ${ents.length} images, ${sq} items`); } }
}
for (const [k, o] of Object.entries(lens).sort()) console.log(`${k.padEnd(20)} ${Object.entries(o).map(([l, n]) => `${l} x${n}`).join(", ")}`);
console.log(`jcal: ${images} images (${most} at the most in a slot, ${pe} pages' ends inside rows) in ${N} fields; ${slots} slots, ${bad} not of their length; ${checked} screen bytes, ${wrong} not the model's (${skipped} more hold a particle's pixel, before or after: not compared); the queue wrong after ${qbad}`); C.kill(); process.exit(bad || wrong || qbad ? 1 : 0);
