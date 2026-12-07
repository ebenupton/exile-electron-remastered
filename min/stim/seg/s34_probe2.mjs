// probe (not a segment): from s33's end, follow the enhanced track west (1972..2016, y 2689..2700) and log every object
// that comes within 400 px, once per (slot, type, first sighting), with its place and energy.
import { loadTo, segEnd, show, opx } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd("s33_firepot")); const seen = new Set();
const scan = (tag) => { for (const o of g.s.slots) { if (!o.type || o.i === g.s.player) continue; const [ox, oy] = opx(o); const d = Math.hypot(ox - g.s.px, oy - g.s.py);
  if (d > 400) continue; const k = o.i + ":" + o.type; if (!seen.has(k)) { seen.add(k); console.log(tag, g.loops, "slot", o.i, "t" + o.type.toString(16), "at", ox, oy, "v", o.vx, o.vy, "e", o.energy, "d", d.toFixed(0), "ship", g.s.px, g.s.py, "en", g.s.energy); } } };
scan("start");
const track = [[1990, 2698], [1972, 2698], [1980, 2700], [2000, 2694], [2016, 2696]];
for (const [x, y] of track) { for (let i = 0; i < 25; i++) { await flyTo(g, x, y, { tol: 3, max: 1, vmax: 8 }); scan("  "); } console.log("at", x, y, g.loops, show(g.s)); }
g.kill(); process.exit(0);
