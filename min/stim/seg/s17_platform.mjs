// s17_platform.mjs: segment 17 (parent: s16_terrace). Goal: push down through the yellow platform into the diagonal
// passage, to the bee-room door (enhanced s5b, c61354b6078a.mjs: "pushed down through the yellow platform into the
// diagonal passage; at the bee-room door"). Route: to 2168,3820 on the platform (greedy fork search, as s10), then L
// presses with px held in 2161..2172 until py >= 3868 (through); then the enhanced waypoints 2152,3905 / 2138,3942 /
// 2122,3964 / 2098,3962 / 2069,3960 / 2069,3880 / 2069,3822 (flyTo, still 6).
import { pans, loadTo, segEnd, commit, show, opx, greedy } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s16_terrace"); const g = await loadTo(PARENT); const marks = [];
const tap = async (k, h = 2, w = 2) => { await g.steps([k], h); await g.steps([], w); };
// VIEW PAN (session 12, the reason written down): the birds (type &29, at about 2170..2176,3813..3827, beside the ship's path)
// hit the ship (energy 255 to 68) when the view is at 0; UP x2 keeps them out of the view (checked: no hit). Undone by DOWN x2
// once the ship is through the platform (before the waypoints), so the view is at 0 at the segment's end.
await tap("UP"); await tap("UP"); marks.push([g.loops, "view panned up twice: the birds beside the platform stay out of view"]);
// (23 Nov build: a greedy fork search, seed 1, wandered off to 2165,3965; a plain flyTo reaches the point from the parent end)
if (!(await flyTo(g, 2168, 3820, { tol: 3, max: 400 }))) throw new Error("no platform: " + show(g.s));
marks.push([g.loops, "on the yellow platform"]); console.log("platform", g.loops, show(g.s));
for (let t = 0; t < 6 && g.s.py < 3868; t++) {
  let n = 0; while (g.s.py < 3868 && n++ < 80) { const x = g.s.px; if (x < 2161 || x > 2172) break; await g.step(["L"]); }
  if (g.s.py < 3868) { if (!(await greedy(g, 2168, 3820, { K: 24, L: 16, stages: 40, tol: 3, seed: 2 + t }))) break; }
}
if (g.s.py < 3868) throw new Error("not through the platform: " + show(g.s));
marks.push([g.loops, "through the yellow platform"]); console.log("through", g.loops, show(g.s));
await tap("DOWN"); await tap("DOWN"); marks.push([g.loops, "view panned back to 0 (the birds are behind)"]);
for (const [x, y, tol] of [[2152, 3905, 4], [2138, 3942, 4], [2122, 3964, 4], [2098, 3962, 8], [2069, 3960, 2], [2069, 3880, 4], [2069, 3822, 8]]) {
  if (!(await flyTo(g, x, y, { tol, max: 250, still: 6 }))) throw new Error(`waypoint ${x},${y}: ` + show(g.s));
}
marks.push([g.loops, "at the bee-room door (diagonal passage)"]); console.log("end", g.loops, show(g.s));
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
if (!process.env.DRY) commit("s17_platform", g, PARENT, {
  parent: "s16_terrace", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "push down through the yellow platform into the diagonal passage; at the bee-room door (enhanced s5b)",
  route: "view UP x2 (birds); flyTo 2168,3820 (tol 3, max 400; the greedy search wandered off on this build); L with px 2161..2172 until py 3868; view DOWN x2; flyTo 2152,3905 / 2138,3942 / 2122,3964 / 2098,3962 / 2069,3960 / 2069,3880 / 2069,3822",
  goal: "the last waypoint 2069,3822 reached and nearly still; energy >= 200",
  sensitivity: "the platform's gap (x 2161..2172); the waypoints (enhanced golden track)",
  hand_tuned: ["view UP x2 before the platform and DOWN x2 after it (birds)", "platform point 2168,3820 and gap x 2161..2172, py 3868 (enhanced s5b's)", "seven waypoints (enhanced s5b's goto list)", "flyTo max 400 to the platform point (23 Nov build)"],
});
g.kill(); process.exit(0);
