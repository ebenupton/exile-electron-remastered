// s41_probe.mjs: the enhanced s12c sequence from s40's end, printed (no commit): W to x 2514, 3 idle, Q to x 2503, then idle; objects near.
import { loadTo, segEnd, opx, show } from "./lib.mjs";
const g = await loadTo(segEnd("s40_perseus"));
const objs = (s) => s.slots.filter((o) => o.type && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 200).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)} f${o.flags.toString(16)}`).join(" ");
console.log("start", show(g.s), objs(g.s));
let n = 0; while (g.s.px < 2514 && n++ < 60) await g.step(["W"]); console.log("at switch", show(g.s), objs(g.s));
for (let i = 0; i < 3; i++) await g.step([]);
n = 0; while (g.s.px > 2503 && n++ < 60) await g.step(["Q"]); console.log("back", show(g.s), objs(g.s));
for (let i = 0; i < 40; i++) await g.step([]); console.log("idle40", show(g.s), objs(g.s));
g.kill(); process.exit(0);
