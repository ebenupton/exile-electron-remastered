import { loadTo, segEnd, show, opx, mpcTo, pool } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s29_rcd"));
const st = (m, h = g) => console.log(m, h.loops, show(h.s), "fl" + h.s.flags.toString(16));
const doorOpen = (s) => s.slots.some((o) => o.type === 0x3d && Math.abs(opx(o)[0] - 2188) <= 4 && opx(o)[1] < 3645);
const robot = (s) => s.slots.filter((o) => o.type === 0x21).map((o) => opx(o).join(",")).join(" ") || "none";
async function goto(x, y, tol, max) { for (let i = 0; i < max; i++) { if (Math.hypot(g.s.px - x, g.s.py - y) <= tol && Math.abs(g.s.vx) <= 2 && Math.abs(g.s.vy) <= 2) return true; await mpcTo(g, x, y, { horizon: 8, commit: 2, max: 1, tol: 0 }); } return false; }
if (!(await goto(2101, 3700, 3, 80))) throw new Error("hole");
let n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]);
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4], [2140, 3816, 4]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp"); }
await g.steps([], 40); await g.steps(["R"], 2); await g.steps([], 10);
for (let k = 0; k < 8 && g.s.heldType !== 0x4e; k++) { await g.steps(["G"], 1); await g.steps([], 5); }
for (const [x, y, tol] of [[2183, 3812, 4], [2186, 3700, 6], [2160, 3655, 3]]) { if (!(await flyTo(g, x, y, { tol, still: 6, max: 400 }))) throw new Error("wp2"); }
st("aim"); await g.steps(["SPACE"], 1); await g.steps([], 12); st("after SPACE"); console.log("door open", doorOpen(g.s), "robot", robot(g.s));
// the grenade: G cycles to a grenade (0x50), then arm it with SPACE and report
for (let k = 0; k < 8 && g.s.heldType !== 0x50; k++) { await g.steps(["G"], 1); await g.steps([], 5); }
st("grenade?"); await g.steps(["SPACE"], 1); await g.steps([], 2);
console.log("objects after arm:", g.s.slots.filter((o) => o.type && o.type !== 0x4e).map((o) => `t${o.type.toString(16)}@${opx(o)}`).join(" "));
g.kill(); process.exit(0);
