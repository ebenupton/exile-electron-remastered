// polished s01 control: W on the ledge to touch the switch (walking), Q back to the lower door, fall through
import { Game } from "../../ctl.mjs"; import { tuntil, tstep, writeRun } from "../lib.mjs";
const g = await Game.create(); g.th = 0;
const sw = (s) => s.slots.find(o => o.type === 66);
const log = (t) => console.log(String(g.loops).padStart(4), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} en ${g.s.energy} th ${g.th}`);
if (!(await tuntil(g, ["W"], (s) => sw(s).flags & 0x80, 200))) throw new Error("no touch");
log("touched");
if (!(await tuntil(g, ["Q"], (s) => s.px <= 2503, 100))) throw new Error("no west");
log("west");
if (!(await tuntil(g, [], (s) => s.py >= 2000, 300))) throw new Error("no fall");
log("fell");
writeRun(g, 0);
g.kill(); process.exit(0);
