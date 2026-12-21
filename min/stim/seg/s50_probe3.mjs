// s50_probe3.mjs (read-only): does SPACE fire from the parent end? variants: SPACE once; "1" then SPACE; SPACE held 3 loops.
import { loadTo, segEnd, show, opx } from "./lib.mjs";
const PARENT = segEnd(process.env.PAR || "s49_perch"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
const bul = (s) => s.slots.filter((o) => o.type === 0x18 && (o.x || o.y)).map((o) => `@${opx(o)}`).join(" ");
const V = { once: [["SPACE"]], sel1: [["1"], ["SPACE"]], held3: [["SPACE"], ["SPACE"], ["SPACE"]] };
for (const [nm, seq] of Object.entries(V)) { const f = await g.fork(); try {
  const out = []; for (const k of seq) { await f.step(k); out.push(bul(f.s) || "-"); }
  for (let i = 0; i < 8; i++) { await f.step([]); out.push(bul(f.s) || "-"); }
  console.log(nm, "held", f.s.held, "type", h(f.s.heldType ?? -1), "|", out.join(" | ").slice(0, 400));
} finally { await f.close(); } }
g.kill(); process.exit(0);
