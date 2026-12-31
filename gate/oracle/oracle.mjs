// oracle.mjs [LOOPS] [OUT]: gate/h/oracle.mjs for the gate: the oracle of the build directory in BUILDO (default
// build/min/o) run for LOOPS loops (default 300) on the recorded keys; its trace (zero page &00-&DF and
// &0800-&0B78 at every process_keys) to OUT (default: not kept); prints the trace's md5.
import { PBJ } from "../h/pbj.mjs"; import fs from "fs"; import crypto from "crypto";
const R = `${new URL("../..", import.meta.url).pathname.replace(/\/$/, "")}/build/min`, O = process.env.BUILDO || `${R}/o`; const LOOPS = +(process.argv[2] || 300), OUT = process.argv[3];
const s = fs.readFileSync(`${O}/symbols.txt`, "utf8"); const g = (n) => +new RegExp(`'${n}':(\\d+)`).exec(s)[1]; const h = (n) => n.toString(16);
const K = fs.readFileSync(process.env.KEYS || new URL("../../build/data/loopkeys.bin", import.meta.url).pathname); const N = Math.min(LOOPS, K.length / 39);
const B = await PBJ.create({ disc: `${O}/exile.ssd`, swram: [6, 7], bank: 6, scan: g("scan_keys_read"), loop: g("main_loop") });
const fd = OUT ? fs.openSync(OUT, "w") : null; const md = crypto.createHash("md5");
for (let loop = 0; loop < N; loop++) {
  B.send(["xt 1", `xgo ${h(g("process_keys"))}`, `xw ${h(g("keys_pressed"))} ${K.subarray(39 * loop, 39 * loop + 39).toString("hex")}`]); await B.reply();
  const z = await B.mem(0, 0xe0), t = await B.mem(0x800, 0x379); if (fd) { fs.writeSync(fd, z); fs.writeSync(fd, t); } md.update(z); md.update(t);
}
if (fd) fs.closeSync(fd); console.log(`${N} loops; trace md5 ${md.digest("hex")}`); B.close(); process.exit(0);
