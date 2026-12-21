// s01 random search (thrust first, then loops): W/Q on or off per loop in the two walks, idle falls; each candidate on a fork
import { Game } from "../../ctl.mjs"; import { isThrust, rng } from "../lib.mjs";
const g = await Game.create(); const R = rng(+process.argv[2] || 5); const N = +process.argv[3] || 150;
const sw = (s) => s.slots.find(o => o.type === 66);
let best = null; const pW = 0.5 + 0.5 * R();
for (let c = 0; c < N; c++) {
  const f = await g.fork(); let th = 0, n = 0, ok = false; const p = pW * R() + 0.2; const seq = [];
  try {
    for (let i = 0; i < 250 && n < 250; i++) {
      let names = [];
      if (!(sw(f.s).flags & 0x80)) names = R() < p ? ["W"] : [];
      else if (f.s.px > 2503) names = R() < p ? ["Q"] : [];
      else names = [];
      const pyb = f.s.py; await f.step(names); n++; th += isThrust(names, pyb, f.s) ? 1 : 0; seq.push(names[0] || "-");
      if (f.s.py >= 2000 && (sw(f.s).flags & 0x80) && f.s.px <= 2503) { ok = true; break; }
    }
  } finally { await f.close(); }
  if (ok && (!best || th < best.th || (th === best.th && n < best.n))) { best = { th, n, seq: seq.join("") }; console.log("cand", c, "th", th, "loops", n, seq.join("")); }
}
console.log("best", best && { th: best.th, n: best.n });
g.kill(); process.exit(0);
