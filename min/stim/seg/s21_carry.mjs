// s21_carry.mjs: segment 21 (parent: s19_throw, 6,305). Goal: carry the flask (held, type 76) from the ledge below the bee
// room's door along the enhanced route (enhanced s5j, s5l): 2069,3972 / 2098,3973 / 2124,3972 / 2138,3942 / 2152,3908 /
// 2165,3872, then up through the yellow platform and into the alcove at 2140,3816 (enhanced s5l's goto).
// (The alcove is on the way to the pool; the flask is carried in hand all the way: it cannot be pocketed.)
// Method (session 5's advice): flyTo with a low speed cap (vmax 10: contact is gentle) and tol 4 with still 6; after each
// waypoint the flask must still be held; if it has been dropped, re-pick it: fly toward it with vmax 4 and press COMMA
// once within 10 px and nearly still (at most 80 loops). No random search.
import { pans, loadTo, segEnd, commit, show, opx, rng } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s19_throw"); const g = await loadTo(PARENT); const marks = [];
const FL = 76;
const flask = () => g.s.slots.filter((o) => o.type === FL && o.i !== g.s.player && o.x > 16).map((o) => opx(o))[0];
async function repick() {
  for (let n = 0; n < 80 && g.s.heldType !== FL; n++) {
    const f = flask(); if (!f) break; const s = g.s; const d = Math.hypot(f[0] - s.px, f[1] - s.py);
    if (d <= 10 && Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3) { await g.step(["COMMA"]); continue; }
    const cl = (v) => Math.max(-4, Math.min(4, v)); const wx = cl(0.5 * (f[0] - s.px)), wy = cl(0.5 * (f[1] - 4 - s.py)); const k = [];
    if (s.vx < wx - 0.5) k.push("W"); else if (s.vx > wx + 0.5) k.push("Q"); if (s.vy > wy + 0.5) k.push("P"); else if (s.vy < wy - 0.5) k.push("L");
    await g.step(k);
  }
  return g.s.heldType === FL;
}
const WP = [[2069, 3972, 4], [2098, 3973, 4], [2124, 3972, 4], [2138, 3942, 4], [2152, 3908, 4], [2165, 3872, 4]];
for (const [x, y, tol] of WP) {
  const ok = await flyTo(g, x, y, { tol, max: 800, still: 6, vmax: 10 });
  console.log("wp", x, y, ok, show(g.s));
  if (g.s.heldType !== FL) { console.log(" dropped; re-picking", show(g.s), flask()); if (!(await repick())) throw new Error("flask lost at " + x + "," + y + ": " + show(g.s)); marks.push([g.loops, "re-picked the flask"]); }
  if (!ok && Math.hypot(g.s.px - x, g.s.py - y) > 8) throw new Error(`waypoint ${x},${y}: ` + show(g.s));
  marks.push([g.loops, `carried past ${x},${y}`]);
}
// up through the gap beside the yellow platform. Measured (forks): the ship with the flask in hand passes only facing east
// with x.xl in a window about one pixel wide (xl 64..76 of square &87: px 2164, the flask at 2169), at rest in x, P alone;
// one pixel either side, or facing west, it bounces off the underside at py 3842..3849 (which is where the enhanced run
// rested for 60 samples before it slipped through at px 2164). The flask cannot be pocketed: store_object refuses sprites
// 8 lines and over (sprite_height_lookup >= &38) and the flask's sprite &76 is 15 lines (&70), in the enhanced game too
// (enhanced s5l's "S" did nothing). In this narrow place the ship's x jumps about 3 px when it turns, so the state is not
// reached by a simple controller: a seeded search in forks finds a key run that does it (hover at py 3874 with random W/Q
// taps, stop the x speed, then P alone while vx stays 0; on a bounce, fall back and go on). The first seed's run that
// gets the ship above py 3812 with the flask is played on the main machine.
const HY = 3874;
async function attempt(f, seed, max = 250) {
  const R = rng(seed); let n = 0; const keys = []; const st = async (k) => { keys.push(k); await f.step(k); n++; };
  while (n < max) {
    const m = 3 + Math.floor(R() * 10);
    for (let i = 0; i < m && n < max; i++) { const s = f.s; const k = []; const r = R();
      if (s.px < 2158) k.push("W"); else if (s.px > 2170) k.push("Q"); else if (i >= m - 2) { if (s.vx < 0) k.push("W"); else if (s.vx > 0) k.push("Q"); } else if (r < 0.3) k.push("W"); else if (r < 0.6) k.push("Q");
      if (s.py + s.vy * 0.5 > HY) k.push("P"); await st(k); }
    if (f.s.vx !== 0 || f.s.py < 3862) continue;
    while (n < max) { await st(["P"]); const s = f.s; if (s.py <= 3812 || s.vx !== 0 || (s.vy >= 0 && s.py < 3866)) break; }
    if (f.s.py <= 3812 && f.s.heldType === FL) return { ok: true, n, keys };
    while (f.s.py < HY - 6 && n < max) await st([]);
  }
  return { ok: false, n, keys };
}
let win = null;
for (let s0 = 1; s0 <= 64 && !win; s0 += 8) {
  const rs = await Promise.all([0, 1, 2, 3, 4, 5, 6, 7].map(async (d) => { const f = await g.fork(); try { return { seed: s0 + d, ...(await attempt(f, s0 + d)) }; } finally { await f.close(); } }));
  for (const r of rs) if (r.ok && (!win || r.n < win.n)) win = r;
}
if (!win) throw new Error("no passage found: " + show(g.s));
for (const k of win.keys) await g.step(k);
console.log("climb (seed " + win.seed + ", " + win.n + " loops)", g.loops, show(g.s));
if (g.s.heldType !== FL) throw new Error("flask lost in the climb: " + show(g.s));
if (g.s.py > 3812) throw new Error("climb stalled: " + show(g.s));
marks.push([g.loops, "up through the gap by the yellow platform, flask held"]);
const okA = await flyTo(g, 2140, 3816, { tol: 4, max: 300, still: 6, vmax: 10 });
console.log("alcove", okA, g.loops, show(g.s));
if (g.s.heldType !== FL || g.s.energy < 200) throw new Error("state: " + show(g.s));
marks.push([g.loops, "up through the platform; in the alcove holding the flask"]);
if (!process.env.DRY) commit("s21_carry", g, PARENT, {
  parent: "s19_throw", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "carry the flask along the enhanced route from the ledge below the bee-room door, up through the yellow platform, into the alcove (enhanced s5j, s5l)",
  route: "flyTo (vmax 10, tol 4, still 6) 2069,3972 / 2098,3973 / 2124,3972 / 2138,3942 / 2152,3908 / 2165,3872; re-pick with COMMA if dropped; seeded fork search (seeds 1.., 8 at a time, 250 loops) for a hover-and-P run that passes the gap; flyTo 2140,3816",
  goal: "flask still held; in the alcove at 2140,3816 within 4 px; energy >= 200",
  sensitivity: "the gap: with the flask held the ship passes only facing east at px 2164 (xl 64..76), x speed 0, P alone; any other x or facing bounces at py 3842..3849",
  hand_tuned: ["enhanced waypoints (s5j) and alcove 2140,3816 (s5l)", "vmax 10 (speed cap), tol 4, still 6", "re-pick: vmax 4, COMMA within 10 px", "gap search: hover py 3874, x kept in 2158..2170, taps W/Q 0.3/0.3, runs of 3..12 loops, the winning seed (16 when built)"],
});
g.kill(); process.exit(0);
