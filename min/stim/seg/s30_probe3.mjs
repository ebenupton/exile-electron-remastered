import { loadTo, segEnd, show, opx, checkpoint, mpcTo, pool } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s29_rcd"));
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16));
async function goto(x, y, tol, max) { for (let i = 0; i < max; i++) { if (Math.hypot(g.s.px - x, g.s.py - y) <= tol && Math.abs(g.s.vx) <= 2 && Math.abs(g.s.vy) <= 2) return true; await mpcTo(g, x, y, { horizon: 8, commit: 2, max: 1, tol: 0 }); } return false; }
if (!(await goto(2101, 3700, 3, 80))) throw new Error("hole");
let n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]);
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4], [2140, 3816, 4]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp"); }
await g.steps([], 40); await g.steps(["R"], 2); await g.steps([], 10);
for (let k = 0; k < 8 && g.s.heldType !== 0x4e; k++) { await g.steps(["G"], 1); await g.steps([], 5); }
for (const [x, y, tol] of [[2183, 3812, 4], [2186, 3700, 6], [2160, 3655, 3]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp2"); }
await g.steps([], 10); st("aim point");
const key = (o) => `t${o.type.toString(16)}`; const snap = (s) => s.slots.filter((o) => o.type).map((o) => `${o.i}:${key(o)}@${opx(o)}`);
const cands = [[], ["P"], ["L"], ["W"], ["Q"], ["P", "W"], ["L", "W"], ["P", "Q"], ["L", "Q"]];
const res = await pool(cands, async (c) => { const f = await g.fork(); try { const before = snap(f.s); const fl0 = f.s.flags;
  await f.step([...c, "SPACE"]); await f.step(c); const got = []; let minE = 255;
  for (let i = 0; i < 40; i++) { await f.step([]); minE = Math.min(minE, f.s.energy); }
  const after = snap(f.s); const gone = before.filter((b) => !after.some((a) => a.split("@")[0] === b.split("@")[0] && a.split("@")[1] === b.split("@")[1])).map((x) => x.split(":")[1]);
  const newO = after.filter((a) => !before.some((b) => b.split(":")[1] === a.split(":")[1])).map((x) => x.split(":")[1]);
  return { c: c.join("+") || "-", held: f.s.heldType.toString(16), flags: f.s.flags.toString(16), minE, px: f.s.px, py: f.s.py, gone: gone.join(" "), added: newO.join(" "), n: after.length }; } finally { await f.close(); } }, 8);
for (const r of res) console.log(JSON.stringify(r));
g.kill(); process.exit(0);
