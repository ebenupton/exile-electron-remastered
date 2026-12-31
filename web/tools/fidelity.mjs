// fidelity.mjs SSD N [REC] [--wasm DIR] [--prompt] [--out F]: the wasm core against the recording.  Boots SSD as a user does (SHIFT+BREAK from power-on, or with --prompt as the video does it: power on, 3 s of BASIC, a user's SHIFT+BREAK; the 1770
// DFS in slot 7, sideways RAM in 0-6), the keyboard empty; breakpoint at process_keys in slot 6 (the game bank the boot finds:
// banks 4 5 6 0 1 2); from the first hit, the fields of each of N loops, compared with byte 0 of REC's 10-byte records
// (default: the recording, build/stage/demo/rec/rec.loops.bin).  Prints the reader's state at the end (mode 0: still playing).
import fs from "fs"; import path from "path"; import crypto from "crypto"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), SITE = path.join(HERE, "../site");
const a = process.argv.slice(2); const opt = (k) => { const i = a.indexOf(k); return i < 0 ? null : a[i + 1]; };
const pos = a.filter((x, i) => !x.startsWith("--") && !(i > 0 && a[i - 1].startsWith("--")));
const SSD = pos[0], N = +pos[1], REC = pos[2] || "/Users/ebenupton/exile/port4/build/stage/demo/rec/rec.loops.bin";
const WD = opt("--wasm") || SITE;
const { default: ElkModule } = await import(path.join(WD, "elkweb.mjs"));
const { loadElk, PROCESS_KEYS } = await import(path.join(SITE, "elkdemo.mjs"));
const elk = await loadElk(ElkModule, { locateFile: (f) => path.join(WD, f) });
const rd = (f) => new Uint8Array(fs.readFileSync(path.join(SITE, "roms", f)));
const files = { os: rd("os.rom"), basic: rd("basic.rom"), dfs: rd("dfs.rom"), disc: new Uint8Array(fs.readFileSync(SSD)) };
if (a.includes("--prompt")) {   // (as video/render.mjs boots: power on, 150 fields of BASIC's prompt, SHIFT down, BREAK down 4 fields later, up 4 later, SHIFT up 30 later)
  elk.powerOn(files); for (let f = 0; f < 190; f++) { if (f === 150) elk.key2("SHIFT", 1); if (f === 154) elk.key2("BREAK", 1); if (f === 158) elk.key2("BREAK", 0); if (f === 188) elk.key2("SHIFT", 0); elk.runField(); }
} else elk.bootDisc(files);
elk.bp(PROCESS_KEYS, 6);
const t0 = Date.now();
const toHit = () => { for (let g = 0; g < 4000; g++) if (elk.run(160000, 2) & 2) return true; return false; };
if (!toHit()) throw new Error("no first process_keys");
console.log(`first process_keys at field ${elk.fields()}; zero page &70-&73 (banks) ${[...elk.ramView().subarray(0x70, 0x74)].join(" ")}; reader ${JSON.stringify(elk.readerState())}`);
const ref = fs.readFileSync(REC); const out = Buffer.alloc(N); const hs = Buffer.alloc(4 * N); let f = elk.fields(), d = 0, first = -1, dh = 0, firsth = -1; const diffs = [];
const GT1 = 33425 + 1 - 0x8000;   // (fin40's game_time + 1: record5.mjs's whole-state hash, the state block (&379 bytes) and zero page &00-&DF, at the hit)
const whole = () => { const p = elk.snap_rom(), q = elk.snap_ram(), H = elk.heap(); return crypto.createHash("sha1").update(H.subarray(p + GT1, p + GT1 + 0x379)).update(H.subarray(q, q + 0xe0)).digest(); };
for (let i = 0; i < N; i++) {
  if (!toHit()) throw new Error(`loop ${i}: no process_keys`);
  const nf = elk.fields() - f; f = elk.fields(); out[i] = Math.min(255, nf);
  whole().copy(hs, 4 * i, 0, 4);
  if (10 * i < ref.length && hs.compare(ref, 10 * i + 6, 10 * i + 10, 4 * i, 4 * i + 4)) { dh++; if (firsth < 0) firsth = i; }
  if (10 * i < ref.length && ref[10 * i] !== out[i]) { d++; if (first < 0) first = i; if (diffs.length < 20) diffs.push(`${i}:${out[i]}/${ref[10 * i]}`); }
}
const n = Math.min(N, ref.length / 10); let tw = 0, tr = 0; for (let i = 0; i < n; i++) { tw += out[i]; tr += ref[10 * i]; }
const st = elk.readerState();
console.log(`${N} loops in ${((Date.now() - t0) / 1000).toFixed(1)} s: ${tw} fields (recording ${tr}); ${d} loops differ in fields${first >= 0 ? `, the first at loop ${first}: ${diffs.join(" ")} (loop:wasm/recording)` : ": IDENTICAL at every loop"}`);
console.log(`whole-state hash (record bytes 6-9): ${dh} loops differ from the recording${firsth >= 0 ? `, the first at loop ${firsth}` : ""}`);
console.log(`reader: first playback bank ${st?.pb}, second ${st?.ob}; bank 1 ${JSON.stringify(st?.b1)}, bank 2 ${JSON.stringify(st?.b2)}; mode ${st?.mode} (${st?.mode ? "handed over, cause " + st.cause : "still playing"})`);
if (opt("--out")) { fs.writeFileSync(opt("--out"), out); fs.writeFileSync(opt("--out") + ".hash", hs); }
