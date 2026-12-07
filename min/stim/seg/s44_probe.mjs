// s44_probe.mjs (read-only): the state at the end of s43_red (17,632): ship, and the hover balls (&1a) with their energy.
import { loadTo, segEnd, show, opx } from "./lib.mjs";
const g = await loadTo(segEnd("s43_red")); console.log(show(g.s));
for (const o of g.s.slots) if (o.type) console.log(o.i, o.type.toString(16), opx(o), "v", o.vx, o.vy, "e", o.energy, "fl", o.flags.toString(16), "tm", o.timer);
g.kill(); process.exit(0);
