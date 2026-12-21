import { Game } from "../../ctl.mjs";
const g = await Game.create();
const show = (t) => console.log(String(g.loops).padStart(4), t, `px ${g.s.px} py ${g.s.py} v ${g.s.vx},${g.s.vy} en ${g.s.energy} fl ${g.s.flags} sw ${g.s.slots.find(o=>o.type===66)?.flags}`);
show("start");
const sw = g.s.slots.find(o => o.type === 66); console.log("switch", sw.x, sw.xl, sw.y, sw.yl, sw.x*16+(sw.xl>>4), sw.y*32+(sw.yl>>3));
for (const n of [[],["W"],["W"],["W"],["W"],["W"],["W"],["W"],["W"],["W"],["W"]]) { await g.step(n); show(n.join("+")||"idle"); }
g.kill(); process.exit(0);
