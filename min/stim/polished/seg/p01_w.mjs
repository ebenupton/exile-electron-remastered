// s01 probe: W held for a loops from start (idle after), find the first loop the switch is touched and the thrust count
import { Game } from "../../ctl.mjs"; import { isThrust } from "../lib.mjs";
const g = await Game.create();
const sw = (s) => s.slots.find(o => o.type === 66);
const res = [];
for (let a = 1; a <= 14; a++) {
  const f = await g.fork(); let th = 0; let loops = 0; let touched = -1;
  try {
    for (let i = 0; i < 80; i++) {
      const names = i < a ? ["W"] : []; const pyb = f.s.py;
      await f.step(names); loops++; th += isThrust(names, pyb, f.s) ? 1 : 0;
      if (sw(f.s).flags & 0x80) { touched = loops; break; }
    }
  } finally { await f.close(); }
  res.push(`a${a}: touch ${touched} th ${th} px ${f.s ? "" : ""}`);
}
console.log(res.join("\n"));
g.kill(); process.exit(0);
