// otr.mjs DIR [LOOPS]: a NARROW=1 port-configuration build (PORTCFG=2 min/v/build.sh) run exactly as min/h/oracle.mjs runs the
// min oracle, its state at each process_keys compared with the oracle's trace build/min/otrace.bin: the first loop that differs.
import { PBJ } from "../../harness/pbj.mjs"; import fs from "fs";
const R = process.argv[2]; const LOOPS = +(process.argv[3] || 1e9);
const s = fs.readFileSync(`${R}/symbols.txt`, "utf8"); const g = (n) => +new RegExp(`'${n}':(\\d+)`).exec(s)[1]; const h = (n) => n.toString(16);
const K = fs.readFileSync("/Users/ebenupton/exile/port4/build/min/loopkeys.bin"); const N = Math.min(LOOPS, K.length / 39);
const fd = fs.openSync("/Users/ebenupton/exile/port4/build/min/otrace.bin", "r"); const ref = Buffer.alloc(0x459);
const B = await PBJ.create({ disc: `${R}/exile.ssd`, swram: [6, 7], bank: 6, scan: g("scan_keys_read"), loop: g("main_loop") });
let bad = 0, loop = 0; const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c, 0x23, 0x26, 0x6a, 0x6b]);   // loopsoak.mjs's (bytes of addresses: they move with the layout)
for (; loop < N; loop++) {
  B.send(["xt 1", `xgo ${h(g("process_keys"))}`, `xw ${h(g("keys_pressed"))} ${K.subarray(39 * loop, 39 * loop + 39).toString("hex")}`]); await B.reply();
  const z = await B.mem(0, 0xe0), t = await B.mem(0x800, 0x379); const cur = Buffer.concat([z, t]); fs.readSync(fd, ref, 0, 0x459, 0x459 * loop);
  if (!cur.equals(ref)) { const d = []; for (let k = 0; k < 0x459; k++) if (cur[k] !== ref[k] && !IGN.has(k)) d.push(`${k < 0xe0 ? "z" + h(k) : h(0x800 + k - 0xe0)}:${h(ref[k])}/${h(cur[k])}`); if (d.length) { console.log(`loop ${loop}: ${d.length} differ (oracle/this): ${d.slice(0, 16).join(" ")}`); if (++bad >= 3) break; } }
}
console.log(bad ? `differs from loop shown (stopped at ${loop})` : `identical to the oracle's trace for ${loop} loops`); B.close(); process.exit(0);
