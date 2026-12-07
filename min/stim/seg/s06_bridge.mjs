// s06_bridge.mjs: segment 6 (parent: s05_door, loop end of s05). Goal: drop through the hole the door left into the
// bridge: the ship inside the bridge box (px 2425..2470, py 2440..2470, the enhanced route's test).
// Route: fly to a point over the hole (the door's place, from the object list, 16 px above it), then descend, steering
// with W/Q to keep over the hole, until inside the box.  Writes seg/s06_bridge.keys.bin and seg/s06_bridge.end.json.
import { flyTo } from "../ctl.mjs"; import fs from "fs"; import { loadTo, commit, segEnd } from "./lib.mjs";
const here = new URL(".", import.meta.url).pathname;
const parts = ["s01_switch", "s02_pericles", "s03_grenade", "s04_teleport", "s05_door"];
const P = segEnd("s05_door"); const g = await loadTo(P);
const parent = P; const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} fl ${g.s.flags} en ${g.s.energy} held ${g.s.heldType}`);
const inBox = (s) => s.px > 2425 && s.px < 2470 && s.py > 2440 && s.py < 2470;
log("parent end");
const endS5 = JSON.parse(fs.readFileSync(here + "s05_door.end.json")); const [dx, dy] = endS5.door;
// the segment 5 blast leaves the ship outside the bridge's west wall, below the roof: climb back up to the hole's
// place (2446,2400, above it), then go down through it
if (!(await flyTo(g, 2446, 2400, { tol: 4, max: 200 }))) log("(climb not complete)");
log("above the hole");
// the hole: the door's place (from segment 5's record of the object list); the ship goes down through it, steering
// over its middle (x = dx + 6), until inside the box
for (let i = 0; i < 300 && !inBox(g.s); i++) {
  const names = g.s.py < 2440 ? (g.s.px > dx + 6 ? ["Q", "L"] : g.s.px < dx + 6 ? ["W", "L"] : ["L"]) : (g.s.px < 2440 ? ["W"] : []);
  await g.step(names);
}
await g.steps([], 30);
if (!inBox(g.s)) throw new Error("did not get into the bridge");
log("inside the bridge");
commit("s06_bridge", g, P, {"parent":"s05_door",start: P,"intent":"drop through the hole into the bridge (inside the box px 2425..2470, py 2440..2470)","route":"flyTo 2446,2400 (climb back above the hole); descend steering to the door's x (from the object list) with L and Q/W; W back east when below 2440","goal":"px,py inside the box","sensitivity":"the hole's place (read from state); the climb point 2446,2400 is hand-picked","regenerated":"23 Nov build: rerun from the parent; the old route is kept unless noted","marks":[]});
g.kill(); process.exit(0);
