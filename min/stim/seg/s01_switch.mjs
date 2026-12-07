// s01_switch.mjs: segment 1 (parent: none, from loop 0 = the game's first process_keys, no keys before it).
// Goal: touch the switch that unlocks the Perseus floor doors (type 66, flags bit 7 set), then fall through the
// floor door to the lower deck (player py >= 2000).  Route as the enhanced opening: idle 60 loops (the ship falls),
// thrust east (W) to px 2514 (the switch), back west (Q) to px 2503, fall to py 1950 (lower deck), west to 2504,
// fall to py 2000 (through the lower door).  Writes seg/s01_switch.keys.bin and seg/s01_switch.end.json.
import { Game } from "../ctl.mjs"; import fs from "fs"; import { commit } from "./lib.mjs";
const here = new URL(".", import.meta.url).pathname;
const g = await Game.create(); const sw = () => g.s.slots.find((o) => o.type === 66);
const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} vy ${g.s.vy} en ${g.s.energy}`);
await g.steps([], 60);
if (!(await g.until(["W"], (s) => s.px >= 2514, 300))) throw new Error("did not reach the switch");
if (!(sw().flags & 0x80)) { await g.steps([], 10); }
log("touched the switch: flags " + sw().flags);
if (!(sw().flags & 0x80)) throw new Error("switch not touched");
await g.steps([], 3);
if (!(await g.until(["Q"], (s) => s.px <= 2503, 100))) throw new Error("no westward move");
if (!(await g.until([], (s) => s.py >= 1950, 200))) throw new Error("did not drop to the lower deck");
log("dropped to the lower deck");
await g.steps([], 10);
if (!(await g.until(["Q"], (s) => s.px <= 2504, 100))) throw new Error("no move west to the lower door");
if (!(await g.until([], (s) => s.py >= 2000, 150))) throw new Error("did not fall through the lower door");
log("fell through the lower door (goal)");
commit("s01_switch", g, 0, {
  parent: null, start: 0, route: "idle 60 loops; W until px>=2514 (switch touched at loop 94); Q to px<=2503; fall to py>=1950 (lower deck); Q to px<=2504; fall to py>=2000",
  goal: "switch flags bit 7 set and py>=2000", intent: "touch the switch that unlocks the Perseus floor doors (type 66, flags bit 7); fall through the floor door to the lower deck",
  sensitivity: "object 13 (the switch) and the floor door objects; loop-count based idle (60) matches the enhanced opening",
  regenerated: "23 Nov build: replayed unchanged from loop 0; same end loop 201 as the 22 Nov build",
  marks: [[94, "touched switch (unlocks floor doors)"], [139, "dropped to lower deck"], [201, "fell through lower door (segment 1 end)"]] });
g.kill(); process.exit(0);
