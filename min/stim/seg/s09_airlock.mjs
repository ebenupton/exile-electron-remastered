// s09_airlock.mjs: segment 9 (parent: s08_outbridge). Goal: remember beside the landing gear, boost up the airlock
// (pushing the cannon aside), pocket the hull grenade (3 pocketed), and teleport back to the landing gear.
// Route: flyTo the remember spot (2566,2506) and R; flyTo up the airlock (2566,2300) (the cannon, type 70 at about
// 2564,2344, is pushed aside); flyTo the hull (2532,2328); fly east onto the grenade (type 80, about 2544,2355) with
// W and COMMA until held; S to pocket; T to teleport back (the remembered spot).
import { loadTo, commit, near, show, opx, searchFork, rng, checkpoint } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = 3139; const g = await loadTo(PARENT);
const marks = [];
const log = (t) => console.log(String(g.loops).padStart(5), t, show(g.s));
const SPOT = [2566, 2506];
if (!(await flyTo(g, SPOT[0], SPOT[1], { tol: 4, max: 300 }))) throw new Error("no landing-gear spot");
await g.steps([], 20); log("beside landing gear");
await g.step(["R"]); await g.steps([], 2); marks.push([g.loops, "remembered beside landing gear"]);
// the airlock: the shaft above the gear is blocked at about py 2496 for a plain climb (the ship stalls there with P
// alone, and tracking x 2556..2564 does not help). Pushes east with W clear it: a bounded search by fork over 24
// seeded key sequences (P, with W on about 60% of the loops, or none), each run until py < 2342; the fewest loops wins
// and is then played on this run (the top of the climb is east of the shaft, at x 2700-2850).
{
  const R0 = rng(11); const CANDS = [];
  for (let c = 0; c < 24; c++) { const seq = []; for (let n = 0; n < 260; n++) seq.push(R0() < 0.6 ? ["P", "W"] : ["P"]); CANDS.push(seq); }
  const sr = await searchFork(g, CANDS, { done: (s) => s.py < 2342, score: (s, used) => used, maxLoops: 260 });
  console.log("airlock search: best", sr.best, "loops", sr.score, "successes", sr.res.filter((r) => r.sc < Infinity).length, "of", CANDS.length);
  if (sr.best < 0) throw new Error("no airlock climb found");
  for (const k of CANDS[sr.best].slice(0, sr.score)) await g.step(k);
}
log("through the airlock"); checkpoint(g, "s09_partial");
marks.push([g.loops, "boosted up through airlock (cannon pushed aside)"]);
if (!(await flyTo(g, 2532, 2328, { tol: 4, max: 200 }))) log("hull point not reached");
log("in the hull");
// onto the grenade: approach from the west, press W (east) and COMMA until it is held
let n = 0;
if (!(await flyTo(g, 2536, 2352, { tol: 4, max: 200 }))) log("grenade approach not complete");
while (g.s.heldType !== 80 && n++ < 80) { await g.step(["W", "COMMA"]); if (g.s.heldType === 80) break; await g.step(["W", "P"]); await g.step(["W", "L"]); }
if (g.s.heldType !== 80) throw new Error("hull grenade not picked up");
log("hull grenade held"); marks.push([g.loops, "hull grenade picked up"]);
await g.steps([], 3); await g.step(["S"]); await g.steps([], 4);
if (g.s.pockets_used !== 3) throw new Error("pockets " + g.s.pockets_used);
marks.push([g.loops, "hull grenade pocketed (3 held)"]);
await g.step(["T"]); await g.steps([], 40);
log("teleported back");
if (Math.hypot(g.s.px - SPOT[0], g.s.py - SPOT[1]) > 12) throw new Error("teleport did not return to the landing gear");
marks.push([g.loops, "teleported back to landing gear"]);
commit("s09_airlock", g, PARENT, {
  parent: "s08_outbridge", start: PARENT, marks,
  intent: "remember beside the landing gear; boost up the airlock (cannon pushed aside); pocket the hull grenade; teleport back",
  route: "flyTo 2566,2506 (R) / 2566,2300 / 2532,2328 / 2536,2352; W+COMMA onto the grenade; S; T; 40 idle loops",
  goal: "pockets_used 3 and teleported back within 12 px of 2566,2506", sensitivity: "the airlock column x 2566 (cannon object at 2564,2344); the hull grenade at about 2544,2355",
  hand_tuned: ["SPOT 2566,2506 (the enhanced remembered spot, golden sample 1750)", "airlock column x 2566; hull point 2532,2328 (enhanced s2c)", "grenade approach point 2536,2352"],
});
g.kill(); process.exit(0);
