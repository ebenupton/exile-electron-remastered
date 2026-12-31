// kbtest.mjs: the keyboard test of the minimal port's Electron build (the gate cannot see the keyboard: its harness
// writes keys_pressed itself).  The game is started as gate/h/elkrun.mjs starts it and left to run; nothing is
// written to keys_pressed but zeros, at each entry to process_keys, so that the game's key functions act on no key and
// each scan (scan_keys, at the end of process_keys: kb_back in the bank, from the columns low's lw_kbd read in the interrupt's slot 7) shifts into a clean history
// byte; keys_pressed is read at the scan's end.
// Then, with elkx's `key` (a key of the Electron's matrix held down: gate/h/mkelkx.sh), each test holds some keys,
// lets three loops pass, and reads keys_pressed's 39 bytes: exactly the game keys those Electron keys stand for must
// be &80 (down at the last scan), every other byte 0; after letting go, all 0.
// The map is written here from the game's key list (keys_to_check's order, src/elk.6502's comment), not taken from
// the game's tables: Copy f0-f9 f9 G Space I Left Right Up Down K O @ Ctrl Tab Y U T R . M , S V Q W P P L Shift,
// with f0-f9 on 0-9, @ on ;, Tab on FUNC.  Two Electron keys stand for two game keys each: 9 and P.
// Tests: no key; each of the 37 keys alone; keys the game does not use; pairs and triples, among them keys that
// share a matrix column.   env: BUILD (default build/min/e), ELKX (default build/min/elkx), VERBOSE.  Exit 0: right.
import { EK, GAME, bycolumn, KB_BUF, KB_PREV, KB_SO, KB_PK, KB_PKH, kbsum, kbpack } from "./keys.mjs";
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16);
const PFB = 6, SPB = 5, GMB = 4;
const ep = spawn(process.env.ELKX || new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"] });
const kill = () => { try { ep.kill("SIGKILL"); } catch (e) { } }; process.on("exit", kill);
const waiters = [], lines = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
await cmd("boot 2.5");
await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
{ const f = `${R}/kbtest-${process.pid}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB, 7]));
  await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
  await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`); }
