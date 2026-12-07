// s42_hole.mjs: segment 42 (parent s41_doors). Enhanced 12107-12801 (source caaae9ffa967.mjs): from under the Perseus (2502,2002) down
// east of the Pericles, west along the ground past the landing gear, and down the hole to 2384,2650. Survival-MPC waypoint runner
// (as s39/s40): each decision tries MV moves, each held SH loops in its own fork (at most 8 live); cost = distance (y weighted 1/2)
// + 4 x energy lost + SPW x speed + 0.05 x keys; the cheapest is played 2 loops. Waypoints env WPS = "x,y,tol;..." (tol > 5: a via
// point, no speed test). Run as committed: SH=20 SPW=0.05. No pans. Dies on energy < FLOOR, a stall, or a waypoint not reached in 800 loops
// (a first list with 2650,2470,8 and 2500,2500,8 timed out twice unnoticed: the ship sat at 2659,2471 and under a ledge at 2498,2536).
import { loadTo, segEnd, show, opx, pans, commit, pool } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PAR = process.env.PAR || "s41_doors"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const SPW = +(process.env.SPW || 0.05), SH = +(process.env.SH || 20), FLOOR = +(process.env.FLOOR || 100), DRY = !!process.env.DRY;
const WPS = (process.env.WPS || "2520,2100,12;2600,2250,12;2650,2380,12;2655,2465,10;2590,2485,10;2500,2530,10;2384,2650,5").split(";").map((w) => w.split(",").map(Number));
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const st = (m) => console.log(m, g.loops, show(g.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
let minE = 255, le = g.s.energy;
st("start");
for (const [tx, ty, tol = 4] of WPS) {
  let stall = 0, hit = false;
  for (let i = 0; i < 400; i++) {
    const s = g.s; if (Math.abs(s.px - tx) <= tol && Math.abs(s.py - ty) <= tol && (tol > 5 || (Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3))) { hit = true; break; }
    const e0 = s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + SPW * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2; j++) { await g.step(MV[b]); minE = Math.min(minE, g.s.energy); }
    if (g.s.energy < le) st(`  ENERGY ${le} > ${g.s.energy}`); le = g.s.energy;
    if (i % 10 === 0) st(`  to ${tx},${ty} ${JSON.stringify(MV[b])} cost ${res[b].toFixed(1)}`);
    if (g.s.energy < FLOOR) die("energy floor");
    stall = Math.abs(g.s.px - tx) + Math.abs(g.s.py - ty) < 1 ? stall + 1 : 0; if (stall > 60) die("stall");
  }
  if (!hit) die(`waypoint ${tx},${ty} not reached in 800 loops`);
  marks.push([g.loops, `waypoint ${tx},${ty}`]); st(`reached ${tx},${ty}`);
}
const pn = await pans(g); if (pn.x || pn.y) die("pan not 0");
st("end");
if (!DRY) commit(process.env.NAME || "s42_hole", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, min_energy: minE, waypoints: WPS, mpc: { SH, FLOOR } },
  intent: "enhanced 12107-12801: down through the Perseus floor door, then to the hole at 2384,2650 (past the turret), survival MPC",
  route: "waypoints " + JSON.stringify(WPS) + "; survival MPC by fork (each move held SH=" + SH + " loops; cost = distance + 4 x energy lost + speed; 2 loops played)",
  goal: "reach the waypoints; energy >= FLOOR (" + FLOOR + ") throughout; view pan 0",
  sensitivity: "medium: every loop's move is fork-picked on the exact state",
  hand_tuned: ["MPC horizon SH=" + SH, "energy floor " + FLOOR, "moves: the nine constant key sets", "2 loops played per decision"] });
g.kill(); process.exit(0);
