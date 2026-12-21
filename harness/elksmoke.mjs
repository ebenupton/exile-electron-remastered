// elksmoke.mjs [FIELDS]: boot the Electron build, run, report where it is and the raster timing;
// write the last field's picture (scratchpad/elk.ppm -> .png).
import { ELK, HBANK } from "./elk.mjs"; import { writePNG } from "./lib/png.mjs"; import fs from "fs";
const OUT = "/private/tmp/claude-501/-Users-ebenupton-exile/9733fba1-65c7-48b8-a4c1-4e6a5f1d384c/scratchpad";
const e = await ELK.create(); const P = e.P; const h = (n) => n.toString(16);
const N = +(process.argv[2] || 200);
console.log("bp main_loop:", await e.cmd(`bp ${h(P.main_loop)} ${HBANK}`), await e.cmd("run 400"), await e.regs());
console.log(await e.cmd("timing"));
for (let k = 0; k < N; k += 50) { await e.cmd("fields 50"); const r = await e.regs(); console.log(`fields +${k + 50}: pc ${h(r.pc)} slot ${r.slot}`); }
console.log(await e.cmd("timing"));
await e.cmd(`screen ${OUT}/elk.ppm`);
const d = fs.readFileSync(`${OUT}/elk.ppm`); const px = d.subarray(d.length - 1024 * 313 * 3);
const w = 512, hh = 313 * 2, rgb = new Uint8Array(w * hh * 3);   // half width, double height
for (let y = 0; y < hh; y++) for (let x = 0; x < w; x++) { const s = ((y >> 1) * 1024 + x * 2) * 3, o = (y * w + x) * 3; rgb[o] = px[s + 2]; rgb[o + 1] = px[s + 1]; rgb[o + 2] = px[s]; }   // (elkx's PPM: bit 0 red; CLK's pixels: bit 2 red)
writePNG(`${OUT}/elk.png`, w, hh, rgb);
const z = await e.mem(0, 0x100); console.log("screen_offset", h(z[0xb0] | z[0xb1] << 8), "elk_wx", h(z[0xe5] | z[0xe6] << 8));
e.close(); process.exit(0);
