// s43_red.mjs: segment 43 (parent s42_hole). Enhanced 12801-13427 in one: down the turret's shaft (x 2437) into the passage, east
// under its roof to the hole (x 2464..2476), down to the shaft bottom (2444,2950) beside the RED DOOR (&3d at 2464,2945, data &11:
// kind 1, key 1 = the red/yellow/green key of s38), RCD (&4e) out of the pockets, face east, SPACE: the door's bit 0 clears.
// NOT the door at 2512,2753 (data &71: key 7, which does not exist; the enhanced run only took the RCD out beside it).
// Survival-MPC waypoint runner as s42_hole (the turret &1f at 2440,2496 fires &18 bullets down the shaft: energy-first forks).
// The fire point is fork-picked among x candidates. Env: DRY=1, WPS, RESUME=<keys file from loop 0> (skip the flight), CANDS.
import { loadTo, segEnd, show, opx, pans, commit, pool, checkpoint, SCRATCH } from "./lib.mjs"; import { P, flyTo } from "../ctl.mjs"; import fs from "fs";
const PAR = "s42_hole"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const SPW = 0.05, SH = +(process.env.SH || 20), DRY = !!process.env.DRY, RCD = 0x4e, DX = 2464, DY = 2945;
const WPS = (process.env.WPS || "2425,2650,6;2437,2700,6;2440,2740,6;2484,2775,4").split(";").map((w) => w.split(",").map(Number));
const CANDS = (process.env.CANDS || "2452;2446;2440;2434").split(";").map(Number);
const wp = (t) => t.split(";").map((w) => w.split(",").map(Number)); const WPS2 = wp(process.env.WPS2 || "2463,2800,8;2452,2895,8"), WPS3 = wp(process.env.WPS3 || "2470,2800,10;2486,2776,6");
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const h = (n) => n.toString(16);
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + h(g.s.flags)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
async function door(c) { const dp = await c.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await c.hex(`snapr ${h(P.background_objects_data)} 256`);
  const o = c.s.slots.find((q) => q.type === 0x3d && Math.abs(opx(q)[0] - DX) < 30 && Math.abs(opx(q)[1] - DY) < 60); if (!o) return null;
  return { slot: o.i, x: opx(o)[0], y: opx(o)[1], data: bg[dp[o.i]] }; }
st("start"); let minE = 255;
const balls = (s) => s.slots.filter((o) => o.type === 0x1a && (o.x || o.y)).map((o) => `#${o.i}@${opx(o)}`).join(" ");
async function fly(wps, floor = 250) { for (const [tx, ty, tol = 4] of wps) { let hit = false;
  for (let i = 0; i < 400; i++) {
    const s = g.s; if (Math.abs(s.px - tx) <= tol && Math.abs(s.py - ty) <= tol && (tol > 5 || (Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3))) { hit = true; break; }
    const e0 = s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + SPW * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2; j++) await g.step(MV[b]); minE = Math.min(minE, g.s.energy);
    if (g.s.energy < floor) die("energy lost");
  }
  if (!hit) die(`waypoint ${tx},${ty} not reached in 800 loops`);
  marks.push([g.loops, `waypoint ${tx},${ty}`]); st(`reached ${tx},${ty}`); checkpoint(g, `s43_wp_${tx}_${ty}`); } }
