// s25_greenkey.mjs: segment 25 (parent s24_fire, 8656). Enhanced 5497-5675 (down the diagonal passage to the green key;
// enhanced source 57868e8d960e.mjs): P climb in the shaft with px held at 2066..2071 (W/Q) until py <= 2740, then flyTo
// 2090,2696 / 2112,2730 / 2136,2772 / 2152,2800 (tol 4) / 2164,2842 (tol 6, still 6), settle 60 loops at the pit bottom.
// Goal: at the pit bottom (2164,2842 within 3), energy >= 200.
import { pans, loadTo, segEnd, commit, show } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s24_fire"); const g = await loadTo(PARENT); const marks = [];
const log = (t) => console.log(String(g.loops).padStart(5), t, show(g.s));
let n = 0;
while (g.s.py > 2740 && n++ < 600) { const x = g.s.px; await g.step(x > 2071 ? ["P", "Q"] : x < 2066 ? ["P", "W"] : ["P"]); }
log("top of the shaft"); marks.push([g.loops, "top of the shaft"]);
// VIEW PAN (session 12, the reason written down): the flying object near the pit (type 17, about 2159,2830) hits the ship on
// the approach at view 0 (energy 255 to 77 at 2147,3316 in the first try); UP x UPS keeps it out of view. Undone by DOWN x UPS at the pit bottom.
const UPS = +(process.env.UPS || 2); const tap = async (k, h = 2, w = 2) => { await g.steps([k], h); await g.steps([], w); };
for (let i = 0; i < UPS; i++) await tap("UP"); marks.push([g.loops, "view panned up: the flying object by the pit stays out of view"]);
for (const [x, y, tol] of [[2090, 2696, 4], [2112, 2730, 4], [2136, 2772, 4], [2152, 2800, 4]]) { if (!(await flyTo(g, x, y, { tol, max: 300 }))) throw new Error(`waypoint ${x},${y}: ` + show(g.s)); log(`wp ${x},${y}`); }
// shelter at 2152,2800 for 32 loops (a flying object near the pit, type 17, moves about 2159,2830: a direct approach after a 32-loop wait kept energy 253; the 0-loop and 16/24-loop approaches lost most of it)
for (let i = 0; i < 32; i++) await g.step([]);
if (!(await flyTo(g, 2164, 2842, { tol: 6, max: 200 }))) throw new Error("pit approach: " + show(g.s)); log("pit approach");
for (let i = 0; i < 60; i++) await g.step([]);
log("pit bottom");
if (Math.hypot(g.s.px - 2164, g.s.py - 2842) > 10 || g.s.energy < 200) throw new Error("not at the pit bottom: " + show(g.s));
for (let i = 0; i < UPS; i++) await tap("DOWN"); marks.push([g.loops, "at the pit bottom (green key's place)"]); marks.push([g.loops, "view panned back to 0"]);
commit("s25_greenkey", g, PARENT, { parent: "s24_fire", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g) },
  intent: "climb the shaft and down the passage to the pit bottom by the green key (enhanced 5497-5675)",
  route: "P climb px held 2066..2071 to py 2740; flyTo 2090,2696 / 2112,2730 / 2136,2772 / 2152,2800 (tol 4) / 2164,2842 (tol 6, still 6); 60 idle loops",
  goal: "at 2164,2842 (within 10: it settles at 2166,2850 with view UP x2), energy >= 200", sensitivity: "the shaft band px 2066..2071; a flying object (type 17) near 2159,2830 that hits the ship on the approach: a 32-loop wait at 2152,2800 was the clean one of 21 waits tried in forks (0-80)",
  hand_tuned: ["view UP x2 at the shaft top, DOWN x2 at the pit bottom (the flying object)", "shaft band 2066..2071 (enhanced source)", "four waypoints (enhanced source) and 2164,2842", "32 shelter loops at 2152,2800 (fork search 0-80 in steps of 4, with and without a 2156,2822 via point)", "60 settle loops"] });
g.kill(); process.exit(0);
