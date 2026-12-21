// fork test: fork at loop N, run K loops of keys in parent and child (same keys: states must match);
// then fork 20 children and run different keys (states must differ). Usage: node test_fork.mjs
import { Game } from "./ctl.mjs";
import { GAME } from "../h/keys.mjs";
const N = +(process.env.N || 700), K = +(process.env.K || 60);
const g = await Game.create();
const keysFor = (i) => (i % 2 ? ["W"] : ["Q"]).concat(i % 3 === 0 ? ["P"] : []);
for (let i = 0; i < N; i++) await g.step([]);
const c = await g.fork();
const same = (a, b) => JSON.stringify(a.slots) === JSON.stringify(b.slots) && a.px === b.px && a.py === b.py && a.energy === b.energy;
let sp, sc; for (let i = 0; i < K; i++) { sp = await g.step(keysFor(i)); sc = await c.step(keysFor(i)); }
console.log("identical after", K, "loops:", same(sp, sc), `px ${sp.px}/${sc.px} py ${sp.py}/${sc.py}`);
await c.close();
// 20 children from the same point with different key sequences
const kids = []; for (let j = 0; j < 20; j++) kids.push(await g.fork());
const t0 = Date.now(); const res = await Promise.all(kids.map(async (k, j) => { let s; for (let i = 0; i < K; i++) s = await k.step(i < 10 + j ? ["W"] : (i % 7 < j % 5 ? ["P"] : ["Q"])); return `${s.px},${s.py}`; }));
console.log("20 children, distinct:", new Set(res).size, `${((Date.now() - t0) / 1000).toFixed(1)}s`, res.slice(0, 4).join(" "));
for (const k of kids) await k.close();
g.kill(); process.exit(0);
