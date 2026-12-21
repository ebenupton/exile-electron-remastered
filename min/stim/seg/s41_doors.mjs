// s41_doors.mjs: segment 41 (parent s40_perseus), REPLACES s41_switch. Enhanced 11831-12107 (s12c): through both Perseus floor doors
// (&3c at 2496,1920 and 2496,1976) to py >= 2000. The switch (&42 at 2521,1912) is NOT touched: on this run the doors were never
// locked (door data 0; the enhanced run's were, hence its "reopened"). Each touch of the switch EORs bit 0 (locked) of both doors' data:
// s41_switch touched it three times (unlocked -> locked -> unlocked -> locked) and slipped through door 1 as it locked: door 2 stayed shut.
// The doors are automatic (type 0): an unlocked door opens when a heavy object rests on it and door_timer (shared, counts 60 -> 0) is 0;
// it shuts again at 20. Closed loop: hold x in 2498..2503 (Q/W on the predicted x), never thrust up, keep x < 2510 (the switch is
// touched from about 2512); stop at py >= 2000. Checks: the switch's data is still &0b, both doors' data bit 0 clear, energy, pan 0.
import { loadTo, segEnd, show, pans, commit } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PAR = "s40_perseus"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const st = (m) => console.log(m, g.loops, show(g.s)); const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
const bg = async (dp) => (await g.hex(`snapr ${(P.background_objects_data + dp).toString(16)} 1`))[0];
const hold = (s) => { const x = s.px + s.vx / 4; return x > 2503 ? ["Q"] : x < 2498 ? ["W"] : []; };
let maxX = 0, m1 = false;
for (let n = 0; n < 600 && g.s.py < 2000; n++) { await g.step(hold(g.s)); maxX = Math.max(maxX, g.s.px);
  if (!m1 && g.s.py >= 1950) { m1 = true; marks.push([g.loops, "through the upper floor door (lower deck)"]); st("lower deck"); } }
if (g.s.py < 2000) die("not through the lower door");
marks.push([g.loops, "through the lower floor door (enhanced 12107); the switch not touched"]); st("through door 2");
const sw = await bg(0x15), d1 = await bg(0x0f), d2 = await bg(0x29); const pn = await pans(g);
console.log("switch data", sw.toString(16), "doors", d1.toString(16), d2.toString(16), "max x", maxX);
if (sw !== 0x0b || (d1 & 1) || (d2 & 1)) die("switch or door state"); if (g.s.energy < 200) die("energy"); if (pn.x || pn.y) die("pan");
if (!process.env.DRY) commit("s41_doors", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, switch_data_at_end: sw, door_data_at_end: [d1, d2] },
  intent: "enhanced 11831-12107 (its state, not its keys): out of the Perseus through both floor doors; the doors are unlocked on this run, so the switch is left alone",
  route: "hold x in 2498..2503 (Q/W on x + vx/4), no thrust up; the automatic doors open under the ship (door_timer 0); stop at py >= 2000",
  goal: "py >= 2000; switch data &0b (not toggled), both doors' data bit 0 (locked) clear; energy >= 200; pan 0",
  sensitivity: "low: closed loop on x; the doors' timing is the game's (door_timer)",
  hand_tuned: ["x band 2498..2503 (s01's door x), lead vx/4"] });
g.kill(); process.exit(0);
