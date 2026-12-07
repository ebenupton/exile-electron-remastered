// s45_robot.mjs: segment 45 (parent s44_balls, end 17,712 on the ledge 2491,2773). Enhanced 13427-13777: down the hole to the shaft
// bottom (2442,2962) beside the red door (&3d at 2464,2945, shot open in s43); R (remember); G until the grenade (&50) is in hand;
// through the red door to 2484,2960 (the magenta robot &1c wakes in the passage), back to 2442,2962; SPACE arms the grenade in hand;
// hold d loops; M drops it, T on the next loop; 150 idle. The drop delay d is fork-picked (candidates on the exact state).
// Survival MPC flight as s43 (energy floor 200). Env: DRY=1 (no commit), DS="50,56,...".
import { loadTo, segEnd, show, opx, pool, pans, commit } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PAR = "s44_balls"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const SPW = 0.05, SH = 20, GRN = 0x50, ROBOTS = [0x1c, 0x1d], DX = 2442, DY = 2962;
const h = (n) => n.toString(16);

const st = (m, c = g) => console.log(m, c.loops, show(c.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const robots = (s) => s.slots.filter((o) => ROBOTS.includes(o.type) && (o.x || o.y));
const PASS = (process.env.PASS || "2470,2958,3;2484,2960,4").split(";").map((w) => w.split(",").map(Number)), BACK = [[DX, DY, 4]];
const near = (s) => s.slots.filter((o) => o.type && [0x1a, 0x1c, 0x1d].includes(o.type) && (o.x || o.y)).map((o) => `#${o.i} t${h(o.type)}@${opx(o)} e${o.energy}`).join(" ");
const WPS = (process.env.WPS || "2463,2800,8;2452,2895,8;2446,2935,4;2442,2962,4").split(";").map((w) => w.split(",").map(Number));
async function fly(wps, floor = 200) { for (const [tx, ty, tol = 4] of wps) { let hit = false;
  for (let i = 0; i < 400; i++) { const s = g.s;
    if (Math.abs(s.px - tx) <= tol && Math.abs(s.py - ty) <= tol && Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3) { hit = true; break; }
    const e0 = s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + SPW * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2; j++) await g.step(MV[b]);
    if (g.s.energy < floor) die("energy lost in flight");
  }
  if (!hit) die(`waypoint ${tx},${ty} not reached`); } }
async function dodge(n, keys = [], tx = DX, ty = DY, floor = 200) { let minE = 255;
  for (let i = 0; i < n; i += 2) { const e0 = g.s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < SH; j++) { await f.step(j === 0 && i === 0 ? [...mv, ...keys] : mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 6 * Math.max(0, e0 - mE) + SPW * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2 && i + j < n; j++) await g.step(j === 0 && i === 0 ? [...MV[b], ...keys] : MV[b]); minE = Math.min(minE, g.s.energy);
    if (g.s.energy < floor) die("energy lost in the dodge"); }
  return minE; }
st("start");
await fly(WPS); marks.push([g.loops, "shaft bottom beside the red door"]); st("at the shaft bottom"); console.log("near", near(g.s));
await dodge(10); await dodge(2, ["R"]); await dodge(10); marks.push([g.loops, "remembered at the shaft bottom"]);
for (let k = 0; k < 8 && g.s.heldType !== GRN; k++) { await dodge(6, ["G"]); if (g.s.energy < 200) die("energy in the G stage"); }
if (g.s.heldType !== GRN) die("no grenade in hand"); marks.push([g.loops, "grenade in hand"]); st("grenade in hand"); console.log("near", near(g.s));
// through the red door to the passage, and back
await fly(PASS); st("passage (robot wakes?)"); await g.steps([], 20);
console.log("robots", robots(g.s).map((o) => `#${o.i}@${opx(o)} t${h(o.type)}`).join(" "));
if (g.s.energy < 200) die("energy in the passage");
await fly(BACK); await g.steps([], 10); st("back at the shaft bottom");
marks.push([g.loops, "back at the shaft bottom, facing the passage"]);
// the throw: fork over the drop delay (after arming with SPACE)
const DS = (process.env.DS || "50,56,62,68,74,80,86,92").split(",").map(Number);
const dodge2 = async (c, n) => { for (let i = 0; i < n; i++) { const res = await pool(MV, async (mv) => { const f = await c.fork(); try { let mE = 255; for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); } return Math.abs(f.s.px - DX) + Math.abs(f.s.py - DY) / 2 + 6 * Math.max(0, c.s.energy - mE); } finally { await f.close(); } }, 7); let b = 0; res.forEach((v, k) => { if (v < res[b]) b = k; }); await c.step(MV[b]); } };
const throwFrom = async (c, d) => { await c.step(["SPACE"]); const armed = c.loops;
  await dodge2(c, d - 2);
  await c.step(["M"]); await c.step(["T"]); let mn = c.s.energy;
  for (let i = 0; i < 150; i++) { await c.step([]); mn = Math.min(mn, c.s.energy); }
  return { d, armed, minE: mn, end: c.s.energy, robotsEnd: robots(c.s).length, pk: c.s.pockets_used, held: c.s.heldType };
};
const res = await pool(DS, async (d) => { const f = await g.fork(); try { return await throwFrom(f, d); } finally { await f.close(); } }, 1);
for (const r of res) console.log("cand", JSON.stringify(r));
const good = res.filter((r) => r.minE >= 200 && r.robotsEnd === 0 && r.held === -1).sort((a, b) => b.minE - a.minE)[0];
if (!good) die("no clean throw");
marks.push([g.loops, `armed the grenade`]);
const fin = await throwFrom(g, good.d); st("thrown and idle"); marks.push([g.loops, "robot destroyed"]);
if (!process.env.DRY) commit("s45_robot", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), throw: good, candidates: res },
  intent: "enhanced 13427-13777: remember at the shaft bottom, grenade in hand; through the red door to the passage (robot wakes), back; armed and thrown down the passage; robot gone",
  route: "survival MPC to 2442,2962; R; G until &50; flyTo 2484,2960 then back to 2442,2962; SPACE arm; d loops hover; M; T; 150 idle",
  goal: "grenade thrown, no magenta robot (&1c) listed, energy >= 200, pan 0",
  sensitivity: "the robot's wake and the throw delay d (fork-picked from " + JSON.stringify(DS) + ")",
  hand_tuned: ["survival MPC horizon 20", "shaft bottom 2442,2962", "passage 2484,2960"] });
g.kill(); process.exit(0);
