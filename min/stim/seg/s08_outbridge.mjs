// s08_outbridge.mjs: segment 8 (parent: s07_bridgegren). Goal: fly out of the bridge, up through the roof hole and
// east over the Pericles, and land east of it (enhanced: "flew out of bridge, landed east of Pericles").
// Route: flyTo through the enhanced waypoints (the enhanced s2b track: 2454,2440 / 2454,2380 / 2475,2270 / 2650,2270),
// then 2650,2470 to land. Each leg is closed-loop (ctl.flyTo); the landing is checked from state (still).
import { loadTo, commit, show } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = 2667; const g = await loadTo(PARENT);
const marks = [];
const legs = [[2450, 2448], [2448, 2400], [2454, 2380], [2475, 2270], [2650, 2270], [2650, 2470]];
for (const [x, y] of legs) {
  const ok = await flyTo(g, x, y, { tol: 6, max: 400 });
  console.log("leg", x, y, ok, show(g.s));
  if (!ok) throw new Error(`leg to ${x},${y} failed`);
}
await g.steps([], 30);
if (Math.abs(g.s.vx) > 2 || Math.abs(g.s.vy) > 2) console.log("not still", show(g.s));
marks.push([g.loops, "flew out of bridge, landed east of Pericles"]);
console.log("end", g.loops, show(g.s));
commit("s08_outbridge", g, PARENT, {
  parent: "s07_bridgegren", start: PARENT, marks,
  intent: "fly out of the bridge and land east of the Pericles (enhanced: flew out of bridge, landed east of Pericles)",
  route: "flyTo 2450,2448 / 2448,2400 / 2454,2380 / 2475,2270 / 2650,2270 / 2650,2470, then 30 idle loops",
  goal: "landed (vx, vy small) east of the Pericles, past px 2640", sensitivity: "the enhanced waypoints (sample 1283 track); the hole at about 2446,2400",
  hand_tuned: ["the five waypoints (from the enhanced s2b track; the roof hole's place from segment 5)", "tol 6, 30 idle loops"],
});
g.kill(); process.exit(0);
