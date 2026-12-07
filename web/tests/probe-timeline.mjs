import { nodeSession } from "./node-env.mjs";
const s = await nodeSession(); s.bootDisc(); let last = "";
for (let f = 0; f < 2000; f++) { s.runField(); const pc = s.elk.pc(), sl = s.elk.paged(); const r = s.elk.ramView(); const k = `${s.gmb} ula ${r[0x282]?.toString(16)} pc ${(pc >> 8).toString(16)} slot ${sl}`; if (f % 25 === 0) console.log(f, k); }
