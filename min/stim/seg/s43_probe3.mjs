// s43_probe3.mjs (read-only): from a scratch checkpoint (keys from loop 0), step with KEYS for N loops, listing objects within 200 px
import { opx, SCRATCH, show } from "./lib.mjs"; import { Game, P, flyTo } from "../ctl.mjs"; import fs from "fs";
const g = await Game.create(); await g.replay(fs.readFileSync(`${SCRATCH}/${process.env.CK}.keys.bin`)); const h = (n) => n.toString(16);
async function info() { const dp = await g.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await g.hex(`snapr ${h(P.background_objects_data)} 256`);
  return g.s.slots.filter((o) => o.type && o.i !== g.s.player && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 200).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}${o.type >= 0x3c && o.type <= 0x42 ? " d" + h(bg[dp[o.i]]) : ""} e${o.energy}`).join(" "); }
const [tx, ty] = (process.env.TO || "2450,2940").split(",").map(Number); const N = +(process.env.N || 120);
for (let i = 0; i < N; i++) { if (i % 6 === 0) console.log(g.loops, show(g.s), "|", await info()); await flyTo(g, tx, ty, { max: 1, tol: 2 }); }
g.kill(); process.exit(0);
