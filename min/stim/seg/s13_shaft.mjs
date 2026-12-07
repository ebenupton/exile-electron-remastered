// s13_shaft.mjs: segment 13 (parent: s12_throughdoor). Goal: climb the north-west diagonal passage,
// step into the long shaft and fall to its foot; remember there (enhanced s3e, s3g, s4a's first mark).
// Route: no view pan (session 12: the enhanced route's UP x3 had no reason on this build and left the ship off the picture);
// flyTo up the diagonal by waypoints (enhanced golden track, samples 2475-2650); then west over the shaft's mouth and
// fall, px held in the shaft's width by Q/W, the fall speed held to 52 by P (at 64 the ship strikes the shaft's sides
// at py 3189 and 3852 and loses 72 and 32; at 44 it comes to rest on a ledge at 2315,3850); at the foot (py unchanged
// for 12 loops, py >= 4190) R.
import { loadTo, commit, show, opx, pans } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = 3876; const g = await loadTo(PARENT); const marks = [];
const WP = [[2394, 2799, 6], [2371, 2752, 6], [2345, 2700, 6], [2336, 2675, 6], [2312, 2640, 5]];
for (const [x, y, tol] of WP) if (!(await flyTo(g, x, y, { tol, max: 250, still: 6 }))) throw new Error(`waypoint ${x},${y}: ` + show(g.s));
marks.push([g.loops, "top of north-west diagonal passage"]); console.log("top", g.loops, show(g.s));
const VCAP = +(process.env.VCAP || 52); const SX = 2308, top = g.s.py; let n = 0, last = -1, same = 0, minE = 255; const tr = [];
while (n++ < 1500) {
  const s = g.s; await g.step((s.px > SX + 3 ? ["Q"] : s.px < SX - 3 ? ["W"] : []).concat(s.vy > VCAP ? ["P"] : []));
  if (process.env.DBG && g.s.energy < s.energy) console.log("hit", g.loops, show(s), "->", show(g.s), g.s.slots.filter((o) => o.type && o.i !== g.s.player && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 120).map((o) => `t${o.type.toString(16)}@${opx(o)}`).join(" "));
  if (n % 40 === 0) tr.push(`${g.s.px},${g.s.py}/${g.s.vy}/${g.s.energy}`); minE = Math.min(minE, g.s.energy);
  if (marks.length === 2 && g.s.py > top + 60) marks.push([g.loops, "stepped into long shaft"]);
  if (g.s.py === last && g.s.py > top + 300) { if (++same > 12) break; } else same = 0; last = g.s.py;
}
console.log(tr.join(" ")); console.log("foot", g.loops, show(g.s), "min energy", minE, g.s.slots.filter((o) => o.type && o.i !== g.s.player && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 150).map((o) => `t${o.type.toString(16)}@${opx(o)}`).join(" "));
if (g.s.py < 4190) throw new Error("not at the foot: " + show(g.s));
marks.push([g.loops, "bottom of long shaft"]);
await g.steps(["R"], 2); await g.steps([], 6); marks.push([g.loops, "remembered at shaft bottom"]);
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
console.log("end", g.loops, show(g.s));
if (!process.env.DRY) commit("s13_shaft", g, PARENT, {
  parent: "s12_throughdoor", start: PARENT, marks,
  intent: "pan up, climb the north-west diagonal passage, fall down the long shaft, remember at its foot (enhanced s3e, s3g)",
  route: "no pan; flyTo 2394,2799 / 2371,2752 / 2345,2700 / 2336,2675 / 2312,2640; then px held to 2308 +- 3 and the fall speed to 52 (P) while falling; R at the foot",
  goal: "at rest at the foot (py >= 4190); energy >= 200; R pressed",
  sensitivity: "the shaft's x (2308) and the fall speed (wall strikes at 64, a ledge at 3850 catches a slow ship); the waypoints",
  extra: { pan_offsets_at_end: await pans(g) },
  hand_tuned: ["fall speed cap 52 (64: strikes cost 104; 44: stops on the ledge at 3850; 36 also reaches the foot, 50 loops later)", "the five waypoints (enhanced golden track, samples 2475-2650)", "shaft x 2308 +- 3 (enhanced golden track)", "foot: py unchanged for 12 loops"],
});
g.kill(); process.exit(0);
