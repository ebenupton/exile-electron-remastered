// s32_shaft.mjs: segment 32 (parent s31_pistol). Enhanced 7742-8016 (source 1546f1409f6e.mjs), to its "top of shaft" checkpoint:
// out of the small craft, west along the cavern, up the long shaft at x 2066..2071 to the corridor junction (py <= 2740). No pans.
import { loadTo, segEnd, show, opx, pans, commit } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s31_pistol"); const g = await loadTo(PARENT); const marks = [];
const near = (s, r = 120) => s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < r).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "|", near(g.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
st("start");
const WPS = (process.env.WPS ? JSON.parse(process.env.WPS) : [[2166, 3662, 4], [2132, 3690, 5], [2078, 3660, 5], [2040, 3626, 5], [2040, 3540, 6], [2070, 3445, 5], [2069, 3330, 3]]);
for (const [x, y, tol] of WPS) { const ok = await flyTo(g, x, y, { tol, still: 6, max: 400 }); st(`wp ${x},${y} ${ok}`); if (!ok) die("waypoint"); }
marks.push([g.loops, "at the foot of the long shaft"]);
let le = g.s.energy, n = 0, stall = 0, ly = g.s.py;
while (g.s.py > 2960 && n++ < 900) { const x = g.s.px; await g.step(x > 2071 ? ["P", "Q"] : x < 2066 ? ["P", "W"] : ["P"]);
  if (g.s.energy < le) st(`  hit e${le}>${g.s.energy}`); le = g.s.energy; if (n % 50 === 0) st("  climb"); }
st("climbed"); { const ok = await flyTo(g, 2070, 2700, { tol: 4, max: 300 }); if (!ok) die("the shaft top"); }
st("top of shaft"); if (g.s.py > 2740) die("the climb");
marks.push([g.loops, "top of the shaft (corridor junction)"]);
if (g.s.energy < 240) die("energy"); { const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); }
if (!process.env.DRY) commit("s32_shaft", g, PARENT, { parent: "s31_pistol", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g) },
  intent: "enhanced 7742-8016 to its top-of-shaft checkpoint: out of the small craft and up the long shaft to the corridor junction",
  route: `flyTo (tol, still 6) ${JSON.stringify(WPS)}; then P (with Q east of 2071, W west of 2066) until py <= 2960; flyTo 2070,2700 (tol 4, to rest)`,
  goal: "at rest at 2070,2700 (tol 4) at the shaft top, energy >= 240, view pan 0",
  sensitivity: "open flying; nothing touched the ship",
  hand_tuned: ["the enhanced route's waypoints and shaft band 2066..2071"] });
g.kill(); process.exit(0);
