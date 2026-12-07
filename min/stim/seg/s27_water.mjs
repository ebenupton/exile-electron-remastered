// s27_water.mjs: segment 27 (parent s26_key). Enhanced 5772-6043 (source a58b6682b828.mjs): the full flask (type &4d)
// picked up in the pool and carried, unspilled, east and down into the fire chamber (2101,3808).
// Pick-up: the enhanced grab's pattern in forks (COMMA with nothing/Q/W/L/CONTROL..., then a two-phase list); the soonest wins.
// Carry: flyTo (vmax VM, still 6) along the enhanced waypoints; heldType must stay &4d (a spilled flask reads &4c).
import { pans, loadTo, segEnd, commit, show, opx, pool, rng, mpcTo } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s26_key"); const g = await loadTo(PARENT); const marks = []; const FULL = 0x4d;
const VM = +(process.env.VM || 7);
const A = [[], ["Q"], ["W"], ["L"], ["P"], ["CONTROL"], ["CONTROL", "W"], ["CONTROL", "Q"]];
const seqs = A.map((a) => [[a, 60]]); for (const a of [["Q"], ["W"], ["P"]]) for (const k of [4, 8, 12, 16, 24]) for (const b of A) seqs.push([[a, k], [b, 60]]);
const run = async (f, seq, lim = 1e9) => { let i = 0; for (const [k, n] of seq) for (let j = 0; j < n && i < lim; j++) { await f.step([...k, "COMMA"]); i++; if (f.s.heldType === FULL) return i; } return -1; };
const res = await pool(seqs, async (seq) => { const f = await g.fork(); try { const r = await run(f, seq); return r > 0 && f.s.energy >= 250 ? r : -1; } finally { await f.close(); } }, 8);
let best = -1; res.forEach((r, i) => { if (r > 0 && (best < 0 || r < res[best])) best = i; });
console.log("grab candidates that work:", res.filter((r) => r > 0).length, "of", res.length, "best", best, best >= 0 && JSON.stringify(seqs[best]), res[best]);
if (best < 0) throw new Error("no pick-up");
await run(g, seqs[best]); if (g.s.heldType !== FULL) throw new Error("pick-up failed on the main line");
marks.push([g.loops, "picked up the full flask"]); console.log(g.loops, "flask held", show(g.s));
// carry: flyTo's rule, with a trace of the flask (its slot's velocity and timer: timer != 0 = disturbed, spilling)
const tr = []; const hist = []; const LAG = +(process.env.LAG || 1); let vpeak = 0;
async function carry(x, y, { tol, vmax, max = 400, still = 6 }) {
  for (let n = 0; n < max; n++) { const s = g.s; const dx = x - s.px, dy = y - s.py;
    if (Math.abs(dx) <= tol && Math.abs(dy) <= tol && Math.abs(s.vx) <= 1 + still && Math.abs(s.vy) <= 1 + still) return true;
    const cl = (v) => Math.max(-vmax, Math.min(vmax, v)); const wx = cl(0.5 * dx), wy = cl(0.5 * dy); const k = [];
    // a key acts on the velocity two loops later: steer on the velocity predicted from the last two loops' keys
    const px = s.vx + 2 * hist.reduce((a, h) => a + (h.includes("W") ? 1 : 0) - (h.includes("Q") ? 1 : 0), 0), py = s.vy + 2 * hist.reduce((a, h) => a + (h.includes("L") ? 1 : 0) - (h.includes("P") ? 1 : 0), 0);
    if (px < wx - 1) k.push("W"); else if (px > wx + 1) k.push("Q"); if (py > wy + 1) k.push("P"); else if (py < wy - 1) k.push("L");
    hist.push(k); if (hist.length > LAG) hist.shift(); await g.step(k); const oo = g.s.held >= 0 ? g.s.slots[g.s.held] : null; if (oo) vpeak = Math.max(vpeak, Math.abs(oo.vx), Math.abs(oo.vy)); const o = g.s.held >= 0 ? g.s.slots[g.s.held] : null;
    tr.push(`${g.loops} ${k.join("+").padEnd(4)} ship ${g.s.px},${g.s.py} v${g.s.vx},${g.s.vy} fl${g.s.flags.toString(16)} ` + (o ? `flask t${o.type.toString(16)} @${opx(o)} v${o.vx},${o.vy} tm${o.timer}` : "none"));
    if (!o || o.type !== FULL || o.timer) return false; }
  return false; }
