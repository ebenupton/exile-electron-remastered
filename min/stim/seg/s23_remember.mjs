// s23_remember.mjs: segment 23 (parent: s22_pool, 7,313). Goal: a remembered position above the pool, where the full flask
// floats (enhanced s6b's second half: "remembered above the pool"), for the teleport back from the green key.
// Route: flyTo 1942,3630 (enhanced s6b's goto; vmax 10), R for 2 loops, idle 10. The store is read back from the game:
// teleports_used rises (to at most 4) and the newest entry of teleports_x/y is the ship's square.
import { pans, loadTo, segEnd, commit, show, opx } from "./lib.mjs"; import { flyTo, P } from "../ctl.mjs";
const PARENT = segEnd("s22_pool"); const g = await loadTo(PARENT); const marks = [];
const tp = async () => { const u = (await g.hex(`snapr ${P.teleports_used.toString(16)} 1`))[0], l = (await g.hex(`snapr ${P.teleport_last.toString(16)} 1`))[0];
  const x = await g.hex(`snapr ${P.teleports_x.toString(16)} 4`), y = await g.hex(`snapr ${P.teleports_y.toString(16)} 4`); return { used: u, last: l, x: [...x], y: [...y] }; };
const t0 = await tp(); console.log("before", JSON.stringify(t0), show(g.s));
if (!(await flyTo(g, 1942, 3630, { tol: 5, max: 300, still: 2, vmax: 10 }))) throw new Error("not above the pool: " + show(g.s));
console.log("above the pool", g.loops, show(g.s));
await g.steps(["R"], 2); await g.steps([], 10); const t1 = await tp(); console.log("after", JSON.stringify(t1), show(g.s));
const slot = (t1.last + 3) & 3;
if (t1.last === t0.last || t1.x[slot] !== (1942 >> 4) || Math.abs(t1.y[slot] - (3630 >> 5)) > 1) throw new Error("not remembered: " + JSON.stringify(t1));
const fl = g.s.slots.find((o) => o.type === 77 && o.x > 16);
if (!fl || g.s.energy < 200) throw new Error("state: " + show(g.s));
marks.push([g.loops, "remembered above the pool (full flask in the pool)"]);
if (!process.env.DRY) commit("s23_remember", g, PARENT, {
  parent: "s22_pool", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "remember the position above the pool, the full flask left in it (enhanced s6b)",
  route: "flyTo 1942,3630 (tol 5, vmax 10); R x2; idle 10",
  goal: "teleport_last advanced and the newest stored square is the ship's (x 121, y 113 +- 1); a full flask (type 77) in the object list; energy >= 200",
  sensitivity: "none seen",
  hand_tuned: ["point 1942,3630 (enhanced s6b's)", "R for 2 loops, 10 idle loops"],
});
g.kill(); process.exit(0);
