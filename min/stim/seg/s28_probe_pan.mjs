// PROBE (session 10), commits nothing: from loop 10,166 of the uncommitted s28 line (run s28 to the shaft foot first, or adapt): pan timing x approach speed, with the true test (fire object gone).
import { loadTo, show, opx, pool } from "/Users/ebenupton/exile/port4/min/stim/seg/lib.mjs";
const g = await loadTo(10166);
const fireo = (s) => s.slots.find((o) => o.type === 0x37 && Math.abs(opx(o)[0] - 2098) < 20 && Math.abs(opx(o)[1] - 3853) < 30);
const flask = (s) => s.slots.find((o) => o.type === 0x4d || o.type === 0x4c);
const cands = JSON.parse(process.env.C || '[{"d":0,"v":20},{"d":5,"v":20},{"d":10,"v":20},{"d":15,"v":20},{"d":20,"v":20},{"d":28,"v":20},{"d":0,"v":4},{"d":10,"v":6},{"d":-10,"v":20},{"d":-20,"v":20},{"d":-30,"v":20},{"d":0,"v":20,"n":1},{"d":-15,"v":20,"n":1},{"d":-15,"v":20},{"d":-25,"v":20},{"d":-40,"v":20}]');
const out = await pool(cands, async (c) => { const f = await g.fork(); try { let first = -1, gone = -1, open = -1, sp = -1; const ev = [];
  const obs = () => { const s = f.s, o = flask(s), d = s.slots.find((o) => o.type === 0x3e && o.x > 16);
    if (open < 0 && d && opx(d)[0] < 2096) { open = f.loops; ev.push(`door ${f.loops}`); }
    if (first < 0 && fireo(s)) { first = f.loops; ev.push(`fire live ${f.loops} flask@${o && opx(o)}`); }
    if (first >= 0 && gone < 0 && !fireo(s)) { gone = f.loops; ev.push(`FIRE GONE ${f.loops} flask@${o && opx(o)} tm${o?.timer}`); }
    if (sp < 0 && o && (o.timer || o.type === 0x4c)) { sp = f.loops; ev.push(`spill ${f.loops} @${opx(o)} fire ${!!fireo(s)}`); } };
  // d >= 0: pan, wait d, go. d < 0: go, pan -d loops after the start
  const pans = []; for (let i = 0; i < (c.n ?? 2); i++) pans.push(["LEFT"], []);
  let q = []; if (c.d >= 0) { for (const k of pans) { await f.step(k); obs(); } await f.steps([], c.d); }
  let t = 0;
  for (let n = 0; n < 300; n++, t++) { const s = f.s; if (c.d < 0 && t === -c.d) q = pans.slice(); const dx = 2140 - s.px, dy = 3816 - s.py; if (!q.length && Math.abs(dx) <= 4 && Math.abs(dy) <= 4 && Math.abs(s.vx) <= 7 && Math.abs(s.vy) <= 7) break;
    const cl = (v) => Math.max(-c.v, Math.min(c.v, v)); const wx = cl(0.8 * dx), wy = cl(0.8 * dy); const k = q.length ? q.shift().slice() : []; if (s.vx < wx - 2) k.push("W"); else if (s.vx > wx + 2) k.push("Q"); if (s.vy > wy + 2) k.push("P"); else if (s.vy < wy - 2) k.push("L"); await f.step(k); obs(); }
  for (let i = 0; i < 90; i++) { await f.step([]); obs(); }
  const o = flask(f.s); return `${JSON.stringify(c)}: ${ev.join("; ")} | end fire ${!!fireo(f.s)} flask t${o?.type.toString(16)}@${o && opx(o)} en ${f.s.energy}`;
} finally { await f.close(); } }, 8);
console.log(out.join("\n")); g.kill(); process.exit(0);
