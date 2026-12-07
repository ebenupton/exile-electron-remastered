// s50_probe2.mjs (read-only): aim register and bullets (t18) after O x n and SPACE, from the parent end, one fork per n.
import { loadTo, segEnd, show, opx } from "./lib.mjs";
const PARENT = segEnd(process.env.PAR || "s49_perch"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
const bul = (s) => s.slots.filter((o) => o.type === 0x18 && (o.x || o.y)).map((o) => `@${opx(o)}`).join(" ");
const aim = async (f) => (await f.hex("snap 34 1"))[0];
for (const n of [0, 6, 10, 14, 18]) { const f = await g.fork(); try {
  for (let i = 0; i < n; i++) await f.step(["O"]); await f.step([]); const a0 = await aim(f);
  await f.step(["SPACE"]); const out = [];
  for (let i = 0; i < 10; i++) { await f.step([]); out.push(bul(f.s) || "-"); }
  console.log("O x" + n, "aim " + h(a0), "bullets:", out.join(" | ").slice(0, 400));
} finally { await f.close(); } }
g.kill(); process.exit(0);