const WI = +(process.env.WI || 0);   // with RESUME: the waypoints before index WI are already flown in the resumed keys
if (process.env.RESUME) { await g.replay(fs.readFileSync(process.env.RESUME).subarray(39 * PARENT)); st("resumed"); }
await fly(WPS.slice(process.env.RESUME ? WI : 0)); const SKIPG = g.s.heldType === RCD;
// on the ledge under the passage's roof (out of the turret's line, above the balls' trigger): the RCD out of the pockets, face east
await g.steps([], 10);
for (let k = 0; k < 8 && g.s.heldType !== RCD; k++) { await g.step(["G"]); await g.steps([], 5); st(`G ${k}: held ${h(g.s.heldType)}`); }
if (g.s.heldType !== RCD) die("RCD not in hand");
marks.push([g.loops, "remote control device in hand"]); checkpoint(g, "s43_rcd");
// down the hole to above the balls' trigger (the first ball is listed with the ship at py 2917)
await fly(WPS2); st("above the shaft bottom"); console.log("door", JSON.stringify(await door(g)));
// the shot: fork each (x, y, n): flyTo x,y for n loops, FUNC if facing west, SPACE, 8 loops; the door's bit 0 must clear
const dive = async (c, x, y, n) => { for (let i = 0; i < n; i++) await flyTo(c, x, y, { tol: 0, max: 1 });
  if (c.s.flags & 0x80) { await c.step(["FUNC"]); await c.step([]); } const at = [c.s.px, c.s.py, h(c.s.flags)]; await c.step(["SPACE"]); await c.steps([], 2); await c.step(["S"]); await c.steps([], 5); return at; };   // S at once: the RCD is lost from the hand in the climb away otherwise
const jobs = []; for (const x of CANDS) for (const y of [2940, 2947]) for (const n of [14, 20, 26]) jobs.push({ x, y, n });
const res = await pool(jobs, async ({ x, y, n }) => { const f = await g.fork(); try { const at = await dive(f, x, y, n); const d = await door(f);
  return { x, y, n, at, data: d && d.data, unlocked: !!d && !(d.data & 1) && f.s.heldType !== RCD && f.s.pockets_used === 3, en: f.s.energy, pk: f.s.pockets_used }; } finally { await f.close(); } }, 8);
for (const r of res) console.log("cand", JSON.stringify(r));
const good = res.filter((r) => r.unlocked && r.en >= 250).sort((a, b) => a.n - b.n)[0]; if (!good) die("no shot unlocks the door");
const d0 = await door(g); const at = await dive(g, good.x, good.y, good.n); marks.push([g.loops - 8, "RCD fired at the red door"]); st("fired+8");
const d1 = await door(g); console.log("door after", JSON.stringify(d1), "balls", balls(g.s)); if (!d1 || (d0 && !(d0.data & 1)) || d1.data & 1) die("door not unlocked on the main line");
marks.push([g.loops, "red door unlocked"]); checkpoint(g, "s43_unlocked");
// away from the hover balls: back up to the ledge, the RCD into the pockets (S)
if (g.s.pockets_used !== 3) die("RCD not pocketed"); await fly(WPS3, 200); if (g.s.pockets_used !== 3) die("pockets");
await g.steps([], 30); st("later"); console.log("door later", JSON.stringify(await door(g)), "balls", balls(g.s));
const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); if (g.s.energy < 200) die("energy");
if (!DRY) commit("s43_red", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, shot: good, waypoints: WPS, min_energy_in_flight: minE, door_data: [d0 ? d0.data : 0x11, d1.data] },
  intent: "enhanced 12801-13427: down the turret's shaft into the passage, east to the hole, down to the shaft bottom beside the red door; RCD out of the pockets, fired at the door: unlocked; RCD pocketed",
  route: "waypoints " + JSON.stringify(WPS) + " (survival MPC by fork, SH=20, 2 loops a decision); 20 idle; G (+5 idle) until the RCD is held; ... see header; shot " + JSON.stringify(good),
  goal: "red door (&3d at 2464,2945) data bit 0 clear (&11 -> &10 or open); RCD pocketed; energy >= 200; pan 0",
  sensitivity: "medium: the MPC dodges the turret's bullets by fork; the fire x is fork-picked",
  hand_tuned: ["MPC horizon SH=20", "waypoint 2470,2743/2470,2800: the hole is at x 2464..2476 (s43_probe2)", "fire x candidates " + JSON.stringify(CANDS)] });
g.kill(); process.exit(0);
