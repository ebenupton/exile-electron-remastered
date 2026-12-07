import { loadTo, segEnd, show, opx, pool } from "./lib.mjs";
const g = await loadTo(segEnd("s29_rcd"));
console.log(show(g.s), "held", g.s.held, "heldType", g.s.heldType);
for (const o of g.s.slots) if (o.type) console.log(o.i, "t" + o.type.toString(16), opx(o).join(","), "v", o.vx, o.vy, "fl", o.flags.toString(16), "en", o.energy, "tm", o.timer);
g.kill(); process.exit(0);
