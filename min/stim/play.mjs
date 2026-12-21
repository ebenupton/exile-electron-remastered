// play.mjs KEYS LOOPS [MARKS.json]: replay a per-loop key file (39 bytes a loop, the min build's format, min/h/keys.mjs)
// on the emulated Electron (build/min/elkx, build/min/e) from the trace's start, as min/h/elkrun.mjs does, and print
// the player's state at the loops in MARKS (the "to" loop of each segment) and at the end.  No oracle comparison.
//   state: the player's object (player_object_number) x.x_low, y.y_low, energy, flags, and pockets_used, current_weapon.
// Env: BUILD (default build/min/e), ELKX (default build/min/elkx), TRACE (default build/min/otrace.bin: only for its
// first record's zero-page counter, c0, which sets where the game's loops start).
import { keycmds, keysetup } from "../h/keys.mjs";
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile/port4", R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const [KEYSF, LOOPSA, MARKSF] = process.argv.slice(2);
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16);
const PFB = 6, SPB = 5, GMB = 4;
const procs = new Set(); const killAll = () => { for (const p of procs) { try { p.kill("SIGKILL"); } catch (e) { } } procs.clear(); };
process.on("exit", killAll);
const ep = spawn(process.env.ELKX || `${R}/elkx`, ["/Users/ebenupton/elkgame/roms"], { stdio: ["pipe", "pipe", "inherit"] }); procs.add(ep);
const waiters = [], lines = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
// boot, as elkrun.mjs does (the loader's work done by hand)
const TMP = process.env.PICTMP || "/private/tmp/claude-501/-Users-ebenupton-exile/dc74e6d0-fe3f-4ad0-a4fc-a18ef6575404/scratchpad"; const tag = process.pid;
await cmd("boot 2.5");
await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
{ const f = `${TMP}/minbanks-${tag}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB, 7]));
  await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
  await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`); }
await cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await cmd(q);
// the game runs, with no keys, to the loop where the trace starts (its zero-page counter c0 = trace record 0's c0 - 1)
const T = fs.openSync(process.env.TRACE || `${R}/otrace.bin`, "r"); const r0 = Buffer.alloc(0x459); fs.readSync(T, r0, 0, 0x459, 0); const want = r0[0xc0];
for (let k = 0; ; k++) { const r = await cmd("run 600"); if (!r.startsWith("@hit") || k > 300) { console.log(`the game did not reach the trace's first process_keys`); break; }
  if ((await hex("snap c0 1"))[0] === ((want - 1) & 255)) break; }
const K = fs.readFileSync(KEYSF); const N = Math.min(+(LOOPSA || 1e9), K.length / 39);
const marks = MARKSF ? new Set(JSON.parse(fs.readFileSync(MARKSF, "utf8")).map((m) => m.loop)) : new Set();
const state = async () => {
  const pl = (await hex(`snapr ${h(P.player_object_number)} 1`))[0];
  const g = async (n, len = 1) => (await hex(`snapr ${h(P["object_stack_" + n])} ${len.toString(16)}`));
  const x = (await g("x", 16))[pl], xl = (await g("x_low", 16))[pl], y = (await g("y", 16))[pl], yl = (await g("y_low", 16))[pl];
  const en = (await g("energy", 16))[pl], fl = (await g("flags", 16))[pl];
  const pu = (await hex(`snapr ${h(P.pockets_used)} 1`))[0], cw = (await hex(`snapr ${h(P.current_weapon)} 1`))[0];
  return { player: pl, x, xl, y, yl, energy: en, flags: fl, pockets_used: pu, current_weapon: cw };
};
let loop = 0;
for (; loop < N; loop++) {
  for (const q of keycmds(P, GMB, K.subarray(39 * loop, 39 * loop + 39))) await cmd(q);
  const r = await cmd("run 3000");
  if (!r.startsWith("@hit")) { console.log(`loop ${loop}: the game did not reach process_keys (${r})`); break; }
  if (marks.has(loop + 1)) console.log(`after loop ${loop} (to ${loop + 1}): ${JSON.stringify(await state())}`);
}
console.log(`played ${loop} loops; final: ${JSON.stringify(await state())}`);
killAll(); process.exit(0);
