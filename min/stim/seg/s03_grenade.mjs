// s03_grenade.mjs: segment 3 (parent s02_pericles, loop 615). Goal: pick up the grenade at the rock (about 3060,2460) and pocket it (S).
// Route: the enhanced route's positions (stimulus/run.golden.json, samples 325-675 every 25) as flyTo waypoints (tol 8, max 80),
// then hover beside the grenade and press COMMA with each thrust combination until held; S twice.
import { loadTo, commit, segEnd } from "./lib.mjs"; import { flyTo } from "../ctl.mjs"; import fs from "fs";
const P = segEnd("s02_pericles");
const GOLD = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/stimulus/run.golden.json")).checkpoints;
const gp = (n) => GOLD.find((c) => c.sample === n).pos;
const g = await loadTo(P);
const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} fl ${g.s.flags} en ${g.s.energy} held ${g.s.heldType}`);
log("parent end");
for (let n = 325; n <= 675; n += 25) { const [x, y] = gp(n); await flyTo(g, x, y, { tol: 8, max: 80 }); }
log("east along the ledge, at the grenade's west side");
const cands = g.s.slots.filter((o) => o.type === 0x50).map((o) => `${o.i}@${o.x * 16 + (o.xl >> 4)},${o.y * 32 + (o.yl >> 3)}`);
console.log("type-80 slots:", cands.join(" "));
const HOV = [[3068, 2518], [3068, 2514], [3072, 2519], [3064, 2520]], ADD = [["COMMA"], ["W", "COMMA"], ["Q", "COMMA"], ["L", "COMMA"], ["P", "COMMA"], ["W", "L", "COMMA"]];
for (const [hx, hy] of HOV) { if (g.s.heldType !== -1) break; await flyTo(g, hx, hy, { tol: 3, max: 120 }); log("hover " + hx + "," + hy);
  for (let i = 0; g.s.heldType === -1 && i < 60; i++) await g.step(ADD[i % ADD.length]); }
if (g.s.heldType === -1) throw new Error("pick-up failed");
log("picked up the grenade");
await g.steps([], 6); await g.step(["S"]); await g.step(["S"]); await g.steps([], 10);
log("pocketed (pockets_used " + g.s.pockets_used + ")");
commit("s03_grenade", g, P, { parent: "s02_pericles", start: P, route: "enhanced golden waypoints 325-675 (every 25 samples, tol 8); hover 3068,2518 then COMMA with thrust combinations; S x2",
  goal: "grenade picked up and pocketed (pockets_used 1)", sensitivity: "grenade type 80 on its ledge; pick-up from hover beside it",
  intent: "pick up the grenade at the rock and pocket it", regenerated: "23 Nov build: same route from loop 615 (enhanced waypoints)", marks: [[g.loops, "grenade pocketed (segment 3 end)"]] });
g.kill(); process.exit(0);
