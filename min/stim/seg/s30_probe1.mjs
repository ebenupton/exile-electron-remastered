import { loadTo, segEnd, show, opx, checkpoint, mpcTo } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s29_rcd"));
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16));
async function goto(x, y, tol, max) { for (let i = 0; i < max; i++) { if (Math.hypot(g.s.px - x, g.s.py - y) <= tol && Math.abs(g.s.vx) <= 2 && Math.abs(g.s.vy) <= 2) return true; await mpcTo(g, x, y, { horizon: 8, commit: 2, max: 1, tol: 0 }); } return false; }
st("start");
if (!(await goto(2101, 3700, 3, 80))) throw new Error("hole");
let n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]); st("top");
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4], [2140, 3816, 4]]) { const r = await flyTo(g, x, y, { tol, still: 6, max: 400 }); st(`wp ${x},${y} ${r}`); if (!r) break; }
await g.steps(["R"], 2); await g.steps([], 10); st("remembered alcove");
checkpoint(g, "s30_alcove");
g.kill(); process.exit(0);
