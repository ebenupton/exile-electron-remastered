import { loadTo, show, opx } from "./lib.mjs"; import fs from "fs";
const g = await loadTo(6184);
const near = () => g.s.slots.filter((o) => o.type && o.i !== g.s.player && o.x > 16 && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 200).map((o) => `#${o.i}t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
const mvs = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/harness/out/s5f.json"));
for (const mv of mvs) { await g.steps(mv, 4); console.log(g.loops, mv.join("+"), show(g.s), near()); }
g.kill(); process.exit(0);
