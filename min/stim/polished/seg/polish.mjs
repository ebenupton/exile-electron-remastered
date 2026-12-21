// polish.mjs NAME BUDGET_S [K]: build a polished segment from the polished prefix.
// 1. base: fly the original segment's trajectory (positions every K loops of the original run) with flyTo from the polished
//    prefix's state. If the original segment picks an object up (held changes), a pickup routine runs at that point:
//    hover beside the nearest object of the original's held type, COMMA each loop, until held. Then the remembered-key
//    events (R, T, S, M, G) are pressed as in the original (rising-edge counts).
// 2. improve: random local edits (delete blocks, drop thrust or horizontal keys, idle blocks) run on forks; keep a candidate
//    only if (thrust, loops) improves and the end state matches the original end and the event counts match.
// Writes polished/run.keys.bin (prefix + keys) and polished/seg/NAME.result.json.
import { Game, flyTo } from "../../ctl.mjs"; import { isThrust, rng, loadPolished, writeRun, RUN } from "../lib.mjs";
import { GAME } from "../../../h/keys.mjs"; import fs from "fs";
const ORIG = "/Users/ebenupton/exile/port4/min/stim"; const SEGS = JSON.parse(fs.readFileSync(`${ORIG}/segments.json`, "utf8")).segments;
const name = process.argv[2], budget = (+process.argv[3] || 600) * 1000, K = +process.argv[4] || 6;
const seg = SEGS.find((x) => x.name === name); const end = JSON.parse(fs.readFileSync(`${ORIG}/seg/${name}.end.json`, "utf8"));
const origRun = fs.readFileSync(`${ORIG}/run.keys.bin`);
const toNames = (rec) => { const n = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80) n.push(GAME[k]); return n; };
const origKeys = []; for (let i = seg.start; i < seg.end; i++) origKeys.push(toNames(origRun.subarray(39 * i, 39 * i + 39)));
const EV = ["R", "T", "S", "M", "G"];
const risingCount = (keys) => { const c = Object.fromEntries(EV.map((e) => [e, 0])); const prev = {}; for (const names of keys) for (const e of EV) { const d = names.includes(e); if (d && !prev[e]) c[e]++; prev[e] = d; } return c; };
const evOrig = risingCount(origKeys);
const parentLoops = fs.statSync(RUN).size / 39;
const restOrig = Math.abs(end.vx) <= 1 && Math.abs(end.vy) <= 1;
const TOL = +(process.env.TOL || 3); const goal = (s) => Math.abs(s.px - end.px) <= TOL && Math.abs(s.py - end.py) <= TOL && s.energy >= end.energy && s.held === (end.held ?? -1) && s.pockets_used === end.pockets_used &&
  (!restOrig || (Math.abs(s.vx) <= 2 && Math.abs(s.vy) <= 2));
