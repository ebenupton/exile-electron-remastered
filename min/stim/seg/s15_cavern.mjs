// s15_cavern.mjs: segment 15 (parent: s14_grenade2). Goal: from the shaft foot, fly back up the long shaft into the large
// cavern at about 2292,3392 (enhanced s4b, 063f08643147.mjs: "flew back up the shaft; in the large cavern at 2292,3392").
// Route: P climb with px held in the shaft (2305..2311,
// Q/W as the enhanced); then flyTo 2290,3400 (tol 6) in the cavern. The enhanced takes no remember here.
import { pans, loadTo, segEnd, commit, show, opx } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s14_grenade2"); const g = await loadTo(PARENT); const marks = [];
const tap = async (k, h = 2, w = 2) => { await g.steps([k], h); await g.steps([], w); };
// (no RIGHT x2: s14 no longer pans LEFT on this build, so the view is already centred)
let n = 0, minE = 255; const tr = [];
while (g.s.py > 3380 && n++ < 1500) {
  const x = g.s.px; await g.step(x > 2311 ? ["P", "Q"] : x < 2305 ? ["P", "W"] : ["P"]);
  minE = Math.min(minE, g.s.energy); if (n % 25 === 0) tr.push(`${g.s.px},${g.s.py}/${g.s.energy}`);
}
console.log(tr.join(" ")); console.log("up shaft", g.loops, show(g.s), "min energy", minE);
if (g.s.py > 3380) throw new Error("did not reach the cavern: " + show(g.s));
marks.push([g.loops, "flew back up the shaft"]);
if (!(await flyTo(g, 2290, 3400, { tol: 6, max: 200, still: 6 }))) console.log("cavern: short of the point", show(g.s));
marks.push([g.loops, "in the large cavern at 2292,3392"]);
console.log("end", g.loops, show(g.s));
if (g.s.energy < 200) throw new Error("energy: " + show(g.s));
if (!process.env.DRY) commit("s15_cavern", g, PARENT, {
  parent: "s14_grenade2", start: PARENT, marks,
  extra: { pan_offsets_at_end: await pans(g) },
  intent: "fly back up the long shaft into the large cavern at about 2292,3392 (enhanced s4b)",
  route: "P climb with px held to 2305..2311 (Q/W); flyTo 2290,3400 (tol 6)",
  goal: "py at or above 3380 (out of the shaft); energy >= 200",
  sensitivity: "the shaft's x band (2305..2311)",
  hand_tuned: ["shaft x band 2305..2311 (enhanced s4b's)", "cavern point 2290,3400 (enhanced goto)"],
});
g.kill(); process.exit(0);
