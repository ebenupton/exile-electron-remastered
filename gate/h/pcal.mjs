// pcal.mjs [TRIALS]: the particles' timing, measured on the emulated Electron for hot/costs.6502:
//  - every way through a unit (kp_unit (pa: kj_first, the test and AUX's paging with it: UNIT 506) to its return in the slot of one unit, ss_7r: elkx lspan), forced in turn (pcases.mjs):
//    its length in 2 MHz cycles as built, and the pad (KP_*) that would make every way as long as the longest;
//  - then, the game left to run, each slot's whole length from the engine's JSR to its return (elkx espan; section 32: the
//    slots' gates), against what the engine's frame wants (gate/h/slotlen.json): 1,171, 874, 1,235; below the window 6,821
//    when the playfield has not stepped, and after a step what the playfield's own time leaves (least 6,815 after a column
//    step, 6,817 after a vertical one: its 1 MHz accesses fall as they fall, up to 6 and 8 cycles more).
// WRITE=1: hot/costs.6502 rewritten with the pads found (then: sh hot/build.sh, and again until nothing changes).
import fs from "fs"; import { boot, h, ROOT, SLOTLEN } from "./plib.mjs"; import { gen, WAYS } from "./pcases.mjs";
const N = +(process.argv[2] || 12); const C = await boot(), S = C.S;
const cf = `${ROOT}/hot/costs.6502`; let costs = fs.readFileSync(cf, "utf8"); const K = Object.fromEntries([...costs.matchAll(/^(KP_\w+)\s*=\s*(\d+)/gm)].map((m) => [m[1], +m[2]]));
const MARK = ["kt_none", "kt_new", "kt_step", "kt_dead", "kt_xout", "kt_yout", "kt_o1", "kt_o2", "kt_make", "st_hit", "km_full", "st_bg"];
const PAD = { kt_none: "KP_NONE", kt_new: "KP_NEW", kt_step: "KP_STEP", kt_dead: "KP_DEAD", kt_xout: "KP_XOUT", kt_yout: "KP_YOUT", kt_o1: "KP_O1", kt_o2: "KP_O2", kt_make: "KP_MAKE" };
await cmd0(); async function cmd0() { await C.cmd("fields 300"); }
await C.cmd(`lspan ${h(S.pa_lo !== undefined ? S.kj_first : S.kp_unit)} ${h(S.ss_7r)} ${MARK.map((m) => h(S[m])).join(" ")}`);
const seen = {};   // way (by its marks) -> { length: count }
const names = (bits) => MARK.filter((m, i) => bits >> i & 1).join(",");
for (const way of WAYS) for (let t = 0; t < N; t++) {
  await C.slot(7); await C.cmd(`romput 6 ${h(C.EN.ENG_PFHB_J + 1)} ${h(C.GATE7 & 255)}`); const w = await C.win();   // (slot 7 of the kind with one unit: ss_7, the strip build in it)
  const L = (await C.mem(0x2f72, 1))[0]; const before = await C.lspanlog();
  await C.force(gen(way, C, w, L)); await C.slot();
  const after = await C.lspanlog(); for (const k in after) { const d = after[k] - (before[k] || 0); if (!d) continue; const [bits, len] = k.split(":"); const nm = names(parseInt(bits, 16)); (seen[nm] ??= {})[len] = (seen[nm][len] || 0) + d; (seen[nm].ways ??= new Set()).add(way); }
}
let bad = 0; const base = {};   // pad name -> the way's length with no pad
for (const [nm, o] of Object.entries(seen)) { const lens = Object.keys(o).filter((k) => k !== "ways"); const pad = PAD[nm.split(",").find((m) => PAD[m])];
  console.log(`${nm.padEnd(28)} ${lens.map((l) => `${l} x${o[l]}`).join(", ")}   (${[...o.ways].join(", ")}; pad ${pad} = ${K[pad]})`);
  if (lens.length !== 1) bad++; for (const l of lens) base[pad] = Math.max(base[pad] ?? 0, +l - K[pad]); }
const all = new Set(Object.values(seen).flatMap((o) => Object.keys(o).filter((k) => k !== "ways")));
console.log(all.size === 1 && !bad ? `every way through a unit: ${[...all][0]} cycles (from kp_unit to its return)` : `the ways are NOT of one length: ${[...all].join(", ")}`);
// the pads that would make them so: the longest way's length with no pad (no pad is one cycle)
let U = Math.max(...Object.values(base)); U += U & 1; while (Object.values(base).some((b) => U - b === 1)) U += 2; if (process.env.UNIT) { if (+process.env.UNIT < U || Object.values(base).some((b) => +process.env.UNIT - b === 1)) console.log(`UNIT ${process.env.UNIT} cannot be made: longest way ${U}`); else U = +process.env.UNIT; }
const want = {};   // (UNIT: the unit's length to keep, section 23)
 for (const [p, b] of Object.entries(base)) want[p] = U - b;
