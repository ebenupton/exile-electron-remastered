// s22_pool.mjs: segment 22 (parent: s21_carry, 6,612). Goal: the flask in the pool, full (type &4d = 77) (enhanced s6a/s6b:
// "flask filled in the pool", "full flask left at the pool").
// Route: the enhanced goto list as flyTo waypoints (still 6, vmax 12) as far as the ledge east of the pool: 2186,3812 /
// 2188,3700 / 2132,3688 / 2076,3662 / 2040,3624 / 1962,3624. The enhanced run then flew down into the pool with the flask;
// here that wedges (the pool's shaft is as narrow as the gap of s21: the ship stops at 1937,3639 with the flask on the
// ledge). Instead the flask is dropped down the shaft: fly west (Q only, so the ship faces west and the flask is 4 px
// behind the ship's x), height held at py 3624, M when the flask's x <= 1942. It falls into the water and fills.
// (Measured in forks: any drop x from 1936 to 1950 ends with a full flask afloat at about 1936..1948, 3712.)
import { pans, loadTo, segEnd, commit, show, opx } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s21_carry"); const g = await loadTo(PARENT); const marks = []; const FL = 76, FULL = 77, HY = 3624, FX = 1942;
const fl = (s) => s.slots.find((o) => (o.type === FL || o.type === FULL) && o.i !== s.player && o.x > 16);
for (const [x, y, tol] of [[2186, 3812, 4], [2188, 3700, 5], [2132, 3688, 5], [2076, 3662, 5], [2040, 3624, 4], [1962, 3624, 4]]) {
  const ok = await flyTo(g, x, y, { tol, max: 300, still: 6, vmax: 12 });
  console.log("wp", x, y, ok, g.loops, show(g.s));
  if (g.s.heldType !== FL) throw new Error(`flask lost at ${x},${y}: ` + show(g.s));
  if (!ok && Math.hypot(g.s.px - x, g.s.py - y) > 10) throw new Error(`waypoint ${x},${y}: ` + show(g.s));
}
marks.push([g.loops, "on the ledge east of the pool with the flask"]);
let dropped = 0;
for (let i = 0; i < 150 && !dropped; i++) { const s = g.s; const k = []; const o = fl(s);
  if (s.vx > -6) k.push("Q"); if (s.py + s.vy * 0.5 > HY) k.push("P");
  if (o && (s.flags & 128) && opx(o)[0] <= FX) { k.push("M"); dropped = 1; }
  await g.step(k); }
for (let i = 0; i < 4 && g.s.heldType === FL; i++) { const s = g.s; const k = []; if (s.py + s.vy * 0.5 > HY) k.push("P"); await g.step(k); }
if (!dropped || g.s.heldType === FL) throw new Error("not dropped: " + show(g.s));
marks.push([g.loops, "flask dropped down the pool's shaft"]); console.log("dropped", g.loops, show(g.s), fl(g.s) && opx(fl(g.s)));
// stop the ship's drift, hold the height, and wait for the flask to fill and come to rest
let n = 0, rest = 0; while (rest < 10 && n++ < 300) { const s = g.s; const k = []; if (s.vx < -1) k.push("W"); else if (s.vx > 1) k.push("Q"); if (s.py + s.vy * 0.5 > HY) k.push("P"); await g.step(k);
  const o = fl(g.s); rest = o && o.type === FULL && Math.abs(o.vy) <= 2 && opx(o)[1] > 3690 ? rest + 1 : 0; }
const o = fl(g.s); console.log("end", g.loops, show(g.s), o && `flask t${o.type.toString(16)}@${opx(o)}`);
if (!o || o.type !== FULL || opx(o)[1] < 3690) throw new Error("flask not full in the pool: " + show(g.s));
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
marks.push([g.loops, "flask full, afloat in the pool"]);
if (!process.env.DRY) commit("s22_pool", g, PARENT, {
  parent: "s21_carry", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "carry the empty flask from the alcove up and west to the pool, drop it down the pool's shaft, where it fills (enhanced s6a and the first half of s6b)",
  route: "flyTo (vmax 12, still 6) 2186,3812 / 2188,3700 / 2132,3688 / 2076,3662 / 2040,3624 / 1962,3624; Q with py held at 3624 until the flask's x <= 1942, facing west; M; hold until the flask is full and at rest",
  goal: "a full flask (type 77) at rest below y 3690 (in the pool); ship not holding; energy >= 200",
  sensitivity: "the flask in hand at every waypoint; the drop x (any of 1936..1950 worked); carrying it down the shaft wedges (not used); the bird near the pool (not met when built)",
  hand_tuned: ["the six waypoints and tolerances (enhanced s6a's goto list, less its last two)", "vmax 12, still 6", "drop: py 3624, flask x <= 1942, westward speed 6", "rest: full, |vy| <= 2, y > 3690 for 10 loops"],
});
g.kill(); process.exit(0);
