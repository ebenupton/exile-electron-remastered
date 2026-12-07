// s31_pistol.mjs: segment 31 (parent s30_small). Enhanced 7584-7742 (sources 52d64c7eaca0.mjs, 4b8e8ca7e46e.mjs): through the open
// door into the small craft, onto the pistol (t5a; a collectable: COMMA while touching it puts it in the weapons tally,
// keys_collected+9 goes 0 -> &ff, and it leaves the list; it is never held). No pans.
import { loadTo, segEnd, show, opx, pool, pans, commit, MPC_MOVES } from "./lib.mjs"; import { flyTo, P } from "../ctl.mjs";
const PARENT = segEnd("s30_small"); const g = await loadTo(PARENT); const marks = []; const PISTOL = 0x5a;
const near = (s) => s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 90).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "|", near(g.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const tally = async (h) => (await h.hex(`snapr ${(P.keys_collected + PISTOL - 0x51).toString(16)} 1`))[0];
const sup = async (h) => (await h.hex(`snapr ${(P.object_stack_supporting + h.s.player).toString(16)} 1`))[0];
st("start"); if (await tally(g)) die("pistol already in the tally");
for (const [x, y, tol] of [[2166, 3660, 4], [2200, 3655, 4]]) if (!(await flyTo(g, x, y, { tol, still: 6, max: 300 }))) die("into the craft " + x + "," + y);
st("inside the craft"); marks.push([g.loops, "inside the small craft"]);
// the enhanced rule: MPC toward the pistol's place with COMMA down every loop (horizon 6, each move in a fork), until it is collected
const T = [2207, 3636]; let got = false;
for (let it = 0; it < 80 && !got && !(it >= 5 && g.s.slots.some((o) => o.type === PISTOL && Math.abs(opx(o)[0] - g.s.px) < 6 && Math.abs(opx(o)[1] - g.s.py) < 10)); it++) {
  const res = await pool(MPC_MOVES, async (mv) => { const f = await g.fork(); try { let c = false, minE = 255;
    for (let i = 0; i < 6 && !c; i++) { await f.step([...mv, "COMMA"]); minE = Math.min(minE, f.s.energy); c = (await tally(f)) === 0xff; }
    const q = f.s.slots.find((o) => o.type === PISTOL); const [tx, ty] = q ? opx(q) : T;
    return (c ? -1000 : 0) + Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) + mv.length * 0.05 + (255 - minE) * 4 + (f.s.held >= 0 ? 500 : 0); } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
  for (let i = 0; i < 2 && !got; i++) { await g.step([...MPC_MOVES[b], "COMMA"]); got = (await tally(g)) === 0xff; }
  if (it % 5 === 0) { st(`  reach ${JSON.stringify(MPC_MOVES[b])} sup ${(await sup(g)).toString(16)}`); }
}
// if the MPC has not collected it (the ship must also FACE the pistol), the grab lists of s29 in forks: the soonest clean one is played
let list = null;
if (!got) { st("grab lists from");
  const A = [[], ["Q"], ["W"], ["L"], ["P"], ["CONTROL"], ["CONTROL", "W"], ["CONTROL", "Q"]];
  const seqs = A.map((a) => [[a, 60]]); for (const a of [["Q"], ["W"], ["L"], ["P"]]) for (const k of [4, 8, 12, 16, 24]) for (const b of A) seqs.push([[a, k], [b, 60]]);
  const run = async (f, seq) => { let i = 0; for (const [k, n] of seq) for (let j = 0; j < n; j++) { await f.step([...k, "COMMA"]); i++; if ((await tally(f)) === 0xff) return i; } return -1; };
  const res = await pool(seqs, async (seq) => { const f = await g.fork(); try { const r = await run(f, seq); return r > 0 && f.s.energy >= 240 && f.s.held < 0 ? r : -1; } finally { await f.close(); } }, 8);
  let best = -1; res.forEach((r, i) => { if (r > 0 && (best < 0 || r < res[best])) best = i; });
  console.log("grab lists that work:", res.filter((r) => r > 0).length, "of", res.length, "best", best >= 0 && JSON.stringify(seqs[best]), res[best]);
  if (best >= 0) { list = seqs[best]; await run(g, list); got = (await tally(g)) === 0xff; } }
if (!got) die("no pick-up");
st("pistol collected"); marks.push([g.loops, "pistol collected"]); const at = g.loops;
await g.steps([], 20);
{ const q = g.s.slots.filter((o) => o.type === PISTOL); if (q.length) console.log("slots still typed &5a:", JSON.stringify(q)); if (q.some((o) => Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 90)) die("the pistol is still listed"); } if (g.s.held >= 0) die("something is held"); if (g.s.energy < 240) die("energy");
{ const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); } st("end");
if (!process.env.DRY) commit("s31_pistol", g, PARENT, { parent: "s30_small", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), pistol_collected_loop: at },
  intent: "enhanced 7584-7742: into the small craft through the open door; collect the pistol (a collectable: into the weapons tally)",
  route: `flyTo 2166,3660 / 2200,3655; then MPC by fork (9 moves, each with COMMA, horizon 6, 2 loops played) toward the pistol (its listed place, else 2207,3636) until the pistol is listed within 6,10 px; then COMMA with the fork-picked grab list ${JSON.stringify(list)} until keys_collected+9 is &ff; 20 idle`,
  goal: "keys_collected+9 (pistol) = &ff, no &5a in the list, hands empty, energy >= 240, view pan 0",
  sensitivity: "needs the craft's door open and the robot gone (s30); the pick-up is a touch with COMMA down",
  hand_tuned: ["the grab list (s29's, fork-picked)", "waypoints 2166,3660 / 2200,3655; pistol's place 2207,3636 (enhanced)"] });
g.kill(); process.exit(0);
