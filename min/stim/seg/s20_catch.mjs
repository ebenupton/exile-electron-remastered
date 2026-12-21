// s20_catch.mjs: segment 20 (parent: s19_dash). Goal: catch the flask thrown out of the bee room (enhanced s5dash phase 2,
// 5c13fb9583c2.mjs, and s5i.json's seventeen COMMA moves, three loops each). The enhanced catch does not replay here, so a
// seeded fork search (8 forks a stage, cap) over variants of s5i.json picks the moves; each stage is played on the main
// machine. Win: the flask held (type 76), energy >= 200.
import { loadTo, commit, show, opx, rng } from "./lib.mjs"; import fs from "fs";
const PARENT = 6224; const g = await loadTo(PARENT); const marks = [];
const S5I = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/harness/out/s5i.json"));
const FL = 0x4c; const MV = [["L", "W"], ["L"], ["L", "Q"], ["W"], ["Q"], []].map((m) => [...m, "COMMA"]);
const flask = (s) => s.slots.filter((o) => o.type === FL && o.i !== s.player && o.x > 16).map((o) => opx(o))[0];
const score = (s) => { const f = flask(s) || [s.px, s.py]; return Math.hypot(f[0] - s.px, f[1] - 4 - s.py) + (255 - s.energy) * 0.5 + (s.energy < 200 ? 100 : 0); };
const R = rng(9);
let n = 0;
while (g.s.heldType !== FL && n++ < 40) {
  const cands = []; for (let c = 0; c < 8; c++) cands.push(S5I.map((m) => (R() < 0.25 ? MV[Math.floor(R() * MV.length)] : m)));
  const res = await Promise.all(cands.map(async (seq) => { const f = await g.fork(); let sc = Infinity, at = 0; try { for (let i = 0; i < seq.length; i++) { await f.steps(seq[i], 3); if (f.s.heldType === FL) { sc = -1; at = i + 1; break; } const v = score(f.s); if (v < sc) { sc = v; at = i + 1; } if (f.s.energy < 30) break; } } finally { await f.close(); } return [sc, at]; }));
  let b = 0; res.forEach((c, i) => { if (c[0] < res[b][0]) b = i; });
  for (const m of cands[b].slice(0, res[b][1])) { await g.steps(m, 3); if (g.s.heldType === FL) break; }
  console.log(" stage", n, res[b][0].toFixed(1), show(g.s), "flask", flask(g.s));
}
if (g.s.heldType !== FL) throw new Error("not caught: " + show(g.s));
marks.push([g.loops, "caught the flask"]); console.log("end", g.loops, show(g.s));
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
if (!process.env.DRY) commit("s20_catch", g, PARENT, {
  parent: "s19_dash", start: PARENT, marks,
  intent: "catch the flask thrown out of the bee room (enhanced s5dash phase 2)",
  route: "seeded fork search (seed 9, 8 forks a stage, 25% mutation of s5i.json's moves, 3 loops a move) until the flask is held",
  goal: "held type 76 (the flask); energy >= 200",
  sensitivity: "the flask's flight (read from state); the shaft's geometry",
  hand_tuned: ["8 forks a stage (cap)", "seed 9; move set L/W/Q + COMMA; score = distance to flask + energy"],
});
g.kill(); process.exit(0);
