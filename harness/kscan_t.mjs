// kscan_t.mjs: elk_kqscan against the key map it was made from: random matrices and histories
import { ELK } from "./elk.mjs"; import fs from "fs";
const h = (n) => n.toString(16); const ST = "/Users/ebenupton/exile/port4/build/oracle-state.bin";
const col = [0x00,0x03,0x0C,0x0B,0x0A,0x09,0x08,0x07,0x06,0x05,0x04,0x04,0x08,0x00,0x05,0x01,0x00,0x02,0x01,0x05,0x04,0x03,0x0D,0x0D,0x07,0x06,0x08,0x09,0x04,0x06,0x05,0x0B,0x09,0x0C,0x0B,0x03,0x03,0x04,0x0D];
const bit = [0x02,0x01,0x01,0x01,0x01,0x01,0x01,0x01,0x01,0x01,0x01,0x01,0x04,0x08,0x02,0x01,0x01,0x02,0x02,0x04,0x02,0x04,0x04,0x02,0x02,0x02,0x02,0x02,0x08,0x08,0x08,0x04,0x08,0x02,0x02,0x02,0x02,0x04,0x08];
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P;
await C.cmd(`bp ${h(P.elk_kqscan_C)} 5`); let bad = 0, n = 0;
for (let t = 0; t < 40; t++) {
  // (elkx applies a put at the next breakpoint: here, the scanner's entry)
  const kb = Buffer.from(Array.from({ length: 14 }, () => Math.random() * 16 | 0)), kp = Buffer.from(Array.from({ length: 39 }, () => Math.random() * 256 | 0));
  await C.cmd(`bp ${h(P.elk_kqscan_C)} 5`); await C.cmd(`put ${h(P.elk_kbuf)} ${kb.toString("hex")}`); await C.cmd(`put ${h(P.keys_pressed)} ${kp.toString("hex")}`);
  let r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no hit", r); break; }
  const f0 = (await C.regs()).fields; await C.cmd(`bp ${h(P.elk_kqscan + 6)} 5`); r = await C.cmd("run 3000"); const f1 = (await C.regs()).fields;
  if (!r.startsWith("@hit")) { console.log("no return", r); break; } const got = await C.mem(P.keys_pressed, 39);
  if (f0 !== f1) continue;   // a field came between (the slot reread the matrix): not a test
  n++; for (let k = 0; k < 39; k++) { const want = (kp[k] >> 1) | ((kb[col[k]] & bit[k]) ? 0x80 : 0); if (got[k] !== want) { bad++; console.log(`key ${k}: ${h(got[k])}, should be ${h(want)}`); } }
}
console.log(`${n} tests, ${bad} wrong`); C.close(); process.exit(0);
