// keysrec.mjs [LOOPS]: the original enhanced Exile run on the recorded game; at every entry to process_keys (once a
// main loop) its keys_pressed table (39 bytes) is appended to build/min/loopkeys.bin: the keys a loop.
import { PBJ, target, keyCode } from "./pbj.mjs"; import fs from "fs";
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, "");   // the repository
const LOOPS = +(process.argv[2] || 1e9); const keys = JSON.parse(fs.readFileSync(`${ROOT}/build/stim.keys.json`)).keys;
const O = { process_keys: 0x01a8, keys_pressed: 0x1263 }; const to = target("orig"); const A = await PBJ.create(to);
const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const h = (n) => n.toString(16);
let i = 0; A.send([kl(keys[i++] || [])]); const out = []; let loop = 0; const t0 = Date.now();
for (; loop < LOOPS && i < keys.length; loop++) {
  for (;;) { A.send(["xt 1", `xgo2 ${h(to.scan)} ${h(O.process_keys)}`]); const r = (await A.reply()).slice(3); if (r === "02") break; A.send([kl(keys[i++] || [])]); }
  out.push(await A.mem(O.keys_pressed, 39));
  if (loop % 10000 === 0) console.error(`loop ${loop}, sample ${i}, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
fs.mkdirSync(`${ROOT}/build/min`, { recursive: true }); fs.writeFileSync(`${ROOT}/build/min/loopkeys.bin`, Buffer.concat(out));
console.log(`${loop} loops recorded`); A.close(); process.exit(0);
