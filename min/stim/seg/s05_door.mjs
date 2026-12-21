// s05_door.mjs: segment 5 (parent: s04_teleport, loop 2157). Goal: blow the bridge roof door.
// Fly to the bridge roof, cycle the pockets (G) until the grenade is in hand, drop it on the door (M), wait for it to
// arm and go off, and check from state that the door object (type &3C at the door's place) is gone.
// The door's place is read from the object list (the type-&3C object nearest the bridge roof, not from a constant).
// Writes seg/s05_door.keys.bin (this segment's keys) and seg/s05_door.end.json.
import { flyTo } from "../ctl.mjs"; import fs from "fs"; import { loadTo, commit, segEnd } from "./lib.mjs";
const here = new URL(".", import.meta.url).pathname;   // (this directory: seg/)
const parts = ["s01_switch", "s02_pericles", "s03_grenade", "s04_teleport"];
const P = segEnd("s04_teleport"); const g = await loadTo(P);
const parent = P; const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} fl ${g.s.flags} en ${g.s.energy} held ${g.s.heldType} pu ${g.s.pockets_used}`);
const at = (o) => [o.x * 16 + (o.xl >> 4), o.y * 32 + (o.yl >> 3)];
const doorNear = (x, y) => g.s.slots.find((o) => o.type === 0x3c && Math.abs(at(o)[0] - x) < 40 && Math.abs(at(o)[1] - y) < 40);
log("parent end");
if (!(await flyTo(g, 2440, 2400, { tol: 3, max: 300 }))) log("(roof not reached within tolerance)");
log("on the bridge roof");
const door = doorNear(2448, 2432); if (!door) throw new Error("no door object near the bridge roof");
const [dx, dy] = at(door); log(`door object slot ${door.i} at ${dx},${dy}`);
// the grenade into hand: G cycles the pockets (2 loops each press, then a pause)
for (let i = 0; g.s.heldType !== 80 && i < 6; i++) { await g.step(["G"]); await g.step(["G"]); await g.steps([], 8); }
if (g.s.heldType !== 80) throw new Error("the grenade is not in hand");
log("grenade in hand");
await g.steps([], 4);
await g.step(["M"]); await g.step(["M"]);
log("dropped the grenade on the door");
// wait for it to arm and go off (about 96 frames); the door object must go
// move clear, up and to the west, before the grenade goes off: the blast throws a ship that stays under the door up
// the shaft (energy 255 -> about 10 when idle or flying straight up; untouched when flying to 2400,2350: scratch test)
await flyTo(g, 2400, 2350, { tol: 4, max: 90 });
let gone = false; for (let i = 0; i < 260 && !gone; i++) { await g.step([]); gone = !doorNear(dx, dy); }
log(gone ? "door gone" : "door still there");
if (!gone) throw new Error("door not destroyed");
await g.steps([], 20);
commit("s05_door", g, P, { extra: { door: [dx, dy] },"parent":"s04_teleport",start: P,"route":"flyTo roof 2440,2400; G cycles to grenade in hand; M; flyTo 2400,2350; wait for door object gone","goal":"bridge roof door object (type 3c) gone","sensitivity":"door found from object list; blast timing (grenade fuse from pocket G); move clear before blast","intent":"blow the bridge roof door with a grenade dropped on it","regenerated":"23 Nov build: rerun from loop 2157 with the same route","marks":[[2315,"grenade dropped on the door"],[2433,"door gone, ship clear (segment 5 end)"]]});
g.kill(); process.exit(0);
