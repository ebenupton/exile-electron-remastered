import { Game } from "../../ctl.mjs"; import { beam } from "../lib.mjs";
const g = await Game.create();
const sw = (s) => s.slots.find(o => o.type === 66);
const stages = [
  { goal: (s) => (sw(s).flags & 0x80) !== 0, h: (s) => Math.abs(s.px - 2514) + Math.abs(s.py - 1912) },
  { goal: (s) => s.py >= 2000, h: (s) => Math.max(0, 2000 - s.py) + Math.abs(s.px - 2504) },
];
const t0 = Date.now();
const best = await beam(g, stages, { B: 4, maxDepth: 200, log: (t) => { if (/depth \d+0 /.test(t) || /depth \d+ nodes \d+ best \d+\//.test(t)) console.log(t); } });
console.log("best", best && { th: best.th, loops: best.loops, end: best.end.px + "," + best.end.py }, (Date.now() - t0) + "ms");
if (best) console.log(JSON.stringify(best.path.map(m => m.join("+") || "-")).slice(0, 3000));
g.kill(); process.exit(0);
