// s43_keys.mjs: read-only: keys_collected, and every door's data byte, at s42's end and at s43's loop 17,790 (after the RCD is held)
import { loadTo, segEnd } from "./lib.mjs"; import { P } from "../ctl.mjs";
const g = await loadTo(segEnd("s42_hole")); const h = (n) => n.toString(16);
const kc = await g.hex(`snapr ${h(P.keys_collected)} 16`); console.log("keys_collected", [...kc].map((b, i) => `${i}:${h(b)}`).join(" "));
const dp = await g.hex(`snapr ${h(P.object_stack_data_pointer)} 16`), bg = await g.hex(`snapr ${h(P.background_objects_data)} 256`);
for (const o of g.s.slots) if (o.type >= 0x3c && o.type <= 0x3f) console.log("door", `#${o.i} t${h(o.type)} @${o.x * 16 + (o.xl >> 4)},${o.y * 32 + (o.yl >> 3)} data ${h(bg[dp[o.i]])}`);
g.kill(); process.exit(0);
