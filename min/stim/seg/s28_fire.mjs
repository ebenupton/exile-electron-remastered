// s28_fire.mjs: segment 28 (parent s27_water). Enhanced 6043-6399 (source 1b3cdd3e70f3.mjs): the full flask left on the
// east half of the closed fire door (2096..2111,3832), R, the ship up the hole at 2101 (hands empty: a plain P climb), round by
// the x 2188 shaft to the alcove (2140,3816) in the chamber's east part: the door slides open, the flask falls on the fire
// (type &37 at 2098,3853), empties (&4d -> &4c) and the fire goes out. The remote control device (&4e) lies under the door.
import { pans, loadTo, segEnd, commit, show, opx, mpcTo } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s27_water"); const g = await loadTo(PARENT); const marks = [];
const flask = (s) => s.slots.find((o) => o.type === 0x4d || o.type === 0x4c);
const fire = (s) => s.slots.some((o) => o.type === 0x37 && Math.abs(opx(o)[0] - 2098) < 20 && Math.abs(opx(o)[1] - 3853) < 30);
const fk = (s) => { const o = flask(s); return o ? `flask t${o.type.toString(16)} tm${o.timer} @${opx(o)} v${o.vx},${o.vy}` : "no flask"; };
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16), fk(g.s), "fire", fire(g.s));
const full = () => { const o = flask(g.s); return !!o && o.type === 0x4d && !o.timer; };
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
st("start");
// THE VIEW'S PAN: 0 on this line from s13 on (session 12), so session 11's DOWN x4 is gone; no pan is used in this segment
// (checked at the start and at the end: the fire's row is in the view with the pan at 0).
{ const pn = await pans(g); if (pn.x || pn.y) die("pan not 0 at the start: " + JSON.stringify(pn)); }
for (let i = 0; i < 15; i++) await mpcTo(g, 2100, 3810, { horizon: 10, max: 1, tol: 0 }); st("on the door");
if (!full() || g.s.held < 0) die("flask");
const fx = () => opx(g.s.slots[g.s.held])[0];
if (fx() < 2101) { await g.step(["W"]); await g.steps([], 8); st("turned east"); }
for (let i = 0; i < 15 && fx() < 2103; i++) await mpcTo(g, 2103, 3810, { horizon: 10, max: 1, tol: 0 });
if (!full() || fx() < 2103) die("placing");
await g.steps(["M"], 2); await g.steps([], 20); st("dropped");
{ const [x, y] = opx(flask(g.s)); if (!full() || g.s.held >= 0 || x < 2099 || x > 2111 || y < 3805 || y > 3822) die("flask not at rest on the door"); }
marks.push([g.loops, "full flask left on the fire door"]);
await g.steps(["R"], 2); await g.steps([], 10); marks.push([g.loops, "remembered on the fire door"]); st("remembered");
// watch: every loop from here, note the loop on which the fire (&37 at 2098,3853) leaves the object list, and the flask then
let fireOut = -1, fireOutNote = ""; { const step0 = g.step.bind(g); let was = fire(g.s);
  g.step = async (k) => { const s = await step0(k); const now = fire(s); if (was && !now) { fireOut = g.loops; fireOutNote = fk(s); st("FIRE LEFT THE LIST:"); } if (!was && now) { st("fire back in the list:"); fireOut = -1; } was = now; return s; }; }
