// probe (not a segment): from s33's end along the track to 2016,2696, then 24 random fire macros (40 loops each, by fork):
// which candidate lowers the energy of the objects within 330 px (types &11 and &2f), keeping the ship's energy high.
import { loadTo, segEnd, show, opx, rng } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s33_firepot"));
for (const [x, y] of [[1990, 2698], [1972, 2698], [2000, 2694], [2016, 2696]]) for (let i = 0; i < 25; i++) await flyTo(g, x, y, { tol: 3, max: 1, vmax: 8 });
const near = (s) => s.slots.filter((o) => o.type && o.i !== s.player && (o.type === 0x11 || o.type === 0x2f) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 330);
console.log("start", g.loops, show(g.s), near(g.s).map((o) => `#${o.i}t${o.type.toString(16)}e${o.energy}`).join(" "));
const MAC = [["SPACE"], ["W"], ["Q"], ["P"], ["UP"], ["DOWN"], ["K"], ["O"]]; const R = rng(7);
const cands = []; for (let c = 0; c < 24; c++) { const seq = []; for (let n = 0; n < 40; n++) seq.push(R() < 0.35 ? MAC[Math.floor(R() * MAC.length)] : []); cands.push(seq); }
const score = (s) => near(s).reduce((a, o) => a + o.energy, 0) + 4 * (255 - s.energy);
const res = []; for (let b = 0; b < cands.length; b += 8) res.push(...await Promise.all(cands.slice(b, b + 8).map(async (seq) => { const f = await g.fork();
  try { for (const k of seq) await f.step(k); return { sc: score(f.s), e: f.s.energy, n: near(f.s).map((o) => o.energy).join("/") }; } finally { await f.close(); } })));
res.forEach((x, i) => console.log(i, Math.round(x.sc), x.e, x.n));
g.kill(); process.exit(0);
