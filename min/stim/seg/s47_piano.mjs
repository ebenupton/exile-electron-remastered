// s47_piano.mjs: segment 47 (parent s46_alcove: ship at rest on the piano (&43 at 2605,2995) in the alcove's right corner, pistol selected).
// Enhanced 13857-14001: pistol shots (aimed with K/O, ricochets) push the piano west, clear of the corner (piano px <= TARGET).
// Seeded fork macro search (as s44): K candidates of 4 macros a stage, the best one's first macro is played; cost = 8 x piano x
// + energy lost + leaving the corner (the pit west of the alcove, x < 2585, drops to the red robot's corridor).
// Env: DRY=1, K, SEED, STAGES, TARGET, EW (energy weight), FLOOR.
import { loadTo, segEnd, show, opx, pool, pans, commit, rng } from "./lib.mjs";
const PAR = "s46_alcove"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const K = +(process.env.K || 40), SEED = +(process.env.SEED || 1), STAGES = +(process.env.STAGES || 120), TARGET = +(process.env.TARGET || 2594), EW = +(process.env.EW || 1), FLOOR = +(process.env.FLOOR || 120);
const h = (n) => n.toString(16); const piano = (s) => s.slots.find((o) => o.type === 0x43 && (o.x || o.y)); const pxf = (s) => { const p = piano(s); return p ? (p.x * 256 + p.xl) / 16 : 2605; };
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + h(g.s.flags), "| piano", pxf(g.s).toFixed(1), piano(g.s) ? opx(piano(g.s))[1] : "-", "bullets", g.s.slots.filter((o) => o.type === 0x18 && (o.x || o.y)).length);
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const rep = (k, c) => Array(c).fill(k);
const MAC = { fire: [["SPACE"], ...rep([], 5)], fire2: [["SPACE"], [], [], ["SPACE"], [], []], turn: [["FUNC"], ...rep([], 5)], "O!": [["O"], ["O"], ["SPACE"], [], [], []], "K!": [["K"], ["K"], ["SPACE"], [], [], []],
  OO: rep(["O"], 6), KK: rep(["K"], 6), "o!": [["O"], ["SPACE"], [], [], [], []], "k!": [["K"], ["SPACE"], [], [], [], []], "I!": [["I"], [], ["SPACE"], [], [], []],
  east: rep(["W"], 3).concat(rep([], 3)), west: rep(["Q"], 3).concat(rep([], 3)), up: rep(["P"], 4).concat(rep([], 2)), down: rep(["L"], 6), wait: rep([], 6) };
const NAMES = Object.keys(MAC); const R = rng(SEED);
const cost = (s, e0, mE) => 8 * pxf(s) + EW * (e0 - mE) + (mE < FLOOR ? 2000 : 0) + (s.px < 2588 ? 40 * (2588 - s.px) : 0) + (s.py < 2940 ? 10 * (2940 - s.py) : 0) + (s.py > 3005 ? 2000 : 0) + 0.2 * (Math.abs(s.vx) + Math.abs(s.vy));
st("start"); let minE = 255; const chosen = [];
for (let stg = 0; stg < STAGES && pxf(g.s) > TARGET; stg++) {
  const cands = []; for (let c = 0; c < K; c++) cands.push([0, 1, 2, 3].map(() => NAMES[Math.floor(R() * NAMES.length)])); cands[0] = ["wait", "wait", "wait", "wait"];
  const e0 = g.s.energy; const res = await pool(cands, async (c) => { const f = await g.fork(); try { let mE = e0; for (const nm of c) for (const k of MAC[nm]) { await f.step(k); mE = Math.min(mE, f.s.energy); } for (let i = 0; i < 12; i++) { await f.step([]); mE = Math.min(mE, f.s.energy); } return cost(f.s, e0, mE); } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
  for (const k of MAC[cands[b][0]]) { await g.step(k); minE = Math.min(minE, g.s.energy); } chosen.push(cands[b][0]);
  if (stg % 4 === 0) st(`stage ${stg} ${cands[b].join(",")} cost ${res[b].toFixed(0)}`);
  if (g.s.energy < FLOOR) die("energy"); }
console.log(chosen.join(" ")); if (pxf(g.s) > TARGET) die("piano not moved"); marks.push([g.loops, "piano pushed west, clear of the corner"]);
for (let i = 0; i < 40; i++) { await g.step([]); minE = Math.min(minE, g.s.energy); } st("settled");
if (pxf(g.s) > TARGET + 1 || g.s.energy < FLOOR || g.s.px < 2585) die("end state"); const pn = await pans(g); if (pn.x || pn.y) die("pan not 0");
if (!process.env.DRY) commit("s47_piano", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, macros: chosen.join(" "), min_energy: minE, piano_x: pxf(g.s), search: { K, SEED } },
  intent: "enhanced 13857-14001: pistol shots (ricochets) push the piano west, clear of the alcove's right corner",
  route: "seeded fork macro search (K candidates of 4 macros + 12 idle a stage, first macro played) until the piano's x <= " + TARGET + "; 40 idle",
  goal: "piano (&43) x <= " + TARGET + ", ship in the alcove (x >= 2585), energy >= " + FLOOR + ", pan 0", sensitivity: "ricochets: every macro is fork-picked on the exact state",
  hand_tuned: [`K ${K} candidates of 4 macros, seed ${SEED}`, "macro set (the enhanced's O!/K!/OO/KK/I! with moves)", "cost 8 x piano x + energy lost; target " + TARGET] });
g.kill(); process.exit(0);
