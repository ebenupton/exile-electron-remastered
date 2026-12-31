// tkcal.mjs [TRIALS] (TK): the sound tick's fixed-time items (spr/sndk.6502) on elkx.  Before a field's interrupt the channels' tables, the
// volume and the driver's zero page are written at random (every way of the envelopes forced often) and the items are owed to the long
// slot (SQ_N 5: the four channels and the divider; or 1: the divider alone, with levels left from nothing); the field's frame runs.  Checked:
//  - every unit of the long slot, whatever it is (an item, a job, a particles' unit), as long as any other (lspan sl_0 -> sl_r), by way;
//  - the long slot its length (espan: 6,821);
//  - the tables, snd_act, snd_rnd, snd_s1, snd_s2 and snd_wx after it as a model of the old tick (game/sndg.6502 snd_tick_g) leaves them.
// LS_A, LS_B: other labels for the span (a section of an item: for finding the pads); MARKS: other marks.  Exit 0: all so.
import { boot, h, Rn } from "./plib.mjs";
const N = +(process.argv[2] || 200); const C = await boot(), S = C.S, P = C.P; await C.cmd("fields 300");
const L = (n) => { const v = P[n] ?? S[n]; if (v === undefined) throw new Error("no label " + n); return v; };
const A = L(process.env.LS_A || "sl_0"), B = L(process.env.LS_B || "sl_r"), WHOLE = !process.env.LS_A && !process.env.LS_B;
const MARK = (process.env.MARKS || "ka_i ka_f ka_a ka_n ka_s ka_r kb_i kb_f kb_a kb_n kb_s kb_r kc_un kc_idle kd_ts kd_nz").split(" ");
await C.espan([]); await C.cmd(`lspan ${h(A)} ${h(B)} ${MARK.map((m) => h(L(m))).join(" ")}`);
const names = (bits) => MARK.filter((m, i) => bits >> i & 1).join(",") || "-";
const ipc = (await import("fs")).readFileSync(new URL("../../common/ipc.6502", import.meta.url), "utf8"); const SQ_N = parseInt(/^SQ_N\s*=\s*&(\w+)/m.exec(ipc)[1], 16);
const T = { dur: P.sound_duration, idx: P.sound_channel_table_indexes, cnt: P.sound_channel_counters, c4: P.sound_data_11c4, dlow: P.sound_duration_low, d4: P.sound_data_11d4, dist: P.sound_channel_distances };
const BIG = [...await C.mem(P.sound_data_big_lookup_table, 208)]; const THR = 0x60, NB = 0x40, NTHR = 0x10;
const Z = { act: 0xF9, rnd: 0xE3, s2: 0xE7, s1: 0xF1, wx: 0xF2, last: 0xF7, sync: 0xE1, nm: 0xE9, nl: 0xED };
const NM = [...await C.mem(Z.nm, 4)], NL = [...await C.mem(Z.nl, 4)];
// ---- the model: the old tick from st_t (no clock, no snd_q), on s; scan: whether the channels are scanned (the old tick: snd_act not 0)
function tick(s, scan) {
  let bx = 0xFF, bv = THR - 1, any = false;
  const half = (X) => { if (s.dlow[X] === 0) return 0; let Y = s.idx[X], a;
    if (s.cnt[X] === 0) { if (s.c4[X] === 0) { s.dlow[X] = (s.dlow[X] - 1) & 255; if (s.dlow[X] === 0) return 0; }
      Y = (Y + 1) & 255; a = BIG[Y];
      if (a & 0x80) { s.c4[X] = (s.c4[X] - 1) & 255; if (s.c4[X] & 0x80) { a &= 0x7F; s.c4[X] = a; Y = (Y + 1) & 255; s.d4[X] = Y; } Y = s.d4[X]; a = BIG[Y]; }
      s.cnt[X] = a; Y = (Y + 1) & 255; s.idx[X] = Y; }
    s.dur[X] = (s.dur[X] + BIG[Y]) & 255; s.cnt[X] = (s.cnt[X] - 1) & 255; return 1; };
  if (scan) for (let X = 3; X >= 0; X--) { if (s.dlow[X] === 0 && s.dur[X] < 2) continue; any = true; let c = half(X), lv = true;
    if (!c) { if (s.dur[X] < 2) lv = false; else s.dur[X] = s.dur[X] - 2; }
    c = lv ? half(X + 4) : 0;
    let a = s.dur[X] - s.dist[X] - (1 - c); if (a < 0) a = 0; a &= s.vol;
    if (X === 0) { if (a < NTHR) continue; a += NB; if (a > 255) a = 255; }
    if (a > bv) { bv = a; bx = X; } }
  const step = () => { let r = s.rnd << 1; if (r & 0x100) r ^= 0x1D; s.rnd = r & 255; return s.rnd; };
  step(); s.s2 = 0; if (scan && !any) s.act = 0;
  let Y = 0;
  if (bx !== 0xFF) { let a = s.dur[bx + 4] ^ 0xFF, y = 4, used = 4; const t1 = [0x00, 0x40, 0x84, 0xB6], t2 = [0xE0, 0x10, 0x4A, 0x80];
    do { y--; } while (a < t1[y]); a = (a - t2[y]) & 255; let n = (used << 8 | a) << y;
    if (bx !== 0) { Y = ((n >> 2) + 255 + (n >> 1 & 1)) & 255; }   // (TK2: a tone leaves snd_s2 0: no second write)
    else { const X = n & 3; s.s2 = step() & NM[X] | NL[X]; Y = step() & NM[X] | NL[X]; } }
  s.s1 = Y; s.wx = ((Y ^ s.last) !== 0 || (s.sync & 1)) ? 1 : 0;
}
// ---- a state at random: every way of an envelope half is forced often
const pick = (a) => a[Rn(a.length)];
function gen() { const s = { dur: [], idx: [], cnt: [], c4: [], dlow: [], d4: [], dist: [], vol: pick([0xFF, 0xFF, 0xFF, 0, Rn(256)]), act: pick([1, 5, 8]), rnd: 1 + Rn(255), last: Rn(256), sync: Rn(2) };
  const rest = Rn(6) === 0;
  for (let k = 0; k < 8; k++) { s.dur[k] = pick([0, 1, 2, 3, Rn(256), Rn(256), 0xF0, 0x60]); s.idx[k] = Rn(206); s.cnt[k] = pick([0, 0, 1, Rn(256)]); s.c4[k] = pick([0, 0, 1, 2, Rn(128), 0x80 + Rn(128)]);
    s.dlow[k] = pick([0, 1, 1, 2, Rn(16)]); s.d4[k] = Rn(206); if (rest && Rn(3)) { s.dlow[k] = 0; if (k < 4) s.dur[k] = Rn(2); } }
  for (let k = 0; k < 4; k++) s.dist[k] = pick([0, 0, 16 * Rn(16), Rn(256)]);
  return s; }
