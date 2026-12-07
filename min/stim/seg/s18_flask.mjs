// s18_flask.mjs: segment 18 (parent: s17_platform). Goal: pick up the flask (type &4c) in the bee room (enhanced s5d1,
// b17488f212f8.mjs: "flask picked up in the bee room"; enhanced goto 1996,3810 then grab type 0x4c). Route: greedy fork
// search (as s10) to a point beside the flask (1994,3818), then a seeded fork search with COMMA among the moves, scored
// by the ship's distance to the flask and its speed (a direct chase pushes the flask away); done when held type 76.
import { pans, loadTo, segEnd, commit, show, opx, greedy, rng } from "./lib.mjs";
const PARENT = segEnd("s17_platform"); const g = await loadTo(PARENT); const marks = [];
const FL = 0x4c; const flask = () => g.s.slots.filter((o) => o.type === FL && o.i !== g.s.player && o.x > 16).map((o) => opx(o)).sort((a, b) => Math.hypot(a[0] - g.s.px, a[1] - g.s.py) - Math.hypot(b[0] - g.s.px, b[1] - g.s.py))[0];
const f0 = flask(); console.log("flask", f0, show(g.s));
if (!(await greedy(g, 1994, 3818, { K: 24, L: 16, stages: 40, tol: 4, seed: 1 }))) throw new Error("no approach: " + show(g.s));
marks.push([g.loops, "beside the flask in the bee room"]); console.log("beside", g.loops, show(g.s), flask());
const R = rng(11); const MOVES = [["COMMA"], ["COMMA", "P"], ["COMMA", "L"], ["COMMA", "W"], ["COMMA", "Q"], ["P"], ["L"], ["W"], ["Q"], []];
const sc = (s) => { const f = flask() || [s.px, s.py]; return Math.hypot(f[0] - s.px, f[1] - 4 - s.py) + 0.5 * (Math.abs(s.vx) + Math.abs(s.vy)) + 0.5 * (255 - s.energy); };
let n = 0;
while (g.s.heldType !== FL && n++ < 25) {
  const cands = []; for (let c = 0; c < 24; c++) { const seq = []; for (let i = 0; i < 12; i++) seq.push(MOVES[Math.floor(R() * MOVES.length)]); cands.push(seq); }
  const res = await Promise.all(cands.map(async (seq) => { const f = await g.fork(); let best = Infinity, at = 0; try { for (let i = 0; i < seq.length; i++) { await f.step(seq[i]); if (f.s.heldType === FL) { best = -1; at = i + 1; break; } const v = sc(f.s); if (v < best) { best = v; at = i + 1; } } } finally { await f.close(); } return [best, at]; }));
  let b = 0; res.forEach((c, i) => { if (c[0] < res[b][0]) b = i; });
  for (const k of cands[b].slice(0, res[b][1])) { await g.step(k); if (g.s.heldType === FL) break; }
  console.log(" stage", n, res[b][0].toFixed(1), show(g.s), flask());
}
if (g.s.heldType !== FL) throw new Error("no pick-up: " + show(g.s));
marks.push([g.loops, "picked up flask"]); console.log("held flask", g.loops, show(g.s));
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
if (!process.env.DRY) commit("s18_flask", g, PARENT, {
  parent: "s17_platform", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "pick up the flask in the bee room (enhanced s5d1)",
  route: "greedy (seed 1, 24 x 16, 40 stages) to 1994,3818; seeded fork search (seed 11, 24 x 12, COMMA among the moves) until held type 76",
  goal: "held type 76 (the flask); energy >= 200",
  sensitivity: "the flask's place (read from state); the bee room's floor; a direct chase pushes the flask away",
  hand_tuned: ["approach point 1994,3818 (enhanced goto 1996,3810 nudged)", "pick-up search seed 11, 24 x 12, score as s10 plus the flask distance"],
});
g.kill(); process.exit(0);
