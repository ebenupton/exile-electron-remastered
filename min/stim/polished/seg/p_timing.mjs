import { Game } from "../../ctl.mjs";
const g = await Game.create(); const t0 = Date.now();
for (let i = 0; i < 20; i++) { const f = await g.fork(); try { await f.step(["W"]); } finally { await f.close(); } }
console.log("20 sequential fork+step+close ms", Date.now() - t0);
const t1 = Date.now(); for (let i = 0; i < 30; i++) await g.step([]); console.log("30 steps ms", Date.now() - t1);
g.kill(); process.exit(0);
