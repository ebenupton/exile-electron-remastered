// s50_probe5.mjs (read-only): weapon energies at the parent end, and a per-loop trace (bullets, aim, placeholder) of SEQ in forks.
import { loadTo, segEnd, show, opx } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PARENT = segEnd(process.env.PAR || "s49_perch"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
console.log("weapon", g.s.current_weapon, "energy lo", (await g.hex(`snapr ${h(P.weapon_energy)} 6`)).toString("hex"), "hi", (await g.hex(`snapr ${h(P.weapon_energy_h)} 6`)).toString("hex"), "autofire", (await g.hex(`snapr ${h(P.autofire_timeout)} 1`)).toString("hex"));
const obs = (s) => s.slots.filter((o) => o.i !== s.player && o.type && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 160 && ![0x3d, 0x41, 0x1d, 0x43, 0x21, 0x1a, 0x42].includes(o.type)).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}v${o.vx},${o.vy}e${o.energy}`).join(" ");
const parse = (t) => t.split(" ").flatMap((w) => { const [k, n = 1] = w.split("*"); return Array(+n).fill(k === "-" ? [] : k.split("+")); });
for (const t of (process.env.TRIES || "SPACE -*10").split("|")) { const f = await g.fork(); try { console.log("==", t);
  for (const k of parse(t)) { await f.step(k); console.log(f.loops, k.join("+").padEnd(6), show(f.s), "aim", (await f.hex("snap 34 1")).toString("hex"), "|", obs(f.s)); }
} finally { await f.close(); } }
g.kill(); process.exit(0);
