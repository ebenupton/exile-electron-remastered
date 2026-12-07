// s19_dash.mjs: segment 19 (parent: s18_flask). Goal: dash out of the bee room with the flask, throwing it ahead through
// the closing door (enhanced s5dash, 5c13fb9583c2.mjs phase 1: s5f.json's sixteen moves, four loops each, then the flask
// is thrown with PERIOD). The enhanced run's moves do not replay here (the bees' shots differ: a replay died at 6232), so a
// seeded fork search over variants of s5f (each move kept or replaced with prob 0.2 from the enhanced move set, four loops
// each) picks the best run in stages; the win is the flask thrown (not held) ahead of the ship, and the ship alive (energy >= 200).
import { loadTo, commit, show, opx, rng } from "./lib.mjs"; import fs from "fs";
const PARENT = 6184; const g = await loadTo(PARENT); const marks = [];
const S5F = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/harness/out/s5f.json"));
const FL = 0x4c; const SET = [["W"], ["Q"], ["P", "W"], ["L", "W"], ["L", "Q"], ["W", "PERIOD"], ["P", "W"], ["L"], ["P"], []];
const flask = (s) => s.slots.filter((o) => o.type === FL && o.i !== s.player && o.x > 16).map((o) => opx(o))[0];
const score = (s) => { const f = flask(s); const thrown = s.heldType !== FL; return (thrown ? 0 : 60) + (f ? Math.max(0, 2060 - f[0]) * 0.2 : 20) + (255 - s.energy) * 0.5 + (s.energy < 200 ? 200 : 0); };
const done = (s) => { const f = flask(s); return s.heldType !== FL && s.energy >= 200 && !!f && f[0] > s.px + 5; };
const R = rng(5); let best = null;
for (let st = 0; st < 8 && !(done(g.s)); st++) {
  const cands = []; for (let c = 0; c < 8; c++) cands.push(S5F.map((m) => (R() < 0.2 ? SET[Math.floor(R() * SET.length)] : m)));
  const res = await Promise.all(cands.map(async (seq) => { const f = await g.fork(); let sc = Infinity, at = 0; try { for (let i = 0; i < seq.length; i++) { await f.steps(seq[i], 4); const v = score(f.s); if (v < sc) { sc = v; at = i + 1; } if (f.s.energy < 30) break; if (done(f.s)) { sc = -1; at = i + 1; break; } } } finally { await f.close(); } return [sc, at]; }));
  let b = 0; res.forEach((c, i) => { if (c[0] < res[b][0]) b = i; });
  for (const m of cands[b].slice(0, res[b][1])) await g.steps(m, 4);
  console.log(" stage", st, res[b][0].toFixed(1), show(g.s), "flask", flask(g.s));
}
if (!done(g.s)) throw new Error("no dash: " + show(g.s));
marks.push([g.loops, "dashed out of the bee room; flask thrown ahead"]); console.log("end", g.loops, show(g.s), "flask", flask(g.s));
if (!process.env.DRY) commit("s19_dash", g, PARENT, {
  parent: "s18_flask", start: PARENT, marks,
  intent: "dash out of the bee room with the flask, thrown ahead through the closing door (enhanced s5dash phase 1)",
  route: "seeded fork search (seed 5, 8 variants of enhanced s5f.json, 4 loops a move, 8 stages) for a run ending with the flask thrown and the ship alive",
  goal: "flask not held and ahead of the ship (x more than 5 px east); energy >= 200",
  sensitivity: "the bees and their shots (the enhanced moves replayed in this build died at 6232, so the search picks variants); the door's closing time",
  hand_tuned: ["8 forks a stage at most (cap)", "enhanced s5f.json's sixteen moves as the seed of the search (4 loops a move)", "move set SET and mutation probability 0.2; seed 5; score weights"],
});
g.kill(); process.exit(0);
