// s26_key.mjs: segment 26 (parent s25_greenkey). Enhanced 5675-5772: the green key collected, teleport back to the pool, R.
// A key is a COLLECTABLE (handle_collectable): picked up with COMMA like anything else, it is collected on the next loop
// (keys_collected[type - &51] goes 0 -> &ff, the object is removed) and is never seen as heldType: no S is needed.
// Pick-up (pick_up_object / can_we_pick_up_object) needs: the ship TOUCHING the object (this_object_supporting = its
// slot: a collision, not a distance), facing it, the object pickable (palette bit 7), and empty hands.
// Session 13 (view 0 line, pit bottom 2166,2850): the ship rests on the pit's east ledge, facing west, with the key 6 px west and
// 14 px below (2160,2864): L alone presses it onto the ledge, never onto the key (this_object_supporting stays &81), so no
// pick-up. Q for a few loops slides it west onto the key (supporting = the key's slot), then L+Q+COMMA collects it.
// WHAT HITS THE SHIP: wasp slot 6 (type &11, energy 10), which circles at 2140..2156,2765..2800 and dives onto the ship 35
// loops after s25's end (touch at loop 9,928: energy 254 -> 62, dead 13 loops later if the ship stays; with COMMA down the
// wasp is picked up instead). No pan and no shelter: the key is collected by about loop 9,901 and T takes the ship away before the dive.
// Route: Q for `lead` loops (fork-picked), L+Q+COMMA until keys_collected[2] is set; T for 2 loops; wait until the ship is
// at rest at the pool; R for 2 loops, idle 10 (checked as s23 does). The view's pan is 0 throughout (checked at the end).
import { pans, loadTo, segEnd, commit, show, pool } from "./lib.mjs"; import { P } from "../ctl.mjs";
const PARENT = segEnd("s25_greenkey"); const g = await loadTo(PARENT); const marks = [];
const KEY = 0x53; const hx = (n) => n.toString(16);
const got = async (f) => (await f.hex(`snapr ${hx(P.keys_collected)} 8`))[KEY - 0x51];
const tp = async (f) => { const l = (await f.hex(`snapr ${hx(P.teleport_last)} 1`))[0]; const x = await f.hex(`snapr ${hx(P.teleports_x)} 4`), y = await f.hex(`snapr ${hx(P.teleports_y)} 4`); return { last: l, x: [...x], y: [...y] }; };
console.log("start", show(g.s), "key byte", await got(g));
// the whole segment on a controller, after `wait` idle loops; returns null if it fails
async function play(f, wait, quiet = true) {
  const mk = [];
  for (let i = 0; i < wait; i++) await f.step(["Q"]);
  let n = 0; while (!(await got(f)) && n++ < 24) await f.step(["L", "Q", "COMMA"]);
  if (!(await got(f)) || f.s.held >= 0) return null; mk.push([f.loops, "green key collected"]); if (!quiet) console.log(f.loops, "key collected", show(f.s));
  await f.steps(["T"], 2);
  // at rest at the pool: far from the pit, slow, for 10 loops running
  let rest = 0; n = 0; while (rest < 10 && n++ < 300) { await f.step([]); rest = f.s.px < 2000 && Math.abs(f.s.vx) <= 2 && Math.abs(f.s.vy) <= 2 ? rest + 1 : 0; }
  if (rest < 10) return null; mk.push([f.loops, "teleported back to the pool"]); if (!quiet) console.log(f.loops, "at the pool", show(f.s));
  const t0 = await tp(f); await f.steps(["R"], 2); await f.steps([], 10); const t1 = await tp(f);
  if (t1.last === t0.last) return null; mk.push([f.loops, "remembered at the pool"]);
  return { mk, energy: f.s.energy, loops: f.loops, t1 };
}
const waits = [0, 1, 2, 3, 4, 6, 8, 10];
const res = await pool(waits, async (w) => { const f = await g.fork(); try { return await play(f, w); } finally { await f.close(); } }, 8);
res.forEach((r, i) => console.log("Q lead", waits[i], r ? `energy ${r.energy} end ${r.loops}` : "failed"));
let best = -1; res.forEach((r, i) => { if (r && r.energy >= 250 && (best < 0 || r.loops < res[best].loops)) best = i; });
if (best < 0) throw new Error("no clean candidate");
const r = await play(g, waits[best], false); if (!r) throw new Error("the picked candidate failed on the main line");
console.log("end", g.loops, show(g.s), JSON.stringify(r.t1), "key byte", await got(g));
const pn = await pans(g); if (pn.x || pn.y) throw new Error("pan not 0: " + JSON.stringify(pn));
if (g.s.energy < 250 || !(await got(g))) throw new Error("state: " + show(g.s));
if (!process.env.DRY) commit("s26_key", g, PARENT, { parent: "s25_greenkey", start: PARENT, marks: r.mk, extra: { keys_collected_green: await got(g), pan_offsets_at_end: await pans(g) },
  intent: "green key collected; teleported back to the pool; remembered there (enhanced 5675-5772)",
  route: `Q x${waits[best]} (slide west off the ledge onto the key); L+Q+COMMA until keys_collected[2] is set; T x2; wait for rest at the pool; R x2; idle 10`,
  goal: "keys_collected[2] (type &53) non-zero; ship at rest at the pool (px < 2000); teleport_last advanced; energy >= 250",
  sensitivity: "wasp slot 6 (type &11) dives onto the ship 35 loops after s25's end (192 energy a touch; COMMA then picks the wasp up): the key must be collected and T pressed before that; no pan used; the Q lead is fork-picked (0..10), re-run if the parent changes",
  hand_tuned: ["Q leads 0,1,2,3,4,6,8,10 (fork-picked, soonest clean)", "at most 24 loops of L+Q+COMMA", "rest: |v| <= 2 for 10 loops", "R for 2 loops, 10 idle loops"] });
g.kill(); process.exit(0);
