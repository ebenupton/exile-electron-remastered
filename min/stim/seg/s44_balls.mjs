// s44_balls.mjs: segment 44 (parent s43_red, end 17,632 at 2494,2774 on the ledge, energy 211). The three hover balls (&1a, energy 4,
// listed at 2491,2764 / 2495,2755 / 2486,2768) are shot with the pistol (already selected). Closed loop: a seeded macro search by fork
// (K candidates of 3 macros a stage, the best one's first macro is played); score = balls gone (left the list from energy <= 10: a
// pistol hit takes 10), 4 x ship energy lost, keeping the ship over the ledge. Ends when no ball has been listed for 40 loops.
import { loadTo, segEnd, show, opx, pool, pans, commit, rng } from "./lib.mjs";
const PARENT = segEnd("s43_red"); const g = await loadTo(PARENT); const marks = [];
const K = +(process.env.K || 24), SEED = +(process.env.SEED || 1), STAGES = +(process.env.STAGES || 90);
const balls = (s) => s.slots.filter((o) => o.type === 0x1a && (o.x || o.y));
const bstr = (s) => balls(s).map((o) => `#${o.i}@${opx(o)}e${o.energy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "|", bstr(g.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
// tracker: balls gone (from energy <= 10), balls seen, quiet loops, min ship energy
const track = (t, s) => { const now = new Map(balls(s).map((o) => [o.i, o.energy]));
  for (const [i, e] of t.last) { if (!now.has(i)) { if (e <= 10) t.gone++; else t.away++; } }
  for (const i of now.keys()) if (!t.last.has(i)) t.seen++; t.last = now; t.minE = Math.min(t.minE, s.energy); t.quiet = now.size ? 0 : t.quiet + 1; };
const clone = (t) => ({ ...t, last: new Map(t.last) });
const T = { last: new Map(), gone: 0, away: 0, seen: 0, minE: 255, quiet: 0 };
track(T, g.s); st("start");
const rep = (k, c) => Array(c).fill(k);
const MAC = { fire: [["SPACE"], ...rep([], 5)], fire2: [["SPACE"], [], [], ["SPACE"], [], []], fire3: [["SPACE"], [], ["SPACE"], [], ["SPACE"], []],
  turn: [["FUNC"], [], ["SPACE"], ...rep([], 3)], east: rep(["W"], 4), west: rep(["Q"], 4), up: [["P"], [], ["SPACE"], [], [], []],
  down: [["L"], [], ["SPACE"], [], [], []], aimK: [["K"], ["K"], ["SPACE"], ...rep([], 3)], aimO: [["O"], ["O"], ["SPACE"], ...rep([], 3)],
  hop: [["SPACE", "P"], ...rep(["P"], 3), [], []], wait: rep([], 6), brakeE: [["Q"], ["Q"], ["FUNC"], ["SPACE"], [], []], brakeW: [["W"], ["W"], ["FUNC"], ["SPACE"], [], []] };
const NAMES = Object.keys(MAC); const R = rng(SEED);
const cost = (t, s, e0) => { let c = -200 * t.gone + 8 * (e0 - t.minE) + (s.energy < 150 ? 300 : 0) + 0.5 * (Math.abs(s.vx) + Math.abs(s.vy));
  for (const o of balls(s)) { const d = Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py); if (d < 20) c += 1.5 * (20 - d); }
  return c; };
let quiet = 0; const chosen = [];
for (let stg = 0; stg < STAGES; stg++) {
  if (T.gone >= 3 && !balls(g.s).length) break;
  const cands = []; for (let c = 0; c < K; c++) cands.push([0, 1, 2, 3].map(() => NAMES[Math.floor(R() * NAMES.length)]));
  cands[0] = ["fire", "fire", "fire", "fire"]; cands[1] = ["wait", "wait", "wait", "wait"];
  const e0 = g.s.energy; const res = await pool(cands, async (c) => { const f = await g.fork(); const t = clone(T); t.minE = e0; try { for (const nm of c) for (const k of MAC[nm]) { await f.step(k); track(t, f.s); } return cost(t, f.s, e0); } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
  for (const k of MAC[cands[b][0]]) { await g.step(k); track(T, g.s); } chosen.push(cands[b][0]);
  if (stg % 4 === 0) st(`stage ${stg} ${cands[b].join(",")} cost ${res[b].toFixed(0)} gone ${T.gone} away ${T.away} minE ${T.minE}`);
  if (T.minE < 120) die("energy");
}
st(`after the fight: gone ${T.gone} away ${T.away} seen ${T.seen} minE ${T.minE}`); console.log(chosen.join(" "));
if (balls(g.s).length) die("balls still listed");
for (let i = 0; i < 40; i++) { await g.step([]); track(T, g.s); if (balls(g.s).length) die("a ball is back"); }
st("settled");
if (g.s.energy < +(process.env.MINE || 150)) die("energy"); { const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); }
if (!process.env.DRY) commit("s44_balls", g, PARENT, { parent: "s43_red", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), macros: chosen.join(" "), min_energy: T.minE, search: { K, SEED } },
  intent: "enhanced 12801-13427 after the red door: the hover balls (&1a) that followed the ship up the shaft shot dead with the pistol",
  route: "seeded fork macro search (K candidates of 3 macros a stage, first macro played), until no ball is listed; 40 idle",
  goal: "no &1a listed for 40 loops, ship energy >= 150, pan 0",
  sensitivity: "the balls' chase (the game's RNG): every macro is fork-picked on the exact state",
  hand_tuned: [`K ${K} candidates of 3 macros, seed ${SEED}`, "macro set (s34's, with brake/hop)", "gone = a ball leaving the list from energy <= 10"] });
g.kill(); process.exit(0);
