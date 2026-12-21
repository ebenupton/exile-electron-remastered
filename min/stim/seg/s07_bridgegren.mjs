// s07_bridgegren.mjs: segment 7 (parent: s06_bridge). Goal: pocket the two grenades inside the bridge (type 80).
// Route: walk west onto the nearest grenade with Q and COMMA pressed (pick-up needs the object in front), then S
// to pocket it; the second one the same way. Hand-tuned: 60-loop search per grenade, Q pushes between attempts.
import { loadTo, commit, near, show, opx } from "./lib.mjs";
const PARENT = 2579; const g = await loadTo(PARENT);
const marks = [];
for (let k = 0; k < 2; k++) {
  let n = 0;
  while (g.s.heldType !== 80 && n++ < 60) {
    await g.step(["Q", "COMMA"]); if (g.s.heldType === 80) break;
    await g.step(["Q"]);
  }
  if (g.s.heldType !== 80) throw new Error("no pick-up for grenade " + k);
  marks.push([g.loops, `picked up bridge grenade ${k + 1}`]);
  await g.steps([], 3); await g.step(["S"]); await g.steps([], 4);
  if (g.s.pockets_used !== k + 1) throw new Error("not pocketed " + k);
  marks.push([g.loops, `pocketed bridge grenade ${k + 1}`]);
  if (k === 0) for (let i = 0; i < 40; i++) await g.step(["Q"]);
}
console.log("end", g.loops, show(g.s));
commit("s07_bridgegren", g, PARENT, {
  parent: "s06_bridge", start: PARENT, marks,
  intent: "pocket the two grenades inside the bridge (enhanced: both bridge grenades pocketed)",
  route: "Q with COMMA until the grenade is held (2 tries each), then S; second grenade the same way; Q x40 between",
  goal: "two grenades pocketed (pockets_used 2)", sensitivity: "the two grenades' positions in the bridge (slots 1 and 7 at about 2435,2475 and 2432,2475)",
  hand_tuned: ["Q x40 after the first pocket (walks clear of the first grenade's place)", "60-loop limit on each pick-up attempt"],
});
g.kill(); process.exit(0);
