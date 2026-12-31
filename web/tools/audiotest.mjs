// audiotest.mjs SSD FIELDS: the sound path the page uses, in node: the wasm Electron boots SSD (SHIFT+BREAK), runs FIELDS fields
// a field at a time as the page does (Elk.runField), and takes the speaker's samples after each field (elk_audio_take, at 48 kHz as
// elk_create sets).  Prints the samples taken against the expected 960 a field, and for each 10 s: the mean absolute deviation from
// the mean (energy), the share of 20 ms blocks that are not silent, and the dominant tone (zero crossings).
import fs from "fs"; import path from "path"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), SITE = path.join(HERE, "../site");
const { default: ElkModule } = await import(path.join(SITE, "elkweb.mjs"));
const { loadElk } = await import(path.join(SITE, "elkplayer.mjs"));
const [SSD, NF] = process.argv.slice(2);
const elk = await loadElk(ElkModule, { locateFile: (f) => path.join(SITE, f) });
const rd = (f) => new Uint8Array(fs.readFileSync(path.join(SITE, "roms", f)));
elk.bootDisc({ os: rd("os.rom"), basic: rd("basic.rom"), dfs: rd("dfs.rom"), disc: new Uint8Array(fs.readFileSync(SSD)) });
let total = 0, seg = [], loud = 0, blocks = 0, firstLoud = -1;
for (let f = 0; f < +NF; f++) {
  elk.runField(); const s = elk.takeAudio(); total += s.length; seg.push(s);
  let m = 0; for (const x of s) m += x; m /= s.length || 1; let dev = 0; for (const x of s) dev += Math.abs(x - m); dev /= s.length || 1;
  blocks++; if (dev > 200) { loud++; if (firstLoud < 0) firstLoud = f; }
  if ((f + 1) % 500 === 0) {
    const all = Int16Array.from(seg.flatMap((x) => [...x])); let mm = 0; for (const x of all) mm += x; mm /= all.length || 1;
    let e = 0, zc = 0; for (let i = 0; i < all.length; i++) { e += Math.abs(all[i] - mm); if (i && (all[i - 1] - mm) * (all[i] - mm) < 0) zc++; }
    const st = elk.readerState();
    console.log(`fields ${f - 498}-${f + 1}: ${all.length} samples, energy ${(e / all.length).toFixed(0)}, ${loud}/${blocks} blocks with sound, ~${(zc / 2 / 10).toFixed(0)} Hz; reader ${st ? "mode " + st.mode : "not yet"}`);
    seg = []; loud = 0; blocks = 0;
  }
}
console.log(`${NF} fields: ${total} samples (expected ${960 * NF}: ${(total / NF).toFixed(2)} a field); first field with sound ${firstLoud}`);
