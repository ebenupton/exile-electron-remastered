// s11_greendoor.mjs: segment 11 (parent: s10_hull). Goal: destroy the green door at the foot of the hole west of the
// landing gear (enhanced s3a, s3b), with the ship's energy kept.
// Facts: a teleport uses up the remembered position, so R is pressed again at the gear first. The turret (type &1f at
// 2440,2496, over the hole) comes into the object list when the ship is within about 90 px of it (px 2476-2491) and then
// fires pistol bullets (&18, 80 energy a hit) at random: each loop with a chance of about energy/8+2 in 256 (7%), by the
// game's random timers. So the time in its sight is what counts, and which loops it fires on changes with any change of
// timing (the old route's slow walk, 100 loops in sight, was clean on the old build by chance; the view pan does not
// hide the turret on this build: it is limited to half a square up and down).
// Route: R at the gear; grenade from the pocket (G); FLY west along the passage (flyTo, speed up to 60: 35-55 loops in
// place of the walk's 150) to the hole's edge and dive (L) to the door; M (drop) on landing, then T (back to the gear);
// wait there until the door object (&3c) has gone with an explosion (&44) at its place; R.
// The start delay and the flight speed are chosen by a fork search (candidates run from the same state, each to the
// teleport): the one that is back at the gear soonest with energy 255 is played.
import { loadTo, commit, show, opx } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = 3452; const g = await loadTo(PARENT); const marks = []; const home = [g.s.px, g.s.py];
const tap = async (k, h = 2, w = 6) => { await g.steps([k], h); await g.steps([], w); };
const find = (s, type, [x, y], r = 60) => s.slots.filter((o) => o.type === type && o.i !== s.player).map((o) => ({ o, p: opx(o), d: Math.hypot(opx(o)[0] - x, opx(o)[1] - y) })).filter((e) => e.d < r).sort((a, b) => a.d - b.d)[0];
await tap("R"); marks.push([g.loops, "remembered again beside the landing gear"]);
for (let i = 0; g.s.heldType !== 80 && i < 6; i++) { await g.step(["G"]); await g.step(["G"]); await g.steps([], 8); }
if (g.s.heldType !== 80) throw new Error("no grenade in hand");
const pk = g.s.pockets_used; const EDGE = [2446, 2540], HOLEX = 2440, FOOT = 2640;
// one attempt, on f (a fork, or g): idle d, fly to the hole's edge, dive, drop, teleport. Returns what happened.
async function attempt(f, { d, vmax }, mk = null) {
  await f.steps([], d);
  await flyTo(f, EDGE[0], EDGE[1], { tol: 8, still: 60, vmax, max: 200 });
  let n = 0; while (n++ < 150 && !(f.s.py > FOOT && Math.abs(f.s.vy) <= 4)) { const s = f.s; const k = []; if (s.py < FOOT - 10 && s.vy < 50) k.push("L"); const wx = (HOLEX - s.px) * 0.8; if (s.vx < wx - 2) k.push("W"); else if (s.vx > wx + 2) k.push("Q"); await f.step(k); }
  if (!(f.s.py > FOOT) || f.s.heldType !== 80) return { ok: false, why: "no landing with the grenade: " + show(f.s) };
  const door = find(f.s, 0x3c, [f.s.px, f.s.py + 22]); if (!door) return { ok: false, why: "no door under the ship: " + show(f.s) };
  if (mk) mk.push([f.loops, "dived down the hole onto the green door (turret over the hole)"]);
  await f.step(["M"]); await f.step(["M"]); if (f.s.heldType === 80) return { ok: false, why: "grenade not dropped" };
  if (mk) mk.push([f.loops, "grenade dropped on green door"]);
  await f.steps([], 2); const gren = find(f.s, 0x12, door.p); if (!gren) return { ok: false, why: "no armed grenade" };
  await f.step(["T"]); await f.step(["T"]); await f.steps([], 6);
  const back = Math.hypot(f.s.px - home[0], f.s.py - home[1]) <= 12;
  return { ok: back && f.s.energy === 255, why: show(f.s), loops: f.loops, door: door.p };
}
const cands = []; for (const d of [0, 2, 4, 6, 8, 10, 12, 16]) for (const vmax of [60, 40, 30]) cands.push({ d, vmax });
const res = [];
for (let i = 0; i < cands.length; i += 8) res.push(...await Promise.all(cands.slice(i, i + 8).map(async (c) => { const f = await g.fork(); try { return await attempt(f, c); } finally { await f.close(); } })));
let best = -1; res.forEach((r, i) => { console.log(JSON.stringify(cands[i]), r.ok ? "ok" : "--", r.loops ?? "", r.why); if (r.ok && (best < 0 || r.loops < res[best].loops)) best = i; });
if (best < 0) throw new Error("no clean candidate");
console.log("chosen", JSON.stringify(cands[best]));
const r = await attempt(g, cands[best], marks); if (!r.ok || r.loops !== res[best].loops) throw new Error("the chosen candidate did not repeat: " + r.why);
const door = { p: r.door };
let gone = false, blast = false;
for (let i = 0; i < 300 && !gone; i++) { await g.step([]); blast ||= !!find(g.s, 0x44, door.p, 30); gone = blast && !find(g.s, 0x3c, door.p, 8); }
if (!gone) throw new Error("door not destroyed");
marks.push([g.loops, "green door destroyed (ship teleported clear, at the gear)"]);
if (Math.hypot(g.s.px - home[0], g.s.py - home[1]) > 12) throw new Error("not back at the gear: " + show(g.s));
await g.steps([], 10); await tap("R");
if (g.s.energy < 250 || g.s.pockets_used !== pk) throw new Error("energy or pockets: " + show(g.s));
console.log("end", g.loops, show(g.s));
if (!process.env.DRY) commit("s11_greendoor", g, PARENT, {
  parent: "s10_hull", start: PARENT, marks,
  intent: "destroy the green door at the foot of the hole (enhanced s3a, s3b), energy kept",
  route: `R; G (grenade in hand); idle ${cands[best].d}; flyTo the hole's edge 2446,2540 (speed up to ${cands[best].vmax}) and dive (L) to the door; M on landing; T to the gear; wait for the blast; R`,
  goal: "door object (type &3c under the landing place) gone after an explosion at its place; ship at the gear, energy >= 250 (255 at the teleport), 2 grenades pocketed",
  sensitivity: "the turret over the hole fires at random (about 7% a loop while the ship is in its sight): the start delay and speed are picked by a fork search and any change of timing before this point changes which candidates are clean; the grenade's fuse; the remembered position must be renewed before T",
  hand_tuned: ["the hole's edge 2446,2540 and the hole's x 2440 (dive: L while vy < 50, px steered to 2440)", "landing: py > 2640 and |vy| <= 4", "2 loops between M and T", "search: idle 0..16 x speed 60/40/30, soonest back at the gear with energy 255", "no view pans (they do not hide the turret on this build)"],
});
g.kill(); process.exit(0);
