// probe: boot, the Supervisor's F5 with a name (the default position), then the disc's catalogue in the module's file
import fs from "fs"; import { nodeSession } from "./node-env.mjs";
const s = await nodeSession(); s.bootDisc(); const out = process.argv[2];
const cat = () => { const d = s.elk.readFile("/disc.ssd"); let r = ""; for (let i = 8; i < 8 + 8 * d[0x105] / 8 * 1; i += 8) r += String.fromCharCode(...d.subarray(i, i + 7)).trim() + " "; return `${d[0x105] / 8} files: ${r}`; };
console.log("before:", cat());
let f = 0; const run = (n) => { for (let k = 0; k < n; k++) { s.runField(); f++; } };
while (s.elk.ramView()[0x282] !== 0x90) run(1); run(150);
s.elk.type(s.elk.str("5")); run(100); s.elk.type(s.elk.str("WEB1\n")); run(150); s.elk.type(s.elk.str("\n")); run(600);
console.log("after:", cat(), "mtime changed:", s.diskChanged());
const v = s.elk.frameView(); const p = Buffer.alloc(640 * 256 * 3); for (let y = 0; y < 256; y++) for (let x = 0; x < 640; x++) { const i = (y * 1024 + x) * 4, o = (y * 640 + x) * 3; p[o] = v[i]; p[o + 1] = v[i + 1]; p[o + 2] = v[i + 2]; }
fs.writeFileSync(out, Buffer.concat([Buffer.from("P6\n640 256\n255\n"), p]));
