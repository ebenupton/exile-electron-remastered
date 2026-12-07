// s45_probe.mjs (read-only): from s44's end, survival MPC down to the shaft bottom, R, G to a grenade, then W into the red door:
// prints the door's data, door_timer, and the objects near, loop by loop. Checkpoints to the scratchpad (s45p_*.keys.bin).
import { loadTo, segEnd, show, opx, pool, checkpoint, SCRATCH } from "./lib.mjs"; import { P, flyTo } from "../ctl.mjs"; import fs from "fs";
const PARENT = segEnd("s44_balls"); const h = (n) => n.toString(16);
const g = await loadTo(PARENT); const t0 = Date.now();
const MV = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
const near = (s) => s.slots.filter((o) => o.i !== s.player && o.type && (o.x || o.y) && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < 160).map((o) => `#${o.i}:t${h(o.type)}@${opx(o)}e${o.energy}`).join(" ");
async function door(c) { const dp = await c.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await c.hex(`snapr ${h(P.background_objects_data)} 256`), tm = await c.hex(`snapr ${h(P.door_timer)} 1`);
  const o = c.s.slots.find((q) => q.type === 0x3d && Math.abs(opx(q)[0] - 2464) < 30 && Math.abs(opx(q)[1] - 2945) < 60); return o ? `door#${o.i}@${opx(o)} data ${h(bg[dp[o.i]])} tm ${tm[0]}` : "door unlisted"; }
const st = async (m) => console.log(m, g.loops, show(g.s), "fl" + h(g.s.flags), await door(g), "|", near(g.s));
async function fly(wps, floor = 200) { for (const [tx, ty, tol = 4] of wps) { let hit = false;
  for (let i = 0; i < 300; i++) { const s = g.s;
    if (Math.abs(s.px - tx) <= tol && Math.abs(s.py - ty) <= tol && (tol > 5 || (Math.abs(s.vx) <= 3 && Math.abs(s.vy) <= 3))) { hit = true; break; }
    const e0 = s.energy;
    const res = await pool(MV, async (mv) => { const f = await g.fork(); try { let mE = 255;
      for (let j = 0; j < 20; j++) { await f.step(mv); mE = Math.min(mE, f.s.energy); }
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + 4 * Math.max(0, e0 - mE) + 0.05 * (Math.abs(f.s.vx) + Math.abs(f.s.vy)) + 0.05 * mv.length; } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, k) => { if (c < res[b]) b = k; });
    for (let j = 0; j < 2; j++) await g.step(MV[b]); if (i % 5 === 0) await st("  fly");
    if (g.s.energy < floor) { await st("ENERGY LOST"); g.kill(); process.exit(1); } }
  await st(`${hit ? "reached" : "NOT reached"} ${tx},${ty}`); if (!hit) { g.kill(); process.exit(1); } } }
console.log("loaded in", (Date.now() - t0) / 1000); await st("start");
if (process.env.RESUME) { await g.replay(fs.readFileSync(process.env.RESUME).subarray(39 * PARENT)); await st("resumed"); }
else { await fly((process.env.WPS || "2463,2800,8;2452,2895,8;2444,2950,4").split(";").map((w) => w.split(",").map(Number))); checkpoint(g, "s45p_bottom"); }
for (let i = 0; i < 20; i++) { await g.step([]); if (i % 4 === 0) await st("  idle"); }
await g.steps(["R"], 2); await g.steps([], 8); await st("remembered");
for (let k = 0; k < 8 && g.s.heldType !== 0x50; k++) { await g.step(["G"]); await g.steps([], 5); await st("G"); }
checkpoint(g, "s45p_grenade");
const KEYS = (process.env.PUSH || "W").split("+").filter(Boolean);
for (let i = 0; i < +(process.env.N || 80); i++) { if (process.env.FLY) { const [x, y] = process.env.FLY.split(",").map(Number); await flyTo(g, x, y, { tol: 0, max: 1 }); } else await g.step(i < 30 ? KEYS : []); await st("  push"); }
checkpoint(g, "s45p_end"); g.kill(); process.exit(0);
