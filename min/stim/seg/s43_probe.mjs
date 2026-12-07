// s43_probe.mjs (read-only): plain flyTo over waypoints from s42's end, with the doors' data and nearby objects at each
import { loadTo, segEnd, show, opx } from "./lib.mjs"; import { P, flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd(process.env.FROM || "s42_hole")); const h = (n) => n.toString(16);
const WPS = (process.env.WPS || "2425,2650,4;2436,2700,4;2437,2740,4;2446,2790,4;2446,2900,5;2444,2950,3").split(";").map((w) => w.split(",").map(Number));
async function info() { const dp = await g.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await g.hex(`snapr ${h(P.background_objects_data)} 256`);
  return g.s.slots.filter((o) => o.type && o.i !== g.s.player && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 250).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}${o.type >= 0x3c && o.type <= 0x42 ? " d" + h(bg[dp[o.i]]) : ""} e${o.energy}`).join(" "); }
console.log("start", g.loops, show(g.s), await info());
for (const [x, y, tol = 4] of WPS) { let minE = 255; const t0 = g.loops; let ok = false;
  for (let i = 0; i < 40 && !ok; i++) { ok = await flyTo(g, x, y, { tol, max: 10, still: 3 }); minE = Math.min(minE, g.s.energy); }
  console.log(`wp ${x},${y} ${ok} loops ${g.loops - t0} minE ${minE}`, g.loops, show(g.s), await info()); if (!ok) break; }
g.kill(); process.exit(0);
