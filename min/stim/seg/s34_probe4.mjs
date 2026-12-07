// probe (not a segment): from s33's end, fly west along the corridor through the bush square (&77,&54 = px 1904..1919, py 2688..2719),
// logging the bush's background data byte (background_objects_data+4: bit 7 = bush not in the list, bits 2.. = birds left x4),
// every new object within 300 px, and energy. Two forks: slow (vmax 8) and fast (vmax 20).
import { loadTo, segEnd, show, opx, pool } from "./lib.mjs"; import { flyTo, P } from "../ctl.mjs";
const g = await loadTo(segEnd("s33_firepot"));
const run = async (f, tag, vmax, xs, y) => { const seen = new Map(); let ld = -1, le = f.s.energy;
  const scan = async () => { const d = (await f.hex(`snapr ${(P.background_objects_data + 4).toString(16)} 1`))[0]; if (d !== ld) { console.log(tag, f.loops, "bush data", d.toString(16), "ship", f.s.px, f.s.py); ld = d; }
    if (f.s.energy !== le) { console.log(tag, f.loops, "ENERGY", le, ">", f.s.energy, "ship", f.s.px, f.s.py); le = f.s.energy; }
    for (const o of f.s.slots) { if (!o.type || o.i === f.s.player) continue; const [ox, oy] = opx(o); if (Math.hypot(ox - f.s.px, oy - f.s.py) > 300) continue; const k = o.i; if (seen.get(k) !== o.type) { seen.set(k, o.type); console.log(tag, f.loops, "new #" + o.i, "t" + o.type.toString(16), "at", ox, oy, "v", o.vx, o.vy, "e", o.energy, "fl", o.flags.toString(16), "ship", f.s.px, f.s.py); } } };
  await scan();
  for (const x of xs) { let ok = false; for (let i = 0; i < 200 && !ok; i++) { ok = await flyTo(f, x, y, { tol: 5, max: 1, vmax, still: 20 }); await scan(); } console.log(tag, "at", x, ok, f.loops, show(f.s)); if (!ok) break; }
  for (let i = 0; i < 60; i++) { await f.step([]); await scan(); } console.log(tag, "end", f.loops, show(f.s), f.s.slots.filter((o) => o.type && o.i !== f.s.player).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}e${o.energy}`).join(" ")); };
const XS = [1980, 1930, 1880, 1830, 1780, 1730, 1680, 1640, 1600];
await pool([[8, 2694], [20, 2694], [40, 2694]], async ([v, y]) => { const f = await g.fork(); try { await run(f, `v${v}`, v, XS, y); } finally { await f.close(); } }, 8);
g.kill(); process.exit(0);
