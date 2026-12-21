// s10_hull.mjs: segment 10 (parent: s09_gear). Goal: up the airlock past the cannon into the hull, pocket the hull
// grenade (3 held), teleport back to the landing gear (enhanced s2c: "boosted up through airlock (cannon pushed aside);
// hull grenade pocketed (3 held); teleported back to landing gear").
// Facts: the airlock is a shaft 3-4 px wide: a P climb passes only with the ship's px held at the cannon's x (the
// cannon, type 70, sits over the shaft: its x is the shaft's); elsewhere the climb stalls under the hull at py 2496.
// The cannon is lifted by the ship (P) and pushed west along the hull floor; the ship then stands in the hull.
// Route: (1) P climb, px held to the cannon's x, until the ship is under the cannon (no more rise);
// (2) bounded greedy fork search (seeded; 30 candidates x 24 loops a stage) by a state score: below the hull floor,
//     height left + the cannon's displacement; in the hull, the distance to the point beside the grenade;
// (3) walk onto the grenade with COMMA (east or west as the grenade lies), S; (4) T, wait for the landing.
import { loadTo, commit, show, opx, rng } from "./lib.mjs";
const PARENT = 3275; const g = await loadTo(PARENT); const marks = []; const home = [g.s.px, g.s.py];
const nearest = (s, type, [x, y]) => s.slots.filter((o) => o.type === type && o.i !== s.player && o.x > 16).map((o) => ({ o, d: Math.hypot(opx(o)[0] - x, opx(o)[1] - y) })).sort((a, b) => a.d - b.d)[0].o;
const can0 = opx(nearest(g.s, 70, home)); let gr0 = opx(nearest(g.s, 80, can0));     // cannon over the shaft; the hull grenade beside it
const FLOOR = can0[1] - 6;                                                            // the ship's py when standing in the hull (cannon's rest y - 6)
console.log("cannon", can0, "grenade", gr0, "hull floor py", FLOOR);
// (1) climb the shaft
let top = g.s.py, stall = 0;
for (let i = 0; i < 200 && stall < 12; i++) { const s = g.s; const k = ["P"]; const w = can0[0] - s.px; if (s.vx < w - 1) k.push("W"); else if (s.vx > w + 1) k.push("Q"); await g.step(k); if (g.s.py < top) { top = g.s.py; stall = 0; } else stall++; }
if (g.s.py > can0[1] + 30) throw new Error("climb stalled low: " + show(g.s));
console.log("under the cannon", g.loops, show(g.s));
// (2) past the cannon, into the hull, beside the grenade
const R = rng(7); const moves = [["P"], ["P", "W"], ["P", "Q"], ["P"], ["Q"], ["W"], [], ["L"]];
const score = (s) => { const c = opx(nearest(s, 70, can0)), gr = opx(nearest(s, 80, gr0)); const d = Math.hypot(s.px - (gr[0] - 8), s.py - (gr[1] - 12));
  return (s.py > FLOOR ? 100 + (s.py - FLOOR) * 3 - Math.abs(c[0] - can0[0]) : d) + (255 - s.energy); };
let inHull = false;
for (let st = 0; st < 40 && !inHull; st++) {
  const cands = []; for (let c = 0; c < 30; c++) { const seq = []; let m = moves[Math.floor(R() * moves.length)]; for (let n = 0; n < 24; n++) { if (R() < 0.25) m = moves[Math.floor(R() * moves.length)]; seq.push(m); } cands.push(seq); }
  const res = await Promise.all(cands.map(async (seq) => { const f = await g.fork(); let best = 1e9, at = 0; for (let i = 0; i < seq.length; i++) { await f.step(seq[i]); const sc = score(f.s); if (i >= 7 && sc < best) { best = sc; at = i + 1; } } await f.close(); return [best, at]; }));
  let b = 0; res.forEach((c, i) => { if (c[0] < res[b][0]) b = i; }); for (const k of cands[b].slice(0, res[b][1])) await g.step(k);
  console.log(" stage", st, res[b][0].toFixed(0), show(g.s));
  inHull = res[b][0] < 20;
}
if (!inHull) throw new Error("not in the hull");
marks.push([g.loops, "up through the airlock, cannon pushed aside; in the hull"]);
// (3) pick up and pocket
const pk0 = g.s.pockets_used; let n = 0;
while (g.s.heldType !== 80 && n++ < 80) { const gr = opx(nearest(g.s, 80, gr0)); gr0 = gr; const dir = gr[0] > g.s.px + 2 ? "W" : "Q"; await g.step([dir, "COMMA"]); if (g.s.heldType === 80) break; await g.step([dir]); }
if (g.s.heldType !== 80) throw new Error("no pick-up: " + show(g.s));
marks.push([g.loops, "picked up hull grenade"]);
await g.steps([], 3); await g.step(["S"]); await g.steps([], 4);
if (g.s.pockets_used !== pk0 + 1) throw new Error("not pocketed");
marks.push([g.loops, `hull grenade pocketed (${g.s.pockets_used} held)`]);
// (4) teleport back
await g.step(["T"]); await g.step(["T"]); n = 0;
while (n++ < 200 && !(Math.hypot(g.s.px - home[0], g.s.py - home[1]) < 12 && g.s.vx === 0 && Math.abs(g.s.vy) <= 1)) await g.step([]);
await g.steps([], 20);
if (Math.hypot(g.s.px - home[0], g.s.py - home[1]) > 12) throw new Error("teleport did not land at the gear: " + show(g.s));
marks.push([g.loops, "teleported back to landing gear"]);
console.log("end", g.loops, show(g.s));
if (!process.env.DRY) commit("s10_hull", g, PARENT, {
  parent: "s09_gear", start: PARENT, marks,
  intent: "up the airlock past the cannon, pocket the hull grenade, teleport back to the landing gear (enhanced s2c)",
  route: "P climb with px held to the cannon's x; greedy fork search (seed 7) lifting the cannon and pushing it west, to the point beside the grenade; walk onto the grenade with COMMA; S; T",
  goal: "pockets_used 3; back within 12 px of the remembered spot; energy 255",
  sensitivity: "the shaft is 3-4 px wide at the cannon's x (px 2563-2566); the cannon's and grenade's places are read from the object list (types 70, 80); the search is seeded and its outcome depends on the exact parent state",
  hand_tuned: ["hull floor = cannon rest y - 6", "point beside the grenade = grenade - (8,12)", "search: seed 7, 30 candidates x 24 loops, move set, done at score < 20", "20 idle loops after the landing"],
});
g.kill(); process.exit(0);