let n = 0; while (g.s.py > 3740 && n++ < 100) { const x = g.s.px; await g.step(x > 2103 ? ["P", "Q"] : x < 2097 ? ["P", "W"] : ["P"]); }
n = 0; while (g.s.py > 3686 && n++ < 200) await g.step(["P"]); st("out of the top");
if (g.s.py > 3686) die("the climb");
for (const [x, y, tol] of [[2186, 3700, 6], [2183, 3812, 4]]) { const r = await flyTo(g, x, y, { tol, still: 6, max: 400 }); st(`wp ${x},${y} ${r}`); if (!r) die("waypoint"); }
// (Session 10's LEFT x2 pan here is not needed: with the pan at 0 the fire stays in the object list all the way round.)
// (Session 13, view 0 line: the door opens while the ship is still coming down the x 2188 shaft, so the water may already be on the
// fire at the shaft foot. The watch below records the loop the fire leaves the list and where the flask was on that loop.)
if (fireOut < 0 && (!full() || !fire(g.s))) die("at the shaft foot: flask not full or fire not live, and no fire-out seen");
{ const r = await flyTo(g, 2140, 3816, { tol: 4, still: 6, max: 400 }); st(`wp 2140,3816 ${r}`); if (!r) die("alcove"); }
marks.push([g.loops, "in the alcove (the fire door opens)"]);
// wait in the alcove until the flask has emptied on the fire and lies still, and the fire is gone
let out = -1, rest = 0;
for (let i = 0; i < 300; i++) { const f0 = fire(g.s), t0 = flask(g.s)?.timer; await g.step([]); const o = flask(g.s); if (f0 !== fire(g.s) || (o && !t0 !== !o.timer)) st("change:"); if (!o) continue;
  if (o.type === 0x4c && out < 0) { out = g.loops; st("flask emptied"); }
  rest = o.type === 0x4c && Math.abs(o.vy) <= 4 && Math.abs(o.vx) <= 1 ? rest + 1 : 0; if (out > 0 && rest >= 20 && !fire(g.s) && g.loops - out >= 40) break; }
st("end");
{ const pn = await pans(g); if (pn.x || pn.y) die("pan not 0 at the end: " + JSON.stringify(pn)); }
// the true sign: the fire left the list on a loop when the flask was spilling (timer running) within 24 px of it, and never came back
{ const m = fireOutNote.match(/tm(\d+) @(\d+),(\d+)/); if (fireOut < 0 || !m || +m[1] === 0 || Math.hypot(+m[2] - 2098, +m[3] - 3853) > 24) die("the fire was not put out by the flask: " + fireOut + " " + fireOutNote); }
marks.push([fireOut, "the fire (&37 at 2098,3853) is put out: " + fireOutNote]);
const o = flask(g.s); if (!o || o.type !== 0x4c || opx(o)[1] < 3836 || fire(g.s) || g.s.energy < 240) die("the fire is not out");
// proof that the fire is gone for good, not merely out of the list: with the view on its square, it does not come back
for (let i = 0; i < 40; i++) { await g.step([]); if (fire(g.s)) die("the fire came back"); }
marks.push([out, "the flask is seen empty below the open door (it fell on the fire during the approach to the alcove)"]);
if (!process.env.DRY) commit("s28_fire", g, PARENT, { parent: "s27_water", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), fire_out_loop: fireOut, flask_at_fire_out: fireOutNote },
  intent: "leave the full flask on the fire door, remember there, fly up the hole and round to the alcove: the door opens, the water puts the fire out (enhanced 6043-6399)",
  route: "no pan (view at 0); fork MPC (horizon 10) at 2100,3810 for 30 loops; W tap to face east if the flask is west of 2101; MPC to 2103 until the flask is at x >= 2103; M x2, 20 idle; R x2, 10 idle; P up the hole (x held 2097..2103) to py 3686; flyTo (still 6) 2186,3700 / 2183,3812; flyTo 2140,3816; idle until the flask is empty (&4c), at rest 20 loops and no fire (&37) at 2098,3853; 40 more loops (no fire)",
  goal: "flask empty (&4c) below the door (py >= 3836), no fire object at 2098,3853, ship in the alcove, energy >= 240; remembered place = the fire door (2100,3810)",
  sensitivity: "the view's pan must be 0 (with the old run's UP pans the fire left the object list during the climb and the flask spilt on the floor: session 11); the flask must be dropped on the door's east half (x 2099..2111) unspilled; the door starts to open as the ship comes down the x 2188 shaft (on this line the water is on the fire by the shaft foot, loop 11,223, before the alcove); a creature (&2e) comes into the alcove and nudges the ship (no energy lost when built)",
  hand_tuned: ["door point 2100,3810 and flask x >= 2103 (enhanced s8b's)", "hole climb band 2097..2103, top py 3686 (enhanced s8b's)", "waypoints 2186,3700 / 2183,3812 / 2140,3816 (enhanced s8b's)", "end: flask &4c at rest 20 loops, 40 loops after emptying, 40 more with no fire"] });
g.kill(); process.exit(0);
