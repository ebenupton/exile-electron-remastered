// s04_teleport.mjs: segment 4 (parent: s03_grenade.keys.bin, loop 2095). Goal: teleport (T) back to the position
// remembered at the Pericles (R, segment 2): teleport fails while holding an object (none held here).
// Writes seg/s04_teleport.keys.bin (this segment's keys) and seg/s04_teleport.end.json.
import { } from "../ctl.mjs"; import fs from "fs"; import { loadTo, commit, segEnd } from "./lib.mjs";
const here = new URL(".", import.meta.url).pathname;
const parts = ["s01_switch", "s02_pericles", "s03_grenade"];
const P = segEnd("s03_grenade"); const g = await loadTo(P);
const parent = P; const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} fl ${g.s.flags} en ${g.s.energy} held ${g.s.heldType}`);
log("parent end");
await g.step(["T"]); await g.step(["T"]);
await g.steps([], 60);
log("after teleport");
if (!(Math.abs(g.s.px - 2556) <= 10 && Math.abs(g.s.py - 2282) <= 10)) throw new Error("did not teleport back to the Pericles");
log("teleported back to the remembered position");
commit("s04_teleport", g, P, {"parent":"s03_grenade",start: P,"route":"T x2 at the grenade-free ship; wait 60 loops","goal":"teleported back to the remembered Pericles position (within 10)","sensitivity":"remembered position from s02 (R); teleport needs no held object","intent":"teleport back to the Pericles remembered position","regenerated":"23 Nov build: same route; teleported back","marks":[[2157,"teleported back (segment 4 end)"]]});
g.kill(); process.exit(0);
