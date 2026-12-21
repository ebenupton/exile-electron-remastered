// route.mjs: the enhanced original on the recorded game (exactly as min/h/keysrec.mjs runs it); the player's position
// (x_low, x, y_low, y) at every process_keys entry -> build/stdb/route.bin (4 bytes a loop).  For cmp.mjs's TOUR.
import { PBJ, target, keyCode } from "../../harness/pbj.mjs"; import fs from "fs";
const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys;
const O = { process_keys: 0x01a8 }; const to = target("orig"); const A = await PBJ.create(to);
const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const h = (n) => n.toString(16);
let i = 0; A.send([kl(keys[i++] || [])]); const out = []; let loop = 0;
for (; i < keys.length; loop++) {
  for (;;) { A.send(["xt 1", `xgo2 ${h(to.scan)} ${h(O.process_keys)}`]); const r = (await A.reply()).slice(3); if (r === "02") break; A.send([kl(keys[i++] || [])]); }
  const t = await A.mem(0x880, 0x35); out.push(Buffer.from([t[0], t[0x11], t[0x23], t[0x34]]));
  if (loop % 20000 === 0) console.error(`loop ${loop}: ${t[0x11]},${t[0x34]}`);
}
fs.writeFileSync("/Users/ebenupton/exile/port4/build/stdb/route.bin", Buffer.concat(out)); console.log(`${loop} loops`); A.close(); process.exit(0);
