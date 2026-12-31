// pslot_t.mjs [TRIALS]: the slots above the window, which are the particles' (hot/part.6502): every way through a
// unit forced in turn (pcases.mjs) in the slot of one unit (ss_7: slot 7 of a field whose window has moved, the strip
// build inside it), and every pair of ways in the slots of two (ss_6, ss_8, and ss_7s: slot 7 of a field whose window has
// not moved), with particles, requests and random numbers made at random each time; each slot's length, from the
// engine's JSR to its return (elkx espan: section 32, the slots' gates) in 2 MHz cycles, must be what the engine's frame
// wants whatever was done in it: 1,171, 1,273 (874 and the strip build's 399) and 1,235 (gate/h/slotlen.json).  Slot 7's
// kind is forced: the engine's JSR's operand written (the gate with the build, or without: both are right in any field).  (The slot below the window, and every slot over a long run of the game:
// gate/h/elkrun.mjs with ESPAN.)  Exit 0: so.
import { boot, h, SLOTLEN } from "./plib.mjs"; import { gen, WAYS, PAIRS } from "./pcases.mjs";
const N = +(process.argv[2] || 10); const C = await boot(), S = C.S; await C.cmd("fields 300");
const MARK = ["kt_none", "kt_new", "kt_step", "kt_dead", "kt_xout", "kt_yout", "kt_o1", "kt_o2", "kt_make", "st_hit", "km_full", "st_bg", "lw_kbd"];
const NICE = { kt_none: "nothing due", kt_new: "a pass begun", kt_step: "a step", kt_dead: "a particle died", kt_xout: "left across", kt_yout: "left up or down", kt_o1: "a request's first half", kt_o2: "its second half", kt_make: "a particle made", st_hit: "met background", km_full: "the table full", st_bg: "on background", lw_kbd: "the keyboard" };
await C.espan(MARK.map((m) => m === "lw_kbd" ? C.P.lw_kbd : S[m]));
const WANT = { 6: SLOTLEN[6], 7: SLOTLEN[7], "7s": SLOTLEN[7], 8: SLOTLEN[8] }, seen = { 6: {}, 7: {}, "7s": {}, 8: {} }; let bad = 0, n = 0;
const kind = (s) => C.cmd(`romput 6 ${h(C.EN.ENG_PFHB_J + 1)} ${h((s ? C.GATE7S : C.GATE7) & 255)}`);
for (const slot of [7, "7s", 6, 8]) for (const name of slot === 7 ? WAYS : PAIRS) for (let t = 0; t < N; t++) {
  await C.slot(parseInt(slot)); const w = await C.win(); if (parseInt(slot) === 7) await kind(slot === "7s");
  const L = (await C.mem(0x2f72, 1))[0], before = await C.espanlog();
  await C.force(gen(name, C, w, L)); await C.slot();
  const after = await C.espanlog();
  for (const k in after) { const d = after[k] - (before[k] || 0); if (!d) continue; const [sp, bits, len] = k.split(":"), b = parseInt(bits, 16); if (+sp !== parseInt(slot) - 5) continue;   // (the field's other slots: as the game left them)
    const sl = slot, ways = MARK.filter((m, i) => b >> i & 1).map((m) => NICE[m]).join(" + "); n += d;
    (seen[sl][ways] ??= {})[len] = (seen[sl][ways][len] || 0) + d; if (+len !== WANT[sl]) { if (bad++ < 10) console.log(`slot ${sl}, forced ${name}: ${len} cycles (${ways}), should be ${WANT[sl]}`); } }
}
// ---- slot 7's other way: the keyboard (docs/minimal-port-plan.md section 14): with the game's request there (KB_REQ), low's lw_kbd copies the
// fourteen columns it last read to KB_PREV and reads the matrix into KB_BUF in place of the slot's unit.  Forced with any bytes in the
// columns and any keys of the matrix held: the slot must be as long as by its unit, and leave KB_PREV = the columns as they were, KB_BUF = the matrix
// (each key's bit in its column's low four), KB_REQ = 0; and (section 24, hot/part.6502 kp_kbd) KB_SO, KB_PK, KB_PKH as gate/h/keys.mjs's
// kbsum, kbpack work them out from the columns read, KB_PKH from the KB_PK (random) before.  (A build that has no KB_PREV: the length alone.)
let kn = 0, kbad = 0;
{ const ipc = (await import("fs")).readFileSync(new URL("../../common/ipc.6502", import.meta.url), "utf8"), eq = (nm) => { const m = new RegExp(`^${nm}\\s*=\\s*&([0-9A-Fa-f]+)`, "m").exec(ipc); return m ? parseInt(m[1], 16) : null; };
  const KB_BUF = eq("KB_BUF"), KB_REQ = eq("KB_REQ"), KB_PREV = eq("KB_PREV"), Rn = (q) => Math.random() * q | 0;
  const KB_SO = eq("KB_SO"), KB_PK = eq("KB_PK"), KB_PKH = eq("KB_PKH"), { kbsum, kbpack } = await import("./keys.mjs");   // (section 24: the slot's summary and packed keys, hot/part.6502 kp_kbd)
  const S7 = { pk: 0, so: 0, pkh: 0 }; const MOVC = [3, 4, 11, 12].flatMap((c) => [1, 2, 4, 8].map((b) => c * 16 + b));
  for (let t = 0; t < 6 * N; t++) { await C.slot(7); await kind(t & 1); const before = await C.espanlog();
    const old = Buffer.from([...Array(14)].map(() => Rn(256))), keys = [...Array(Rn(5))].map(() => KB_SO !== null && Rn(2) ? MOVC[Rn(16)] : Rn(14) * 16 + (1 << Rn(4)));   // (section 24: half the keys from the movement columns 3, 4, 11, 12, whose bits kp_kbd packs or sorts)
    const oldpk = Rn(256); if (KB_SO !== null) { await C.memw(KB_PK, [oldpk]); await C.memw(KB_SO, [Rn(256)]); await C.memw(KB_PKH, [Rn(256)]); }
    await C.memw(KB_BUF, [...old]); for (const k of keys) await C.cmd(`key ${h(k)} 1`); await C.memw(KB_REQ, [1]);
    await C.slot(); const after = await C.espanlog(); const buf = await C.mem(KB_BUF, 14), prev = KB_PREV === null ? null : await C.mem(KB_PREV, 14), req = (await C.mem(KB_REQ, 1))[0];
    for (const k of keys) await C.cmd(`key ${h(k)} 0`);
    const want = Buffer.alloc(14); for (const k of keys) want[k >> 4] |= k & 15; const e = [];
    for (const k in after) { const d = after[k] - (before[k] || 0); if (!d) continue; const [sp, bits, len] = k.split(":"), b = parseInt(bits, 16); if (+sp !== 2) continue; kn += d; if (+len !== WANT[7] || !(b >> MARK.indexOf("lw_kbd") & 1) || (!(t & 1) && b !== 1 << MARK.indexOf("lw_kbd"))) e.push(`${len} cycles (marks ${bits})`); }
    if (KB_SO !== null) { const so = (await C.mem(KB_SO, 1))[0], pk = (await C.mem(KB_PK, 1))[0], pkh = (await C.mem(KB_PKH, 1))[0], wpk = kbpack(buf);
      if (so !== kbsum(buf)) e.push(`KB_SO ${h(so)}, want ${h(kbsum(buf))}`); else S7.so++;
      if (pk !== wpk) e.push(`KB_PK ${h(pk)}, want ${h(wpk)}`); else S7.pk++;
      if (pkh !== (wpk & oldpk)) e.push(`KB_PKH ${h(pkh)}, want ${h(wpk & oldpk)} (KB_PK was ${h(oldpk)})`); else S7.pkh++; }
    if (req) e.push("KB_REQ not cleared"); if (buf.some((v, c) => (v & 15) !== want[c])) e.push(`KB_BUF ${buf.toString("hex")}, the matrix ${want.toString("hex")}`); if (prev && !prev.equals(old)) e.push(`KB_PREV ${prev.toString("hex")}, the columns were ${old.toString("hex")}`);
    if (e.length) { kbad++; bad++; if (kbad < 6) console.log(`slot 7, the keyboard's way: ${e.join("; ")}`); } }
  console.log(`slot 7 by the keyboard (lw_kbd: the columns copied to KB_PREV, the matrix read${KB_SO !== null ? "; kp_kbd: KB_SO, KB_PK, KB_PKH" : ""}): ${kn} slots, each to be ${WANT[7]} cycles with KB_PREV, KB_BUF and KB_REQ${KB_SO !== null ? `, KB_SO (right ${S7.so}), KB_PK (${S7.pk}) and KB_PKH (${S7.pkh})` : ""} as they should be: ${kbad} wrong`); n += kn; }
for (const sl of [6, 7, "7s", 8]) { console.log(`slot ${sl} (${sl === 7 ? "one unit and the strip build" : "two units"}; ${WANT[sl]} cycles):`); for (const [ways, o] of Object.entries(seen[sl]).sort()) console.log(`   ${ways.padEnd(72)} ${Object.entries(o).map(([l, c]) => `${l} x${c}`).join(", ")}`); }
console.log(`pslot_t: ${n} slots timed: ${bad} not of their length`); C.kill(); process.exit(bad ? 1 : 0);
