// s30_small.mjs: segment 30 (parent s29_rcd). Enhanced 6915-7296 less the pistol (s31): out of the fire chamber to the alcove
// west of the x 2188 shaft's foot (remembered there), G until the RCD is in hand, up to the aim point west of the small craft, SPACE
// (the RCD opens its door, t3d at 2188: the robot t21 inside wakes), G until a grenade is in hand, SPACE arms it in hand, M drops it
// by the robot, T at once to the alcove; wait out the blast; fly back (robot gone). Route by the session-13 Haiku agent; no pans.
import { loadTo, segEnd, show, opx, mpcTo, pool, checkpoint, pans, commit } from "./lib.mjs"; import { flyTo, P } from "../ctl.mjs";
const g = await loadTo(segEnd("s29_rcd")); const marks = []; const PARENT = segEnd("s29_rcd");
const st = (m, h = g) => console.log(m, h.loops, show(h.s), "fl" + h.s.flags.toString(16));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const doorOpen = (s) => s.slots.some((o) => o.type === 0x3d && Math.abs(opx(o)[0] - 2188) <= 4 && opx(o)[1] < 3645);
const robot = (s) => s.slots.filter((o) => o.type === 0x21).map((o) => opx(o).join(",")).join(" ") || "none";
const cl = (v, m) => Math.max(-m, Math.min(m, v));
// one loop of flyTo's rule (names), toward (x,y)
function keysToward(s, x, y, vmax = 20, kx = 0.8, ky = 0.8, vtol = 2) { const k = []; const wx = cl(kx * (x - s.px), vmax), wy = cl(ky * (y - s.py), vmax);
  if (s.vx < wx - vtol) k.push("W"); else if (s.vx > wx + vtol) k.push("Q"); if (s.vy > wy + vtol) k.push("P"); else if (s.vy < wy - vtol) k.push("L"); return k; }
