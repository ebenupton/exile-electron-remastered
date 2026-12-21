// probe (not a segment): from s34's end, the enhanced waypoints west along the corridor and on to the gap by the red key's slab, with plain flyTo;
// logs each new object within 260 px, each energy change (with what is within 60 px), the view's pan, and stops at a failed waypoint.
import { loadTo, segEnd, show, opx, pans } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const g = await loadTo(segEnd(process.env.FROM || "s34_birds")); const seen = new Map(); let le = g.s.energy;
const T = (t) => ({ 0x2f: "whitebird", 0x2e: "greenbird", 0x11: "wasp", 0x40: "bush", 0x49: "placeholder", 0x37: "fireball", 0x52: "redkey" })[t] || "t" + t.toString(16);
const scan = () => { const s = g.s; if (s.energy !== le) { if (s.energy < le) console.log("  ENERGY", g.loops, le, ">", s.energy, show(s), "|", s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 60).map((o) => `#${o.i}:${T(o.type)}@${opx(o)}`).join(" ")); le = s.energy; }
  for (const o of s.slots) { if (!o.type || o.i === s.player || !(o.x || o.y)) { continue; } const [ox, oy] = opx(o); if (Math.hypot(ox - s.px, oy - s.py) > 260) continue; if (seen.get(o.i) !== o.type) { seen.set(o.i, o.type); console.log("  new", g.loops, "#" + o.i, T(o.type), "at", ox, oy, "v", o.vx, o.vy, "e", o.energy, "ship", s.px, s.py); } } };
const fa = async () => (await g.hex("snap 34 1"))[0].toString(16);
console.log("start", g.loops, show(g.s), "firing_angle", await fa()); await g.steps(["I"], 2); await g.steps([], 2); console.log("after I: firing_angle", await fa());
const WPS = JSON.parse(process.env.WPS || "null") || [[1930, 2694, 5], [1880, 2694, 5], [1830, 2694, 5], [1780, 2694, 5], [1730, 2694, 5], [1680, 2694, 5], [1640, 2694, 5], [1600, 2694, 5], [1548, 2699, 3], [1500, 2699, 6], [1450, 2699, 6], [1398, 2699, 8], [1385, 2610, 6], [1384, 2552, 4], [1362, 2575, 4], [1330, 2580, 5], [1300, 2580, 5], [1300, 2670, 6], [1200, 2678, 6], [1120, 2640, 6], [1060, 2585, 5], [1031, 2572, 3]];
for (const [x, y, tol] of WPS) { let ok = false; for (let i = 0; i < 250 && !ok; i++) { ok = await flyTo(g, x, y, { tol, max: 1, still: 6 }); scan(); } console.log("wp", x, y, ok, g.loops, show(g.s), "pan", JSON.stringify(await pans(g))); if (!ok || g.s.energy < 100) break; }
g.kill(); process.exit(0);
