// s38_redkey.mjs: segment 38 (parent s37_gap). Enhanced 9161-9711: up the gap beside the slab into the surface wind, touch the
// placeholder (&49: it becomes the red key &52, which the wind blows east), chase the key along the surface and collect it
// (keys_collected+1 = &ff). Closed loop: the enhanced rule: MPC by fork (each move held HORIZON loops with COMMA down, cost =
// distance to the key (its place in the fork) + 4 x energy lost, the cheapest played one loop); then grab lists by fork if needed. No pans.
import { loadTo, segEnd, show, opx, pool, pans, commit } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PARENT = segEnd("s37_gap"); const g = await loadTo(PARENT); const marks = []; const SPD = +(process.env.SPD || 3); const KEY = 0x52, HOR = +(process.env.HOR || 5), EW = +(process.env.EW || 4);
const near = (s) => s.slots.filter((o) => o.type && o.i !== s.player && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 250).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "|", near(g.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const tally = async (h) => (await h.hex(`snapr ${(P.keys_collected + KEY - 0x51).toString(16)} 1`))[0];
const thing = (s, types) => s.slots.filter((o) => types.includes(o.type) && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 400).sort((a, b) => Math.hypot(opx(a)[0] - s.px, opx(a)[1] - s.py) - Math.hypot(opx(b)[0] - s.px, opx(b)[1] - s.py))[0];
if (await tally(g)) die("red key already in the tally"); st("start"); let minE = 255;
let n = 0; while (g.s.py > 2520 && n++ < 80) { const x = g.s.px; await g.step(x > 1033 ? ["P", "Q"] : x < 1027 ? ["P", "W"] : ["P"]); minE = Math.min(minE, g.s.energy); }
if (g.s.py > 2520) die("gap not climbed"); st("top of the gap"); marks.push([g.loops, "top of the gap: in the wind"]);
let got = false;
const mpc = async (types, off, dflt, moves) => { const e0 = g.s.energy;
  const res = await pool(moves, async (mv) => { const f = await g.fork(); try { let c = false, mE = 255;
    for (let i = 0; i < HOR && !c; i++) { await f.step([...mv, "COMMA"]); mE = Math.min(mE, f.s.energy); c = (await tally(f)) === 0xff; }
    const k = thing(f.s, types); const [tx, ty] = k ? [opx(k)[0] + off[0], opx(k)[1] + off[1]] : dflt;
    return (c ? -1000 : 0) + Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) + mv.length * 0.05 + Math.max(0, e0 - mE) * EW + SPD * (Math.abs(f.s.vx) + Math.abs(f.s.vy)); } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
  await g.step([...moves[b], "COMMA"]); minE = Math.min(minE, g.s.energy); got = (await tally(g)) === 0xff; return moves[b]; };
let seenKey = false;
for (let i = 0; i < 150 && !got; i++) { const mv = await mpc([0x49, KEY], [-3, -16], [1100, 2506], [[], ["L"], ["Q"], ["L", "Q"], ["W"], ["L", "W"], ["P", "Q"]]);
  if (!seenKey && thing(g.s, [KEY])) { seenKey = true; st("the red key is out"); marks.push([g.loops, "placeholder touched: the red key is out"]); }
  if (i % 10 === 0) st("  reach " + JSON.stringify(mv)); if (g.s.px > 1200) break; if (g.s.energy < 40) die("energy"); }
st("after the reach"); if (!seenKey && !got) die("the key never appeared");
for (let i = 0; i < +(process.env.CHASE || 450) && !got; i++) { if (!thing(g.s, [KEY])) { st("key lost from the list"); break; }
  const mv = await mpc([KEY], [-4, -16], [g.s.px, g.s.py], [[], ["L"], ["Q"], ["W"], ["L", "W"], ["P", "W"], ["P"], ["P", "Q"], ["L", "Q"]]);
  if (i % 15 === 0) st("  chase " + JSON.stringify(mv)); if (g.s.energy < 40) die("energy"); }
st(got ? "collected in the chase" : "end of the chase"); marks.push([g.loops, "end of the chase"]);
let list = null;
if (!got) { for (let i = 0; i < 40; i++) { await g.step([]); minE = Math.min(minE, g.s.energy); } st("settled");
  const A = [[], ["W"], ["Q"], ["CONTROL"], ["CONTROL", "W"], ["CONTROL", "Q"], ["L"], ["L", "W"], ["L", "Q"]]; const seqs = [];
  for (const a of A) for (const k of [0, 4, 8, 12, 20]) for (const b of A) seqs.push([[a, k], [b, 40]]);
  const run = async (f, seq) => { let i = 0; for (const [k, c] of seq) for (let j = 0; j < c; j++) { await f.step([...k, "COMMA"]); i++; if ((await tally(f)) === 0xff) return i; } return -1; };
  const res = await pool(seqs, async (seq) => { const f = await g.fork(); try { const e0 = f.s.energy; const r = await run(f, seq); return r > 0 && f.s.energy >= e0 - 4 ? r : -1; } finally { await f.close(); } }, 8);
  let best = -1; res.forEach((r, i) => { if (r > 0 && (best < 0 || r < res[best])) best = i; });
  console.log("grab lists that work:", res.filter((r) => r > 0).length, "of", res.length, "best", best >= 0 && JSON.stringify(seqs[best]), res[best]);
  if (best >= 0) { list = seqs[best]; await run(g, list); got = (await tally(g)) === 0xff; } }
if (!got) die("red key not collected"); const at = g.loops; st("red key collected"); marks.push([g.loops, "red key collected"]);
// after the pick-up the ship is doing 76 east in the wind: 10 idle loops took its energy from 255 to 1 (probe). So: a survival MPC
// (each move held SH = 30 loops in a fork; cost = 4 x energy lost + speed at the end; the cheapest played 2 loops) until slow, or 60 loops.
// With SH 12 it took two knocks (255 > 127 > 1); with 30, ONE knock of 128 at 1154,2508 (7 loops after the pick-up; every move had it in its
// horizon), then Q / L+Q on the ground hold the ship against the wind: it stops at 1228,2507. The knock is accepted (the enhanced route lost 170 here).
{ const SH = +(process.env.SH || 30), MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]]; let le = g.s.energy;
  for (let i = 0; i < 30; i++) { const e0 = g.s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255; for (let j = 0; j < SH; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); } return Math.max(0, e0 - mE) * 4 + 0.5 * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + mv.length * 0.05; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2; j++) { await g.step(MV[b]); if (g.s.energy < le) st(`  ENERGY ${le} > ${g.s.energy}`); le = g.s.energy; minE = Math.min(minE, le); }
    if (i % 3 === 0) st(`  survive ${JSON.stringify(MV[b])} cost ${res[b].toFixed(1)}`);
    if (i >= 5 && Math.abs(g.s.vx) <= 3 && Math.abs(g.s.vy) <= 3) break; } }
