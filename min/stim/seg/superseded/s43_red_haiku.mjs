// s43_red.mjs: segment 43 (parent s42_hole). Enhanced 12801-13010 (source b4b41376f6cc.mjs): fly by 2425,2650 / 2436,2700 /
// 2437,2740 to 2488,2754 beside the red door (&3d at 2512,2753), take the RCD (&4e) out of the pockets, face the door, fire it.
// Survival-MPC waypoint runner as s42_hole; hover = a one-loop MPC toward a point (4-loop forks). The fire point is chosen by
// fork among candidates (hover 25 loops, SPACE, 40 loops; the door's data bit 0 must clear). Ends when the door is unlocked.
// Env: DRY=1 (no commit), WPS, CANDS="x,y;x,y" (fire points, default below).
import { loadTo, segEnd, show, opx, pans, commit, pool } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PAR = process.env.PAR || "s42_hole"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const HSPW = +(process.env.HSPW || 0.5), SPW = 0.05, SH = 20, FLOOR = 100, DRY = !!process.env.DRY, RCD = 0x4e, DOORX = 2512;
const WPS = (process.env.WPS || "2425,2650,4;2436,2700,2;2437,2740,3;2488,2754,3").split(";").map((w) => w.split(",").map(Number));
const CANDS = (process.env.CANDS || "2491,2745;2488,2745;2494,2745;2491,2742;2491,2748;2497,2745").split(";").map((w) => w.split(",").map(Number));
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const h = (n) => n.toString(16);
async function doorOn(c) { const dp = await c.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await c.hex(`snapr ${h(P.background_objects_data)} 256`);
  const o = c.s.slots.find((q) => q.type === 0x3d && Math.abs(opx(q)[0] - DOORX) < 30); if (!o) return null;
  return { slot: o.i, x: opx(o)[0], y: opx(o)[1], data: bg[dp[o.i]] }; }
