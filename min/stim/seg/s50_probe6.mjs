// s50_probe6.mjs (read-only): grid of hop heights (P x n) and aims (I, O x m) from the perch: where the bullet goes, and whether the placeholder (&49) turns into the icer (&5b).
import { loadTo, segEnd, show, opx, pool } from "./lib.mjs";
const PARENT = segEnd(process.env.PAR || "s49_perch"); const g = await loadTo(PARENT); const h = (n) => n.toString(16);
const NS = (process.env.NS || "3,5,7,9,11,14").split(",").map(Number), MS = (process.env.MS || "0,2,3,4,5,6,8").split(",").map(Number); const jobs = []; for (const n of NS) for (const m of MS) jobs.push([n, m]);
const out = await pool(jobs, async ([n, m]) => { const f = await g.fork(); try { await f.step(["I"]);
  for (let i = 0; i < Math.max(n, m); i++) await f.step([...(i < n ? ["P"] : []), ...(i < m ? ["O"] : [])]);
  const at = `${f.s.px},${f.s.py} v${f.s.vy} aim ${(await f.hex("snap 34 1")).toString("hex")}`; await f.step(["SPACE"]); const tr = []; let icer = null;
  for (let i = 0; i < 14; i++) { await f.step([]); const b = f.s.slots.find((o) => o.type === 0x18 && (o.x || o.y)); const e = f.s.slots.find((o) => o.type === 0x44 && (o.x || o.y)); if (b) tr.push(opx(b).join(",")); else if (e && tr.at(-1)?.[0] !== "X") tr.push("X" + opx(e).join(","));
    const ic = f.s.slots.find((o) => o.type === 0x5b); if (ic && !icer) icer = `ICER@${opx(ic)} loop+${i}`; }
  return `P${n} O${m} fire at ${at} en ${f.s.energy} ${icer || "-"} | ${tr.join(" ")}`; } finally { await f.close(); } }, 8);
console.log(out.join("\n")); g.kill(); process.exit(0);
