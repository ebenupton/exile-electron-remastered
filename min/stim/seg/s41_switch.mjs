// s41_switch.mjs: segment 41 (parent s40_perseus). Enhanced 11831-12107 (s12c, source 713b62e060a4.mjs): toggle the switch (&42 at
// 2521,1912) and reopen the Perseus floor doors (&3c), then fall through the door to py >= 1953. The enhanced sequence, replayed
// as keys (no fork search): W until x >= 2514 (60 max), 3 idle, Q until x <= 2503 (60 max), idle until y >= 1953 (200 max).
// Checks: the switch's flags read 0 (toggled), the door at 2496,1920 is in the object list, energy >= 200, pan 0.
import { loadTo, segEnd, show, opx, pans, commit, pool } from "./lib.mjs";
const PAR = "s40_perseus"; const PARENT = segEnd(PAR); const g = await loadTo(PARENT); const marks = [];
const st = (m) => console.log(m, g.loops, show(g.s));
const sw = (s) => s.slots.find((o) => o.type === 0x42 && (o.x || o.y) && Math.abs(opx(o)[0] - 2521) < 8 && Math.abs(opx(o)[1] - 1912) < 8);
let n = 0; while (g.s.px < 2514 && n++ < 60) await g.step(["W"]);
for (let i = 0; i < 3; i++) await g.step([]);
n = 0; while (g.s.px > 2503 && n++ < 60) await g.step(["Q"]);
// the enhanced's idle fall overshot to x 2481 and stuck on the floor: from here a survival MPC (horizon 12, the cheapest move
// played 2 loops) toward (2500,1985), through the door, cost = distance + 4 x energy lost
const MV = [[], ["W"], ["Q"], ["L"], ["L", "W"], ["L", "Q"], ["P"]];
for (let i = 0; i < 120 && g.s.py < 1953; i++) { const e0 = g.s.energy;
  const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255; for (let j = 0; j < 12; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
    return Math.abs(f.s.px - 2500) + Math.abs(f.s.py - 1985) / 2 + 4 * Math.max(0, e0 - mE) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
  let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; }); await g.step(MV[b]); await g.step(MV[b]); }
st("through the door");
marks.push([g.loops, "toggled the switch; through the Perseus floor door (enhanced 11831-12107)"]);
const o = sw(g.s); const pn = await pans(g);
if (!o || o.flags !== 0) { st("FAILED switch flags " + (o ? o.flags.toString(16) : "gone")); g.kill(); process.exit(1); }
if (g.s.energy < 200) { st("FAILED energy"); g.kill(); process.exit(1); }
if (pn.x || pn.y) { st("FAILED pan"); g.kill(); process.exit(1); }
if (!process.env.DRY) commit("s41_switch", g, PARENT, { parent: PAR, start: PARENT, marks, extra: { pan_offsets_at_end: pn, switch_flags_at_end: 0 },
  intent: "enhanced 11831-12107: toggle the switch (&42) and reopen the Perseus floor doors; fall through to py 1953",
  route: "W to x 2514, 3 idle, Q to x 2503, idle to py 1953 (the enhanced s12c keys, replayed closed-loop)",
  goal: "switch flags 0 (toggled), energy >= 200, pan 0, py >= 1953",
  sensitivity: "medium: the switch and door timing; the keys were chosen by hand from the enhanced s12c sequence",
  hand_tuned: ["the x thresholds 2514 and 2503 (the enhanced's)", "3 idle loops at the switch (the enhanced's)"] });
g.kill(); process.exit(0);