// hover: each loop plays the move whose 4-loop fork ends nearest (tx,ty), energy-first
async function hoverOn(c, tx, ty, n) { let minE = 255; for (let i = 0; i < n; i++) { const e0 = c.s.energy;
  const res = await pool(MV, async (mv) => { const f = await c.fork(); try { let mE = 255; for (let j = 0; j < 4; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
    return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + HSPW * (Math.abs(f.s.vx) + Math.abs(f.s.vy)); } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((cc, k) => { if (cc < res[b]) b = k; }); await c.step(MV[b]); minE = Math.min(minE, c.s.energy); } return minE; }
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
    for (let j = 0; j < 2; j++) await g.step(MV[b]);
    if (g.s.energy < FLOOR) die("energy floor");
    stall = Math.abs(g.s.px - tx) + Math.abs(g.s.py - ty) < 1 ? stall + 1 : 0; if (stall > 60) die("stall");
  }
  if (!hit) die(`waypoint ${tx},${ty} not reached in 800 loops`);
  marks.push([g.loops, `waypoint ${tx},${ty}`]); st(`reached ${tx},${ty}`);
}
await hoverOn(g, 2488, 2754, 40); st("hovered"); console.log("door", JSON.stringify(await doorOn(g)));
// the RCD out of the pockets: G brings the next pocket's thing to the hand (one loop, then idle)
for (let k = 0; k < 8 && g.s.heldType !== RCD; k++) { await g.step(["G"]); await hoverOn(g, 2488, 2754, 5); st(`G ${k}: held ${h(g.s.heldType)}`); }
if (g.s.heldType !== RCD) die("RCD not in hand");
marks.push([g.loops, "remote control device in hand"]);
// probe: FUNC alone in forks
if (process.env.FPROBE) { for (const seq of [[["FUNC"]], [["FUNC"],[]], [["FUNC"],[],[]], [[],["FUNC"]]]) { const f = await g.fork(); try { const out = []; for (const k of seq) { await f.step(k); out.push(`${JSON.stringify(k)}->fl${h(f.s.flags)} v${f.s.vx},${f.s.vy}`); } console.log("FPROBE", out.join(" ")); } finally { await f.close(); } } }
// facing east (flags bit 7 clear; set = facing west, session 14)
if (g.s.flags & 0x80) { await g.step(["FUNC"]); await hoverOn(g, 2488, 2754, 3); st("FUNC"); }
if (g.s.flags & 0x80) die("still facing west");
if (process.env.DIAG) { const fs = await import("fs"); const pf = "/private/tmp/claude-501/-Users-ebenupton-exile/dc74e6d0-fe3f-4ad0-a4fc-a18ef6575404/scratchpad/ff.bin"; fs.writeFileSync(pf, Buffer.from([0xff]));
  const runD = async (poke) => { const f = await g.fork(); try { if (poke) await f.cmd(`ram ${h(P.keys_collected + 7)} ${pf}`); await hoverOn(f, 2496, 2754, 25); await f.step(["SPACE"]); await f.steps([], 15);
    console.log("DIAG poke", poke, "door", JSON.stringify(await doorOn(f)), "pos", f.s.px, f.s.py, "fl", h(f.s.flags)); } finally { await f.close(); } };
  const f0 = await g.fork(); try { await f0.cmd(`ram ${h(P.keys_collected + 7)} ${pf}`); console.log("DIAG keys7 after poke", await f0.hex(`snapr ${h(P.keys_collected)} 8`)); } finally { await f0.close(); }
  for (const seq of [[["SPACE"]], [["I"], ["SPACE"]]]) { const f = await g.fork(); try { let out = []; for (const k of seq) { await f.step(k); }
    for (let j = 0; j < 12; j++) { await f.step([]); out.push(f.s.slots.filter((q) => q.type && Math.hypot(opx(q)[0] - f.s.px, opx(q)[1] - f.s.py) < 60).map((q) => `t${h(q.type)}@${opx(q)}`).join(",")); }
    console.log("DIAG seq", JSON.stringify(seq), "near:", out.join(" | ")); console.log("DIAG held", h(f.s.heldType), "flags", h(f.s.flags), "cur", await f.hex(`snapr ${h(P.current_weapon)} 1`)); } finally { await f.close(); } }
  await runD(false); await runD(true); g.kill(); process.exit(0); }
// the fire point: fork each candidate (hover, SPACE, 40 loops), report the door's data
const AIMS = (process.env.AIMS || "0,1").split(",").map(Number);
const jobs = []; for (const c of CANDS) for (const a of AIMS) jobs.push({ c, a });
const res = await pool(jobs, async ({ c: [cx, cy], a }) => { const f = await g.fork(); try {
  await hoverOn(f, cx, cy, 25); const pre = f.s.flags & 0x80 ? "F" : ""; const fireAt = [f.s.px, f.s.py, f.s.vx, f.s.vy];
  if (f.s.flags & 0x80) { await f.step(["FUNC"]); await f.steps([], 2); }
  if (a) { await f.step(["I"]); } await f.step(["SPACE"]); await f.steps([], 15);
  const d = await doorOn(f); return { c: [cx, cy], a, pre, unlocked: d && !(d.data & 1), data: d && d.data, en: f.s.energy, pos: [f.s.px, f.s.py], fl: f.s.flags.toString(16), at: fireAt }; } finally { await f.close(); } }, 8);
for (const r of res) console.log("cand", JSON.stringify(r));
const good = res.find((r) => r.unlocked && r.en >= 240); if (good) good.a = good.a;
if (!good) die("no fire point unlocks the door");
const [cx, cy] = good.c; await hoverOn(g, cx, cy, 25); st("at fire point"); if (g.s.flags & 0x80) { await g.step(["FUNC"]); await g.steps([], 2); } if (good.a) await g.step(["I"]); await g.step(["SPACE"]); marks.push([g.loops, "RCD fired at the red door"]);
await g.steps([], 40); st("fired+40"); const d1 = await doorOn(g); console.log("door after", JSON.stringify(d1));
if (!d1 || d1.data & 1) die("door still locked on the main line");
await g.steps([], 40); st("later");
const pn = await pans(g); if (pn.x || pn.y) die("pan not 0");
if (!DRY) commit("s43_red", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, fire_point: good.c, aim_key: good.a, waypoints: WPS },
  intent: "enhanced 12801-13010: fly to beside the red door, RCD out of the pockets, face it, fire: the red door unlocks",
  route: "waypoints " + JSON.stringify(WPS) + " (survival MPC by fork, SH=20); hover 40; G (+5 hover) until the RCD is held; FUNC if facing west; hover to " + JSON.stringify(good.c) + " 25 loops (fork-picked); SPACE; 80 loops",
  goal: "red door (&3d near 2512) data bit 0 clear; energy >= 240; pan 0",
  sensitivity: "medium: the waypoint and hover MPCs are fork-picked; the fire point was chosen among candidates by fork",
  hand_tuned: ["MPC horizon SH=20 (waypoints), 4 (hover)", "2 loops played per waypoint decision", "fire point candidates " + JSON.stringify(CANDS)] });
g.kill(); process.exit(0);
