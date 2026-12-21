// s19_throw.mjs: segment 19 (parent: s18_flask; replaces s19_dash and s20_catch). Goal: the flask and the ship both out of
// the bee room, the flask in hand in the shaft beyond the door.
// Facts (measured, and read in the disassembly): an invisible switch in the tile west of the room's stone door
// (tile &7f,&77: x 2032..2047, y 3808..3839) is triggered by the flask (type &4c) alone and closes the door (2 px a loop,
// 16 loops); the closed door does not reopen from inside, the flask cannot be pocketed (S does nothing) and the ship
// cannot teleport while holding. s19_dash/s20_catch ended with the ship and the flask shut in the room (the "throw" there
// was the name PERIOD, which is not a key here: the throw key is FULLSTOP), and the wasps then kill the ship (s21's failure).
// Route: W for 21 loops from the room's west wall (the ship reaches about 46), the height held near py 3830 with P;
// FULLSTOP for 2 loops (the flask leaves at about 60 and passes under the closing door); W on until the ship is past the
// door (px >= 2062); then a reactive chase with COMMA down: x toward the flask, vertical speed toward the flask's.
// The flask comes to rest on the ledge at the passage's mouth (about 2055..2080, 3980) and is picked up there.
import { pans, loadTo, segEnd, commit, show, opx, pool } from "./lib.mjs";
const PARENT = segEnd("s18_flask"); const g = await loadTo(PARENT); const marks = [];
const FL = 0x4c; const ob = (s, t) => s.slots.filter((o) => o.type === t && o.i !== s.player && o.x > 16)[0];
// one throw run from the given state with (N, Y): W for N loops at height Y (P held), FULLSTOP x2 from loop N, W until
// past the door, then the chase. Returns null if the ship or the flask fails, else the loop of the catch.
async function run(f, { N, Y, pre = 0 }) {
  const hold = (s, k) => { if (s.py + s.vy * 0.4 > Y) k.push("P"); return k; }; let out = 0, thrown = 0;
  for (let i = 0; i < 170; i++) {
    const s = f.s; let k;
    if (i < N + 2 || (s.px < 2062 && s.py < 3850)) { k = ["W"]; if (i >= N && i < N + 2) k.push("FULLSTOP"); k = hold(s, k); }
    else {
      if (!out) out = f.loops;
      const fl = ob(s, FL); k = ["COMMA"];
      if (fl) { const [fx, fy] = opx(fl); const wx = Math.max(-16, Math.min(16, (fx - 4 - s.px) * 1.5)); if (s.vx < wx - 2) k.push("W"); else if (s.vx > wx + 2) k.push("Q");
        const wv = fl.vy + Math.max(-10, Math.min(40, (fy - s.py) * 0.8)); if (s.vy < wv - 1) k.push("L"); else if (s.vy > wv + 2) k.push("P"); }
    }
    await f.step(k);
    if (!thrown && f.s.heldType !== FL) thrown = f.loops;
    if (f.s.heldType === FL && i > N + 4) break;
    if (f.s.energy < 200) return { fail: "energy " + f.s.energy + " at px " + f.s.px + " py " + f.s.py + " i " + i };
  }
  if (f.s.heldType !== FL || !out || f.s.px < 2050 || f.s.energy < 200) return { fail: show(f.s) };
  return { loops: f.loops, out, thrown };
}
const cands = []; for (let N = 15; N <= 30; N++) for (const Y of [3822, 3824, 3826, 3828, 3830, 3832]) cands.push({ N, Y });
const res = await pool(cands, async (c) => { const f = await g.fork(); try { return await run(f, c); } finally { await f.close(); } });
res.forEach((r, i) => console.log(JSON.stringify(cands[i]), r.fail || ("ok " + r.loops)));
let b = -1; res.forEach((r, i) => { if (!r.fail && (b < 0 || r.loops < res[b].loops)) b = i; });
console.log("throw candidates", cands.length, "clean", res.filter((r) => !r.fail).length, "best", b >= 0 ? JSON.stringify(cands[b]) : "none");
if (b < 0) throw new Error("no clean throw");
const r = await run(g, cands[b]); if (r.fail || r.loops !== res[b].loops) throw new Error("the throw did not replay as its fork: " + show(g.s));
marks.push([r.thrown, "flask thrown east under the closing door"], [r.out, "ship out under the closing bee-room door"], [g.loops, "flask picked up on the ledge below the door (shaft)"]);
console.log("end", g.loops, show(g.s), "thrown", r.thrown, "out", r.out);
if (!process.env.DRY) commit("s19_throw", g, PARENT, {
  parent: "s18_flask", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "dash to the bee-room door, throw the flask under it as it closes, follow it out, and pick it up in the shaft beyond (enhanced s5dash; replaces s19_dash and s20_catch, which left ship and flask shut in the room)",
  route: `W for N loops with py held at Y (P), FULLSTOP x2 at N; W until px >= 2062; then COMMA with x steered to the flask and vertical speed to the flask's; (N, Y) chosen by fork from ${cands.length} (${JSON.stringify(cands[b])})`,
  goal: "held type 76 (the flask); ship east of the door (px >= 2050); energy >= 200",
  sensitivity: "the throw timing (N W loops) and hover height Y: the door (tile &80,&77) closes after the flask passes the switch at x 2030, 16 loops, 2 px a loop: the ship must be past it in time; with N=21, Y=3830 the ship was stopped at px 2032 on this build (energy to 63 by wasps) and the run was rejected; wasps",
  hand_tuned: ["candidate grid N 17..25 x Y 3826..3832, soonest clean catch", "ship past the door: px >= 2062 (or py >= 3850)", "chase gains: x 1.5 (cap 16), y 0.8 (cap -10..40) on the flask's vy; flask offset 4 px"],
});
g.kill(); process.exit(0);
