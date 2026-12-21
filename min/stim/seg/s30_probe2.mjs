import { loadTo, segEnd, show, opx, checkpoint, mpcTo } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s29_rcd"));
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16));
const near = (x, y, r) => g.s.slots.filter((o) => o.type && o.i !== g.s.player && Math.hypot(opx(o)[0] - x, opx(o)[1] - y) < r).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
async function goto(x, y, tol, max) { for (let i = 0; i < max; i++) { if (Math.hypot(g.s.px - x, g.s.py - y) <= tol && Math.abs(g.s.vx) <= 2 && Math.abs(g.s.vy) <= 2) return true; await mpcTo(g, x, y, { horizon: 8, commit: 2, max: 1, tol: 0 }); } return false; }
if (!(await goto(2101, 3700, 3, 80))) throw new Error("hole");
let n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]);
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4], [2140, 3816, 4]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp"); }
await g.steps([], 40); await g.steps(["R"], 2); await g.steps([], 10); st("remembered alcove");
for (let k = 0; k < 8 && g.s.heldType !== 0x4e; k++) { await g.steps(["G"], 1); await g.steps([], 5); }
st("RCD"); console.log("alcove near", near(2140, 3816, 100));
for (const [x, y, tol] of [[2183, 3812, 4], [2186, 3700, 6], [2160, 3655, 3]]) { const r = await flyTo(g, x, y, { tol, still: 6, max: 400 }); st(`wp ${x},${y} ${r}`); if (!r) break; }
console.log("door near", near(2160, 3650, 100));
g.kill(); process.exit(0);
