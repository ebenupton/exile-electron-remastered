// scrolltb.mjs -- the scrolling testbed's check (TESTBED=1 builds: src/testbed.6502, docs/scroll-elkgame.md 14).
// No oracle: the Electron alone, from the game's start (the oracle's decrypted state, as harness/elkloop.mjs
// gives it), then the testbed's camera.  At every field's host slot (elk_slot: the window just shown, the
// ring as it showed it) every cell of the window is checked against map/world.bin, the game's own render of
// the whole map (harness/mkmap.mjs), and the ring's gap cells against zero.
//   node harness/scrolltb.mjs FIELDS   (env: SHOW=n mismatching fields to describe; LAGLOG=file)
import { ELK } from "./elk.mjs"; import fs from "fs";
const FIELDS = +(process.argv[2] || 2000), SHOW = +(process.env.SHOW || 5);
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const ENG = Object.fromEntries(fs.readFileSync(`${ROOT}/build/engine.6502`, "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
const W = fs.readFileSync("/Users/ebenupton/exile/map/world.bin"), MW = 4096, MH = 8192;
const h = (n) => n.toString(16);
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P;
if (P.tb_ready === undefined) { console.log("not a TESTBED=1 build"); process.exit(2); }
const VH = 128, VC = +(process.env.VC || 56);   // the window: 128 lines, VC columns checked
const LP = [0, -1, -1, -1, -1, -1, 6, -1, -1, 1, 2, 3, 4, 5, 6, 7];   // logical colour -> physical (measured: COLMAP=1); -1: never in the background
const PH = (b) => { const L = LP[((b >> 4) & 8) | ((b >> 3) & 4) | ((b >> 2) & 2) | ((b >> 1) & 1)], R = LP[((b >> 3) & 8) | ((b >> 2) & 4) | ((b >> 1) & 2) | (b & 1)]; return L < 0 || R < 0 ? -1 : enc(L, R); };   // (world.bin is physical colours)
const enc = (l, r) => ((l & 8) << 4) | ((l & 4) << 3) | ((l & 2) << 2) | ((l & 1) << 1) | ((r & 8) << 3) | ((r & 4) << 2) | ((r & 2) << 1) | (r & 1);
await C.cmd(`bp ${h(P.elk_slot)} 99`);
let f = 0, checked = 0, bad = 0, shown = 0, maxlag = 0; const lags = new Map(); const t0 = Date.now();
const s16 = (v) => (v << 16) >> 16, s8 = (v) => (v << 24) >> 24;
for (; f < FIELDS; f++) {
  const r = await C.cmd("run 5"); if (!r.startsWith("@hit")) { console.log(`field ${f}: no host slot (${r})`); process.exit(3); }
  if (process.env.STATELOG) { const g = await C.regs(); const st = await C.romm(6, 0x27B4, 1); const k = await C.romm(6, P.ej_k & 0x3fff, 1); const nb = await C.romm(6, P.ej_need & 0x3fff, 2); const sm = await C.romm(6, ENG.ENG_SMODE & 0x3fff, 1); const wxb = await C.romm(6, ENG.ENG_WX & 0x3fff, 4); fs.appendFileSync(process.env.STATELOG, `${g.fields} s${st[0]} k${k[0]} need${nb[0]} bnd${nb[1]} sm${sm[0]} wx${wxb[0] | wxb[1] << 8} wy${wxb[2] | wxb[3] << 8}\n`); }
  const e = await C.romm(6, ENG.ENG_WX & 0x3fff, 4); const wx = e[0] | e[1] << 8, wyNow = e[2] | e[3] << 8;
  const m = await C.mem(P.elk_mx, 4); const mx = m[0] | m[1] << 8, my = m[2] | m[3] << 8;
  const sh = globalThis.PREV; globalThis.PREV = { my, wy: wyNow };   // the window just shown: set up last field
  const ready = (P.tb_ready < 0x8000 ? await C.mem(P.tb_ready, 1) : await C.romm(5, P.tb_ready & 0x3fff, 1))[0]; if (!ready || !sh) continue;
  const lo = await C.mem(P.elk_ox, 2), ox = s8(lo[0]), oy = s8(lo[1]);
  const zw = await C.mem(0xe5, 2), vwx = zw[0] | zw[1] << 8;   // elk_wx: the view's tape column
  let dc = ((wx - vwx) % 2560 + 2560) % 2560; if (dc >= 1280) dc -= 2560;   // the window's columns from the view's
  lags.set(dc, (lags.get(dc) || 0) + 1); maxlag = Math.max(maxlag, Math.abs(dc));
  let swy = sh.wy % 2560; if (swy >= 1280) swy -= 2560;
  const ytop = 8 * s16(sh.my) + swy;   // the window's first map line
  globalThis.VL = globalThis.VL || new Map(); VL.set(swy, (VL.get(swy) || 0) + 1);
  if (globalThis.YT !== undefined && globalThis.YT !== ytop) globalThis.VS = (globalThis.VS || 0) + 1; globalThis.YT = ytop;   // the window's vertical steps
  if (Math.abs(swy) >= 16 || Math.abs(dc) >= 15) globalThis.CL = (globalThis.CL || 0) + 1;   // at a clamp
  if (process.env.LAGLOG) fs.appendFileSync(process.env.LAGLOG, `${f} ${dc} ${ox} ${oy} ${swy}\n`);
  globalThis.NCOM = (globalThis.NCOM || 0) + ((await C.romm(6, ENG.ENG_SMODE & 0x3fff, 1))[0] === 1 ? 1 : 0);
  const ring = await C.mem(0x3000, 0x5000);
  const wmc = s16(mx) + dc;   // the window's map column
  const addr = (r, c) => ((((vwx + dc + c + 72 * Math.floor(r / 8)) * 8 + (((r % 8) + 8) % 8)) % 0x5000) + 0x5000) % 0x5000;
  let n = 0, g = 0; const cols = new Set(); const bySq = new Map();
  for (let j = 0; j < VH; j++) {
    const Y = ytop + j, r = Y - 8 * s16(my), y = ((Y % MH) + MH) % MH;
    for (let c = 0; c < VC; c++) {
      const x = ((2 * (wmc + c)) % MW + MW) % MW, a = addr(r, c);
      const want = enc(W[y * MW + x], W[y * MW + x + 1]);
      if (PH(ring[a]) !== want) { n++; cols.add(c); const k = `${(wmc + c) >> 3},${Y >> 5}`; bySq.set(k, (bySq.get(k) || 0) + 1);
        if (process.env.DETAIL && shown < SHOW && n <= +process.env.DETAIL) console.log(`   c${c} j${j} (map ${wmc + c},${Y}): ring ${h(ring[a])} world ${h(want)}`); }
    }
    for (let c = 57; c < 72; c++) if (ring[addr(r, c)]) g++;
  }
  if (process.env.ERRLOG && (n || g)) fs.appendFileSync(process.env.ERRLOG, `${f} ${[...bySq.entries()].map(([k, v]) => k + ':' + v).join(' ')}\n`);
  checked++;
  if (n || g) { bad++; if (shown++ < SHOW) console.log(`field ${f}: ${n} window bytes wrong (columns ${[...cols].sort((p, q) => p - q).join(",")}), ${g} gap bytes non-zero; window ${dc} columns from the view (ox ${ox}, oy ${oy}, shown wy ${swy}), map column ${wmc}, first line ${ytop}`); }
}
console.log(`${checked} fields checked, ${bad} wrong; ${globalThis.NCOM || 0} commits (${((globalThis.NCOM || 0) / Math.max(1, checked)).toFixed(3)} a field); ${globalThis.VS || 0} vertical steps (${((globalThis.VS || 0) / Math.max(1, checked)).toFixed(3)} a field); ${globalThis.CL || 0} fields at a clamp; lag (window - view, columns): ${[...lags.entries()].sort((p, q) => p[0] - q[0]).map(([k, v]) => `${k}:${v}`).join(" ")}; max ${maxlag}; shown wy: ${[...(globalThis.VL||new Map()).entries()].sort((p,q)=>p[0]-q[0]).map(([k,v])=>k+':'+v).join(' ')}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (process.env.TIMING !== '0') { const t = await C.cmd('timing'); const parts = (t.match(/\[lock[^\]]*\]x\d+/g) || []); const tot = parts.reduce((a, p) => a + +p.split('x').pop(), 0); const std = parts.filter((p) => p.includes(process.env.STDT || 'pal 29/712 exit 158/8')).reduce((a, p) => a + +p.split('x').pop(), 0); console.log(`timing: ${std} of ${tot} fields standard; others: ${parts.filter((p) => !p.includes(process.env.STDT || 'pal 29/712 exit 158/8')).sort((a, b) => +b.split('x').pop() - +a.split('x').pop()).slice(0, 5).join(' ')}`); }
if (process.env.COLMAP) console.log('logical>physical:', [...globalThis.CM.entries()].sort().map(([k, v]) => k + ' x' + v).join(', '));
C.close(); process.exit(bad ? 1 : 0);
