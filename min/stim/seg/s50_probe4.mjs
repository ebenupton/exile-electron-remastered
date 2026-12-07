// s50_probe4.mjs (read-only): weapon state and the object slots (all, including empty-looking ones) at the parent end.
import { loadTo, segEnd, opx } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PARENT = segEnd(process.env.PAR || "s49_perch"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
const z = async (sym) => (await g.hex(`snap ${h(sym)} 1`))[0];
console.log("current_weapon", await z(P.current_weapon), "object_held", (await z(P.object_held)) << 24 >> 24, "autofire", await z(P.autofire_timeout));
console.log("slots:", g.s.slots.map((o) => `${o.i}:t${h(o.type)}@${o.x},${o.y}e${o.energy}`).join(" "));
g.kill(); process.exit(0);
