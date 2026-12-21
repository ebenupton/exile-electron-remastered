// s14_grenade2.mjs: segment 14 (parent: s13_shaft). Goal: from the shaft foot, fetch the grenade beside the second turret
// (&1f at 2464,4096; the grenade at 2432,4096 on the same ledge), pocket it (3 held), teleport back to the shaft foot and
// remember there again (enhanced s4a). No pans (they do not keep the turret out on this build).
// The turret fires ICER bullets (type &13): 160 energy a hit, a knock-back, and two hits kill. It fires at random
// (energy/8+2 against a random byte: about 7% of loops, then a random pick of target) and only hits a ship that is above
// the ledge's lip; below the lip, west of it (2408,4106), the ship is sheltered (60 loops hovering there: no shot).
// So: fly to the shelter, then one dash over the lip (climb to wy0, steer onto the grenade with COMMA down), S on the
// first loop held, T as soon as it is pocketed. The dash's variants (lip height, aim offset, speed, a wait in the shelter
// to shift the random phase) are run in forks (8 live at most) to the teleport; the soonest with energy 255 is played.
import { pans, loadTo, commit, show, opx, pool, segEnd } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s13_shaft"); const g = await loadTo(PARENT); const marks = []; const home = [g.s.px, g.s.py];
const G0 = [2432, 4096], HIDE = [2408, 4106];
const gren = (s) => s.slots.filter((o) => o.type === 0x50 && o.i !== s.player && Math.hypot(opx(o)[0] - G0[0], opx(o)[1] - G0[1]) < 60).map(opx)[0];
console.log("grenade", gren(g.s), "home", home, show(g.s));
for (const [x, y, tol] of [[2309, 4125, 4], [2362, 4128, 4], [2396, 4098, 4], [...HIDE, 4]]) if (!(await flyTo(g, x, y, { tol, max: 250, still: 6 }))) throw new Error(`waypoint ${x},${y}: ` + show(g.s));
if (g.s.energy !== 255) throw new Error("hit on the approach: " + show(g.s));
marks.push([g.loops, "in the shelter below the ledge's lip (2408,4106)"]); console.log("shelter", g.loops, show(g.s));
// the dash, from the shelter to the teleport: returns the loops at the pick-up and at the pocketing, or null
async function dash(f, { wy0, ox, oy, vmax, wait }) {
  for (let i = 0; i < wait; i++) await flyTo(f, HIDE[0], HIDE[1], { tol: 0, max: 1 });
  let n = 0, ph = 0;
  while (n++ < 90 && f.s.heldType !== 80) {
    const s = f.s, gr = gren(s) || G0; if (ph === 0 && s.py <= wy0 + 3) ph = 1;
    const [tx, ty] = ph === 0 ? [2410, wy0 - 4] : [gr[0] + ox, gr[1] + oy]; const k = [];
    const cl = (v) => Math.max(-vmax, Math.min(vmax, v)); const wx = cl(0.8 * (tx - s.px)), wy = cl(0.8 * (ty - s.py));
    if (s.vx < wx - 2) k.push("W"); else if (s.vx > wx + 2) k.push("Q"); if (s.vy > wy + 2) k.push("P"); else if (s.vy < wy - 2) k.push("L");
    if (ph) k.push("COMMA"); await f.step(k); if (f.s.energy < 255) return null;
  }
  if (f.s.heldType !== 80) return null; const picked = f.loops;
  n = 0; while (n++ < 10 && f.s.pockets_used !== 3) { await f.step(n & 1 ? ["S"] : []); if (f.s.energy < 255) return null; }
  if (f.s.pockets_used !== 3) return null; const pocketed = f.loops;
  await f.steps(["T"], 2); await f.steps([], 2); n = 0;
  while (n++ < 200 && !(Math.hypot(f.s.px - home[0], f.s.py - home[1]) < 12 && Math.abs(f.s.vx) <= 1 && Math.abs(f.s.vy) <= 1)) await f.step([]);
  if (Math.hypot(f.s.px - home[0], f.s.py - home[1]) >= 12 || f.s.energy < 255) return null;
  return { picked, pocketed, loops: f.loops };
}
const cands = []; for (const wait of [0, 3, 6, 9]) for (const wy0 of [4072, 4080]) for (const [ox, oy] of [[0, -14], [-2, -18], [4, -14], [-6, -12]]) for (const vmax of [16, 30]) cands.push({ wy0, ox, oy, vmax, wait });
const res = await pool(cands, async (c) => { const f = await g.fork(); try { return await dash(f, c); } finally { await f.close(); } });
let b = -1; res.forEach((r, i) => { if (r && (b < 0 || r.loops < res[b].loops)) b = i; });
console.log("dash candidates", cands.length, "clean", res.filter(Boolean).length, "best", JSON.stringify(cands[b]), JSON.stringify(res[b]));
if (b < 0) throw new Error("no clean dash");
const r = await dash(g, cands[b]); if (!r || r.loops !== res[b].loops) throw new Error("the dash did not replay as its fork: " + show(g.s));
marks.push([r.picked, "picked up grenade beside second turret"], [r.pocketed, "pocketed (3 held)"], [g.loops, "teleported back to shaft bottom"]);
await g.steps([], 10); await g.steps(["R"], 2); await g.steps([], 6); marks.push([g.loops, "remembered at shaft bottom again"]);
console.log("end", g.loops, show(g.s));
if (g.s.energy < 200 || g.s.pockets_used !== 3 || Math.hypot(g.s.px - home[0], g.s.py - home[1]) >= 12) throw new Error("end: " + show(g.s));
if (!process.env.DRY) commit("s14_grenade2", g, PARENT, {
  parent: "s13_shaft", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "from the shaft foot, pocket the grenade beside the second turret (3 held); teleport back; remember at the shaft foot (enhanced s4a)",
  route: `flyTo 2309,4125 / 2362,4128 / 2396,4098 / 2408,4106 (shelter below the lip); dash over the lip with COMMA (chosen by fork from ${cands.length}: ${JSON.stringify(cands[b])}); S; T; R`,
  goal: "held type 80 then pockets_used 3; back within 12 px of the shaft foot; R pressed; energy 255 throughout",
  sensitivity: "the second turret &1f (2464,4096) fires icer bullets (&13, 160 a hit) at random at a ship above the lip: the dash is re-picked by fork from the exact parent state (re-run if anything earlier changes); the shelter point; the grenade's place",
  hand_tuned: ["no pans", "waypoints 2309,4125 / 2362,4128 / 2396,4098 (enhanced golden track) and the shelter 2408,4106", "dash grid: wait 0/3/6/9 x lip 4072/4080 x aim (0,-14) (-2,-18) (4,-14) (-6,-12) from the grenade x speed 16/30; soonest clean one", "S on alternate loops from the pick-up; T at once; 10 loops, then R"],
});
g.kill(); process.exit(0);
