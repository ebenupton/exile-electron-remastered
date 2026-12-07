// s24_fire.mjs: segment 24 (parent s23_remember, 8073). Enhanced 5061-5497 ("paused near the fire on the floating island
// (bird following); in the shaft above the island"; enhanced source 4278cf1189da.mjs). Route: the enhanced waypoints
// 1992,3624 (tol 5) / 2040,3540 (tol 6) / 2072,3448 (tol 4), 12 hover loops at 2072,3448 (the enhanced's mpc hover by the
// fire), then 2069,3400 / 2069,3310 / 2069,3220 (tol 4). Goal: at 2069,3220 (the shaft above the island), energy >= 200.
import { pans, loadTo, segEnd, commit, show } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s23_remember"); const g = await loadTo(PARENT); const marks = [];
const log = (t) => console.log(String(g.loops).padStart(5), t, show(g.s));
for (const [x, y, tol] of [[1992, 3624, 5], [2040, 3540, 6], [2072, 3448, 4]]) { if (!(await flyTo(g, x, y, { tol, max: 300 }))) throw new Error(`waypoint ${x},${y}: ` + show(g.s)); log(`wp ${x},${y}`); }
for (let i = 0; i < 12; i++) await g.step([]);
log("hovered by the fire");
marks.push([g.loops, "hovered by the fire"]);
for (const [x, y, tol] of [[2069, 3400, 4], [2069, 3310, 4], [2069, 3220, 4]]) { if (!(await flyTo(g, x, y, { tol, max: 300 }))) throw new Error(`waypoint ${x},${y}: ` + show(g.s)); log(`wp ${x},${y}`); }
marks.push([g.loops, "in the shaft above the floating island"]);
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
commit("s24_fire", g, PARENT, { parent: "s23_remember", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g) },
  intent: "paused near the fire on the floating island (bird following); in the shaft above the island (enhanced 5061-5497)",
  route: "flyTo 1992,3624 (tol 5) / 2040,3540 (tol 6) / 2072,3448 (tol 4); 12 idle loops by the fire; flyTo 2069,3400 / 2069,3310 / 2069,3220 (tol 4)",
  goal: "at 2069,3220 (within 4), energy >= 200", sensitivity: "the fire and the floating island (their hazards are timed; the enhanced's mpc hover was 12 loops)",
  hand_tuned: ["the enhanced's six waypoints", "12 idle loops by the fire (enhanced's mpc hover)"] });
g.kill(); process.exit(0);
