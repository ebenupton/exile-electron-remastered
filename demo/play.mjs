// play.mjs DIR N OUT [--tlog] [--key L] [--learn CHECKS.json]: the automatic playthrough's banks (DIR: mkdemo.py's output) played
// on the harness's start (autoplay's emu.mjs, APIN: fin40's pin), the keyboard empty: the banks in slots 3 and 2, the patch at
// lw_kbd, at loop 0 (no read is made before the first process_keys).  Writes OUT: record5.mjs's ten bytes a loop.
//   --tlog: every read's time from lw_kbd to lw_ks, by the reader's path (DIR/paths.json)
//   --key L: SPACE held from loop L for 8 loops (the take-over by a key)
//   --learn F: the values the checks saw, by read, into F (a learning run: banks made with --learn)
// Prints the reader's latch (why and at which check it handed over) at the end.
import fs from "fs"; import crypto from "crypto";
process.env.APIN = process.env.APIN || "pin7";
const { Game, P, SCR } = await import("/Users/ebenupton/exile/autoplay/emu.mjs"); const ARGV = process.argv; process.argv = [ARGV[0], "play.mjs", "/dev/null"]; const { recordLoops } = await import("/Users/ebenupton/exile/autoplay/record5.mjs"); process.argv = ARGV;   // (record5 reads its arguments as it loads)
const a = process.argv.slice(2); const D = a[0], N = +a[1], OUT = a[2]; const opt = (k) => { const i = a.indexOf(k); return i < 0 ? null : a[i + 1] ?? true; };
const L = JSON.parse(fs.readFileSync(`${D}/layout.json`, "utf8")); const h = (n) => n.toString(16); const B1 = 3, B2 = 2;
const g = await Game.create(); const PLAIN = opt("--plain");   // (--plain KEYS: no banks: fin40 itself with the key log through the matrix, as recorded)
if (!PLAIN) {
const pb1 = fs.readFileSync(`${D}/PB1`); pb1[0] = B2; const f1 = `${SCR}/pb1-${process.pid}.bin`; fs.writeFileSync(f1, pb1);
const pt = fs.readFileSync(`${D}/patch.bin`); pt[1] = B1; const fp = `${SCR}/patch-${process.pid}.bin`; fs.writeFileSync(fp, pt);
await g.cmd(`rom ${B1} 0 ${f1}`); await g.cmd(`rom ${B2} 0 ${D}/PB2`); await g.cmd(`ram ${h(P.lw_kbd)} ${fp}`); fs.unlinkSync(f1); fs.unlinkSync(fp);
}
const tl = `${D}/tlog-${process.pid}.txt`; const names = {};
if (opt("--tlog")) {
  const pcs = [P.lw_kbd, P.lw_ks];
  if (!PLAIN) for (const [b, s] of [[B1, 1], [B2, 2]]) for (const n of ["h1", "cp", "sw", "take_k", "take_m", "take_e", "r1", "r2", "chain", "nc", "pt"]) { const ad = L[`bank${s}`].labels[n] + (n === "pt" ? 8 : 0); const k = (b << 16) | ad; pcs.push(k); names[k] = `b${s}:${n === "pt" ? "carry" : n}`; }
  await g.cmd(`tlog ${tl} ${pcs.map(h).join(" ")}`);
}
const K = PLAIN ? fs.readFileSync(PLAIN).subarray(0, 39 * N) : Buffer.alloc(39 * N); const kl = opt("--key"); if (kl) for (let i = +kl; i < +kl + 8 && i < N; i++) K[39 * i + 13] = 0x80;   // (13: SPACE)
const t0 = Date.now(); const r = await recordLoops(g, K, N); fs.writeFileSync(OUT, r.out);
if (PLAIN) { console.log(`${N} loops (plain), ${r.fields} fields; sha1 ${crypto.createHash("sha1").update(r.out).digest("hex")}`); }
const st = async (b) => [...await g.hex(`romm ${b} 0 10`)];
const s1 = await st(B1), s2 = await st(B2); const lat = (s) => `mode ${s[4]} armed ${s[5]} cause ${s[9]} at check ${s[10]} (ci ${s[7]})`;
console.log(`${N} loops, ${r.fields} fields, ${r.reads} reads, ${r.aged} aged; sha1 ${crypto.createHash("sha1").update(r.out).digest("hex")}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (!PLAIN) console.log(`bank 1: ${lat(s1)}; bank 2: ${lat(s2)}; lw_kbd now ${(await g.hex(`snap ${h(P.lw_kbd)} 17`)).toString("hex")}`);
if (opt("--learn")) {
  const out = {};
  for (const [b, s] of [[B1, 1], [B2, 2]]) { const q = L[`bank${s}`]; const n = q.check_reads.length;
    const f = await g.hex(`romm ${b} ${h(q.sym.CKF - 0x8000)} ${h(n)}`), z = await g.hex(`romm ${b} ${h(q.sym.CKZ - 0x8000)} ${h(n)}`);
    const done = (s === 1 ? s1 : s2)[7]; for (let i = 0; i < Math.min(n, done); i++) out[q.check_reads[i]] = [f[i], z[i]]; console.log(`bank ${s}: ${Math.min(n, done)} of ${n} checks seen`); }
  fs.writeFileSync(opt("--learn"), JSON.stringify(out));
}
if (opt("--tlog")) {
  await g.cmd("tlog -"); const c = {}; const ent = []; let t = 0, path = "";
  for (const l of fs.readFileSync(tl, "utf8").trim().split("\n")) { const [k, tt] = l.split(" "); const key = parseInt(k, 16);
    if (key === P.lw_kbd) { t = +tt; path = ""; ent.push(+tt); } else if (key === P.lw_ks) { const q = `${path || "scan"} ${(+tt - t) / 8}`; c[q] = (c[q] || 0) + 1; } else path += (path ? "+" : "") + names[key]; }
  fs.writeFileSync(`${D}/paths.json`, JSON.stringify(c, null, 1)); fs.writeFileSync(`${D}/entries.bin`, Buffer.from(new BigInt64Array(ent.map((x) => BigInt(x - ent[0]))).buffer)); fs.unlinkSync(tl); console.log("paths:", JSON.stringify(c));
}
g.kill(); process.exit(0);
