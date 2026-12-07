// s45_trace.mjs (read-only): from the scratch checkpoint s45_c (s45_robot.mjs's stage C), plays SEQ (a list "keys*n;keys*n;..." with + between keys, e.g.
// "SPACE;*60;FULLSTOP*2;*150") and prints the ship, grenade, robots and bullets each loop.
import { loadTo, segEnd, show, opx, SCRATCH } from "./lib.mjs"; import fs from "fs";
const PARENT = segEnd(process.env.PAR || "s44_balls"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
if ((process.env.CK || "s45_c") !== "none") await g.replay(fs.readFileSync(`${SCRATCH}/${process.env.CK || "s45_c"}.keys.bin`).subarray(39 * PARENT));
const near = (s) => s.slots.filter((o) => o.i !== s.player && o.type && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 200 && ![0x3d, 0x40, 0x41, 0x42, 0x43, 0x49].includes(o.type)).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}v${o.vx},${o.vy}e${o.energy}tm${o.timer}`).join(" ");
const EV = +(process.env.EV || 1); let n = 0;
for (const part of (process.env.SEQ || "SPACE;*60;FULLSTOP*2;*150").split(";")) { const [k, c = "1"] = part.split("*"); const keys = k.split("+").filter(Boolean);
  for (let i = 0; i < +c; i++) { await g.step(keys); if (n++ % EV === 0 || keys.length && i === 0) console.log(g.loops, keys.join("+").padEnd(8), show(g.s), "fl" + h(g.s.flags), "|", near(g.s)); } }
g.kill(); process.exit(0);
