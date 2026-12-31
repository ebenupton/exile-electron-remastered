// lib.mjs: shared by render.mjs and cut.mjs: the wasm Electron booted on the demo disc (web/site/elkdemo.mjs), the game's loops
// counted at process_keys, the picture's active area, a PNG writer.
import fs from "fs"; import path from "path"; import zlib from "zlib"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url));
export const SITE = path.join(HERE, "../web/site");
export const DEFAULT_DISC = "/Users/ebenupton/exile/port4/build/stage/demo/demo.ssd";
export const PRELIM_DISC = "/Users/ebenupton/exile/port4/build/stage/demo/full/prelim-demo.ssd";
export const pickDisc = (d) => d || (fs.existsSync(DEFAULT_DISC) ? DEFAULT_DISC : PRELIM_DISC);
const { default: ElkModule } = await import(path.join(SITE, "elkweb.mjs"));
const D = await import(path.join(SITE, "elkdemo.mjs"));
export const { ACTIVE_W, ACTIVE_H, FRAME_W, FRAME_H, PROCESS_KEYS } = D;

// the machine, booted (SHIFT+BREAK) on the disc, the breakpoint at process_keys in the game bank (slot 6: the boot finds 4 5 6 0 1 2)
// prompt: power on without SHIFT (the banner and BASIC's prompt); the caller does SHIFT+BREAK with Run.shiftBreakAt()
export async function boot(disc, prompt = false) {
  const elk = await D.loadElk(ElkModule, { locateFile: (f) => path.join(SITE, f) });
  const rd = (f) => new Uint8Array(fs.readFileSync(path.join(SITE, "roms", f)));
  const files = { os: rd("os.rom"), basic: rd("basic.rom"), dfs: rd("dfs.rom"), disc: new Uint8Array(fs.readFileSync(disc)) };
  if (prompt) elk.powerOn(files); else elk.bootDisc(files);
  elk.bp(PROCESS_KEYS, 6);
  return new Run(elk);
}
// loop: -1 before the game's first process_keys; then the loop in progress (0 from the first hit), as the recording counts
export class Run {
  constructor(elk) { this.elk = elk; this.loop = -1; this.field = 0; }
  // SHIFT+BREAK as a user does it, from field F: SHIFT down; 4 fields later BREAK down; 4 later BREAK up; 30 later (0.6 s) SHIFT up
  shiftBreakAt(F) { this.sb = F; }
  // one field; returns the number of process_keys hits in it
  step() { const e = this.elk, F = e.fields(); let n = 0;
    if (this.sb !== undefined) { const k = this.field - this.sb; if (k === 0) e.key2("SHIFT", 1); else if (k === 4) e.key2("BREAK", 1); else if (k === 8) e.key2("BREAK", 0); else if (k === 38) e.key2("SHIFT", 0); }
    for (let g = 0; g < 16; g++) { const r = e.run(80000, 3); if (r & 2) { n++; this.loop++; } if (e.fields() !== F) break; }
    this.field++; return n; }
  // fast-forward to the field in which loop L starts (no picture made)
  toLoop(L) { while (this.loop < L) this.step(); }
  // the active area (ACTIVE_W x ACTIVE_H) of the last complete field, RGB (3 bytes a pixel)
  rgb(out = Buffer.alloc(ACTIVE_W * ACTIVE_H * 3)) {
    const f = this.elk.frameView(); let o = 0;
    for (let y = 0; y < ACTIVE_H; y++) { let p = y * FRAME_W * 4; for (let x = 0; x < ACTIVE_W; x++, p += 4) { out[o++] = f[p]; out[o++] = f[p + 1]; out[o++] = f[p + 2]; } }
    return out;
  }
  reader() { return this.elk.readerState(); }
}

// nearest-neighbour integer scale of an RGB image
export function scaleRGB(src, w, h, sx, sy) {
  const W = w * sx, out = Buffer.alloc(W * h * sy * 3);
  for (let y = 0; y < h; y++) { const row = Buffer.alloc(W * 3); for (let x = 0; x < w; x++) { const s = 3 * (y * w + x); for (let k = 0; k < sx; k++) src.copy(row, 3 * (x * sx + k), s, s + 3); }
    for (let k = 0; k < sy; k++) row.copy(out, (y * sy + k) * W * 3); }
  return out;
}
// a PNG (RGB, 8 bits)
const CRC = (() => { const t = new Int32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c; } return t; })();
const crc = (b) => { let c = -1; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
const chunk = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
export function png(rgb, w, h) {
  const raw = Buffer.alloc((w * 3 + 1) * h); for (let y = 0; y < h; y++) rgb.copy(raw, y * (w * 3 + 1) + 1, y * w * 3, (y + 1) * w * 3);
  const hd = Buffer.alloc(13); hd.writeUInt32BE(w, 0); hd.writeUInt32BE(h, 4); hd[8] = 8; hd[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", hd), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]);
}
