// s37_gap.mjs: segment (parent s36_cavern). Enhanced 8831-9161: under the surface to the gap beside the red key slab (1031,2572). The enhanced UP x2 pan (to keep the white-bird flock of square (&47,&59), 5 birds, from spawning) is NOT made: this view is 4 rows high and its bottom stays above row 89 (view_rows), so the flock square never enters it.
// Closed loop: plain flyTo through the enhanced route's waypoints; dies on any energy loss, on a white bird (&2f) in the object list,
// or on a view pan. No pans: the view's rows are recorded (view_rows: least top and greatest bottom row of the 4-row view) to show what it took in.
import { loadTo, segEnd, show, opx, pans, commit } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const NAME = "s37_gap", PAR = "s36_cavern"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const WPS = [[1300, 2670, 6], [1200, 2678, 6, "lowest point, above the flock"], [1120, 2640, 6], [1060, 2585, 5], [1031, 2572, 3, "at the gap beside the red key slab"]];
const st = (m) => console.log(m, g.loops, show(g.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
let top = 1e9, bot = -1e9; const watch = async () => { if (g.s.energy < 255) die("energy lost"); if (g.s.slots.some((o) => o.type === 0x2f && (o.x || o.y))) die("a white bird is listed");
  const b = await g.hex("snap c9 2"); const r = b[1] + b[0] / 256; top = Math.min(top, r); bot = Math.max(bot, r + 4); };

for (const [x, y, tol, mark] of WPS) { let ok = false; for (let i = 0; i < 250 && !ok; i++) { ok = await flyTo(g, x, y, { tol, max: 1, still: 6 }); await watch(); } if (!ok) die(`waypoint ${x},${y}`); st(`wp ${x},${y}`); if (mark) marks.push([g.loops, mark]); }
const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); if (g.s.pockets_used !== 3) die("pockets");
console.log("view rows", top.toFixed(2), bot.toFixed(2));
if (!process.env.DRY) commit(NAME, g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, view_rows: [+top.toFixed(2), +bot.toFixed(2)] },
  intent: "Enhanced 8831-9161: under the surface to the gap beside the red key slab (1031,2572). The enhanced UP x2 pan (to keep the white-bird flock of square (&47,&59), 5 birds, from spawning) is NOT made: this view is 4 rows high and its bottom stays above row 89 (view_rows), so the flock square never enters it.",
  route: "flyTo (tol, still 6) through " + WPS.map(([x, y, t]) => `${x},${y}(${t})`).join(" "),
  goal: "at the last waypoint; energy 255 at every loop; no &2f in the object list at any loop; pockets 3; view pan 0",
  sensitivity: "low: nothing on this leg touched the ship; the flight is reactive",
  hand_tuned: ["the waypoints and tolerances (the enhanced route's)"] });
g.kill(); process.exit(0);