if (g.s.energy < +(process.env.MINE || 130)) die("energy after the pick-up"); const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); if (g.s.pockets_used !== 3) die("pockets"); st("end");
if (!process.env.DRY) commit("s38_redkey", g, PARENT, { parent: "s37_gap", start: PARENT, marks, extra: { pan_offsets_at_end: pn, red_key_collected_loop: at, min_energy: minE, grab_list: list, mpc: { HOR, EW } },
  intent: "enhanced 9161-9711: up the gap into the wind, touch the placeholder, chase the red key east along the surface, collect it",
  route: "P (x kept 1027..1033) to py <= 2520; MPC with COMMA toward the placeholder/key (offset -3,-16), then toward the key (-4,-16) until collected; grab lists by fork if the chase ends without it; then a survival MPC (horizon 30, 2 loops played) until the ship is slow",
  goal: "keys_collected+1 = &ff (red key), energy >= 130 at the end (one wind knock of 128 accepted), ship at rest on the surface, pockets 3, view pan 0",
  sensitivity: "high: the wind's knocks and the key's flight; every loop's move is fork-picked on the exact state",
  hand_tuned: ["MPC horizon 5, one loop played, energy weight 4 (the enhanced's)", "the move sets and offsets (the enhanced's)", "gap x band 1027..1033, top py 2520", "survival horizon 30 (12 took two knocks)", "end energy floor 130"] });
g.kill(); process.exit(0);