for (const [x, y, tol] of [[1942, 3632, 4], [1990, 3624, 5], [2040, 3624, 5], [2078, 3662, 5], [2101, 3688, 3]]) {
  const ok = await carry(x, y, { tol, vmax: VM }); console.log("wp", x, y, ok, g.loops, show(g.s), "flask peak v", vpeak);
  if (!ok) { console.log(tr.slice(-(+process.env.TR || 25)).join("\n")); throw new Error(`waypoint ${x},${y}: ` + show(g.s)); }
}
if (process.env.PROBE) {
  const cands = []; for (const tx of [2092, 2095, 2098, 2101, 2104, 2107, 2110]) for (const face of ["W", "Q"]) cands.push([tx, face]);
  const out = await pool(cands, async ([tx, face]) => { const f = await g.fork(); try { let maxy = 0, sp = 0;
    for (let i = 0; i < 150; i++) { const s = f.s; const k = []; const west = !!(s.flags & 128);
      if ((face === "Q") !== west && i < 20) k.push(face); else { const wx = Math.max(-4, Math.min(4, 0.5 * (tx - s.px))); if (s.vx < wx - 1) k.push("W"); else if (s.vx > wx + 1) k.push("Q"); }
      if (s.vy < 5) k.push("L"); else if (s.vy > 7) k.push("P");
      await f.step(k); maxy = Math.max(maxy, f.s.py); const o = f.s.held >= 0 ? f.s.slots[f.s.held] : null; if (!o || o.type !== FULL || o.timer) { sp = 1; break; } }
    return `tx ${tx} face ${face}: max py ${maxy} end ${f.s.px},${f.s.py} fl ${f.s.flags.toString(16)} ${sp ? "SPILT/LOST" : "ok"}`; } finally { await f.close(); } }, 8);
  console.log(out.join("\n")); g.kill(); process.exit(0); }
// down the hole at 2101 into the fire chamber's WEST part, on the fire door (the enhanced route's s8a): a fork MPC with the
// enhanced move set; the horizon is fork-picked (6 and 14 pass the hole, 10 dithers on the lip for ever: session 10).
// The x 2188 shaft (seg/s27_water_shaft2188.mjs, the first committed s27) ends in the EAST part, from which the fire door
// cannot be reached with the water.
const okf = (s) => { const o = s.held >= 0 ? s.slots[s.held] : null; return !!o && o.type === FULL && !o.timer; };
const MV = [[], ["L"], ["L", "Q"], ["L", "W"], ["Q"], ["W"], ["P"]]; const HS = [6, 14, 8, 12, 10, 7, 9]; const SETTLE = 30;
const down = async (f, h) => { const ok = await mpcTo(f, 2101, 3808, { horizon: h, moves: MV, max: 100 }); if (!ok) return false; for (let i = 0; i < SETTLE; i++) { await f.step([]); if (!okf(f.s)) return false; } return okf(f.s) && f.s.py >= 3800 && f.s.px >= 2092 && f.s.px <= 2110 && f.s.energy >= 250; };
let H = -1, bl = 1e9; for (const h of HS) { const f = await g.fork(); try { const ok = await down(f, h); console.log("horizon", h, ok, f.loops, show(f.s)); if (ok && f.loops < bl) { bl = f.loops; H = h; } } finally { await f.close(); } }
if (H < 0) throw new Error("no horizon passes the hole with the water");
if (!(await down(g, H))) throw new Error("the hole, on the main line: " + show(g.s));
console.log("chamber (west part)", g.loops, show(g.s), "horizon", H);
console.log("near:", g.s.slots.filter((o) => o.type && o.x > 16 && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 150).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}`).join(" "));
marks.push([g.loops, "carried the water (unspilled) down the hole at 2101 onto the fire door"]);
if (!process.env.DRY) commit("s27_water", g, PARENT, { parent: "s26_key", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g) },
  intent: "pick up the full flask in the pool; carry the water, unspilled, east and down the hole at 2101 into the fire chamber, onto the fire door (enhanced 5772-6043)",
  route: `COMMA with ${JSON.stringify(seqs[best])} (fork-picked) until held; carry (vmax ${VM}, still 6) 1942,3632 / 1990,3624 / 2040,3624 / 2078,3662 / 2101,3688 ; fork MPC to 2101,3808 (moves none, L, L+Q, L+W, Q, W, P; horizon ${H}, fork-picked from ${HS.join("/")}; 2 loops a step; spill = cost 500); ${SETTLE} idle loops`,
  goal: "full flask (type &4d, timer 0) in hand on the fire door (px 2092..2110, py >= 3800) after 30 idle loops; energy >= 250",
  sensitivity: "the flask must stay &4d (unspilled) throughout; the grab list and the MPC horizon are fork-picked: re-run if the parent changes. Replaces the first s27 (x 2188 shaft, end 10,196, seg/s27_water_shaft2188.mjs): that end is in the chamber's east part, and the water spills on every way from there to the fire door",
  regenerated: "session 10: replaced (was the x 2188 shaft, 10,196)",
  hand_tuned: ["the grab list (enhanced Game.grab's, plus P)", "the waypoints and tolerances (enhanced s8a's)", `vmax ${VM}, still 6, carry gain 0.5, dead band 1`, "MPC move set (enhanced s8a's), horizons 6/14/8/12/10/7/9, 30 settle loops"] });
g.kill(); process.exit(0);
