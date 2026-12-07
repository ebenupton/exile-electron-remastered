// r03_pick.mjs: pick-up search for the grenade at 3076,2523 from the polished s02 end, by seeded random key runs on forks.
// Writes the found pick-up keys to seg/r03_pick.json (names per loop) and reports the loop count.
import { Game, flyTo } from "../../ctl.mjs"; import { rng } from "../lib.mjs"; import fs from "fs";
const here = new URL("..", import.meta.url).pathname;
const GOLD = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/stimulus/run.golden.json")).checkpoints;
const gp = (n) => GOLD.find((c) => c.sample === n).pos;
const g = await Game.create(); await g.replay(fs.readFileSync(here + "run.keys.bin"));
for (let n = 325; n <= 675; n += 25) { const [x, y] = gp(n); await flyTo(g, x, y, { tol: 8, max: 80 }); }
await flyTo(g, +process.argv[2] || 3066, +process.argv[3] || 2516, { tol: 4, max: 120 });
console.log("start", g.loops, g.s.px, g.s.py, g.s.vx, g.s.vy, "held", g.s.heldType);
const base = g.loops; const R = rng(+(process.argv[4] || 7));
const MOVES = [[], ["W"], ["Q"], ["L"], ["P"], ["W", "L"], ["Q", "L"], ["W", "P"], ["Q", "P"]];
let found = null; const TRIES = +(process.argv[5] || 150);
for (let c = 0; c < TRIES && !found; c++) {
  const f = await g.fork(); const seq = [];
  try {
    for (let i = 0; i < 60 && f.s.heldType === -1; i++) {
      const m = MOVES[Math.floor(R() * MOVES.length)]; const names = ["COMMA", ...m]; seq.push(names); await f.step(names);
    }
    if (f.s.heldType !== -1) found = seq;
  } finally { await f.close(); }
}
if (!found) { console.log("no pick-up found"); g.kill(); process.exit(1); }
for (const n of found) await g.step(n);
console.log("picked at loop", g.loops, "(", g.loops - base, "loops after start), held", g.s.heldType, "px", g.s.px, g.s.py);
fs.writeFileSync(here + "seg/r03_pick.json", JSON.stringify(found));
g.kill(); process.exit(0);
