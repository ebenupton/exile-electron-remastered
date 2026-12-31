// pfid.mjs: the particle fidelity check (docs/minimal-port-plan.md section 66).  The port (BUILD, SPSYM; default the installed build) on
// elkx with the recording's keys, as gate/h/elkrun.mjs starts it (real time); at each process_keys of two scenes the sprite bank's
// particles (kp_n, kp_s) and the player: the jetpack's thrust at the start (loops 0-400) and the surface wind west of the ships
// (loops 4800-5100: the player walks and flies into it, the debris blown).  Their statistics (gate/h/pfidlib.mjs) against the BBC
// original's (gate/h/pfid-ref.json: gate/h/pfid-bbc.mjs, the enhanced build on beebjit, the same kinds of scene) within the tolerances
// below, and no request dropped at a full ring.  Prints each comparison and "pfid: PASS" or "pfid: FAIL n"; exit 0 on PASS.
// What it catches: particles with no randomness (life, speed, place: the fault of section 66, sd and spreads 0), lives too short or long,
// passes that do not keep up (steps a loop), spawns away from the source, the wind's speed.  The scenes differ between the two machines
// (the recordings are different games), so the comparisons are of distributions, with tolerances wide enough for that.
import { keycmds, keysetup } from "./keys.mjs"; import { stats } from "./pfidlib.mjs";
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`), SPV = symf(process.env.SPSYM || `${ROOT}/build/sp/symbols.txt`), h = (n) => n.toString(16), PFB = 6, SPB = 5, GMB = 4;
const ep = spawn(process.env.ELKX || new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"], env: (() => { const e = { ...process.env }; delete e.ELKDISC; return e; })() });
process.on("exit", () => { try { ep.kill("SIGKILL"); } catch (e) { } });
const waiters = [], lines = []; readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
await cmd("boot 2.5"); await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
{ const f = `${process.env.PICTMP || "/tmp"}/pfid-${process.pid}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB, 7]));
  await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f); await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`); }
await cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await cmd(q);
const T = fs.openSync(process.env.TRACE || new URL("../../build/data/otrace.bin", import.meta.url).pathname, "r"), K = fs.readFileSync(process.env.KEYS || new URL("../../build/data/loopkeys.bin", import.meta.url).pathname), REC = 0x459;
{ const r0 = Buffer.alloc(REC); fs.readSync(T, r0, 0, REC, 0); const want = r0[0xc0];
  for (let k = 0; ; k++) { const r = await cmd("run 600"); if (!r.startsWith("@hit") || k > 300) { console.log("pfid: the game did not start"); process.exit(2); } if ((await hex("snap c0 1"))[0] === ((want - 1) & 255)) break; } }
const SCENES = [["thrust", 0, 400], ["wind", 4800, 300]], D = { thrust: [], wind: [] }, drop = {}; const os = (n) => P["object_stack_" + n];
const END = Math.max(...SCENES.map(([, a, n]) => a + n));
for (let loop = 0; loop < END; loop++) {
  const sc = SCENES.find(([, a, n]) => loop >= a && loop < a + n);
  if (sc) { const kp = await hex(`romm ${SPV.pa_lo !== undefined ? 7 : SPB} ${h(SPV.kp_n)} 1`), ks = await hex(`romm ${SPV.pa_lo !== undefined ? 7 : SPB} ${h(SPV.kp_s)} 100`), n = (kp[0] + 1) & 255, pd = await hex("mem 2f78 2"), g = async (k) => (await hex(`snapr ${h(os(k))} 1`))[0];
    D[sc[0]].push({ s: loop, n, pl: [await g("x"), await g("x_low"), await g("y"), await g("y_low"), await g("sprite"), 0], p: [...ks.subarray(0, 8 * n)] });
    const dv = pd[0] | pd[1] << 8; drop[sc[0]] ??= [dv, dv]; drop[sc[0]][1] = dv; }
  for (const q of keycmds(P, GMB, K.subarray(39 * loop, 39 * loop + 39))) await cmd(q);
  const r = await cmd("run 3000"); if (!r.startsWith("@hit")) { console.log(`pfid: lost at loop ${loop}: ${r}`); process.exit(2); }
}
await cmd("quit");
const ref = JSON.parse(fs.readFileSync(new URL("pfid-ref.json", import.meta.url)));
const got = { thrust: stats(D.thrust, 3, 0x86, 0xfe), wind: stats(D.wind, 3, 0x96, 0xbe, [24, 48]) };
// [kind, statistic, test, what it guards]: ratio [lo, hi] of the reference, or abs: |got - ref| <= tol, or min: got >= v
const C = [
  ["thrust", "seen", { ratio: [0.75, 1.33] }, "lifetime in loops"], ["thrust", "life0", { ratio: [0.7, 1.3] }, "life when first seen"],
  ["thrust", "life0sd", { ratio: [0.5, 2] }, "life's randomness"], ["thrust", "steps", { min: 0.9 }, "a step a loop"],
  ["thrust", "dyVmed", { abs: 6 }, "spawn below the player (lines)"], ["thrust", "dxiqr", { ratio: [0.5, 2] }, "spawn spread across"],
  ["thrust", "dyiqr", { ratio: [0.3, 3] }, "spawn spread down"], ["thrust", "absvx", { ratio: [0.5, 2] }, "speed across"],
  ["wind", "life0", { ratio: [0.75, 1.33] }, "life when first seen"], ["wind", "life0sd", { ratio: [0.5, 2] }, "life's randomness"],
  ["wind", "steps", { min: 0.7 }, "a step a loop (the particles' worst scene: the bar relaxed, user's ruling 2026-12-22; it was 0.85)"], ["wind", "dxiqr", { ratio: [0.6, 1.6] }, "spawn spread across (a square)"],
  ["wind", "dyiqr", { ratio: [0.6, 1.6] }, "spawn spread down (a square)"], ["wind", "dymed", { abs: 8 }, "spawn height against the object (lines)"],
  ["wind", "absvx", { ratio: [0.8, 1.25] }, "the wind's speed"], ["wind", "vxsd", { ratio: [0.5, 2] }, "speed's randomness"],
];
let bad = 0; const f2 = (v) => (v === null || v === undefined ? "-" : Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(2));
for (const [k, st, t, what] of C) { const g = got[k][st], r = ref[k][st]; let ok;
  if (t.ratio) ok = g !== null && g >= t.ratio[0] * r && g <= t.ratio[1] * r; else if (t.abs) ok = g !== null && Math.abs(g - r) <= t.abs; else ok = g >= t.min;
  if (!ok) bad++; console.log(`pfid ${k.padEnd(6)} ${st.padEnd(8)} port ${f2(g).padStart(7)}  BBC ${f2(r).padStart(7)}  ${t.ratio ? `x${t.ratio.join("-")}` : t.abs ? `+-${t.abs}` : `>= ${t.min}`}  ${ok ? "ok" : "FAIL"}  (${what})`); }
for (const k of Object.keys(drop)) { const d = drop[k][1] - drop[k][0]; if (d) bad++; console.log(`pfid ${k.padEnd(6)} requests dropped at a full ring: ${d}${d ? "  FAIL" : "  ok"}`); }
console.log(`pfid: thrust ${got.thrust.n} particles followed (BBC ${ref.thrust.n}), wind ${got.wind.n} (BBC ${ref.wind.n}); mean alive ${f2(got.thrust.alive)} / ${f2(got.wind.alive)}`);
if (got.thrust.n < 50 || got.wind.n < 25) { bad++; console.log("pfid: too few particles followed  FAIL"); }
console.log(bad ? `pfid: FAIL ${bad}` : "pfid: PASS"); process.exit(bad ? 1 : 0);
