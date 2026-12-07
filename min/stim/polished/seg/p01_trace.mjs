import { Game } from "../../ctl.mjs";
const g = await Game.create();
const sw = () => g.s.slots.find(o => o.type === 66);
const show = (t) => console.log(String(g.loops).padStart(4), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} en ${g.s.energy} fl ${g.s.flags}`);
await g.until(["W"], (s) => sw().flags & 0x80, 200);
await g.until(["Q"], (s) => s.px <= 2503, 100);
for (let i = 0; i < 70; i++) { await g.step([]); if (i % 4 === 0) show("idle"); }
g.kill(); process.exit(0);
