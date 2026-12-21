// s34_birds.mjs: segment 34 (parent s33_firepot). Enhanced 8016-8360's second part: the two white birds (&2f) of the bush at square
// (&77,&54) (px 1904..1919, py 2688..2719, background object data &88 = bush not listed, 2 birds) are shot with the pistol.
// On this build they come out when the bush's COLUMN enters the view (the ship at px <= 1965: the view's left edge is 3 squares
// west of the ship), not at 2012 as on the enhanced build (wider view). The ship faces the way it last thrust; FUNC turns it.
// Closed loop: creep west until a bird is listed; then a seeded macro search by fork (K candidates of 3 macros a stage; the best
// one's first macro is played), score = damage done to the birds, kills, 4 x ship energy lost, and keeping station. No pans.
import { loadTo, segEnd, show, opx, pool, pans, commit, rng } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s33_firepot"); const g = await loadTo(PARENT); const marks = [];
const K = +(process.env.K || 24), SEED = +(process.env.SEED || 1), STAGES = +(process.env.STAGES || 110), XLO = 1972, XHI = 2030;
const birds = (s) => s.slots.filter((o) => o.type === 0x2f && (o.x || o.y));
const bstr = (s) => birds(s).map((o) => `#${o.i}@${opx(o)}v${o.vx},${o.vy}e${o.energy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "|", bstr(g.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
// tracker: damage done to the birds, and kills (a bird that leaves the list from energy <= 14 is dead; from more, it has only gone away)
const track = (t, s) => { const now = new Map(birds(s).map((o) => [o.i, o.energy]));
  for (const [i, e] of t.last) { if (now.has(i)) { if (now.get(i) < e) t.dmg += e - now.get(i); } else if (e <= 14) { t.kills++; t.dmg += e; } else t.away++; }
  for (const i of now.keys()) if (!t.last.has(i)) t.seen++; t.last = now; t.minE = Math.min(t.minE, s.energy); };
const clone = (t) => ({ ...t, last: new Map(t.last) });
const T = { last: new Map(), dmg: 0, kills: 0, away: 0, seen: 0, minE: 255 };
// to the trigger: creep west until the first bird is listed
let n = 0; while (!birds(g.s).length && n++ < 300) await flyTo(g, 1960, 2696, { tol: 0, max: 1, vmax: 6 });
if (!birds(g.s).length) die("no bird"); track(T, g.s); st("first bird out"); marks.push([g.loops, "the bush's column in view: first white bird out"]);
const rep = (k, c) => Array(c).fill(k);
const MAC = { fire: [["SPACE"], ...rep([], 5)], fire2: [["SPACE"], [], [], ["SPACE"], [], []], fire3: [["SPACE"], [], ["SPACE"], [], ["SPACE"], []], turn: [["FUNC"], [], ["SPACE"], ...rep([], 3)],
  east: rep(["W"], 6), west: rep(["Q"], 6), eastT: [["W"], ["W"], ["W"], ["FUNC"], ["SPACE"], []], westT: [["Q"], ["Q"], ["Q"], ["FUNC"], ["SPACE"], []], hop: [["SPACE", "P"], ...rep(["P"], 3), [], []],
  up: [["P"], ["P"], ["SPACE"], ["P"], [], []], wait: rep([], 6), aimK: [["K"], ["K"], ["SPACE"], ...rep([], 3)], aimO: [["O"], ["O"], ["SPACE"], ...rep([], 3)], brakeE: [["Q"], ["Q"], ["FUNC"], ["SPACE"], [], []], brakeW: [["W"], ["W"], ["FUNC"], ["SPACE"], [], []] };
const NAMES = Object.keys(MAC); const R = rng(SEED);
const cost = (t, s, e0) => { let c = -t.dmg - 150 * t.kills + 4 * (e0 - t.minE) + (s.energy < 250 ? 200 : 0);
  if (s.px < XLO) c += 3 * (XLO - s.px); if (s.px > XHI) c += 3 * (s.px - XHI); c += 0.5 * Math.abs(s.vx);
  for (const o of birds(s)) { const d = Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py); if (d < 26) c += 2 * (26 - d); } return c; };
const chosen = []; let quiet = 0;
for (let stg = 0; stg < STAGES; stg++) {
  if (T.kills >= 2 && !birds(g.s).length) break;
  if (!birds(g.s).length) { quiet++; } else quiet = 0;
  const cands = []; for (let c = 0; c < K; c++) cands.push([0, 1, 2].map(() => NAMES[Math.floor(R() * NAMES.length)])); cands[0] = ["fire", "fire", "fire"]; cands[1] = ["wait", "wait", "wait"];
  const e0 = T.minE; const res = await pool(cands, async (c) => { const f = await g.fork(); const t = clone(T); try { for (const nm of c) for (const k of MAC[nm]) { await f.step(k); track(t, f.s); } return cost(t, f.s, e0); } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
  for (const k of MAC[cands[b][0]]) { await g.step(k); track(T, g.s); } chosen.push(cands[b][0]);
  if (stg % 4 === 0) st(`stage ${stg} ${cands[b].join(",")} cost ${res[b].toFixed(0)} dmg ${T.dmg} kills ${T.kills} away ${T.away} minE ${T.minE}`);
  if (T.minE < 200) die("energy");
}
st(`after the fight: kills ${T.kills} dmg ${T.dmg} away ${T.away} seen ${T.seen} minE ${T.minE}`); console.log(chosen.join(" "));
if (T.kills < 2) die("birds not both dead"); marks.push([g.loops, "both white birds shot dead"]);
for (let i = 0; i < 40; i++) { await g.step([]); if (birds(g.s).length) die("a bird is back"); } st("settled");
if (g.s.energy < +(process.env.MINE || 250) || g.s.pockets_used !== 3) die("energy or pockets"); { const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); }
if (!process.env.DRY) commit("s34_birds", g, PARENT, { parent: "s33_firepot", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), macros: chosen.join(" "), min_energy: T.minE, search: { K, SEED } },
  intent: "enhanced 8016-8360 after 'ready': both white birds of the corridor's bush shot dead with the pistol",
  route: "creep west (flyTo 1960,2696 vmax 6) until a &2f is listed (the bush's column enters the view at px 1965); then macros of 6 loops picked by seeded fork search until both birds are dead; 40 idle",
  goal: "two &2f killed (left the list from energy <= 14), none listed for 40 loops, ship energy >= 250, pockets 3, view pan 0",
  sensitivity: "the birds' flight (the game's RNG): every macro is fork-picked on the exact state",
  hand_tuned: ["macro set (the enhanced s10d's, plus turn/brake with FUNC)", `K ${K} candidates of 3 macros, seed ${SEED}`, "station 1972..2030 (clear of the fire pot at 2050), bird-distance guard 26 px", "kill = a bird leaving the list from energy <= 14"] });
g.kill(); process.exit(0);
