// s01 probe: W for k loops from start, then idle until the lower door (py >= 2000); report touch, thrust, px at the fall
import { Game } from "../../ctl.mjs"; import { isThrust } from "../lib.mjs";
const g = await Game.create();
const sw = (s) => s.slots.find(o => o.type === 66);
const out = [];
for (const k of [18, 20, 22, 24, 26, 28]) {
  const f = await g.fork(); let th = 0, n = 0;
  try {
    for (let i = 0; i < k; i++) { const pyb = f.s.py; await f.step(["W"]); n++; th += isThrust(["W"], pyb, f.s) ? 1 : 0; }
    const touched = (sw(f.s).flags & 0x80) !== 0; const px0 = f.s.px, py0 = f.s.py;
    let fall = -1;
    for (let i = 0; i < 200; i++) { const pyb = f.s.py; await f.step([]); n++; if (f.s.py >= 2000) { fall = n; break; } }
    out.push(`k${k}: touched ${touched} after-burst px ${px0} py ${py0} th ${th} fall-at ${fall} px ${f.s.px} py ${f.s.py} en ${f.s.energy}`);
  } finally { await f.close(); }
}
console.log(out.join("\n"));
g.kill(); process.exit(0);
