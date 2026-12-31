// oracle.mjs [LOOPS] [OUT]: the minimal port's oracle (the BBC Micro build of the same logic: ORACLE=1 main/build.sh)
// driven by the keys a loop (build/min/loopkeys.bin, gate/h/keysrec.mjs).  At every entry to process_keys the
// loop's keys are written to keys_pressed and the game's state is appended to OUT (default build/min/otrace.bin):
// zero page &00-&DF and &0800-&0B78, 0x459 bytes a loop.  Prints the md5 of the whole trace.
import { PBJ, keyCode } from "./pbj.mjs"; import fs from "fs"; import crypto from "crypto";
const R = `${new URL("../..", import.meta.url).pathname.replace(/\/$/, "")}/build/min`; const LOOPS = +(process.argv[2] || 1e9), OUT = process.argv[3] || new URL("../../build/data/otrace.bin", import.meta.url).pathname;
const s = fs.readFileSync(`${R}/o/symbols.txt`, "utf8"); const g = (n) => +new RegExp(`'${n}':(\\d+)`).exec(s)[1]; const h = (n) => n.toString(16);
const K = fs.readFileSync(process.env.KEYS || new URL("../../build/data/loopkeys.bin", import.meta.url).pathname); const N = Math.min(LOOPS, K.length / 39);
const B = await PBJ.create({ disc: `${R}/o/exile.ssd`, swram: [6, 7], bank: 6, scan: g("scan_keys_read"), loop: g("main_loop") });
const fd = fs.openSync(OUT, "w"); const md = crypto.createHash("md5"); const t0 = Date.now();
for (let loop = 0; loop < N; loop++) {
  B.send(["xt 1", `xgo ${h(g("process_keys"))}`, `xw ${h(g("keys_pressed"))} ${K.subarray(39 * loop, 39 * loop + 39).toString("hex")}`]); await B.reply();
  const z = await B.mem(0, 0xe0), t = await B.mem(0x800, 0x379); fs.writeSync(fd, z); fs.writeSync(fd, t); md.update(z); md.update(t);
  if (loop % 5000 === 0 || loop === N - 1) console.error(`loop ${loop}: player ${t[0x91]},${t[0xb4]}  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
fs.closeSync(fd); console.log(`${N} loops; trace md5 ${md.digest("hex")}`); B.close(); process.exit(0);
