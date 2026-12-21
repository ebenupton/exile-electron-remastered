import { Game } from "../../ctl.mjs";
const g = await Game.create();
const sw = () => g.s.slots.find(o => o.type === 66);
await g.until(["W"], (s) => sw().flags & 0x80, 200);
await g.until(["Q"], (s) => s.px <= 2503, 100);
while (g.s.py < 1950) await g.step([]);
console.log("base", g.loops, g.s.px, g.s.py, g.s.vx, g.s.vy);
const moves = [[], ["L"], ["Q"], ["W"], ["L", "Q"], ["L", "W"], ["Q", "L"]];
const cands = [];
for (const a of moves) for (let k = 0; k <= 60; k += 4) for (const b of moves) cands.push({ a, k, b });
// the loop count to py >= 2000 for each candidate, from a fork
const res = await Promise.all(cands.map(async (c) => {
  const f = await g.fork(); let n = 0;
  try {
    for (; n < 200; n++) {
      const names = n < c.k ? c.a : c.b; await f.step(names);
      if (f.s.py >= 2000) break;
    }
  } finally { await f.close(); }
  return { c, n, px: 0 };
}));
res.sort((x, y) => x.n - y.n);
for (const r of res.slice(0, 12)) console.log(JSON.stringify(r.c), r.n);
g.kill(); process.exit(0);
