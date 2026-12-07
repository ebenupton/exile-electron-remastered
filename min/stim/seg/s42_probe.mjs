// s42_probe.mjs: read-only, from s41's end: does the second door (&3c at 2496,1976) open with time, or with another touch of the switch?
import { loadTo, segEnd, show, opx } from "./lib.mjs";
const g = await loadTo(segEnd("s41_switch"));
const d = (s) => s.slots.filter((o) => o.type === 0x3c || o.type === 0x42).map((o) => `#${o.i}:t${o.type.toString(16)}@${opx(o)} f${o.flags.toString(16)} tm${o.timer}`).join(" | ");
const f = await g.fork(); for (let i = 0; i < 200; i++) { await f.step([]); if (i % 40 === 39) console.log("idle", i + 1, show(f.s), d(f.s)); } await f.close();
const f2 = await g.fork(); let n = 0; while (f2.s.px < 2514 && n++ < 60) await f2.step(["W"]); for (let i = 0; i < 60; i++) { await f2.step([]); } console.log("after W touch", show(f2.s), d(f2.s)); await f2.close();
g.kill(); process.exit(0);