const root = await loadPolished(parentLoops);
// original trajectory: waypoints, and the pickup point (first loop where the original holds something)
const orig = await Game.create(); await orig.replay(origRun.subarray(0, 39 * seg.start));
const heldType0 = orig.s.held; const way = []; let pickIdx = -1; let pickType = null;
for (let i = seg.start; i < seg.end; i++) {
  await orig.stepRec(origRun.subarray(39 * i, 39 * i + 39));
  if (pickIdx < 0 && orig.s.held !== -1 && heldType0 === -1) { pickIdx = i; pickType = orig.s.heldType; way.push("PICK"); }
  if ((i - seg.start) % K === K - 1) way.push([orig.s.px, orig.s.py]);
}
orig.kill();
// pickup routine: the nearest object of the held type, hover at (ox-6, oy-5), COMMA each loop, until held
async function pickup(g) {
  for (let n = 0; n < 150 && g.s.held === -1; n++) {
    const obj = g.s.slots.filter((o) => o.type === pickType && (o.x || o.y)).map((o) => [o.x * 16 + (o.xl >> 4), o.y * 32 + (o.yl >> 3)]);
    const near = obj.sort((a, b) => Math.hypot(a[0] - g.s.px, a[1] - g.s.py) - Math.hypot(b[0] - g.s.px, b[1] - g.s.py))[0];
    const tx = near[0] - 6, ty = near[1] - 5; const dx = tx - g.s.px, dy = ty - g.s.py; const cl = (v) => Math.max(-20, Math.min(20, v));
    const wx = cl(0.8 * dx), wy = cl(0.8 * dy); const names = ["COMMA"];
    if (g.s.vx < wx - 2) names.push("W"); else if (g.s.vx > wx + 2) names.push("Q");
    if (g.s.vy > wy + 2) names.push("P"); else if (g.s.vy < wy - 2) names.push("L");
    await g.step(names);
  }
  return g.s.held !== -1;
}
const g = await loadPolished(parentLoops); g.th = 0;
const STRAIGHT = process.env.STRAIGHT === "1";
let pickedOk = true;
if (!STRAIGHT) {
let pickedOk = true;
for (const w of way.concat([[end.px, end.py]])) {
  if (w === "PICK") { pickedOk = await pickup(g); if (!pickedOk) console.log("pickup did not succeed"); continue; }
  await flyTo(g, w[0], w[1], { tol: 6, max: 150, still: 6 });
}
for (let r = 0; r < 3 && !(Math.abs(g.s.px - end.px) <= 3 && Math.abs(g.s.py - end.py) <= 3); r++) await flyTo(g, end.px, end.py, { tol: 3, max: 200, still: 6 });
for (let i = 0; i < 40 && !(Math.abs(g.s.vx) <= 1 && Math.abs(g.s.vy) <= 1); i++) await g.step([]);
for (let i = 0; i < 40 && !goal(g.s); i++) await g.step([]);
for (const e of EV) for (let n = 0; n < evOrig[e]; n++) { await g.step([e]); await g.step([]); await g.step([]); }
}
const baseKeys = STRAIGHT ? origKeys.slice() : []; if (!STRAIGHT) { const buf = Buffer.concat(g.log); for (let i = parentLoops; i < g.loops; i++) baseKeys.push(toNames(buf.subarray(39 * i, 39 * i + 39))); }
console.log(name, "base keys", baseKeys.length, "end", JSON.stringify({ px: g.s.px, py: g.s.py, vx: g.s.vx, vy: g.s.vy, en: g.s.energy, held: g.s.held, pk: g.s.pockets_used }), "goal", goal(g.s));
// evaluation on forks of the polished root: the first loop where the goal holds (with the event counts) ends the candidate
async function evalKeys(keys) {
  const f = await root.fork(); let th = 0; const ev = Object.fromEntries(EV.map((e) => [e, 0])); const prev = {};
  try {
    for (let i = 0; i < keys.length; i++) {
      const names = keys[i]; const pyb = f.s.py; await f.step(names);
      th += isThrust(names, pyb, f.s) ? 1 : 0;
      for (const e of EV) { const d = names.includes(e); if (d && !prev[e]) ev[e]++; prev[e] = d; }
      if (goal(f.s) && EV.every((e) => ev[e] === evOrig[e])) return { ok: true, th, len: i + 1, keys: keys.slice(0, i + 1), end: f.s };
    }
    return { ok: false };
  } finally { await f.close(); }
}
const R1 = rng(+(process.env.SEED || 1));
function mutate(keys) {
  const L = keys.length; const r = R1(); const k = keys.slice();
  const len = 1 + Math.floor(R1() * Math.min(20, Math.max(1, L / 2)));
  const i = Math.floor(R1() * Math.max(1, L - len));
  const T = ["P", "L", "SEMICOLON"];
  if (r < 0.4) k.splice(i, len);
  else if (r < 0.65) { for (let j = i; j < Math.min(L, i + len); j++) k[j] = k[j].filter((x) => !T.includes(x)); }
  else if (r < 0.85) { for (let j = i; j < Math.min(L, i + len); j++) k[j] = k[j].filter((x) => !["W", "Q"].includes(x)); }
  else for (let j = i; j < Math.min(L, i + len); j++) k[j] = [];
  return k;
}
const score = (c) => c.th * 100000 + c.len;
let cur = await evalKeys(baseKeys);
console.log(name, "base candidate:", cur.ok ? `th ${cur.th} len ${cur.len}` : "does not reach the goal");
if (!cur.ok) { fs.writeFileSync(`${new URL("..", import.meta.url).pathname}seg/${name}.base.json`, JSON.stringify(baseKeys)); root.kill(); g.kill(); process.exit(2); }
const t0 = Date.now(); let it = 0;
while (Date.now() - t0 < budget) {
  const cands = [0, 1, 2].map(() => mutate(cur.keys));
  const res = await Promise.all(cands.map((k) => evalKeys(k)));
  for (const r of res) if (r.ok && score(r) < score(cur)) { cur = r; console.log(`  it ${it} th ${r.th} len ${r.len}`); }
  it++;
}
console.log(name, "result th", cur.th, "loops", cur.len, "iterations", it);
const w = await loadPolished(parentLoops); for (const n of cur.keys) await w.step(n);
writeRun(w, parentLoops);
fs.writeFileSync(`${new URL("..", import.meta.url).pathname}seg/${name}.result.json`, JSON.stringify({ th: cur.th, loops: cur.len, orig_loops: seg.end - seg.start, parent_loops: parentLoops, end: { px: cur.end.px, py: cur.end.py, vx: cur.end.vx, vy: cur.end.vy, energy: cur.end.energy, held: cur.end.held, pockets_used: cur.end.pockets_used } }, null, 1));
root.kill(); g.kill(); w.kill(); process.exit(0);