const put = async (s) => { for (const k of ["dur", "idx", "cnt", "c4", "dlow", "d4", "dist"]) await C.memw(T[k], s[k]); await C.memw(P.volume, [s.vol]);
  await C.memw(Z.act, [s.act]); await C.memw(Z.rnd, [s.rnd]); await C.memw(Z.last, [s.last]); await C.memw(Z.sync, [s.sync]); };
const get = async () => { const s = {}; for (const k of ["dur", "idx", "cnt", "c4", "dlow", "d4", "dist"]) s[k] = [...await C.mem(T[k], k === "dist" ? 4 : 8)];
  for (const k of ["act", "rnd", "s1", "s2", "wx"]) s[k] = (await C.mem(Z[k], 1))[0]; return s; };
const lens = {}; let bad = 0, wrong = 0, sbad = 0, n = 0; const U = {};
for (let t = 0; t < N; t++) {
  await C.cmd(`bp ${h(P.lw_de)} 99`); const r = await C.cmd("run 50"); if (!r.startsWith("@hit")) throw new Error("no interrupt: " + r);
  const s = gen(), k = t % 5 === 4 ? 1 : 5; await put(s); await C.memw(SQ_N, [k]);
  const want = JSON.parse(JSON.stringify(s)); tick(want, k === 5);
  const before = await C.lspanlog(); await C.slot(); const after = await C.lspanlog(); const got = await get(); const left = (await C.mem(SQ_N, 1))[0];
  for (const q in after) { const d = after[q] - (before[q] || 0); if (!d) continue; const [bits, len] = q.split(":"); const nm = names(parseInt(bits, 16)); (lens[nm] ??= {})[len] = (lens[nm][len] || 0) + d; U[len] = (U[len] || 0) + d; }
  const e = []; for (const q of ["dur", "idx", "cnt", "c4", "dlow", "d4"]) if (got[q].join() !== want[q].join()) e.push(`${q} ${got[q].map(h).join(" ")} want ${want[q].map(h).join(" ")}`);
  for (const q of ["act", "rnd", "s1", "s2", "wx"]) if (got[q] !== want[q]) e.push(`${q} ${h(got[q])} want ${h(want[q])}`);
  if (left !== 0) e.push(`SQ_N left ${left}`);
  n++; if (e.length) { if (wrong++ < 6) console.log(`trial ${t} (items ${k}): ${e.join("; ")}\n   from ${JSON.stringify(s)}`); }
  const sl = await C.espanlog(); for (const q in sl) { const [sp, , len] = q.split(":"); if (+sp === 0 && +len !== 6821) { if (sbad++ < 5) console.log(`trial ${t}: the long slot ${len} cycles`); } } await C.espan([]);
}
for (const [k, o] of Object.entries(lens).sort()) console.log(`${k.padEnd(44)} ${Object.entries(o).map(([l, c]) => `${l} x${c}`).join(", ")}`);
const ul = Object.keys(U).map(Number).sort((a, b) => a - b), one = ul.length === 1 || (ul.length === 2 && ul[1] - ul[0] === 1 && U[ul[0]] === n); if (WHOLE && !one) bad = 1;   // (the first unit of a slot is a cycle less from sl_0: its first main-memory read falls on the clock)
console.log(`tkcal: ${n} fields; ${WHOLE ? `units ${Object.entries(U).map(([l, c]) => `${l} x${c}`).join(", ")}${one ? "" : " NOT of one length"}; the long slot not 6821: ${sbad}; ` : ""}state not as the model after ${wrong}`);
C.kill(); process.exit(bad || wrong || (WHOLE && sbad) ? 1 : 0);
