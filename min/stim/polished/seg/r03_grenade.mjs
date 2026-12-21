// s03_grenade.mjs: segment 3 (parent: s02_pericles.keys.bin, loop 615). Goal: pick up the grenade at the rock
// (about 3060,2460) and pocket it (S).  Route: the enhanced route's positions (run.golden.json, every 25 samples,
// samples 325-600) as waypoints, then flyTo the rock.  Pick-up as the enhanced harness: W, then W+COMMA until held.
// Writes seg/s03_grenade.keys.bin (this segment's keys) and seg/s03_grenade.end.json.
import { Game, flyTo } from "../../ctl.mjs"; import fs from "fs";
const here = new URL("..", import.meta.url).pathname; const RUNP = here + "run.keys.bin";
const GOLD = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/stimulus/run.golden.json")).checkpoints;
const gp = (n) => GOLD.find((c) => c.sample === n).pos;
const g = await Game.create(); await g.replay(fs.readFileSync(RUNP));
const parent = g.loops; const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} fl ${g.s.flags} en ${g.s.energy} held ${g.s.heldType}`);
log("parent end");
for (let n = 325; n <= 675; n += 25) { const [x, y] = gp(n); await flyTo(g, x, y, { tol: 8, max: 80 }); }
log("east along the ledge, at the grenade's west side");
const cands = g.s.slots.filter((o) => o.type === 0x50).map((o) => `${o.i}@${o.x * 16 + (o.xl >> 4)},${o.y * 32 + (o.yl >> 3)}`);
console.log("type-80 slots:", cands.join(" "));
// the grenade: the type-80 object nearest the rock (3076,2523 in this build); fly to it, then pick it up
const gren = g.s.slots.filter((o) => o.type === 0x50 && Math.abs(o.x * 16 + (o.xl >> 4) - 3060) < 200 && Math.abs(o.y * 32 + (o.yl >> 3) - 2460) < 200)[0];
log("at the grenade (ship's sprite beside it)");
// pick-up: hover beside the grenade and press COMMA (with each thrust combination) until held
const HOV = [[3068, 2518], [3068, 2514], [3072, 2519], [3064, 2520]], ADD = [["COMMA"], ["W", "COMMA"], ["Q", "COMMA"], ["L", "COMMA"], ["P", "COMMA"], ["W", "L", "COMMA"]];
let n = 0;
for (const [hx, hy] of HOV) { if (g.s.heldType !== -1) break; await flyTo(g, hx, hy, { tol: 3, max: 120 }); log("hover " + hx + "," + hy);
  for (let i = 0; g.s.heldType === -1 && i < 60; i++) { await g.step(ADD[i % ADD.length]); n++; } }
if (g.s.heldType === -1) throw new Error("pick-up failed");
log("picked up the grenade");
await g.steps([], 6); await g.step(["S"]); await g.step(["S"]); await g.steps([], 10);
log("pocketed (pockets_used " + g.s.pockets_used + ")");
fs.writeFileSync(here + "seg/r03_grenade.keys.bin", g.keyBuf().subarray(39 * parent));
fs.writeFileSync(here + "seg/r03_grenade.end.json", JSON.stringify({ parent_loops: parent, loops: g.loops, px: g.s.px, py: g.s.py, energy: g.s.energy, held: g.s.held, pockets_used: g.s.pockets_used }, null, 1));
g.kill(); process.exit(0);
