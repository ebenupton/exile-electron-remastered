// dsoak.mjs [SAMPLES]: the deferred-rendering soak.  The port built with DEFERRED=1 against the
// reference build it reproduces (disc/ExileRef.ssd, from ../../harness/mkref.mjs): both scan the
// keys synchronously, once a main loop (ExileRef's `scan`, the port's scan_keys_read), so each
// stimulus sample is one loop in both whatever their speeds.  At every scan the two must agree in
// zero page (pointer bytes and stack-pointer copies masked), the tables &0800-&0B78 (game_time
// masked) and the screen.
//   SEED2=1: instead, the port against itself with another particle RNG seed: game logic (zero
//   page and tables) must not change; particles, and so the screen, may.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline"; import { keyCode } from "./pbj.mjs";
const N = +(process.argv[2] || 1e9), SEED2 = !!process.env.SEED2;
const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys;
const P = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const R = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/disc/ExileRef.json")).labels;
const REF = { disc: "/Users/ebenupton/exile/disc/ExileRef.ssd", swram: [7], scan: R.scan, loop: 0x19da };
const PORT = { disc: "/Users/ebenupton/exile/port4/build/exile-port.ssd", swram: [6, 7], scan: P.scan_keys_read, loop: P.main_loop };
const h = (n) => n.toString(16);
function emu(t, extra = []) {
  const sw = t.swram.map((n) => `-swram ${n}`).join(" ");
  const p = spawn("/bin/sh", ["-c", `/Users/ebenupton/exile/port4/beebjit/beebjit -0 ${t.disc} ${sw} -rom d /Users/ebenupton/exile/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r`], { cwd: "/Users/ebenupton/exile/port4/build/bjd", detached: true });
  const e = { p, w: [], l: [], logs: [] };
  readline.createInterface({ input: p.stdout }).on("line", (l) => { const g = /@l (\d+) (\d+) (\d+) (\d+) (\d+)$/.exec(l); if (g) { e.logs.push(g.slice(1).map(Number)); return; } if (l.includes("@w ")) { (e.ww = e.ww || []).push(`s${CUR} ${l.replace(/.*@w /, "")}`); return; } const m = /@(m [0-9a-f]*|ok \w+)$/.exec(l); if (!m) return; const w = e.w.shift(); if (w) w(m[0]); else e.l.push(m[0]); });
  e.send = (ls) => p.stdin.write(ls.join("\n") + "\n"); e.get = () => new Promise((r) => { if (e.l.length) r(e.l.shift()); else e.w.push(r); });
  e.mem = async (a, n) => { e.send([`xm ${h(a)} ${h(n)}`]); return Buffer.from((await e.get()).slice(3), "hex"); };
  const boot = fs.readFileSync("/Users/ebenupton/exile/bj/boot2.txt", "utf8").trim().split("\n").filter((l) => !l.startsWith("xgo"));
  e.send([...boot, "xq 1", `xgo ${h(t.loop)}`, ...extra, `xgo ${h(t.scan)}`]); return e;
}
const A = SEED2 ? emu(PORT) : emu(REF), B = SEED2 ? emu(PORT, ["xw 27f 139be207"]) : emu(PORT);
if (SEED2) await B.get();
const DEF = P.kp_check !== undefined;         // the port has deferred drawing (the vsync kernels)
if (DEF) { B.send([`xlog ${h(P.kp_check)}`]); await B.get(); }
const NOPART = !!process.env.NOPART;     // particles not drawn (in both builds): the screens must then match exactly
const O = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/exile_disassembly/tmp/mc.syms", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
// (the particle plot's store, STA (screen_address),Y, becomes BIT screen_address: the particles still
// read the screen and run as before, but draw nothing)
async function noStore(e, from) { const m = await e.mem(from, 64); for (let k = 0; k < 62; k++) if (m[k] === 0x51 && m[k + 1] === 0x8f && m[k + 2] === 0x91 && m[k + 3] === 0x8f) { e.send([`xw ${h(from + k + 2)} 248f`]); await e.get(); return; } throw new Error("no particle store at " + h(from)); }
if (NOPART && !SEED2) { await noStore(A, O.plot_pixel); await noStore(B, P.plot_pixel); }
let scrDiffs = 0; var CUR = 0;
if (process.env.XWW) for (const e of [A, B]) { e.send([`xww ${process.env.XWW}`]); await e.get(); }
// the port's screen as it will be: its screen memory with the queued work applied (a model of
// the kernels: kernels.6502)
let SPR = null;
async function portScreen(e) {
  const s = await e.mem(0x4000, 0x4000); if (!DEF) return s;
  const z = await e.mem(0xe0, 2), rd = z[0], wr = z[1]; if (rd === wr) return s;
  if (!SPR) SPR = await e.mem(P.sprite_data - 32, 0x1000);   // (from 32 bytes before the sheet: the plotter reads there)
  const Q = await e.mem(P.QPAGE, 256), R = await e.mem(P.hdr_ring, 256);
  const put = (a, v) => { if (a >= 0x4000 && a < 0x8000) s[a - 0x4000] = v; }, get = (a) => (a >= 0x4000 && a < 0x8000) ? s[a - 0x4000] : 0;
  for (let x = rd; x !== wr; x = (x + 16) & 255) { const r = Q.subarray(x, x + 16), kind = r[0];
    if (kind === 6) { const b = (r[3] | r[4] << 8), n = r[5] || 256; for (let k = 0; k < n; k++) put(b + k, 0); }
    else if (kind === 3) { const h = R.subarray((r[9] & 15) * 16, (r[9] & 15) * 16 + 16); const pal = new Uint8Array(0x23);
      pal[1] = h[3]; pal[2] = h[4]; pal[0x10] = h[5]; pal[0x11] = h[6]; pal[0x20] = h[7]; pal[0x22] = h[8];
      const nb = h[9], st = new Uint8Array(256); const base = 0x80; let sp = base, last = 0;
      const src = (r[3] | r[4] << 8) - P.sprite_data + 32;
      for (let y = nb; y >= 0; y--) { const b = SPR[src + y]; for (const v of [pal[b & 0x11], pal[b & 0x22], pal[(b >> 2) & 0x11], pal[(b >> 2) & 0x22]]) { st[sp] = v; sp = (sp - 1) & 255; last = v; } }
      st[sp] = last; sp = (sp - 1) & 255;
      st[(base + h[10]) & 255] = 0; st[(base + h[11]) & 255] = 0;
      let X = (base + h[12]) & 255; const dir = h[13] === 0xca ? -1 : 1, scr = r[5] | r[6] << 8; let Y = r[7];
      for (let c = 0; c < r[8]; c++) { X = (X + dir) & 255; let v = st[X]; X = (X + dir) & 255; v |= st[X]; const a = scr + Y;
        if (h[14] === 0x51) { const q = v ^ get(a); if (!(q & 0x80)) put(a, q); } else put(a, (v & 0x80) ? v : v ^ get(a)); Y -= 8; } }
  }
  return s;
}
const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c, 0x23, 0x26, 0x6a, 0x98]);   // pointers, SP copies, used_in_sound, play_sound2's saved A (its return address)
let scrdiff = 0; const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const t0 = Date.now(); let bad = 0, i = 0;
for (; i < Math.min(N, keys.length); i++) { CUR = i;
  for (const [e, t] of [[A, SEED2 ? PORT : REF], [B, PORT]]) e.send([kl(keys[i]), "xt 1", `xgo ${h(t.scan)}`]);
  const za = await A.mem(0, 0xe0), zb = await B.mem(0, 0xe0), ta = await A.mem(0x800, 0x379), tb = await B.mem(0x800, 0x379);
  ta[0] = ta[1] = ta[2] = tb[0] = tb[1] = tb[2] = 0;
  const d = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && za[k] !== zb[k]) d.push(`z${h(k)}:${h(za[k])}/${h(zb[k])}`);
  for (let k = 0; k < ta.length; k++) if (ta[k] !== tb[k]) d.push(`${h(0x800 + k)}:${h(ta[k])}/${h(tb[k])}`);
  if (SEED2 && i % 50 === 0) { const sa = await A.mem(0x4000, 0x4000), sb = await B.mem(0x4000, 0x4000); if (!sa.equals(sb)) scrdiff++; }
  if (!SEED2) { const sa = await A.mem(0x4000, 0x4000), sb = await portScreen(B); if (!sa.equals(sb) && !NOPART && DEF) scrDiffs++; else if (!sa.equals(sb)) { let n = 0, f = -1, l = -1; for (let k = 0; k < sa.length; k++) if (sa[k] !== sb[k]) { n++; if (f < 0) f = k; l = k; } d.push(`screen (${n} bytes, &${h(0x4000 + f)}-&${h(0x4000 + l)}${process.env.SCRDUMP ? " e.g. " + [...Array(8).keys()].map((q) => `${h(sa[f + q])}/${h(sb[f + q])}`).join(" ") : ""})`); } }
  if (d.length) { console.log(`sample ${i + 1}: ${d.length} differ: ${d.slice(0, 24).join(" ")}`); if (++bad >= 3) break; }
  if (i % 4000 === 0) console.log(`sample ${i}, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
const pa = await A.mem(0x800, 0x100);
if (process.env.XWW) { console.log("stores to", process.env.XWW, "ref:\n " + (A.ww || []).slice(-25).join("\n ")); console.log("port:\n " + (B.ww || []).slice(-25).join("\n ")); }
if (DEF) {
  const c = await B.mem(P.chk_frames, 6), ce = await B.mem(P.chk_exp, 2), cl = await B.mem(P.chk_lo, 2), ve = await B.mem(P.vs_edge, 1);
  const w = (o) => c[o] | c[o + 1] << 8;
  console.log(`vsync kernels: ${w(0)} fields; T1 at scanline 0 read ${cl[0] | cl[1] << 8} (expected ${ce[0] | ce[1] << 8}); misses ${w(2)}, late ${w(4)}; vsync edge at T1 = C0 + ${ve[0]}`);
  const L = B.logs, pos = new Map(), gaps = new Map();
  for (let k = 0; k < L.length; k++) { const key = `h ${L[k][1]} scanline ${L[k][2]} row ${L[k][3]}${L[k][4] ? " (adjust)" : ""}`; pos.set(key, (pos.get(key) || 0) + 1);
    if (k) { const g = (L[k][0] - L[k - 1][0]) % 19968; gaps.set(g, (gaps.get(g) || 0) + 1); } }
  console.log(`kp_check hits ${L.length}: CRTC at the hit ${[...pos].map(([k, n]) => `${k}: ${n}`).join("; ")}; cycles between hits mod 19968: ${[...gaps].map(([k, n]) => `${k}: ${n}`).join(", ")}`);
}
if (SEED2) console.log(`the screens (particles) differed at ${scrdiff} of ${Math.ceil(i / 50)} samples checked`);
if (DEF && !NOPART && !SEED2) console.log(`(particles drawn at once: the screens differed at ${scrDiffs} of ${i} samples; NOPART=1 checks them exactly)`);
console.log(bad ? `FAIL at sample ${i + 1}` : `PASS: ${i} samples identical (${SEED2 ? "port vs port, other particle seed" : "port vs ExileRef"}); player at ${pa[0x91] * 16 + (pa[0x80] >> 4)},${pa[0xb4] * 32 + (pa[0xa3] >> 3)}`, `${((Date.now() - t0) / 1000).toFixed(0)} s`);
for (const e of [A, B]) try { process.kill(-e.p.pid, "SIGKILL"); } catch (x) { }
process.exit(bad ? 1 : 0);