async function holdTo(f, x, y, n) { for (let i = 0; i < n; i++) await f.step(keysToward(f.s, x, y)); }
async function goto(f, x, y, tol, max) { return flyTo(f, x, y, { tol, still: 6, max }); }
// the grenade run from the aim point: H = hover point, a = idle loops before arming, d = loops from arming to the drop
async function run(f, H, a, d) {
  const L = (m) => { };
  for (let k = 0; k < 8 && f.s.heldType !== 0x50; k++) { await f.step(["G"]); await f.steps([], 5); }
  if (f.s.heldType !== 0x50) return { ok: false, why: "no grenade" };
  if (!(await goto(f, H[0], H[1], 3, 200))) return { ok: false, why: "hover" };
  await f.steps([], a); const arm = f.loops; await f.step(["SPACE"]); await holdTo(f, H[0], H[1], d - 2);
  const robotAtDrop = robot(f.s); const eDrop = f.s.energy; const held0 = f.s.heldType;
  await f.step(["M"]); await f.step(["T"]); let minE = 255; const tele = f.loops;
  for (let i = 0; i < 140; i++) { await f.step([]); minE = Math.min(minE, f.s.energy); }
  const near = Math.hypot(f.s.px - 2140, f.s.py - 3818) < 30;
  if (!near) return { ok: false, why: `not teleported ${f.s.px},${f.s.py}`, arm, tele };
  for (const [x, y, tol, mx] of [[2183, 3812, 4, 400], [2186, 3700, 6, 400], [2160, 3655, 3, 400]]) if (!(await goto(f, x, y, tol, mx))) return { ok: false, why: "flyback " + x + "," + y, arm, tele };
  const rb = robot(f.s);
  return { ok: rb === "none" && minE >= 200, robotAtDrop, rb, arm, d, eDrop, held0, minE, loops: f.loops, why: rb === "none" ? "" : "robot alive " + rb, en: f.s.energy };
}
// from the fire door: up the hole (x 2101) to the pool's top, to the alcove, remember there, RCD into the hand, back to the aim point
async function gotoMpc(x, y, tol, max) { for (let i = 0; i < max; i++) { if (Math.hypot(g.s.px - x, g.s.py - y) <= tol && Math.abs(g.s.vx) <= 2 && Math.abs(g.s.vy) <= 2) return true; await mpcTo(g, x, y, { horizon: 8, commit: 2, max: 1, tol: 0 }); } return false; }
if (!(await gotoMpc(2101, 3700, 3, 80))) die("the hole");
{ let n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]); }
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4], [2140, 3816, 4]]) if (!(await goto(g, x, y, tol, 400))) die("wp " + x + "," + y);
await g.steps([], 40); await g.steps(["R"], 2); await g.steps([], 10); st("remembered in the alcove"); marks.push([g.loops, "remembered in the alcove"]);
for (let k = 0; k < 8 && g.s.heldType !== 0x4e; k++) { await g.steps(["G"], 1); await g.steps([], 5); }
if (g.s.heldType !== 0x4e) die("RCD not cycled to the hand");
marks.push([g.loops, "cycled pockets (G) until the RCD was in hand"]);
for (const [x, y, tol] of [[2183, 3812, 4], [2186, 3700, 6], [2160, 3655, 3]]) if (!(await goto(g, x, y, tol, 400))) die("wp2 " + x + "," + y);
// aim: fly to the aim point (2160,3655) and fire the RCD once at the door (it opens)
if (!(await goto(g, 2160, 3655, 3, 200))) die("aim point unreachable");
if (g.s.heldType !== 0x4e) die("RCD not in hand");
await g.steps(["SPACE"], 1); await g.steps([], 12); if (!doorOpen(g.s)) die("the door did not open");
st("door open, robot " + robot(g.s)); marks.push([g.loops, "fired the RCD at the small craft's vertical door (it opens; robot wakes)"]);
const S0 = g.loops; const S0buf = g.keyBuf();
// candidates (the enhanced grid): hover points x arm wait x drop delay
const cands = []; for (const H of [[2160, 3655], [2146, 3662]]) for (const a of [0, 12]) for (const d of [74, 82, 88, 92]) cands.push({ H, a, d });
const res = await pool(cands, async (c) => { const f = await g.fork(); try { return await run(f, c.H, c.a, c.d); } catch (e) { return { ok: false, why: "exc " + e.message }; } finally { await f.close(); } }, 8);
res.forEach((r, i) => console.log(JSON.stringify(cands[i]), r.ok ? "OK" : "-", r.why || "", r.minE ?? "", r.arm ?? "", r.loops ?? ""));
let b = -1; res.forEach((r, i) => { if (r.ok && (b < 0 || r.loops < res[b].loops)) b = i; });
if (b < 0) die("no grenade candidate");
console.log("chosen", JSON.stringify(cands[b]));
const r = await run(g, cands[b].H, cands[b].a, cands[b].d); if (!r.ok || r.loops !== res[b].loops) die("main line did not replay its fork: " + JSON.stringify(r));
st("grenade dropped, teleported, robot gone"); marks.push([r.arm, "armed the grenade in hand (fire)"], [g.loops, "robot destroyed; flew back up"]);
if (g.s.energy < 240) die("energy"); { const pn = await pans(g); if (pn.x || pn.y) die("pan not 0: " + JSON.stringify(pn)); }
if (!process.env.DRY) commit("s30_small", g, PARENT, { parent: "s29_rcd", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), grenade_run: cands[b] },
  intent: "enhanced 6915-7296 less the pistol: remember in the alcove; cycle the pockets to the RCD; fire it at the small craft's door (it opens, the robot wakes); cycle to a grenade; arm it in hand; drop it by the robot and teleport to the alcove; fly back, robot gone",
  route: `climb the x 2101 hole (mpc), P to 3686, flyTo 2186,3700 / 2183,3812 / 2140,3816; 40 idle, R x2; G (1 loop, 5 idle) until the RCD (&4e) is in hand; flyTo 2183,3812 / 2186,3700 / 2160,3655; SPACE once, 12 idle (door open); G until a grenade (&50) is in hand; hover ${JSON.stringify(cands[b].H)}, ${cands[b].a} idle, SPACE (arm), hover ${cands[b].d - 2} loops, M, T, 140 idle; flyTo 2183,3812 / 2186,3700 / 2160,3655`,
  goal: "door open, robot (&21) gone from the list, hands empty, pockets 3 (RCD + 2 grenades: one grenade used), energy >= 240, view pan 0",
  sensitivity: "the grenade run (hover point, wait, drop delay) is fork-picked from 16 candidates on the exact parent state: 2 of 16 are clean; the fuse runs from SPACE",
  hand_tuned: ["waypoints 2186,3700 / 2183,3812 / 2140,3816 (alcove) / 2160,3655 (aim point)", "the grenade grid: hover 2160,3655 / 2146,3662 x idle 0/12 x drop delay 74/82/88/92", "140 idle after T"] });
g.kill(); process.exit(0);