if ((await cmd("key d1 0")).startsWith("@err") ) { console.log("kbtest: this elkx has no `key` command (rebuild it: gate/h/mkelkx.sh)"); process.exit(2); }
if (bycolumn(P)) {
  // ---- a build whose keys' history is by column (docs/minimal-port-plan.md section 14): there is no keys_pressed.  What the game takes
  // as down is what its process_keys calls a key's function for: each key's own call (pk_d0 ... pk_d37: elkx hits counts them, a loop at a
  // time); Shift, which has no function, is its bit of its column (KB_BUF + 13, bit 3), as the game's own tests of it read it.  Whether a
  // key is taken as newly pressed or held is the same bit of KB_PREV (the fire key: its own history byte, kb_fire), read at pk_srv, where
  // process_keys has settled the two (the slot's copy, or its own).  A test: the keys held from one process_keys; then four loops: exactly
  // the game keys those Electron keys stand for must be down in the third and fourth; each must be NEWLY pressed in the first loop it is
  // down in and held in the next; let go, within three loops nothing is down.  The loops from the press to the first loop that sees it are
  // counted (the latency).  The game's key functions are not run.
  // (and the carry each call is given, the game's "held", is kept: pk_down is PHP : PLA : STA function_table,X : RTS -- the table is not
  // read with pk_down replaced -- and checked against KB_PREV's bit, the fire key's against kb_fire: section 24)
  const FT = P.function_table; await cmd(`romput ${GMB} ${h(P.pk_down)} 08689d${h(FT & 255).padStart(2, "0")}${h(FT >> 8)}60`); let cn = 0, cbad = 0;   // (no key's function is run: pk_down returns at once -- the test before kept them from running by zeroing keys_pressed --: a pause or a stop would end the test)
  // (plan section 85: a build whose every-key way is a loop, pk_call its one call, has pk_d labels only on the few-keys way: there every call is
  // counted in pk_down itself, which also adds one to function_table_h's byte for the key -- the table is not read with pk_down replaced --
  // zeroed after each loop's count is read)
  const ROLL = P.pk_call !== undefined || !!process.env.KBROLL, FTH = P.function_table_h; if (ROLL) await cmd(`romput ${GMB} ${h(P.pk_down)} 08689d${h(FT & 255).padStart(2, "0")}${h(FT >> 8)}fe${h(FTH & 255).padStart(2, "0")}${h(FTH >> 8)}60`);
  const zc = async () => { if (ROLL) await cmd(`romput ${GMB} ${h(FTH)} ${"00".repeat(38)}`); };
  const KD = ROLL ? [] : [...Array(38).keys()].map((k) => P[`pk_d${k}`]); if (KD.some((a) => a === undefined)) { console.log("kbtest: this build has no pk_d labels"); process.exit(2); }
  const col = (k) => EK[GAME[k]] >> 4, bit = (k) => EK[GAME[k]] & 15;
  const run = async (a) => { await cmd(`bp ${h(a)} ${GMB}`); const r = await cmd("run 3000"); if (!r.startsWith("@hit")) { console.log(`kbtest: the game did not reach &${h(a)} (${r})`); process.exit(2); } };
  // (section 24: the eight keys of the few-keys way have a second call, pk_aK, on the every-key way: a key's calls are the two summed)
  const KA = [...Array(38).keys()].map((k) => ROLL ? undefined : P[`pk_a${k}`]), KAL = KA.map((a, k) => a === undefined ? -1 : k).filter((k) => k >= 0);
  const hitsOn = () => cmd(`hits ${[...KD, ...KAL.map((k) => KA[k]), P.pk_srv - 6].map((a) => h(a + GMB * 65536)).join(" ")}`);   // (last: pk_srv - 6, the fallback's own copy of KB_PK, LDA KB_PK : STA KB_PKH -- in a build before section 24, pk_age's DEX or near: only counted)
  let nfb = 0;
  const PK = KB_SO !== null && P.pk_dn8 !== undefined; let pkn = 0, pkbad = 0;   // (section 24: KB_SO, KB_PK, KB_PKH at pk_srv as the columns there say)
  // one loop, from pk_srv to pk_srv: what was read there (the columns now, before; the fire key's history) and the keys whose functions were called
  const snapshot = async () => { const o = { buf: await hex(`snap ${h(KB_BUF)} e`), prev: await hex(`snap ${h(KB_PREV)} e`), fire: (await hex(`snapr ${h(P.kb_fire)} 1`))[0] };
    if (PK) { const so = (await hex(`snap ${h(KB_SO)} 1`))[0], pk = (await hex(`snap ${h(KB_PK)} 1`))[0], pkh = (await hex(`snap ${h(KB_PKH)} 1`))[0]; pkn++;
      if (so !== kbsum(o.buf) || pk !== kbpack(o.buf) || pkh !== (kbpack(o.buf) & kbpack(o.prev))) { if (pkbad++ < 5) console.log(`kbtest: at pk_srv KB_SO ${h(so)} KB_PK ${h(pk)} KB_PKH ${h(pkh)}; the columns say ${h(kbsum(o.buf))} ${h(kbpack(o.buf))} ${h(kbpack(o.buf) & kbpack(o.prev))}`); } }
    return o; };
  // (a loop's calls are counted from one return of process_keys to the next (PKRET: after the game's JSR process_keys), not from pk_srv:
  // elkx stops at a breakpoint only at the end of its 32-cycle slice, and since section 24 the first key's call (and on the no-key way
  // pk_exit itself) is nearer pk_srv than that; the columns are still read at pk_srv, where the press is made, as before)
  const img = fs.readFileSync(`${B}/GAME.rom`); let PKRET = -1;
  for (let a = 0; a + 2 < img.length; a++) if (img[a] === 0x20 && img[a + 1] === (P.process_keys & 255) && img[a + 2] === P.process_keys >> 8) { if (PKRET >= 0) { console.log("kbtest: two calls of process_keys"); process.exit(2); } PKRET = 0x8000 + a + 3; }
  await run(PKRET); await hitsOn(); await zc(); await run(P.pk_srv); let cur = await snapshot();
  const loopk = async (force) => { const st = cur; await run(PKRET); const r0 = (await cmd("hitlog")).slice(2).trim().split(" ").map((q) => +q.split(":")[1]), r = ROLL ? [...await hex(`romm ${GMB} ${h(FTH)} 26`)] : r0.slice(0, 38); const o0 = ROLL ? 0 : 38; KAL.forEach((k, i) => { r[k] += r0[o0 + i]; }); nfb += r0[o0 + KAL.length] ? 1 : 0; const fr = await hex(`romm ${GMB} ${h(FT)} 26`);
    for (let k = 0; k < 38; k++) if (r[k]) { cn++; const want = k === 13 ? (st.fire & 0xc0) === 0xc0 : !!(st.prev[col(k)] & bit(k)); if (!!(fr[k] & 1) !== want) { if (cbad++ < 5) console.log(`kbtest: key ${k} (${GAME[k]}) called with C = ${fr[k] & 1}, held is ${+want}`); } }
    await hitsOn(); await zc(); if (force) { await cmd(`put ${h(0x2f6b)} 01`); await run(P.process_keys); } await run(P.pk_srv); cur = await snapshot();   // (force: the next loop finds KB_REQ (common/ipc.6502) still set, as after a loop shorter than a field, and ages the columns itself)
    return { ...st, down: r.map((n, k) => n ? k : -1).filter((k) => k >= 0), calls: r }; };
  for (let k = 0; k < 40; k++) await loopk();
  let bad = 0, n = 0; const lat = {};
  const names = (ks) => ks.map((k) => `${k}:${GAME[k]}`).join(" ") || "nothing";
  const test = async (keys, force) => {
    for (const k of keys) await cmd(`key ${h(EK[k])} 1`);
    const L = []; for (let q = 0; q < 5; q++) L.push(await loopk(force));   // (L[0] is the loop that was under way at the press: its tests were over)
    for (const k of keys) await cmd(`key ${h(EK[k])} 0`);
    const U = []; for (let q = 0; q < 4; q++) U.push(await loopk(force));
    const want = GAME.map((g, k) => keys.includes(g) && k < 38 ? k : -1).filter((k) => k >= 0), shift = keys.includes("SHIFT"); n++; const errs = [];
    for (const q of [3, 4]) { if (L[q].down.join() !== want.join()) errs.push(`held, loop ${q}: down ${names(L[q].down)}, want ${names(want)}`); if (!!(L[q].buf[13] & 8) !== shift) errs.push(`held, loop ${q}: Shift's bit ${L[q].buf[13] & 8 ? "set" : "clear"}`); }
    if (L.some((l) => l.calls.some((c) => c > 1))) errs.push("a key's function called twice in a loop");
    for (const k of want) { const f = L.findIndex((l) => l.down.includes(k)); if (f < 0) continue; lat[f] = (lat[f] || 0) + 1; if (process.env.KBDEBUG && f === 0) console.log(`   key ${k} seen in L[0]: ${keys.join("+")}`);
      const isnew = (l) => k === 13 ? (l.fire & 0xc0) === 0x80 : !(l.prev[col(k)] & bit(k)), held = (l) => k === 13 ? (l.fire & 0xc0) === 0xc0 : !!(l.prev[col(k)] & bit(k));
      if (!force && !isnew(L[f])) errs.push(`key ${k} (${GAME[k]}): not newly pressed in the first loop it was down in (loop ${f})`);
      for (let q = f + 1; q < 5; q++) { if (!L[q].down.includes(k)) errs.push(`key ${k}: not down in loop ${q}`); else if (!held(L[q])) errs.push(`key ${k} (${GAME[k]}): newly pressed again in loop ${q}`); } }
    if (U[2].down.length || U[3].down.length || U[3].buf.some((v, c) => v & 15)) errs.push(`let go: still down ${names(U[3].down)}, columns ${U[3].buf.toString("hex")}`);
    if ((errs.length || process.env.KBDEBUG2 === keys.join("+")) && process.env.KBDEBUG) for (const l of [...L, ...U]) console.log(`   calls ${l.calls.map((c, k) => c ? `${k}:${c}` : '').filter((q) => q).join(' ')} buf ${l.buf.toString('hex')} prev ${l.prev.toString('hex')}`);
    if (errs.length) { bad++; console.log(`kbtest: ${keys.join("+") || "no key"}: ${errs.slice(0, 4).join("; ")}`); } else if (process.env.VERBOSE) console.log(`${keys.join("+") || "no key"}: ${names(L[4].down)}${shift ? " Shift" : ""}`);
  };
  await test([]);
  for (const k of [...new Set(GAME)]) await test([k]);
  for (const k of ["A", "RETURN", "ESCAPE", "DELETE", "Z", "X", "MINUS", "COLON", "SLASH", "N", "H", "J", "B", "F", "C", "D", "E"]) await test([k]);   // (not the game's)
  for (const ks of [["0", "P"], ["P", "SEMICOLON"], ["0", "P", "SEMICOLON"], ["SHIFT", "CONTROL"], ["SHIFT", "CONTROL", "FUNC"], ["SPACE", "COPY", "RIGHT"], ["9", "L", "O", "FULLSTOP"], ["LEFT", "DOWN"], ["LEFT", "RIGHT"], ["UP", "SPACE"],
    ["Q", "W"], ["COMMA", "FULLSTOP", "M"], ["1", "Q", "A"], ["K", "I", "8", "COMMA"], ["G", "T", "5"], ["S", "V", "R"], ["Y", "U", "7"]]) await test(ks);
  // the fallback (section 24): every loop finds the request still there and ages the columns itself, so a key is held at once (C = 1,
  // KB_PKH = KB_PK); the carry and KB_SO/KB_PK/KB_PKH checks above apply as ever, the newly-pressed one does not
  for (const ks of [["L"], ["P"], ["W", "Q"], ["S", "SEMICOLON", "O"], ["L", "SPACE"], ["9", "L", "O", "FULLSTOP"], ["K"]]) await test(ks, true);
  await test([]);
  console.log(`kbtest: loops whose process_keys aged the columns itself (no slot 7 since the last): ${nfb}`);
  console.log(`kbtest: the carry (held) of each call against the columns before: ${cn} calls, ${cbad} wrong`); bad += cbad ? 1 : 0;
  if (PK) { console.log(`kbtest: KB_SO, KB_PK, KB_PKH at pk_srv against the columns there: ${pkn} loops, ${pkbad} wrong`); bad += pkbad ? 1 : 0; }
  console.log(`kbtest: ${n} tests (no key, ${new Set(GAME).size} keys alone, 17 keys the game does not use, 17 pairs and triples, and 7 with every loop aging the columns itself), ${bad} wrong: ${bad ? "FAIL" : "PASS"}; a key was first seen down in the loop after the one it was pressed in + ${JSON.stringify(lat)} (loops later: how many keys)`);
  kill(); process.exit(bad ? 1 : 0);
}
// the scan's end: the PLP : RTS that closes kb_back (found in the image after its label)
const img = fs.readFileSync(`${B}/GAME.rom`); let SCANEND = -1;
for (let a = P.kb_back - 0x8000; a < P.kb_back - 0x8000 + 0x100; a++) if (img[a] === 0x28 && img[a + 1] === 0x60) { SCANEND = 0x8000 + a + 1; break; }
if (SCANEND < 0) { console.log("kbtest: kb_back's PLP : RTS not found"); process.exit(2); }
const ZERO = "00".repeat(39);
// one game loop: on from process_keys (where the zeros queued are written: elkx writes an rput at the breakpoint) to
// the scan's end, where keys_pressed is read; then to the next process_keys
const run = async (a) => { await cmd(`bp ${h(a)} ${GMB}`); const r = await cmd("run 3000"); if (!r.startsWith("@hit")) { console.log(`kbtest: the game did not reach &${h(a)} (${r})`); process.exit(2); } };
const loopk = async () => { await run(SCANEND); const k = await hex(`snapr ${h(P.keys_pressed)} 27`); await cmd(`rput ${GMB} ${h(P.keys_pressed)} ${ZERO}`); await run(P.process_keys); return k; };
await run(P.process_keys);
for (let k = 0; k < 40; k++) await loopk();   // (the start: the typed CALL's keys are long gone)
let bad = 0, n = 0; const lat = {};
const show = (b) => [...b].map((v, i) => v ? `${i}:${GAME[i]}=${v.toString(16)}` : "").filter(Boolean).join(" ") || "nothing";
const test = async (keys) => {
  for (const k of keys) await cmd(`key ${h(EK[k])} 1`);
  const d0 = await loopk(), d1 = await loopk(), down = await loopk();   // (the matrix is read once a loop, in the interrupt's slot 7 after the loop's top: a scan may use the read before: three loops)
  if (keys.length) { const f = [d0, d1, down].findIndex((d) => d.some((v) => v)); lat[f] = (lat[f] || 0) + 1; }   // (the scan, counted from the loop of the press, that first has the key: the game acts on it at the next process_keys)
  for (const k of keys) await cmd(`key ${h(EK[k])} 0`);
  await loopk(); await loopk(); const up = await loopk();
  const want = Buffer.from(GAME.map((g) => keys.includes(g) ? 0x80 : 0)); n++;
  const ok = down.equals(want) && up.every((v) => v === 0);
  if (!ok) { bad++; console.log(`kbtest: ${keys.join("+") || "no key"}: held, keys_pressed shows ${show(down)}, want ${show(want)}; let go, ${show(up)}`); }
  else if (process.env.VERBOSE) console.log(`${keys.join("+") || "no key"}: ${show(down)}`);
};
await test([]);
for (const k of [...new Set(GAME)]) await test([k]);
for (const k of ["A", "RETURN", "ESCAPE", "DELETE", "Z", "X", "MINUS", "COLON", "SLASH", "N", "H", "J", "B", "F", "C", "D", "E"]) await test([k]);   // (not the game's)
for (const ks of [["0", "P"], ["P", "SEMICOLON"], ["0", "P", "SEMICOLON"], ["SHIFT", "CONTROL"], ["SHIFT", "CONTROL", "FUNC"], ["SPACE", "COPY", "RIGHT"], ["9", "L", "O", "FULLSTOP"], ["LEFT", "DOWN"], ["LEFT", "RIGHT"], ["UP", "SPACE"],
  ["Q", "W"], ["COMMA", "FULLSTOP", "M"], ["1", "Q", "A"], ["K", "I", "8", "COMMA"], ["G", "T", "5"], ["S", "V", "R"], ["Y", "U", "7"]]) await test(ks);
await test([]);
console.log(`kbtest: ${n} tests (no key, ${new Set(GAME).size} keys alone, 17 keys the game does not use, 17 pairs and triples, and 7 with every loop aging the columns itself), ${bad} wrong: ${bad ? "FAIL" : "PASS"}; the scan that first had a held key, counted from the loop of the press (the game acts on it a loop later): ${JSON.stringify(lat)} (tests)`);
kill(); process.exit(bad ? 1 : 0);
