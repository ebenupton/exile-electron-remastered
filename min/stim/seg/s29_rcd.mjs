// NOT COMMITTED, UNTESTED past the teleport (session 10): needs a true s28 (fire out) as its parent.
// s29_rcd.mjs: segment 29 (parent s28_fire). Enhanced 6399-6915 (sources 5d72893f2085.mjs, f161571c940f.mjs, first line):
// teleport back to the fire door's place (remembered in s28), pick up the remote control device (type &4e, under the door,
// where the fire was), pocket it (S), remember again (a teleport uses up the remembered place).
import { pans, loadTo, segEnd, commit, show, opx, pool } from "./lib.mjs";
const PARENT = segEnd("s28_fire"); const g = await loadTo(PARENT); const marks = []; const RCD = 0x4e;
const near = (s) => s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 120).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "fl" + g.s.flags.toString(16), "|", near(g.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
st("start");
await g.steps(["T"], 2); await g.steps([], 30);
{ let same = 0, last = ""; for (let i = 0; i < 150 && same < 6; i++) { await g.step([]); const k = g.s.px + "," + g.s.py; same = k === last ? same + 1 : 0; last = k; } }
st("teleported"); marks.push([g.loops, "teleported back into the fire chamber"]);
if (Math.abs(g.s.px - 2100) > 30 || g.s.py < 3790) die("not in the chamber");
if (g.s.slots.some((o) => o.type === 0x37 && Math.hypot(opx(o)[0] - g.s.px, opx(o)[1] - g.s.py) < 80)) die("the fire is still burning");
// the pick-up: the enhanced grab's lists in forks (COMMA with a held key, then two-phase lists); the soonest clean one is played
const A = [[], ["Q"], ["W"], ["L"], ["P"], ["CONTROL"], ["CONTROL", "W"], ["CONTROL", "Q"]];
const seqs = A.map((a) => [[a, 60]]); for (const a of [["Q"], ["W"], ["L"]]) for (const k of [4, 8, 12, 16, 24]) for (const b of A) seqs.push([[a, k], [b, 60]]);
const run = async (f, seq) => { let i = 0; for (const [k, n] of seq) for (let j = 0; j < n; j++) { await f.step([...k, "COMMA"]); i++; if (f.s.heldType === RCD) return i; } return -1; };
const res = await pool(seqs, async (seq) => { const f = await g.fork(); try { const r = await run(f, seq); return r > 0 && f.s.energy >= 240 ? r : -1; } finally { await f.close(); } }, 8);
let best = -1; res.forEach((r, i) => { if (r > 0 && (best < 0 || r < res[best])) best = i; });
console.log("grab lists that work:", res.filter((r) => r > 0).length, "of", res.length, "best", best >= 0 && JSON.stringify(seqs[best]), res[best]);
if (best < 0) die("no pick-up");
await run(g, seqs[best]); if (g.s.heldType !== RCD) die("pick-up on the main line");
st("RCD held"); marks.push([g.loops, "picked up the remote control device"]);
const pk = g.s.pockets_used; await g.steps([], 6);
for (let i = 0; i < 12 && g.s.held >= 0; i++) await g.step(i % 2 ? [] : ["S"]); await g.steps([], 10);
st("pocketed"); if (g.s.held >= 0 || g.s.pockets_used !== pk + 1) die("pocketing");
marks.push([g.loops, "remote control device pocketed"]);
await g.steps(["R"], 2); await g.steps([], 10); st("remembered"); marks.push([g.loops, "remembered under the fire door"]);
if (g.s.energy < 240) die("energy");
{ const pn = await pans(g); if (pn.x || pn.y) die("pan not 0: " + JSON.stringify(pn)); }
if (!process.env.DRY) commit("s29_rcd", g, PARENT, { parent: "s28_fire", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g) },
  intent: "teleport back into the fire chamber, pick up the remote control device where the fire was, pocket it, remember (enhanced 6399-6915 and the first line of the next)",
  route: `T x2, idle to rest; COMMA with ${JSON.stringify(seqs[best])} (fork-picked) until the RCD (&4e) is held; 6 idle; S on alternate loops until the hands are empty; R x2, 10 idle`,
  goal: "RCD in a pocket (pockets_used + 1, hands empty), no fire, energy >= 240, remembered where the ship stands",
  sensitivity: "needs the fire out (s28) and the remembered place on the fire door; the grab list is fork-picked: re-run if the parent changes",
  hand_tuned: ["the grab list (enhanced Game.grab's, plus P and L leads)", "S on alternate loops; R for 2 loops, 10 idle"] });
g.kill(); process.exit(0);
