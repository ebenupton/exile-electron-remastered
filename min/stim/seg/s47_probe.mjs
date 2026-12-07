// s47_probe.mjs (read-only): from s46's end in the piano alcove: constant-key tries in forks; prints ship and piano (&43) every 10 loops.
import { loadTo, segEnd, show, opx, pool } from "./lib.mjs";
const g = await loadTo(segEnd(process.env.PAR || "s46_alcove")); const h = (n) => n.toString(16);
const near = (s) => s.slots.filter((o) => o.i !== s.player && o.type && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 120).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}v${o.vx},${o.vy}`).join(" ");
const TRIES = (process.env.TRIES || "*90|W*90|L+W*90|L*90|Q*90|L+Q*90|SPACE;*8;SPACE;*8;SPACE;*30|FUNC;*6;SPACE;*8;SPACE;*8;SPACE;*30").split("|");
const out = await pool(TRIES, async (t) => { const f = await g.fork(); const tr = []; try { let n = 0;
  for (const part of t.split(";")) { const [k, c = "1"] = part.split("*"); const keys = k.split("+").filter(Boolean);
    for (let i = 0; i < +c; i++) { await f.step(keys); if (++n % +(process.env.EV || 10) === 0) tr.push(`${f.loops} ${f.s.px},${f.s.py} v${f.s.vx},${f.s.vy} e${f.s.energy} fl${h(f.s.flags)} | ${near(f.s)}`); } }
  return tr; } finally { await f.close(); } }, 8);
TRIES.forEach((t, i) => { console.log("== " + t); for (const l of out[i]) console.log("  " + l); });
g.kill(); process.exit(0);
