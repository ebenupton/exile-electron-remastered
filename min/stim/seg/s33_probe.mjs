import { loadTo, segEnd, show, opx, mpcTo, checkpoint, pool } from "./lib.mjs"; import { flyTo, P } from "../ctl.mjs";
const g = await loadTo(segEnd("s32_shaft"));
const near = (s, r = 250) => s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < r).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}e${o.energy}`).join(" ");
const st = (m, h = g) => console.log(m, h.loops, show(h.s), "w" + h.s.current_weapon, "|", near(h.s));
await g.steps(["R"], 2); await g.steps([], 6);
await flyTo(g, 2072, 2694, { tol: 3, max: 200 }); st("at 2072");
// watch the fire from 2062 (close enough to list it)
{ const f = await g.fork(); try { await flyTo(f, 2064, 2694, { tol: 2, max: 100 }); for (let i = 0; i < 16; i++) { await flyTo(f, 2064, 2694, { tol: 0, max: 10 }); st("watch", f); } } finally { await f.close(); } }
const cands = []; for (const Y of [2694, 2686, 2678, 2670]) for (const w of [0, 15, 30, 45]) cands.push({ Y, w });
const res = await pool(cands, async (c) => { const f = await g.fork(); try { let minE = 255; await f.steps([], 0);
  for (let i = 0; i < c.w; i++) await flyTo(f, 2072, c.Y, { tol: 0, max: 1 });
  let ok = false; for (let i = 0; i < 150 && !ok; i++) { ok = await flyTo(f, 2012, c.Y, { tol: 4, max: 1, still: 2 }); minE = Math.min(minE, f.s.energy); }
  return { ...c, ok, minE, at: [f.s.px, f.s.py], loops: f.loops, near: near(f.s) }; } finally { await f.close(); } }, 8);
for (const r of res) console.log(JSON.stringify(r));
g.kill(); process.exit(0);
