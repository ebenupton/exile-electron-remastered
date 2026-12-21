// s09_gear.mjs: segment 9 (parent: s08_outbridge). Goal: remember beside the landing gear (enhanced: "remembered beside
// landing gear", sample 1756). The enhanced segment went on up the airlock to the hull for a third grenade; that was
// tried (fork-searched climbs, a greedy fork search to the hull point) and did not get into the hull here: see README.
// So this build's route skips the hull grenade and keeps the two bridge grenades (pockets 2).
// Route: flyTo the spot beside the landing gear (2566,2506), 20 idle loops, R.
import { loadTo, commit, show } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = 3139; const g = await loadTo(PARENT);
const SPOT = [2566, 2506];
if (!(await flyTo(g, SPOT[0], SPOT[1], { tol: 4, max: 300 }))) throw new Error("no landing-gear spot");
await g.steps([], 20);
await g.step(["R"]); await g.steps([], 2);
console.log("end", g.loops, show(g.s));
commit("s09_gear", g, PARENT, {
  parent: "s08_outbridge", start: PARENT, marks: [[g.loops, "remembered beside landing gear"]],
  intent: "remember beside the landing gear (enhanced sample 1756)",
  route: "flyTo 2566,2506; 20 idle loops; R",
  goal: "landed beside the gear within 4 px of 2566,2506; R pressed", sensitivity: "the spot's position (golden sample 1750)",
  hand_tuned: ["SPOT 2566,2506 (the enhanced remembered spot)", "20 idle loops before R"],
});
g.kill(); process.exit(0);
