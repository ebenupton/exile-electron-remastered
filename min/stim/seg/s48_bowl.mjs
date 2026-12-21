// s48_bowl.mjs: segment 48 (parent s47_piano: ship on the alcove floor 2606,2986, piano pushed west to 2575). Enhanced 14001-14141:
// L+W sinks the ship through the soft floor in the alcove's right corner (py > 3030); survival MPC through the bowl chamber (its floor is at py 3071: a hover point 2650,3056 tol 6 was not held) by 2655,3040,
// then up the column (x 2647 here: 2648,2990 / 2648,2925, tol 8) into the two-transporter room 2612,2916. No pan.
import { loadTo, segEnd, show, opx, pool, pans, commit, checkpoint } from "./lib.mjs";
const PAR = process.env.PAR || "s47_piano"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const SH = +(process.env.SH || 20), FLOOR = +(process.env.FLOOR || 200), h = (n) => n.toString(16);
const WPS = (process.env.WPS || "2655,3040,8;2648,2990,8;2648,2925,8;2612,2916,6").split(";").map((w) => w.split(",").map(Number));
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const near = (s) => s.slots.filter((o) => o.i !== s.player && o.type && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 200).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}e${o.energy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + h(g.s.flags), "|", near(g.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
let minE = 255; st("start");
for (let i = 0; i < 80 && g.s.py <= 3030; i++) { await g.step(["L", "W"]); minE = Math.min(minE, g.s.energy); } if (g.s.py <= 3030) die("not through the soft floor"); marks.push([g.loops, "sank through the soft floor in the alcove's right corner"]); st("through the floor");
for (const [tx, ty, tol = 5] of WPS) { let hit = false;
  for (let i = 0; i < 200; i++) { const s = g.s; if (Math.abs(s.px - tx) <= tol && Math.abs(s.py - ty) <= tol && Math.abs(s.vx) <= 6 && Math.abs(s.vy) <= 6) { hit = true; break; }
    const e0 = s.energy; const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + 0.05 * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((v, k) => { if (v < res[b]) b = k; });
    for (let j = 0; j < 2; j++) { await g.step(MV[b]); minE = Math.min(minE, g.s.energy); } if (i % 10 === 0) st("  fly");
    if (g.s.energy < FLOOR) die("energy lost"); }
  if (!hit) die(`waypoint ${tx},${ty} not reached`); marks.push([g.loops, `waypoint ${tx},${ty}`]); st(`reached ${tx},${ty}`); checkpoint(g, `s48_${tx}_${ty}`); }
for (let i = 0; i < 30; i++) { await g.step([]); minE = Math.min(minE, g.s.energy); } st("settled 30"); if (g.s.energy < FLOOR) die("energy at rest");
const pn = await pans(g); if (pn.x || pn.y) die("pan not 0");
if (!process.env.DRY) commit("s48_bowl", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, waypoints: WPS, min_energy: minE },
  intent: "enhanced 14001-14141: sank through the soft floor in the alcove's right corner; into the bowl chamber; up the column into the two-transporter room",
  route: "L+W until py > 3030; survival MPC by fork (SH " + SH + ", 2 loops a decision) through " + JSON.stringify(WPS) + "; 30 idle",
  goal: "ship at rest in the two-transporter room (2612,2916), energy >= " + FLOOR + ", pan 0", sensitivity: "medium: MPC on the exact state; anything listed in the passage",
  hand_tuned: ["waypoints (the enhanced route's), tolerance 5", "MPC horizon " + SH] });
g.kill(); process.exit(0);
