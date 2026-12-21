// s50_probe.mjs (read-only): objects near the perch at the parent end, and the first O-aim hit by fork (SPACE x n) on the icer's placeholder.
import { loadTo, segEnd, show, opx } from "./lib.mjs";
const PARENT = segEnd(process.env.PAR || "s49_perch"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
const all = (s) => s.slots.filter((o) => o.type && (o.x || o.y)).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}e${o.energy}`).join(" ");
console.log("start", show(g.s), "\n", all(g.s));
const K = +(process.env.N || 20);
for (let n = 1; n <= K; n++) { const f = await g.fork(); try {
  await f.step(["W"]); await f.step(["W"]); for (let i = 0; i < 6; i++) await f.step([]);
  for (let i = 0; i < n; i++) await f.step(["O"]); await f.step([]);
  const before = all(f.s);
  await f.step(["SPACE"]); for (let i = 0; i < 12; i++) await f.step([]);
  const t5b = f.s.slots.some((o) => o.type === 0x5b);
  console.log("O x" + n, "aim", "hit?", t5b ? "ICER" : "-", "|", all(f.s).slice(0, 260));
} finally { await f.close(); } }
g.kill(); process.exit(0);
