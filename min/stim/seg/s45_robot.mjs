// s45_robot.mjs: segment 45 (parent s44_balls, end 17,712 on the ledge 2491,2773). Enhanced 13427-13777.
// A: survival MPC down the hole to the shaft bottom (2446,2958); the pipe's FOURTH hover ball (&1a) comes out about 60 loops after the
//    ship arrives: shot with the pistol (s44's seeded fork macro search, with a term that keeps the ship at the shaft bottom).
// B: R (remember); G until a grenade (&50) is in hand.
// C: the red door (&3d at 2464,2945, kind 1, unlocked in s43) OPENS WHEN THE SHIP TOUCHES IT (handle_door: a kind-1 door toggles
//    open/shut at either end of its travel on the touch of a heavy object; no timer); MPC to 2484,2960 until the magenta robot (&1c)
//    is listed; back to 2442,2962, facing east.
// D: SPACE arms the grenade in hand; hold d loops; FULLSTOP x2 throws it east down the passage; then hold or climb; fork-picked.
// Env: DRY=1 (no commit), RESUME=a|b|c (scratch checkpoints s45_a/b/c.keys.bin), K, SEED.
import { loadTo, segEnd, show, opx, pool, pans, commit, rng, checkpoint, SCRATCH } from "./lib.mjs"; import { P, flyTo } from "../ctl.mjs"; import fs from "fs";
const PAR = "s44_balls"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const SH = 20, GRN = 0x50, BX = 2446, BY = 2958, K = +(process.env.K || 24), R = rng(+(process.env.SEED || 1)), RES = process.env.RESUME || "";
const h = (n) => n.toString(16);
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const listed = (s, t) => s.slots.filter((o) => o.type === t && (o.x || o.y));
const near = (s) => s.slots.filter((o) => o.i !== s.player && [0x1a, 0x1c, 0x1d, 0x50, 0x18].includes(o.type) && (o.x || o.y)).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}e${o.energy}`).join(" ");
async function door(c) { const dp = await c.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await c.hex(`snapr ${h(P.background_objects_data)} 256`);
  const o = c.s.slots.find((q) => q.type === 0x3d && Math.abs(opx(q)[0] - 2464) < 30 && Math.abs(opx(q)[1] - 2945) < 60); return o ? { y: opx(o)[1], data: bg[dp[o.i]] } : null; }
const st = (m, c = g) => console.log(m, c.loops, show(c.s), "fl" + h(c.s.flags), "|", near(c.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
let minE = 255;
async function mpc(c, tx, ty, { floor = 200, n = 2, keys = [] } = {}) { const e0 = c.s.energy;
  const res = await pool(MV, async (mv) => { const f = await c.fork(); try { let mE = 255;
    for (let j = 0; j < SH; j++) { await f.step(j ? mv : [...mv, ...keys]); mE = Math.min(mE, f.s.energy); }
    return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + 0.05 * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((v, k) => { if (v < res[b]) b = k; });
  for (let j = 0; j < n; j++) { await c.step(j ? MV[b] : [...MV[b], ...keys]); if (c === g) minE = Math.min(minE, c.s.energy); }
  if (c === g && c.s.energy < floor) die("energy lost"); }
async function fly(wps, stop = null) { for (const [tx, ty, tol = 4] of wps) { let hit = false;
  for (let i = 0; i < 200; i++) { const s = g.s; if (stop && stop(s)) return;
    if (Math.abs(s.px - tx) <= tol && Math.abs(s.py - ty) <= tol && (tol > 5 || (Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3))) { hit = true; break; }
    await mpc(g, tx, ty); }
  if (!hit) die(`waypoint ${tx},${ty} not reached`); st(`reached ${tx},${ty}`); } }
const resume = async (n) => { await g.replay(fs.readFileSync(`${SCRATCH}/s45_${n}.keys.bin`).subarray(39 * PARENT)); st("resumed " + n); };
st("start");
// ---- A: down the hole; the fourth ball
if (RES) await resume(RES); const done = (x) => RES && RES >= x;
if (!done("a")) {
  await fly([[2463, 2800, 8], [2452, 2895, 8], [BX, BY, 8]]); marks.push([g.loops, "shaft bottom beside the red door"]);
  const balls = (s) => listed(s, 0x1a);
  const track = (t, s) => { const now = new Map(balls(s).map((o) => [o.i, o.energy]));
    for (const [i, e] of t.last) if (!now.has(i)) { if (e <= 10 && t.hit.has(i)) t.gone++; else t.away++; }
    t.last = now; t.minE = Math.min(t.minE, s.energy); t.bul = listed(s, 0x18).length; };
  // a ball that leaves the list unshot (energy 4 from the start) has only gone out of range: count a kill when the ball vanishes within 3 loops of a bullet near it
  const T = { last: new Map(), hit: new Set(), gone: 0, away: 0, minE: 255 };
  const track2 = (t, s) => { for (const o of balls(s)) if (listed(s, 0x18).some((b) => Math.hypot(opx(b)[0] - opx(o)[0], opx(b)[1] - opx(o)[1]) < 24)) t.hit.add(o.i); track(t, s); };
  const clone = (t) => ({ ...t, last: new Map(t.last), hit: new Set(t.hit) });
  const rep = (k, c) => Array(c).fill(k);
  const MAC = { fire: [["SPACE"], ...rep([], 5)], fire2: [["SPACE"], [], [], ["SPACE"], [], []], fire3: [["SPACE"], [], ["SPACE"], [], ["SPACE"], []],
    turn: [["FUNC"], [], ["SPACE"], ...rep([], 3)], east: rep(["W"], 4), west: rep(["Q"], 4), up: [["P"], [], ["SPACE"], [], [], []],
    down: [["L"], [], ["SPACE"], [], [], []], aimK: [["K"], ["K"], ["SPACE"], ...rep([], 3)], aimO: [["O"], ["O"], ["SPACE"], ...rep([], 3)],
    hop: [["SPACE", "P"], ...rep(["P"], 3), [], []], wait: rep([], 6), brakeE: [["Q"], ["Q"], ["FUNC"], ["SPACE"], [], []], brakeW: [["W"], ["W"], ["FUNC"], ["SPACE"], [], []] };
  const NAMES = Object.keys(MAC);
  const cost = (t, s, e0) => { let c = -200 * t.gone + 8 * (e0 - t.minE) + 0.5 * (Math.abs(s.vx) + Math.abs(s.vy)) + 2 * Math.max(0, Math.hypot(s.px - BX, (s.py - BY)) - 10) + (s.py < 2925 ? 100 : 0);
    for (const o of balls(s)) { const d = Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py); if (d < 20) c += 1.5 * (20 - d); } return c; };
  // wait (MPC hold) for the ball: up to 120 loops
  for (let i = 0; i < 60 && !balls(g.s).length; i++) await mpc(g, BX, BY);
  st("ball?"); track2(T, g.s); const chosen = [];
  if (balls(g.s).length) { for (let stg = 0; stg < 120 && !(T.gone >= 1 && !balls(g.s).length); stg++) {
    const cands = []; for (let c = 0; c < K; c++) cands.push([0, 1, 2, 3].map(() => NAMES[Math.floor(R() * NAMES.length)]));
    cands[0] = ["fire", "fire", "fire", "fire"]; cands[1] = ["wait", "wait", "wait", "wait"];
    const e0 = g.s.energy; const res = await pool(cands, async (c) => { const f = await g.fork(); const t = clone(T); t.minE = e0; try { for (const nm of c) for (const k of MAC[nm]) { await f.step(k); track2(t, f.s); } return cost(t, f.s, e0); } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
    for (const k of MAC[cands[b][0]]) { await g.step(k); track2(T, g.s); minE = Math.min(minE, g.s.energy); } chosen.push(cands[b][0]);
    if (stg % 4 === 0) st(`stage ${stg} ${cands[b].join(",")} cost ${res[b].toFixed(0)} gone ${T.gone} away ${T.away}`);
    if (g.s.energy < 200) die("energy in the fight"); }
    if (!(T.gone >= 1) || balls(g.s).length) die("the fourth ball lives"); marks.push([g.loops, "fourth hover ball shot"]); }
  console.log("macros", chosen.join(" "));
  for (let i = 0; i < 20; i++) { await mpc(g, BX, BY); if (balls(g.s).length) die("a ball is back"); }
  st("A done"); checkpoint(g, "s45_a"); }
// ---- B: remember; grenade in hand
if (!done("b")) {
  await fly([[2442, 2962, 4]]); await g.steps([], 4); await g.steps(["R"], 2); await g.steps([], 8); marks.push([g.loops, "remembered at the shaft bottom"]);
  for (let k = 0; k < 8 && g.s.heldType !== GRN; k++) { await g.step(["G"]); await g.steps([], 5); }
  if (g.s.heldType !== GRN) die("no grenade in hand"); marks.push([g.loops, "grenade in hand"]); st("B done: grenade in hand"); checkpoint(g, "s45_b"); }
// ---- C: through the red door until the robot is listed, and back
if (!done("c")) {
  console.log("door", JSON.stringify(await door(g)));
  let opened = 0;
  for (let i = 0; i < 150 && !listed(g.s, 0x1c).length; i++) { await mpc(g, 2484, 2960); if (g.s.heldType !== GRN) die("grenade lost");
    if (!opened) { const d = await door(g); if (d && d.data & 2) { opened = g.loops; marks.push([g.loops, "red door opens at the ship's touch"]); st("door opening " + JSON.stringify(d)); } } }
  if (!listed(g.s, 0x1c).length) die("no robot"); marks.push([g.loops, "through the red door: magenta robot awake"]); st("robot awake");
  for (let i = 0; i < 100 && !(Math.abs(g.s.px - 2442) <= 4 && Math.abs(g.s.py - 2962) <= 4); i++) { await mpc(g, 2442, 2962); if (g.s.heldType !== GRN) die("grenade lost"); }
  if (g.s.flags & 0x80) { await g.step(["FUNC"]); await g.steps([], 5); }
  marks.push([g.loops, "back at the shaft bottom, facing the passage"]); st("C done"); console.log("door", JSON.stringify(await door(g))); checkpoint(g, "s45_c"); }
// ---- D: the throw
const cl = (v, m) => Math.max(-m, Math.min(m, v));
const toward = (s, x, y) => { const k = []; const wx = cl(0.8 * (x - s.px), 20), wy = cl(0.8 * (y - s.py), 20);
  if (s.vx < wx - 2) k.push("W"); else if (s.vx > wx + 2) k.push("Q"); if (s.vy > wy + 2) k.push("P"); else if (s.vy < wy - 2) k.push("L"); return k; };
async function run(c, { d, aim, hx, after, w }, log = false) {
  // the door shuts again when the ship comes back through it (a touch at the open end): nudge it (W until its bit 1 is set), back off
  let dr = await door(c); for (let i = 0; i < 40 && !(dr.data & 2); i++) { await c.step(c.s.vx < 12 ? ["W"] : []); dr = await door(c); } if (!(dr.data & 2)) return { err: "door not opened" };
  const opened = c.loops; for (let i = 0; i < 30; i++) await c.step(toward(c.s, hx, 2962)); if (c.s.flags & 0x80) { await c.step(["FUNC"]); for (let i = 0; i < 5; i++) await c.step(toward(c.s, hx, 2962)); }
  for (let i = 0; i < aim; i++) { await c.step(["K"]); await c.step([]); }
  await c.step(["SPACE"]); const armed = c.loops; let mE = c.s.energy;
  for (let i = 0; i < d; i++) { await c.step(toward(c.s, hx, 2962)); mE = Math.min(mE, c.s.energy); }
  for (let i = 0; i < w; i++) { await c.step(["W"]); }
  dr = await door(c); const at = [c.s.px, c.s.py, c.s.vx, dr.data]; await c.step(["FULLSTOP"]); await c.step(["FULLSTOP"]); const thrown = c.loops; if (log) st("thrown", c);
  const [ax, ay] = after === "up" ? [2452, 2890] : [hx, 2962]; let gr = null, rb = null;
  for (let i = 0; i < 150; i++) { await c.step(toward(c.s, ax, ay)); mE = Math.min(mE, c.s.energy); const o = c.s.slots.find((q) => q.type === 0x12 && (q.x || q.y)); if (o) { gr = opx(o).concat(c.loops); const r = listed(c.s, 0x1c)[0]; rb = r ? opx(r) : null; } if (log && i % 10 === 0) st("  after", c); }
  for (let i = 0; i < 60; i++) { await c.step(toward(c.s, 2442, 2962)); mE = Math.min(mE, c.s.energy); }
  return { opened, armed, thrown, at, gr, rb, minE: mE, en: c.s.energy, robots: listed(c.s, 0x1c).length, held: c.s.heldType, pk: c.s.pockets_used, px: c.s.px, py: c.s.py }; }
const cands = []; for (const d of (process.env.DS || "30,40,50,60,70,80").split(",").map(Number)) for (const aim of [0, 1, 2]) for (const after of ["hold", "up"]) for (const w of [0, 2]) cands.push({ d, aim, hx: 2442, after, w });
const res = await pool(cands, async (c) => { const f = await g.fork(); try { return await run(f, c); } catch (e) { return { err: e.message }; } finally { await f.close(); } }, 8);
res.forEach((r, i) => console.log("cand", JSON.stringify(cands[i]), JSON.stringify(r)));
const okc = (r) => !r.err && r.robots === 0 && r.minE >= 200 && r.held === -1 && r.pk === 2 && Math.abs(r.px - 2442) < 8;
let b = -1; res.forEach((r, i) => { if (okc(r) && (b < 0 || r.minE > res[b].minE)) b = i; }); if (b < 0) die("no clean throw");
const fin = await run(g, cands[b], true); marks.push([fin.opened, "red door reopened at the ship's touch"]); if (!okc(fin) || fin.minE !== res[b].minE) die("main line differs from its fork " + JSON.stringify(fin));
marks.push([fin.armed, "armed the grenade in hand"], [fin.thrown, "threw it down the passage"], [g.loops, "robot destroyed by the blast"]); st("robot gone");
minE = Math.min(minE, fin.minE); const pn = await pans(g); if (pn.x || pn.y) die("pan not 0");
if (!process.env.DRY) commit("s45_robot", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, throw: cands[b], min_energy: minE },
  intent: "enhanced 13427-13777: the pipe's fourth hover ball shot; remembered at the shaft bottom; grenade in hand; through the red door (it opens at the ship's touch): magenta robot wakes; back; grenade armed in hand, held, thrown down the passage; robot destroyed",
  route: "survival MPC 2463,2800 / 2452,2895 / 2446,2958; seeded fork macro search with the pistol until the ball is shot; flyTo 2442,2962; R x2; G until &50; MPC to 2484,2960 until &1c is listed; MPC back to 2442,2962 (the door shuts at the touch); W until the door opens again, 30 loops back to 2442,2962, face east; " + JSON.stringify(cands[b]) + ": K taps, SPACE, hold d loops, W w loops, FULLSTOP x2, 150 loops hold/up, 60 loops back",
  goal: "no hover ball, no magenta robot (&1c) listed; hands empty, pockets 2 (RCD + one grenade); energy >= 200 throughout; pan 0",
  sensitivity: "the ball's chase, the robot's wake and walk, the fuse: every stage is fork-picked on the exact state",
  hand_tuned: ["MPC horizon 20, 2 loops a decision", `macro search K ${K} seed ${process.env.SEED || 1} (s44's macro set)`, "shaft bottom 2446,2958 / 2442,2962; passage 2484,2960", "throw grid: d 30..80 x K 0/1/2 x hold/up x W 0/2"] });
g.kill(); process.exit(0);
