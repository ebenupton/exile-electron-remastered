// prof.mjs [LOOPS] : the grind's profile run of the minimal port's Electron build (the same start and the same
// keys as min/h/elkrun.mjs, no picture check).  From the trace's first process_keys on, elkx's per-(slot, PC)
// profile (pcprof: time and executions of every instruction) and its call-context times (pmark: the interrupt,
// and each entry of the playfield and sprite banks) are taken for LOOPS game loops (default 20000).
//   env: BUILD (the build's directory: default build/min/grind/port/build/min/e, the provenance build's),
//        OUT (default build/min/grind): OUT/pcprof.bin, OUT/ctx.json {loops, fields, ctx: {path: [2 MHz cycles, entries]}}
// At the end the state (zero page &00-&DF but the gate's exceptions, and the state block) is compared with the
// oracle's trace once, so that a profile of a run that has left the trace is not taken for a good one.
import { keycmds, keysetup } from "../h/keys.mjs";
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile/port4", R = `${ROOT}/build/min`, OUT = process.env.OUT || `${R}/grind`, B = process.env.BUILD || `${OUT}/port/build/min/e`;
const LOOPS = +(process.argv[2] || 20000);
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16);
const PFB = 6, SPB = 5, GMB = 4; const SPV = symf(process.env.SPSYM || `${ROOT}/build/sp/symbols.txt`);   // (the sprite bank's: "sprite" is the thunk TH_SPDRAW into Exile's plotter there, "blit" its line loop)
const ep = spawn(process.env.ELKX || `${R}/elkx`, ["/Users/ebenupton/elkgame/roms"], { stdio: ["pipe", "pipe", "inherit"] });
const kill = () => { try { ep.kill("SIGKILL"); } catch (e) { } }; process.on("exit", kill); for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(s, () => { kill(); process.exit(1); });
const waiters = [], lines = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; if (l.startsWith("@err")) console.error("elkx:", l); const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
await cmd("boot 2.5");
await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
{ const f = `${OUT}/minbanks-${process.pid}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB, 7]));
  await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
  await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`); }
// the contexts: the interrupt (the stub's entry) and the playfield's frame in it; the game's calls out: gf_put
// (sp_draw) and gf_sync (sp_sync) with sp_call inside them (the gateway into the sprite bank), the playfield's
// target call (the callee of the playfield bank's copy of the gateway, pf/ipc.6502: its JSR's operand), pf_init,
// pf_link, and the keyboard read
const GWJ = 0x8bf7;   // (pf_target: pf/ipc.6502 PF_TARGET)
for (const [n, a, s] of [["irq", P.lw_irq, 99], ["pf_init", 0x8000, PFB], ["pf_frame", 0x8003, PFB], ["pf_link", 0x800c, PFB], ["pf_target", GWJ, PFB],
  ["sprite", 0xbfdb, GMB], ["blit", SPV.q_blit, SPB], ["kb_read", P.lw_kbd, 99], ...(P.kb_back === undefined ? [] : [["kb_back", P.kb_back, GMB]])]) await cmd(`pmark ${n} ${h(a)} ${s}`);
const T = fs.openSync(process.env.TRACE || `${R}/otrace.bin`, "r"), K = fs.readFileSync(process.env.KEYS || `${R}/loopkeys.bin`), REC = 0x459;
const N = Math.min(LOOPS, Math.floor(fs.fstatSync(T).size / REC), K.length / 39);
await cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await cmd(q);
{ const r0 = Buffer.alloc(REC); fs.readSync(T, r0, 0, REC, 0); const want = r0[0xc0];
  for (let k = 0; ; k++) { const r = await cmd("run 600"); if (!r.startsWith("@hit") || k > 300) { console.log(`prof: the game did not reach the trace's first process_keys (${r})`); process.exit(2); }
    if ((await hex("snap c0 1"))[0] === ((want - 1) & 255)) break; } }
const sy = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const PFS = sy(`${ROOT}/build/pf/symbols.txt`), SPS = sy(`${ROOT}/build/sp/symbols.txt`);
await cmd(`slidle 6 ${h(PFS.pf_burn)} ${h(PFS.pf_jcol_r)}`); await cmd(`slidle 6 ${h(PFS.pgu_none)} ${h(PFS.ptg_0)}`);
await cmd(`slidle 5 ${h(SPS.sm_1)} ${h(SPS.ss_6)}`); await cmd(`slidle 5 ${h(SPS.ss_6 + 11)} ${h(SPS.ss_7)}`); await cmd(`slidle 5 ${h(SPS.ss_7 + 13)} ${h(SPS.ss_7k)}`); await cmd(`slidle 5 ${h(SPS.ss_7k + 3)} ${h(SPS.ss_8)}`); await cmd(`slidle 5 ${h(SPS.ss_8 + 11)} ${h(SPS.kp_tend)}`);
const START = +(process.env.START || 0), FR = +(process.env.FRAMES || 104);
let fields = 0, loop = 0; const t0 = Date.now(); const perloop = []; const marks = [];
for (; loop < N; loop++) {
  if (loop === START) await cmd(`slent ${h(PFS.pf_slot)} ${h(PFS.pf_ha)} ${h(PFS.pf_hb)} ${h(PFS.pf_hc)}`);
  for (const q of keycmds(P, GMB, K.subarray(39 * loop, 39 * loop + 39))) await cmd(q);   // (the loop's recorded keys, by the build's kind: min/h/keys.mjs)
  const r = await cmd("run 3000"); fields += +r.slice(5); perloop.push(+r.slice(5));
  const fr = +(await cmd("slframe")).slice(3); marks.push(fr); if (fr >= FR) break;
}
await cmd(`sllog ${OUT}/slots.txt`); fs.writeFileSync(`${OUT}/loopmarks.json`, JSON.stringify(marks)); console.log(`slots: ${loop + 1} loops`); kill(); process.exit(0);
// (the last loop's state against the trace: the gate's exceptions, min/h/elkrun.mjs IGN and DELTA)
const z = await hex("snap 0 e0"), t = await hex(`snapr ${h(P.game_time + 1)} 379`), rec = Buffer.alloc(REC); fs.readSync(T, rec, 0, REC, (loop - 1) * REC);
const EXC = new Set([0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c, 0x7d, 0x81, 0xa5, 0x4c, 0x4d, 0x4e, 0x57, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5e, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66]); let nd = 0;
for (let k = 0; k < 0xe0; k++) if (rec[k] !== z[k] && !EXC.has(k)) nd++;
for (let k = 3; k < 0x379; k++) if (rec[0xe0 + k] !== t[k]) nd++;
const p = (await cmd("prof 0")).slice(2).trim().split(/\s+/).filter(Boolean); const ctx = {};
for (const e of p) { const m = /^(.*)=(\d+)\/(\d+)$/.exec(e); if (m) ctx[m[1]] = [+m[2], +m[3]]; }
await cmd(`pcprof ${OUT}/pcprof.bin`);
const hist = {}; for (const f of perloop) hist[f] = (hist[f] || 0) + 1;
fs.writeFileSync(`${OUT}/ctx.json`, JSON.stringify({ build: B, loops: loop, fields, fields_hist: hist, state_differs: nd, ctx }, null, 1));
console.log(`prof: ${loop} loops, ${fields} fields: ${(fields / loop).toFixed(3)} a loop (${(50 * loop / fields).toFixed(2)} loops a second); state at the last loop ${nd ? `DIFFERS from the oracle's in ${nd} bytes` : "identical to the oracle's"}; ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${OUT}/pcprof.bin, ctx.json`);
kill(); process.exit(nd ? 1 : 0);
