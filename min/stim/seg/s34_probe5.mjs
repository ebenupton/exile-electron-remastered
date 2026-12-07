// probe (not a segment): (a) which key turns the ship (player_facing, zp &df); (b) which background data byte is the bush's;
// (c) a plain fight: face west, creep to the trigger (x 1965), then SPACE every 6 loops holding station: the birds' and ship's energy.
import { loadTo, segEnd, show, opx, pool } from "./lib.mjs"; import { flyTo, P } from "../ctl.mjs";
const g = await loadTo(segEnd("s33_firepot"));
const facing = async (f) => (await f.hex("snap df 1"))[0]; const tab = async (f) => f.hex(`snapr ${P.background_objects_data.toString(16)} eb`);
const birds = (s) => s.slots.filter((o) => o.type === 0x2f && (o.x || o.y)).map((o) => `#${o.i}@${opx(o)}v${o.vx},${o.vy}e${o.energy}`).join(" ");
console.log("facing at start", (await facing(g)).toString(16), "flags", g.s.flags.toString(16));
await pool(["FUNC"], async (k) => { const f = await g.fork(); try { await f.steps([k], 2); await f.steps([], 4); console.log("key", k, "facing", (await facing(f)).toString(16), "flags", f.s.flags.toString(16), show(f.s)); } finally { await f.close(); } });
const t0 = await tab(g);
const fight = async (f, tag, turn, hold) => { if (turn) { await f.steps([turn], 2); await f.steps([], 4); }
  let n = 0; while (!birds(f.s) && n++ < 300) await flyTo(f, 1960, 2696, { tol: 0, max: 1, vmax: 6 });
  const t1 = await tab(f); const df = []; for (let i = 0; i < t0.length; i++) if (t0[i] !== t1[i]) df.push(`${i}:${t0[i].toString(16)}>${t1[i].toString(16)}`);
  console.log(tag, "trigger", f.loops, show(f.s), "facing", (await facing(f)).toString(16), birds(f.s), "table diff", df.join(" "));
  for (let i = 0; i < 240; i++) { const k = i % 6 === 0 ? ["SPACE"] : []; const s = f.s; if (hold) { if (s.px < hold - 2 && s.vx < 2) k.push("W"); else if (s.px > hold + 2 && s.vx > -2) k.push("Q"); if (s.vy > 1 || s.py > 2700) k.push("P"); }
    await f.step(k); if (i % 12 === 11) console.log(tag, f.loops, show(f.s), "f", (await facing(f)).toString(16), "|", birds(f.s), "| bullets", f.s.slots.filter((o) => o.type === 0x18).map((o) => `${opx(o)}v${o.vx},${o.vy}`).join(" ")); }
  const t2 = await tab(f); const d2 = []; for (let i = 0; i < t0.length; i++) if (t0[i] !== t2[i]) d2.push(`${i}:${t0[i].toString(16)}>${t2[i].toString(16)}`); console.log(tag, "end table diff", d2.join(" ")); };
await pool([["turn-hold", "FUNC", 1966], ["turn-free", "FUNC", 0], ["turn-back", "FUNC", 2000]], async ([tag, turn, hold]) => { const f = await g.fork(); try { await fight(f, tag, turn, hold); } finally { await f.close(); } });
g.kill(); process.exit(0);
