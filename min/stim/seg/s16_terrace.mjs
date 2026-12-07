// s16_terrace.mjs: segment 16 (parent: s15_cavern). Goal: down through the large cavern to the imps' terrace (enhanced
// s5a, b47a15502104.mjs: "down through the cavern to the imps' terrace"). Route: no view pan (session 12: the enhanced route's UP x2 had no reason here and left the ship off the picture), then flyTo the enhanced
// golden track's point 2222,3830 (the terrace), by greedy fork search, then settle.
import { pans, loadTo, segEnd, commit, show, opx, greedyE } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s15_cavern"); const g = await loadTo(PARENT); const marks = [];
// a plain flyTo stalls on the cavern floor (the ship bounces at py 3426..3445); a seeded greedy fork search (as s10)
// finds the way down to the enhanced terrace point 2222,3830
const near = (s) => Math.hypot(s.px - 2222, s.py - 3830) <= 4 && Math.abs(s.vx) <= 2 && Math.abs(s.vy) <= 2;
if (!(await greedyE(g, 2222, 3830, { K: 24, L: 20, stages: +(process.env.STAGES || 40), seed: +(process.env.SEED || 1), done: near }))) throw new Error("no way to the terrace: " + show(g.s));
marks.push([g.loops, "on the imps' terrace"]);
console.log("terrace", g.loops, show(g.s));
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
console.log("end", g.loops, show(g.s));
if (!process.env.DRY) commit("s16_terrace", g, PARENT, {
  parent: "s15_cavern", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "down through the large cavern to the imps' terrace (enhanced s5a)",
  route: "no pan; energy-first greedy fork search (greedyE, seed 1, 24 x 20 per stage) until within 4 px of 2222,3830 and speed <= 2; no idle settle (idling falls 20 px in 30 loops)",
  goal: "within 5 px of 2222,3830 and nearly still",
  sensitivity: "the waypoints (enhanced golden track); the imps are not engaged",
  hand_tuned: ["no pans", "done = within 4 px and speed <= 2 (greedy stopped at the first stage within 6 px, moving fast: it overshot to 2247,3851 at speed 45)", "terrace point 2222,3830 (enhanced s5a's last waypoint); greedy seed 1, 24 x 20, 40 stages"],
});
g.kill(); process.exit(0);
