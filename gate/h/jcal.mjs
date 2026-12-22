// jcal.mjs [TRIALS] (fj, plan section 72): the long slot's line-loop jobs (hot/part.6502 kj_first, kj_go) on elkx.  Before a field's interrupt,
// the queue (jq_*) is written with random entries (cells anywhere in the ring, any first line, 1-4 columns, upright or up-down, images anywhere in
// the bank, all of one line count per trial: m = trial mod 8), then the field runs.  (fpl, plan section 75) Sheet entries too (ks_go: one
// column, upright, a random colour table of the sixteen as the bank holds them, a random pair shift LSR/NOP/ASL, the column in a page;
// SHEET=0: none, SHEET=2: only sheet entries); cells in the window's 16 cell rows (WIN=0: anywhere in the ring, where the field's own
// strip and step may rewrite a cell: a few bytes off the model a run, on section 74's build as well); their model: the two pixels' colour from sp_ct, then as a hot row; jq_c 0 after.  Checked: every unit of the long slot as long as a particle unit
// with the test (lspan kj_first -> its return: UNIT, 506), every slot its length (espan; up to 16 columns: slots 6-8 take the rest), by way (job / entry not done / no job); the screen bytes as the model says (each row: the byte
// exclusive-or the image's, kept if bit 7 of the result is set, else as it was); the queue emptied (jq_n 0, jq_rd on by the entries).
// In a tree: PROOT=tree BUILD=tree/build/min/e SPSYM=... PFSYM=... PFENG=... node gate/h/jcal.mjs N (JUD=0: no up-down entries).  Exit 0: all so.
import { boot, h, Rn } from "./plib.mjs";
const N = +(process.argv[2] || 40); const C = await boot(), S = C.S, P = C.P; await C.cmd("fields 300");
const RET = S.sl_1 + 3, JQN = 16, UNIT = +(process.env.UNIT || 506) + (S.sl_it !== undefined ? 9 : 0), MAXC0 = +(process.env.MAXC || 16); let MAXC = MAXC0;   // (TK: the span from sl_1, the long slot's own JSR kj_first (9 cycles more): a unit that is one of the sound tick's items does not pass kj_first, and a span begun in slot 8 would end here)
const SQ_N = S.sl_it === undefined ? null : parseInt(/^SQ_N\s*=\s*&(\w+)/m.exec((await import("fs")).readFileSync(new URL("../../common/ipc.6502", import.meta.url), "utf8"))[1], 16);
await C.espan([]);
const MARK = ["kj_go", "kj_more", ...(process.env.SHEET === "0" ? [] : ["ks_go"]), "kt_none", "kt_new", "kt_step", "kt_make", "kt_dead", "kt_xout", "kt_yout", "kt_o1", "kt_o2"];
await C.cmd(`lspan ${h(S.sl_it !== undefined ? S.sl_1 : S.kj_first)} ${h(RET)} ${MARK.map((m) => h(S[m])).join(" ")}`);
const names = (bits) => MARK.filter((m, i) => bits >> i & 1).join(",") || "?";
const lens = {}; let bad = 0, wrong = 0, checked = 0, qbad = 0, sbad = 0;
const lo = S.sp_data, hi = S.sp_dend; const XT = [...await C.sp(S.sp_xt, 16)];
if (process.env.SHEET !== "0") await C.spw(S.sp_ct, Array.from({ length: 256 }, () => Rn(256)));   // (the colour tables random: every byte's way tried)
for (let t = 0; t < N; t++) {
  await C.cmd(`bp ${h(P.lw_de)} 99`); { const r = await C.cmd("run 50"); if (!r.startsWith("@hit")) throw new Error("no interrupt: " + r); }
  if (SQ_N !== null) MAXC = MAXC0 - (await C.mem(SQ_N, 1))[0];   // (TK: the tail left the tick to this long slot's units only with that much of their room free, hot/dx.6502 xr_xk: the test may queue the rest)
  const m = t % 8; const K = 1 + Rn(4); const wp = await C.sp(S.w_pa, 2); const WP = process.env.WIN === "0" ? null : wp[0] | wp[1] << 8; const ents = []; let cols = 0; const used = new Set();
  for (let k = 0; k < K; k++) {
    const n = 1 + Rn(Math.min(4, MAXC - cols)); if (cols + n > MAXC) break; cols += n;
    let sa; for (;;) { const cell = WP === null ? 0x3000 + 8 * Rn((0x8000 - 0x3000) / 8) : wrap(WP + 576 * Rn(16), Rn(56)); const l = Rn(8 - m); sa = cell | l; let ok = true; for (let c = 0; c < n; c++) { const a = wrap(sa, c); if (used.has(a >> 3)) ok = false; } if (ok) break; }
    for (let c = 0; c < n; c++) used.add(wrap(sa, c) >> 3);
    const hgt = 1 + Rn(24); let ia; for (;;) { ia = lo + Rn(hi - lo - 200); let ok = true; for (let c = 0; c < n; c++) { const b = ia + c * hgt; if ((b >> 8) !== ((b + m) >> 8)) ok = false; } if (ok) break; }
    const SH = process.env.SHEET ?? "1"; const sheet = SH === "2" || (SH === "1" && Rn(2) === 1);
    if (sheet) { if (n > 1) { for (let c = 1; c < n; c++) used.delete(wrap(sa, c) >> 3); cols -= n - 1; }
      let ja; for (;;) { ja = lo + Rn(hi - lo - 200); if ((ja >> 8) === ((ja + m) >> 8)) break; }
      ents.push({ sa, ia: ja, n: 1, m, hgt: 0, ud: 0, sheet: 1, ct: XT[Rn(16)], op: [0x4A, 0xEA, 0x0A][Rn(3)] }); continue; }
    ents.push({ sa, ia, n, m, hgt, ud: process.env.JUD === "0" ? 0 : Rn(2) });
  }
  // to the field's interrupt (low2's lw_de), the queue written there
  const r0 = Rn(JQN); const arr = { jq_sl: [], jq_sh: [], jq_il: [], jq_ih: [], jq_m: [], jq_h: [], jq_c: [] };
  const cur = {}; for (const k in arr) cur[k] = [...await C.sp(S[k], JQN)];
  ents.forEach((e, k) => { const i = (r0 + k) % JQN; cur.jq_sl[i] = e.sa & 255; cur.jq_sh[i] = e.sa >> 8; cur.jq_il[i] = e.ia & 255; cur.jq_ih[i] = e.ia >> 8; cur.jq_m[i] = e.m | (e.ud ? 0x80 : 0) | (e.sheet ? 0x40 : 0); cur.jq_h[i] = e.sheet ? e.ct : e.hgt; cur.jq_c[i] = e.sheet ? e.op : e.n; });
  for (const k in arr) await C.spw(S[k], cur[k]);
  await C.spw(S.jq_rd, [r0]); await C.spw(S.jq_n, [ents.length]);
  // the model, from the screen and the bank as they are now
  const expect = []; const bank = await C.sp(lo, hi - lo); const CT = S.sp_ct === undefined ? null : await C.sp(S.sp_ct, 256);   // (o5: no colour tables in the sprite bank, nor sheet entries)
  for (const e of ents) for (let c = 0; c < e.n; c++) { const a = wrap(e.sa, c); const b = await C.mem(a, e.m + 1);
    for (let y = 0; y <= e.m; y++) { const x = e.ud ? e.m - y : y; let i = bank[e.ia + c * e.hgt + x - lo];
      if (e.sheet) { const v = e.op === 0x4A ? i >> 1 : e.op === 0x0A ? (i << 1) & 255 : i; i = CT[(v & 0x66) | e.ct]; }
      const s = b[y]; const rr = s ^ i; expect.push([a + y, (rr & 0x80) ? rr : s]); } }
  const before = await C.lspanlog(); await C.slot(); const after = await C.lspanlog();
  for (const k in after) { const d = after[k] - (before[k] || 0); if (!d) continue; const [bits, len] = k.split(":"); const nm = names(parseInt(bits, 16)); const key = nm.startsWith("kj_go") ? `${nm} m=${m}` : nm;
    (lens[key] ??= {})[len] = (lens[key][len] || 0) + d; if (+len !== UNIT) bad += d; }
  const sl = await C.espanlog(); for (const k in sl) { const [sp, , len] = k.split(":"); const want = [6821, 1171, 1273, 1235, null][+sp]; if (want && +len !== want) { if (sbad++ < 5) console.log(`trial ${t}: span ${sp} ${len} cycles`); } } await C.espan([]);
  for (const [a, v] of expect) { const b = (await C.mem(a, 1))[0]; checked++; if (b !== v) { if (wrong++ < 8) console.log(`trial ${t}: &${h(a)} = &${h(b)}, model &${h(v)}`); } }
  const jc = await C.sp(S.jq_c, JQN); ents.forEach((e, k) => { if (e.sheet && jc[(r0 + k) % JQN] !== 0) { if (qbad++ < 5) console.log(`trial ${t}: a sheet entry's jq_c not 0`); } });
  const q = await C.sp(S.jq_n, 2); if (q[0] !== 0 || q[1] !== (r0 + ents.length) % JQN) { if (qbad++ < 5) console.log(`trial ${t}: jq_n ${q[0]} jq_rd ${q[1]} (want 0, ${(r0 + ents.length) % JQN})`); }
}
function wrap(sa, c) { let a = sa + 8 * c; if (a >= 0x8000) a -= 0x5000; return a; }
for (const [k, o] of Object.entries(lens).sort()) console.log(`${k.padEnd(30)} ${Object.entries(o).map(([l, n]) => `${l} x${n}`).join(", ")}`);
console.log(`units not ${UNIT}: ${bad}; slots not of their length: ${sbad}; screen bytes ${checked} checked, ${wrong} not as the model; queue wrong after ${qbad} trials`);
C.kill(); process.exit(bad || wrong || qbad || sbad ? 1 : 0);