if (all.size !== 1 || bad || process.env.UNIT) console.log(`pads for a unit of ${U}: ${Object.entries(want).map(([p, v]) => `${p} = ${v}`).join(", ")}`);
// the slots, the game running
const JOBS = ["pf_jcol_r", "pf_jcol_l", "pf_jdn", "pf_jup", "pf_jidle"];
await C.espan([...JOBS.map((m) => C.F[m]), C.P.lw_kbd, S.ss_7s]); await C.cmd("bp ffff 99"); await C.cmd(`run ${+(process.env.FIELDS || 1500)}`);
const sl = await C.espanlog(), by = {}; for (const k in sl) { const [sp, bits, len] = k.split(":"); const b = parseInt(bits, 16), nm = sp !== "0" ? `s${+sp + 5}${b & 64 ? "s" : ""}${b & 32 ? "k" : ""}` : b & 3 ? "col" : b & 12 ? "vert" : b & 16 ? "idlef" : "idle"; (by[nm] ??= {})[len] = (by[nm][len] || 0) + sl[k]; }
const WANT = { s6: ["slot 6", SLOTLEN[6], "KP_S6"], s7: ["slot 7", SLOTLEN[7], "KP_S7"], s7k: ["slot 7, the keyboard", SLOTLEN[7], "KP_S7KE"], s7s: ["slot 7, the window still", SLOTLEN[7], "KP_S7S"], s7sk: ["... the keyboard and a unit", SLOTLEN[7], "KP_S7K"], s8: ["slot 8", SLOTLEN[8], "KP_S8"], idle: ["the long slot", SLOTLEN.idle, "KP_LP"], idlef: ["... the strip's cells worked out", SLOTLEN.idle, "KP_LQ"] }; let sbad = 0;
for (const [k, [nm, len, pad]] of Object.entries(WANT)) { const o = by[k] || {}, ls = Object.keys(o).filter((l) => !(k.startsWith("s") && +l === len && false)); 
  const un = k.startsWith("s") ? ls.filter((l) => o[l] > 8 || +l !== len) : ls;   // (a start's first fields run the slots unlinked: the playfield's own burns, the same lengths)
  console.log(`${nm.padEnd(34)} ${ls.map((l) => `${l} x${o[l]}`).join(", ") || "not seen"}   (to be ${len}; ${pad} = ${K[pad]})`);
  if (!ls.length) continue; if (ls.length !== 1 || +ls[0] !== len) { sbad++; if (ls.length === 1) want[pad] = K[pad] + (k === "idlef" ? +ls[0] - len : len - +ls[0]); } }
for (const [k, nm] of [["col", "after a column step"], ["vert", "after a vertical step"]]) { const o = by[k] || {}, ls = Object.keys(o).map(Number).sort((a, b) => a - b);
  if (!ls.length) { console.log(`${nm.padEnd(34)} not seen (the window does not move in this run: ESPAN with gate/h/elkrun.mjs shows them)   (KP_MV = ${K.KP_MV})`); continue; }
  const ok = ls[0] === SLOTLEN[k] && ls[ls.length - 1] <= SLOTLEN[k] + 8; console.log(`${nm.padEnd(34)} ${ls.map((l) => `${l} x${o[l]}`).join(", ")}   (to be ${SLOTLEN[k]} at the least; KP_MV = ${K.KP_MV})${ok ? "" : "  NOT SO"}`); if (!ok) { sbad++; if (k === "col") want.KP_MV = K.KP_MV + SLOTLEN[k] - ls[0]; } }
if (process.env.WRITE === "1" && Object.keys(want).length) { for (const [p, v] of Object.entries(want)) { if (v < 0) { console.log(`${p} would be ${v}: left`); continue; } costs = costs.replace(new RegExp(`^${p}\\s*=\\s*\\d+`, "m"), `${p} = ${v}`); } fs.writeFileSync(cf, costs); console.log("hot/costs.6502 rewritten"); }
C.kill(); process.exit(bad || sbad || all.size !== 1 ? 1 : 0);
