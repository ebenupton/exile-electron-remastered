// s43_probe2.mjs (read-only): where is the way down from the passage? from 2437,2741, flyTo(x,2742) then L for 80 loops, by fork
import { loadTo, segEnd, show, opx, pool } from "./lib.mjs"; import { P, flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s42_hole"));
for (const [x, y] of [[2425, 2650], [2436, 2700], [2437, 2740]]) await flyTo(g, x, y, { tol: 4, max: 400, still: 3 });
console.log("at", g.loops, show(g.s));
const xs = []; for (let x = 2420; x <= 2500; x += 4) xs.push(x);
const res = await pool(xs, async (x) => { const f = await g.fork(); try { await flyTo(f, x, 2742, { tol: 1, max: 150, still: 1 }); const a = [f.s.px, f.s.py]; let my = 0; for (let i = 0; i < 80; i++) { await f.step(["L"]); my = Math.max(my, f.s.py); }
  return `x ${x}: at ${a} -> ${f.s.px},${f.s.py} maxy ${my} en ${f.s.energy}`; } finally { await f.close(); } }, 8);
console.log(res.join("\n")); g.kill(); process.exit(0);
