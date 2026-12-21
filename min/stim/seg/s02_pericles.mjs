// s02_pericles.mjs: segment 2 (parent s01_switch, loop 201). Goal: land on the Pericles (the floor at about 2558,2282),
// settle, then Remember (R). Route: the video track's frames 1505-1575 as waypoints (video2/w0.reg.json), then flyTo the landing point.
import { loadTo, commit, segEnd } from "./lib.mjs"; import fs from "fs";
const P = segEnd("s01_switch");
const REG = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/video2/w0.reg.json"));
const vt = (v) => { const i = Math.round(v) - REG.first; if (i < 0 || i >= REG.px.length || !REG.pok[i]) return null; return [REG.px[i] - 6.5, REG.py[i] - 17]; };
const g = await loadTo(P); const { flyTo } = await import("../ctl.mjs");
const log = (t) => console.log(String(g.loops).padStart(5), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} fl ${g.s.flags} en ${g.s.energy}`);
for (let v = 1505; v <= 1575; v += 5) { const t = vt(v); if (t) await flyTo(g, t[0], t[1], { tol: 6, max: 60 }); }
if (!(await flyTo(g, 2558, 2282, { tol: 4, max: 200 }))) log("(landing point not held within tolerance)");
for (let i = 0; i < 40 && !(g.s.vx === 0 && g.s.vy === 0); i++) await g.step([]);
await g.steps([], 5);
log("landed on the Pericles");
if (!(Math.abs(g.s.px - 2558) <= 8 && Math.abs(g.s.py - 2282) <= 8)) throw new Error("not on the Pericles");
await g.step(["R"]); await g.step(["R"]); await g.steps([], 10);
log("remembered the position");
commit("s02_pericles", g, P, { parent: "s01_switch", start: P, route: "video-track waypoints 1505-1575 (every 5 frames), flyTo 2558,2282 (tol 4), settle, R x2", goal: "on the Pericles (|px-2558|,|py-2282| <= 8), remembered", sensitivity: "video track waypoints; flyTo tolerances", intent: "land on the Pericles and remember the position", regenerated: "23 Nov build: replayed the 22 Nov route unchanged from loop 201; landed and remembered", marks: [[603, "landed on the Pericles"], [615, "remembered position (segment 2 end)"]] });
g.kill(); process.exit(0);
