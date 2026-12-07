// probe (not a segment): from s33's end, creep west along the corridor and list what appears (the white birds), one fork
import { loadTo, segEnd, show, opx } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s33_firepot"));
const near = (s, r = 250) => s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < r).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}e${o.energy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "w" + g.s.current_weapon, "|", near(g.s));
let le = 255; for (const x of [2000, 1990, 1980, 1972]) { for (let i = 0; i < 40; i++) { await flyTo(g, x, 2696, { tol: 0, max: 1, vmax: 8 }); if (g.s.energy < le) st(`hit ${le}>${g.s.energy}`); le = g.s.energy; if (i % 10 === 0) st("  x" + x); } }
for (let i = 0; i < 6; i++) { await g.step(["SPACE"]); await g.steps([], 5); st("fired"); }
g.kill(); process.exit(0);
