// tracecmp.mjs A.trace B.trace [A/symbols.txt B/symbols.txt]: two runs' own traces (gate/h/elkrun.mjs TRACEOUT: at each
// process_keys, zero page &00-&DF and the state block, &379 bytes from game_time + 1) compared loop for loop.
// Left out, as gate/h/elkrun.mjs leaves them out against the oracle: the plotter's scratch and the stack pointers'
// copies (IGN); the three pointers' high bytes are compared less the move of their tables between the two builds.
//   env: BITS (zp:mask pairs, hex: only those bits of a byte compared), EXTRA (more zero-page bytes left out, hex, comma-separated), MAXSHOW (differing loops listed: 5), MASK6E=1 (skip_sprite_calculation_flags compared only as "(flags & 5) != 0")
import fs from "fs";
const [fa, fb, sa, sb] = process.argv.slice(2); const REC = 0x459;
// (fx, section 51) GTA, GTB: the two runs' game_time files (gate/h/elkrun.mjs GTOUT: its four bytes at each process_keys): game_time is
// compared, all four bytes, loop for loop, and game_time + 1 .. + 3 in the traces with it (the clock counts since section 51)
const GT = process.env.GTA && process.env.GTB ? [fs.readFileSync(process.env.GTA), fs.readFileSync(process.env.GTB)] : null;
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const A = sa ? symf(sa) : null, B = sb ? symf(sb) : null;
const IGN = new Set([0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c, 0x4c, 0x4d, 0x4e, 0x57, 0x5e, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66]);
const DBITS = [];
const DSF = String(process.argv[4] || "").replace(/build\/min\/e\/symbols\.txt$/, "dead-scratch.txt"), DSL = DSF.endsWith("dead-scratch.txt") && fs.existsSync(DSF) ? DSF : new URL("../dead-scratch.txt", import.meta.url);   // (the list frozen with build A: bench/snap.sh)
// dead scratch (the user's ruling, docs/audits/dead-scratch.md): the bytes of gate/dead-scratch.txt, each proven unread before its next write
for (const l of fs.readFileSync(DSL, "utf8").split("\n")) if (/^[0-9a-f]{2} /.test(l)) IGN.add(parseInt(l, 16)); else if (/^[0-9a-f]{2}:[0-9a-f]{2} /.test(l)) DBITS.push([parseInt(l, 16), 255 - parseInt(l.slice(3), 16)]);   // ("31:7f": the bits &7F of &31 are dead: only the rest compared)
for (const q of (process.env.EXTRA || "").split(",").filter(Boolean)) IGN.add(parseInt(q, 16));   // (EXTRA=hex,hex: more zero-page bytes left out: say why wherever it is used)
const BITS = new Map((process.env.BITS || "").split(",").filter(Boolean).map((q) => q.split(":").map((v) => parseInt(v, 16))));   // (BITS=zp:mask,...: only those bits of a zero-page byte compared)
for (const [k, m] of DBITS) BITS.set(k, m);
const pg = (n) => A && B ? ((B[n] >> 8) - (A[n] >> 8)) & 255 : 0;
const DELTA = new Map([[0x7d, pg("wall_base_y_lookup")], [0x81, pg("wall_base_y_lookup")], [0xa5, pg("map_data")]]);
const a = fs.openSync(fa, "r"), b = fs.openSync(fb, "r"); const na = fs.fstatSync(a).size / REC, nb = fs.fstatSync(b).size / REC, N = Math.min(na, nb);
const ra = Buffer.alloc(REC * 1024), rb = Buffer.alloc(REC * 1024); let bad = 0, first = null, shown = 0; const MAX = +(process.env.MAXSHOW || 5), M6E = !!process.env.MASK6E; const by = new Map();
for (let l0 = 0; l0 < N; l0 += 1024) { const n = Math.min(1024, N - l0); fs.readSync(a, ra, 0, n * REC, l0 * REC); fs.readSync(b, rb, 0, n * REC, l0 * REC);
  if (!ra.subarray(0, n * REC).equals(rb.subarray(0, n * REC)) || DELTA.get(0x7d) || DELTA.get(0xa5)) for (let q = 0; q < n; q++) { const o = q * REC, d = [];
    for (let k = 0; k < REC; k++) { const x = ra[o + k], y = rb[o + k]; if (x === y) continue; if (k < 0xe0) { if (IGN.has(k)) continue; if (DELTA.has(k) && ((y - x) & 255) === DELTA.get(k)) continue; if (M6E && k === 0x6e && !(x & 5) === !(y & 5)) continue; if (BITS.has(k) && !((x ^ y) & BITS.get(k))) continue; }
      else if (k < 0xe3 && !GT) continue;   // (game_time + 1 .. + 3: the clock's; compared only with GTA/GTB, the clocks' own files)
      const nm = k < 0xe0 ? `z${k.toString(16).padStart(2, "0")}` : `s+${(k - 0xe0).toString(16)}`; d.push(`${nm}:${x.toString(16)}/${y.toString(16)}`); by.set(nm, (by.get(nm) || 0) + 1); }
    if (d.length) { if (first === null) first = l0 + q; bad++; if (shown++ < MAX) console.log(`loop ${l0 + q}: ${d.length} differ (A/B): ${d.slice(0, 30).join(" ")}`); } } }
let gbad = 0; if (GT) { const n = Math.min(N, GT[0].length >> 2, GT[1].length >> 2); let gb = 0, gf = null;
  for (let l = 0; l < n; l++) if (GT[0].readUInt32LE(4 * l) !== GT[1].readUInt32LE(4 * l)) { if (gf === null) gf = l; if (gb++ < MAX) console.log(`loop ${l}: game_time ${GT[0].readUInt32LE(4 * l)}/${GT[1].readUInt32LE(4 * l)}`); }
  console.log(`tracecmp: game_time compared at ${n} loops: ${gb ? `${gb} LOOPS DIFFER, the first at loop ${gf}` : "IDENTICAL at every loop"}`); gbad = gb; }
console.log(`tracecmp: ${N} loops compared (${na} and ${nb} in the files): ${bad ? `${bad} LOOPS DIFFER, the first at loop ${first}; bytes by how many loops: ${[...by.entries()].sort((x, y) => y[1] - x[1]).slice(0, 12).map(([k, n]) => `${k} ${n}`).join(", ")}` : "IDENTICAL at every loop"}`);
process.exit(bad || gbad ? 1 : 0);
