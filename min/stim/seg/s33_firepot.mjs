// s33_firepot.mjs: segment 33 (parent s32_shaft). Enhanced 8016-8360's first part (source 9ec0f3c5df18.mjs, to "ready"): from the
// shaft top west along the corridor over the fire pot (it throws a fireball &37 up to 2050,2699..2705, on the ship's path, at
// intervals: a touch costs 160 and the next kills), then the pistol selected (key 1: current_weapon 1). No pans.
import { loadTo, segEnd, show, opx, pool, pans, commit } from "./lib.mjs"; import { flyTo } from "../ctl.mjs";
const PARENT = segEnd("s32_shaft"); const g = await loadTo(PARENT); const marks = [];
const near = (s, r = 250) => s.slots.filter((o) => o.type && o.i !== s.player && Math.hypot(opx(o)[0] - s.px, opx(o)[1] - s.py) < r).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)}v${o.vx},${o.vy}e${o.energy}`).join(" ");
const st = (m) => console.log(m, g.loops, show(g.s), "w" + g.s.current_weapon, "|", near(g.s));
const die = (m) => { st("FAILED: " + m); g.kill(); process.exit(1); };
await g.steps(["R"], 2); await g.steps([], 6); marks.push([g.loops, "remembered at the shaft top"]);
if (!(await flyTo(g, 2072, 2694, { tol: 3, max: 200 }))) die("2072,2694"); st("east of the fire pot");
// the crossing: height Y and wait w (hovering at 2072,Y) picked by fork: the soonest that arrives at 2012,Y with energy 255 throughout
const cross = async (f, c) => { let minE = 255; for (let i = 0; i < c.w; i++) await flyTo(f, 2072, c.Y, { tol: 0, max: 1 });
  let ok = false; for (let i = 0; i < 150 && !ok; i++) { ok = await flyTo(f, 2012, c.Y, { tol: 4, max: 1, still: 2 }); minE = Math.min(minE, f.s.energy); } return { ok, minE, loops: f.loops }; };
const cands = []; for (const Y of [2694, 2686]) for (const w of [0, 8, 15, 30, 45, 60, 75, 90]) cands.push({ Y, w });
const res = await pool(cands, async (c) => { const f = await g.fork(); try { return await cross(f, c); } finally { await f.close(); } }, 8);
res.forEach((r, i) => console.log(JSON.stringify(cands[i]), JSON.stringify(r)));
let b = -1; res.forEach((r, i) => { if (r.ok && r.minE === 255 && (b < 0 || r.loops < res[b].loops)) b = i; }); if (b < 0) die("no clean crossing");
const r = await cross(g, cands[b]); if (!r.ok || r.minE !== 255 || r.loops !== res[b].loops) die("the main line did not replay its fork");
st("west of the fire pot"); marks.push([g.loops, "crossed the fire pot"]);
await g.steps(["1"], 2); await g.steps([], 30); if (g.s.current_weapon !== 1) die("pistol not selected");
st("pistol selected"); marks.push([g.loops, "pistol selected (key 1)"]);
if (g.s.energy < 250 || g.s.pockets_used !== 3) die("energy or pockets"); { const pn = await pans(g); if (pn.x || pn.y) die("pan not 0"); }
if (!process.env.DRY) commit("s33_firepot", g, PARENT, { parent: "s32_shaft", start: PARENT, marks, extra: { pan_offsets_at_end: await pans(g), crossing: cands[b], clean_crossings: res.filter((x) => x.ok && x.minE === 255).length + " of " + res.length },
  intent: "enhanced 8016-8360 to its 'ready': remember at the shaft top; cross the fire pot in the corridor; select the pistol",
  route: `R x2, 6 idle; flyTo 2072,2694; hover ${cands[b].w} loops at 2072,${cands[b].Y}; flyTo 2012,${cands[b].Y} (tol 4, still 2); key 1 x2, 30 idle`,
  goal: "at 2012 (tol 4) west of the fire pot, energy 255 all the way, pockets 3, current_weapon 1, view pan 0",
  sensitivity: "the fire pot's fireball timing: the crossing (height, wait) is fork-picked from 16 on the exact parent state",
  hand_tuned: ["crossing grid: Y 2694/2686 x wait 0/8/15/30/45/60/75/90", "2072 and 2012 (the enhanced route's points)"] });
g.kill(); process.exit(0);
