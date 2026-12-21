// s43_probe4.mjs (read-only): from the scratch checkpoint above the shaft bottom, pan (PAN key x K), then flyTo x,TY for 150 loops:
// when does a hover ball (&1a, from the pipe at square (&97,&5c)) get listed, and at what ship py?
import { opx, SCRATCH, show, pool, pans } from "./lib.mjs"; import { Game, P, flyTo } from "../ctl.mjs"; import fs from "fs";
const g = await Game.create(); await g.replay(fs.readFileSync(`${SCRATCH}/${process.env.CK || "s43_wp_2450_2900"}.keys.bin`));
const jobs = []; for (const key of ["UP", "DOWN"]) for (const k of [0, 1, 2, 4]) for (const ty of (process.env.TYS || "2947,2936").split(",").map(Number)) if (!(key === "DOWN" && k === 0)) jobs.push({ key, k, ty });
const res = await pool(jobs, async ({ key, k, ty }) => { const f = await g.fork(); try { let first = null, minE = 255, maxy = 0;
  for (let i = 0; i < 150; i++) { const s = f.s; const names = []; if (i < 2 * k && i % 2 === 0) names.push(key);
    if (s.vx < 0.8 * (2452 - s.px) - 2) names.push("W"); else if (s.vx > 0.8 * (2452 - s.px) + 2) names.push("Q");
    const wy = Math.max(-20, Math.min(20, 0.8 * (ty - s.py))); if (s.vy > wy + 2) names.push("P"); else if (s.vy < wy - 2) names.push("L");
    await f.step(names); minE = Math.min(minE, f.s.energy); maxy = Math.max(maxy, f.s.py); if (!first && f.s.slots.some((o) => o.type === 0x1a)) first = [f.loops, f.s.py]; }
  const pn = await pans(f); return `${key} x${k} ty ${ty}: pan ${pn.x},${pn.y} first ball ${first} maxy ${maxy} minE ${minE} end ${f.s.px},${f.s.py}`; } finally { await f.close(); } }, 8);
console.log(res.join("\n")); g.kill(); process.exit(0);
