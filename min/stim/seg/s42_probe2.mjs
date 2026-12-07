// s42_probe2.mjs: read-only: the door objects' data (background_objects_data[data_pointer]), tx, energy, supporting, door_timer
// along s01 (loops 90..201) and along s41 (16,523..16,629).
import { Game, P } from "../ctl.mjs"; import fs from "fs";
const buf = fs.readFileSync(new URL("../run.keys.bin", import.meta.url).pathname);
const g = await Game.create(); const h = (n) => n.toString(16);
const rd = async (a, n) => g.hex(`snapr ${h(a)} ${h(n)}`);
async function d() { const s = g.s; const out = [];
  const tx = await rd(P.object_stack_tx, 16), sup = await rd(P.object_stack_supporting, 16), dp = await rd(P.object_stack_data_pointer, 16), bg = await rd(P.background_objects_data, 256), dt = (await rd(P.door_timer, 1))[0];
  for (const o of s.slots) if (o.type === 0x3c || o.type === 0x42) out.push(`#${o.i}:t${h(o.type)}@${o.x * 16 + (o.xl >> 4)},${o.y * 32 + (o.yl >> 3)} fl${h(o.flags)} tx${h(tx[o.i])} en${h(o.energy)} sup${h(sup[o.i])} dp${h(dp[o.i])} data${h(bg[dp[o.i]])}`);
  console.log(g.loops, `ship ${s.px},${s.py} v${s.vx},${s.vy} sup${h(sup[s.player])} dt${dt}`, out.join(" | ")); }
const R = (process.env.R || "90-201:6,16523-16629:6").split(",").map((r) => { const [a, b, st] = r.split(/[-:]/).map(Number); return [a, b, st]; });
for (const [a, b, st] of R) { await g.replay(buf.subarray(39 * g.loops, 39 * a)); await d(); while (g.loops < b) { await g.replay(buf.subarray(39 * g.loops, 39 * Math.min(b, g.loops + st))); await d(); } }
g.kill(); process.exit(0);
