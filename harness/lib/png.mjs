// png.mjs -- a minimal RGB PNG writer, and the BBC/Electron MODE 2 byte decoding.
import zlib from "zlib"; import fs from "fs";
const crcT = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c; });
const crc = (b) => { let c = -1; for (const x of b) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
const chunk = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
export function writePNG(path, w, h, rgb) {   // rgb: Uint8Array w*h*3
  const raw = Buffer.alloc((w * 3 + 1) * h); for (let y = 0; y < h; y++) { raw[y * (w * 3 + 1)] = 0; Buffer.from(rgb.buffer, rgb.byteOffset + y * w * 3, w * 3).copy(raw, y * (w * 3 + 1) + 1); }
  const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 2;
  fs.writeFileSync(path, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
}
export const PAL8 = [[0, 0, 0], [255, 0, 0], [0, 255, 0], [255, 255, 0], [0, 0, 255], [255, 0, 255], [0, 255, 255], [255, 255, 255]];
// MODE 2: a byte holds two pixels; the left's colour bits are 7,5,3,1, the right's 6,4,2,0
export const m2 = (b) => [((b >> 4) & 8) | ((b >> 3) & 4) | ((b >> 2) & 2) | ((b >> 1) & 1), ((b >> 3) & 8) | ((b >> 2) & 4) | ((b >> 1) & 2) | (b & 1)];
// render a character-cell screen: addr(r, c) gives the cell's first byte (8 lines follow)
export function renderCells(path, rows, cols, addr, mem, scale = 2, logical = (i) => PAL8[i & 7]) {
  const w = cols * 2 * scale * 2, h = rows * 8 * scale, rgb = new Uint8Array(w * h * 3);
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const a = addr(r, c); for (let l = 0; l < 8; l++) { const px = m2(mem(a + l));
    for (let p = 0; p < 2; p++) { const col = logical(px[p]); for (let dy = 0; dy < scale; dy++) for (let dx = 0; dx < scale * 2; dx++) { const o = (((r * 8 + l) * scale + dy) * w + (c * 2 + p) * scale * 2 + dx) * 3; rgb[o] = col[0]; rgb[o + 1] = col[1]; rgb[o + 2] = col[2]; } } } }
  writePNG(path, w, h, rgb);
}
