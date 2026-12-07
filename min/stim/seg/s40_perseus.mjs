// s40_perseus.mjs: segment 40 (parent s39_surface), the generic survival-MPC waypoint runner (copied from s39_surface.mjs). Enhanced 9711-10583 (source 71ed0e13419a.mjs): east along the surface in the wind
// toward the Pericles, WITHOUT the enhanced near-death (the turret at the landing gear). Closed loop, by fork: each loop the ship
// tries MV moves, each held SH loops in its own fork; cost = distance to the target (x and y, y weighted 1/2) + 4 x energy lost
// + 0.5 x speed at the end + 0.05 x move length; the cheapest move is played for 2 loops (energy-first, as s38's survival MPC).
// Stages: TX/TY are the waypoints (env WPS = "x,y;x,y;..."). No pans. Dies on energy < FLOOR or a stall (60 loops).
import { loadTo, segEnd, show, opx, pans, commit, pool } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PAR = process.env.PAR || "s39_surface"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const SPW = +(process.env.SPW || 0.5), SH = +(process.env.SH || 30), FLOOR = +(process.env.FLOOR || 100), DRY = !!process.env.DRY;
const WPS = (process.env.WPS || "2502,1898").split(";").map((w) => w.split(",").map(Number));
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const st = (m) => console.log(m, g.loops, show(g.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
let minE = 255, le = g.s.energy;
st("start");
for (const [tx, ty] of WPS) {
  let stall = 0;
  for (let i = 0; i < 400; i++) {
    const s = g.s; if (Math.abs(s.px - tx) <= 4 && Math.abs(s.py - ty) <= 4 && Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3) break;
    const e0 = s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + SPW * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2; j++) { await g.step(MV[b]); minE = Math.min(minE, g.s.energy); }
    if (g.s.energy < le) st(`  ENERGY ${le} > ${g.s.energy}`); le = g.s.energy;
    if (i % 5 === 0) st(`  to ${tx},${ty} ${JSON.stringify(MV[b])} cost ${res[b].toFixed(1)}`);
    if (g.s.energy < FLOOR) die("energy floor");
    stall = Math.abs(g.s.px - tx) + Math.abs(g.s.py - ty) < 1 ? stall + 1 : 0; if (stall > 60) die("stall");
  }
  marks.push([g.loops, `waypoint ${tx},${ty}`]); st(`reached ${tx},${ty}`);
}
const pn = await pans(g); if (pn.x || pn.y) die("pan not 0");
st("end");
if (!DRY) commit(process.env.NAME || "s40_perseus", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, min_energy: minE, waypoints: WPS, mpc: { SH, FLOOR } },
  intent: "north from the Pericles floor to the Perseus switch area (enhanced 11831 at 2502,1898), survival MPC",
  route: "waypoints " + JSON.stringify(WPS) + "; survival MPC by fork (each move held SH=" + SH + " loops; cost = distance + 4 x energy lost + speed; 2 loops played)",
  goal: "reach the waypoints; energy >= FLOOR (" + FLOOR + ") throughout; view pan 0",
  sensitivity: "high: the wind and the turret; every loop's move is fork-picked on the exact state",
  hand_tuned: ["MPC horizon SH=" + SH, "energy floor " + FLOOR, "moves: the nine constant key sets", "2 loops played per decision"] });
g.kill(); process.exit(0);
