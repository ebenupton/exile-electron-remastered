import { loadTo, segEnd, show, opx, checkpoint, mpcTo, pool } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s29_rcd"));
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16));
const list = (s) => s.slots.map((o) => o.type ? `${o.i}:t${o.type.toString(16)}@${opx(o)}` : `${o.i}:-`).join(" ");
async function goto(x, y, tol, max) { for (let i = 0; i < max; i++) { if (Math.hypot(g.s.px - x, g.s.py - y) <= tol && Math.abs(g.s.vx) <= 2 && Math.abs(g.s.vy) <= 2) return true; await mpcTo(g, x, y, { horizon: 8, commit: 2, max: 1, tol: 0 }); } return false; }
if (!(await goto(2101, 3700, 3, 80))) throw new Error("hole");
let n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]);
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4], [2140, 3816, 4]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp"); }
await g.steps([], 40); await g.steps(["R"], 2); await g.steps([], 10);
for (let k = 0; k < 8 && g.s.heldType !== 0x4e; k++) { await g.steps(["G"], 1); await g.steps([], 5); }
for (const [x, y, tol] of [[2183, 3812, 4], [2186, 3700, 6], [2160, 3655, 3]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp2"); }
st("aim"); console.log(list(g.s));
for (const [x, y] of [[2150, 3650], [2140, 3650], [2130, 3650]]) { await flyTo(g, x, y, { tol: 3, still: 6, max: 200 }); st(`at ${x},${y}`); console.log(list(g.s)); }
g.kill(); process.exit(0);
