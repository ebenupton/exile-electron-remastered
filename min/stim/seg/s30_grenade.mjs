// s30_grenade.mjs (NOT COMMITTED YET): segment 30 part 1 (parent s29_rcd). Enhanced 6915-7584: from the alcove (remembered),
// fly to the small craft's aim point, fire the RCD at its vertical door (t3d at 2188,3649, slides up to 3618), cycle to a grenade,
// arm it in hand, drop it beside the woken robot (t21), teleport back to the alcove, wait, fly back and check the robot is gone.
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
// the pistol (t5a) inside the craft: fly in past the door, touch it, then COMMA grab lists by fork (s29's rule: the pick-up is a
// touch, a facing and COMMA with empty hands); a collectable goes into the tally (its byte goes 0 -> &ff) and leaves the list
const TALLY = P.background_objects_handler_lookup + 199 + 0x5a; const tally = async (h) => (await h.hex(`snapr ${TALLY.toString(16)} 1`))[0];
const PISTOL = 0x5a; const tally0 = await tally(g);
const near60 = (s) => s.slots.filter((o) => o.type && Math.hypot(opx(o)[0] - 2188, opx(o)[1] - 3640) < 60).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
console.log("before the craft", near60(g.s));
for (const [x, y, tol] of [[2166, 3660, 4], [2200, 3655, 4]]) if (!(await flyTo(g, x, y, { tol, still: 6, max: 300 }))) die("into the craft " + x + "," + y + " | " + near60(g.s));
st("in the craft"); if (g.s.energy < 240) die("energy in the craft");
const pz = g.s.slots.find((o) => o.type === PISTOL); const PT = pz ? opx(pz) : [2207, 3636];
console.log("pistol", PT.join(","), "tally0", tally0, "listed", !!pz);
// the pistol may still be falling: hover after it, until it is at rest (its velocity 0) and the ship is touching it
{ let still = 0, n = 0; while (n++ < 400 && still < 6) { const q = g.s.slots.find((o) => o.type === PISTOL); if (!q) { await g.step(keysToward(g.s, PT[0], PT[1], 8)); continue; } const [qx, qy] = opx(q);
    const dx = Math.abs(qx - g.s.px), dy = Math.abs(qy - g.s.py); still = q.vx === 0 && q.vy === 0 ? still + 1 : 0;
    await g.step(keysToward(g.s, qx, qy - 1, 8)); } if (still < 6) die("the pistol did not come to rest " + near60(g.s)); }
{ const q = g.s.slots.find((o) => o.type === PISTOL); const [qx, qy] = opx(q); if (!(await flyTo(g, qx, qy, { tol: 2, still: 6, max: 200 }))) die("touch the pistol " + near60(g.s)); }
st("touching the pistol");
const A = [[], ["Q"], ["W"], ["L"], ["P"], ["CONTROL"], ["CONTROL", "W"], ["CONTROL", "Q"]];
const seqs = A.map((a) => [[a, 60]]); for (const a of [["Q"], ["W"], ["L"]]) for (const k of [4, 8, 12, 16, 24]) for (const b of A) seqs.push([[a, k], [b, 60]]);
const runG = async (f, seq) => { let i = 0; for (const [k, n] of seq) for (let j = 0; j < n; j++) { await f.step([...k, "COMMA"]); i++; if (tally0 !== undefined && f.s.slots.every((o) => o.type !== PISTOL)) { await f.steps([], 3); return i; } } return -1; };
const resG = await pool(seqs, async (seq) => { const f = await g.fork(); try { const r = await runG(f, seq); return r > 0 && f.s.energy >= 240 && f.s.heldType < 0 && (await tally(f)) === 0xff ? r : -1; } catch (e) { return -1; } finally { await f.close(); } }, 8);
let bg = -1; resG.forEach((r, i) => { if (r > 0 && (bg < 0 || r < resG[bg])) bg = i; });
console.log("pistol grab lists that work:", resG.filter((r) => r > 0).length, "of", resG.length, "best", bg >= 0 && JSON.stringify(seqs[bg]), resG[bg]);
if (bg < 0) die("no pistol pick-up");
await runG(g, seqs[bg]); if (!(await tally(g)) === 0xff || (await tally(g)) !== 0xff) die("pick-up on the main line");
st("pistol collected"); marks.push([g.loops, "collected the pistol inside the craft"]);
await g.steps([], 10); if (g.s.energy < 240) die("energy after the pistol");
const pk = g.s.pockets_used;
checkpoint(g, "s30_pistol_done");
if (!process.env.DRY) commit("s30_small", g, PARENT, { parent: "s29_rcd", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "enhanced 6915-7584 and the pistol: remember in the alcove; cycle to the RCD; fire it at the small craft's vertical door (it opens; robot wakes); cycle to a grenade; arm it in hand; drop it beside the robot and teleport to the alcove; fly back; robot gone; fly into the craft and collect the pistol",
  route: `climb the x 2101 hole (mpc), P to 3686, flyTo 2186,3700 / 2183,3812 / 2140,3816; R; G until RCD (&4e) in hand; flyTo 2183,3812 / 2186,3700 / 2160,3655; SPACE once (door opens); grenade run: G until &50 in hand, hover 2160,3655, 12 idle, SPACE (arm), 72 loops hover, M, T, 140 idle, flyTo 2183,3812 / 2186,3700 / 2160,3655 (robot gone); flyTo 2188,3640 / 2200,3643 / pistol; COMMA grab list ${JSON.stringify(seqs[bg])} (fork-picked)`,
  goal: "robot (t21) gone, RCD and grenades in pockets, pistol collected (its tally byte 0 -> &ff, not in the list), energy >= 240",
  sensitivity: "the grenade run is fork-picked from the exact parent state (16 candidates, the enhanced grid); the robot and the door are the enemy/door timing; the pistol grab list is fork-picked",
  hand_tuned: ["the grenade grid: hover 2160,3655 / 2146,3662 x idle 0/12 x drop delay 74..92 (soonest clean: 12,74)", "COMMA grab list for the pistol (fork-picked)"] });
g.kill(); process.exit(0);
