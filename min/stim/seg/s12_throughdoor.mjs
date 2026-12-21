// s12_throughdoor.mjs: segment 12 (parent: s11_greendoor). Goal: down the hole, through the place of the destroyed green
// door, into the passage below (enhanced s3d: "through door, in passage below").
// The turret over the hole (&1f at 2440,2496) fires at random while the ship is in its sight (see s11): so the ship FLIES
// west (flyTo, speed up to 60) to the hole's edge, dives (L) down the hole and through the door's place, and goes round
// the passage by waypoints (the enhanced golden track, samples 2350-2450). The start delay and the flight speed are
// chosen by a fork search: the candidate that reaches the last waypoint soonest with energy 255 is played.
import { loadTo, commit, show } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = +(process.env.PARENT || 3599); const g = await loadTo(PARENT); const marks = [];
const EDGE = [2446, 2540], HOLEX = 2438, THROUGH = 2740;
const WP = [[2492, 2772, 6], [2440, 2818, 6], [2403, 2816, 6]];
async function attempt(f, { d, vmax }, mk = null) {
  await f.steps([], d);
  await flyTo(f, EDGE[0], EDGE[1], { tol: 8, still: 60, vmax, max: 200 });
  if (mk) mk.push([f.loops, "flew west to the hole (turret over it)"]);
  // the dive: L down the hole, px steered to the hole's x, slowed before the door's place
  let n = 0; while (n++ < 200 && f.s.py < THROUGH - 30) { const s = f.s; const k = []; const wy = Math.min(50, 0.8 * (THROUGH - s.py) + 10); if (s.vy < wy - 2) k.push("L"); else if (s.vy > wy + 6) k.push("P"); const wx = (HOLEX - s.px) * 0.8; if (s.vx < wx - 2) k.push("W"); else if (s.vx > wx + 2) k.push("Q"); await f.step(k); }
  if (!(await flyTo(f, 2437, THROUGH, { tol: 5, max: 150, still: 6 }))) return { ok: false, why: "door's place not passed: " + show(f.s) };
  if (mk) mk.push([f.loops, "through the green door's place"]);
  for (const [x, y, tol] of WP) if (!(await flyTo(f, x, y, { tol, max: 250, still: 6 }))) return { ok: false, why: `waypoint ${x},${y}: ` + show(f.s) };
  return { ok: f.s.energy === 255, why: show(f.s), loops: f.loops };
}
const cands = []; for (const d of [0, 2, 4, 6, 8, 10, 12, 16]) for (const vmax of [60, 40, 30]) cands.push({ d, vmax });
const res = [];
for (let i = 0; i < cands.length; i += 8) res.push(...await Promise.all(cands.slice(i, i + 8).map(async (c) => { const f = await g.fork(); try { return await attempt(f, c); } finally { await f.close(); } })));
let best = -1; res.forEach((r, i) => { console.log(JSON.stringify(cands[i]), r.ok ? "ok" : "--", r.loops ?? "", r.why); if (r.ok && (best < 0 || r.loops < res[best].loops)) best = i; });
if (best < 0) throw new Error("no clean candidate");
console.log("chosen", JSON.stringify(cands[best]));
const r = await attempt(g, cands[best], marks); if (!r.ok || r.loops !== res[best].loops) throw new Error("the chosen candidate did not repeat: " + r.why);
marks.push([g.loops, "in the passage below the green door"]);
console.log("end", g.loops, show(g.s));
if (!process.env.DRY) commit("s12_throughdoor", g, PARENT, {
  parent: "s11_greendoor", start: PARENT, marks,
  intent: "down the hole and through the destroyed green door into the passage below (enhanced s3d)",
  route: `idle ${cands[best].d}; flyTo the hole's edge 2446,2540 (speed up to ${cands[best].vmax}); dive (L) down the hole; flyTo 2437,2740 / 2492,2772 / 2440,2818 / 2403,2816`,
  goal: "within 6 px of 2403,2816 (the foot of the north-west diagonal passage), energy 255",
  sensitivity: "the door must be gone (segment 11); the turret over the hole fires at random (about 7% a loop in its sight): delay and speed picked by a fork search, and any change of timing before this point changes which candidates are clean; the waypoints",
  hand_tuned: ["the hole's edge 2446,2540, the hole's x 2438, dive speed up to 50 slowed toward the door's place (2740)", "the four waypoints (enhanced golden track, samples 2350-2450), tol 5-6, still 6", "search: idle 0..16 x speed 60/40/30, soonest at the last waypoint with energy 255"],
});
g.kill(); process.exit(0);
