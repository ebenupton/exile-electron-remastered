// r03_finish.mjs: rebased s03 (not polished): from the polished s02 end, golden waypoints, hover (3066,2516), the found
// pick-up keys (r03_pick.json), then idle, S, S, idle (pocket). Appends the keys to run.keys.bin.
import { Game, flyTo } from "../../ctl.mjs"; import { writeRun } from "../lib.mjs"; import fs from "fs";
const here = new URL("..", import.meta.url).pathname;
const GOLD = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/stimulus/run.golden.json")).checkpoints;
const gp = (n) => GOLD.find((c) => c.sample === n).pos;
const parent = fs.statSync(here + "run.keys.bin").size / 39;
const g = await Game.create(); await g.replay(fs.readFileSync(here + "run.keys.bin"));
for (let n = 325; n <= 675; n += 25) { const [x, y] = gp(n); await flyTo(g, x, y, { tol: 8, max: 80 }); }
await flyTo(g, 3066, 2516, { tol: 4, max: 120 });
for (const n of JSON.parse(fs.readFileSync(here + "seg/r03_pick.json", "utf8"))) await g.step(n);
if (g.s.heldType !== 80) throw new Error("not held");
await g.steps([], 6); await g.step(["S"]); await g.step(["S"]); await g.steps([], 10);
console.log("pocketed: loops", g.loops, "px", g.s.px, "py", g.s.py, "held", g.s.held, "pockets", g.s.pockets_used, "energy", g.s.energy, "vx", g.s.vx, "vy", g.s.vy);
writeRun(g, parent);
fs.writeFileSync(here + "seg/r03_grenade.result.json", JSON.stringify({ th: null, loops: g.loops - parent, orig_loops: 1480, parent_loops: parent, end: { px: g.s.px, py: g.s.py, vx: g.s.vx, vy: g.s.vy, energy: g.s.energy, held: g.s.held, pockets_used: g.s.pockets_used } }, null, 1));
g.kill(); process.exit(0);
