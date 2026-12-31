// bootplay.mjs SSD N OUT [REF] [--key L]: the automatic playthrough's disc booted as a user boots it (SHIFT+BREAK; the Plus 3's
// 1770 DFS in slot 7, sideways RAM in slots 0-6: the ElkSD128's layout and the web page's), the keyboard EMPTY, on the harness
// emulator (emu/build/elkx, Clock Signal's core; ELKX: another binary, e.g. autoplay/pin7/elkx; ELKROMS:
// its ROM directory, default emu/build/roms); from the game's first process_keys, record5.mjs's
// ten bytes a loop for N loops into OUT, compared loop by loop with REF (the recording) if given.  --key L: SPACE held from
// loop L for 8 loops (the take-over on the disc).  Prints the banks the boot found and the reader's latch at the end.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline"; import crypto from "crypto";
const { Game, P } = await import("../../emu/js/emu.mjs");
const ARGV = process.argv; process.argv = [ARGV[0], "bootplay.mjs", "/dev/null"]; const { recordLoops } = await import("../../emu/js/record5.mjs"); process.argv = ARGV;
const a = process.argv.slice(2); const [SSD, NN, OUT, REF] = a.filter((x, i) => !x.startsWith("--") && !(i > 0 && a[i - 1] === "--key")); const N = +NN;
const ki = a.indexOf("--key"); const KL = ki >= 0 ? +a[ki + 1] : -1;
const h = (n) => n.toString(16);
const g = Object.create(Game.prototype); g.procs = new Set(); g.waiters = []; g.lines = [];
const EMU = new URL("../../emu/build/", import.meta.url).pathname;
g.ep = spawn(process.env.ELKX || `${EMU}elkx`, [process.env.ELKROMS || `${EMU}roms`], { stdio: ["pipe", "pipe", "inherit"], env: { ...process.env, ELKDISC: SSD, ELKRAM: process.env.ELKRAM || "0123456", ELKFS: process.env.ELKFS || "7" } }); g.procs.add(g.ep);
readline.createInterface({ input: g.ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = g.waiters.shift(); if (w) w(l); else g.lines.push(l); });
process.on("exit", () => g.kill());
await g.cmd("shiftbreak"); await g.cmd("boot 3");
if (process.env.MENUKEY) { await g.cmd(`boot ${+process.env.MENUKEY - 3}`); await g.cmd("key 31 1"); await g.cmd("boot 0.1"); await g.cmd("key 31 0"); console.log(`"0" pressed by hand at ${process.env.MENUKEY} s: the player's game, no playback`); }   // (MENUKEY=s: the start key pressed on the menu, as a player would)
// the banks: the boot writes the first four into UI_ZB (&70); the game bank is the third.  Wait for it, then for process_keys
let zb; for (let t = 0; t < 600; t++) { zb = [...await g.hex("mem 70 4")]; if (zb[0] && zb[1] && zb[2] && new Set(zb).size === 4 && zb.every((x) => x < 16)) break; await g.cmd("boot 0.1"); }
const GMB = zb[2]; await g.cmd(`bp ${h(P.process_keys)} ${GMB}`);
let r; for (let t = 0; t < 100; t++) { r = await g.cmd("run 3000"); if (r.startsWith("@hit")) break; }
if (!r.startsWith("@hit")) throw new Error("no first process_keys: " + r);
const tr = (await g.hex(`mem ${h(P.lw_kbd)} 17`)).toString("hex"); const pb = (await g.hex(`mem ${h(P.lw_kbd + 1)} 1`))[0];
console.log(`boot: banks ${zb.join(" ")} (playfield, sprites, game, AUX); lw_kbd ${tr} (the first playback bank ${pb}); ${await g.cmd("now")}`);
g.sw = await g.hex(`romm ${GMB} ${h(P.sprite_width_lookup)} 7d`); g.sh = await g.hex(`romm ${GMB} ${h(P.sprite_height_lookup)} 7d`);
g.log = []; g.prev = Buffer.alloc(39); g.loops = 0; g.fields = 0; g.lastFields = 0; g.s = await g.state();
const ob = (await g.hex(`romm ${pb} 0 1`))[0];
const K = Buffer.alloc(39 * N); if (KL >= 0) for (let i = KL; i < KL + 8 && i < N; i++) K[39 * i + 13] = 0x80;
const TL = `${OUT}.tlog`; await g.cmd(`tlog ${TL} ${h(P.lw_kbd)}`);   // (every read's start, in the emulator's time: kept as offsets from the first)
const t0 = Date.now(); const rr = await recordLoops(g, K, N); await g.cmd("tlog -");
{ const t = fs.readFileSync(TL, "utf8").trim().split("\n").map((l) => +l.split(" ")[1]); fs.writeFileSync(`${OUT}.entries.bin`, Buffer.from(new BigInt64Array(t.map((x) => BigInt(x - t[0]))).buffer)); fs.unlinkSync(TL); } fs.writeFileSync(OUT, rr.out);
console.log(`leak (the &7E07/&7E08/&7E09 bytes seen by the ULA in the window's fetches): ${await g.cmd("leak")}`);
const lat = async (b) => { const s = [...await g.hex(`romm ${b} 0 10`)]; return `mode ${s[4]} cause ${s[9]} (1 a key, 2 a mismatch, 3 the end) at check ${s[10] - 1}, ${s[7]} checks made`; };
console.log(`${N} loops, ${rr.fields} fields, ${rr.reads} reads, ${rr.aged} aged; sha1 ${crypto.createHash("sha1").update(rr.out).digest("hex")}; ${((Date.now() - t0) / 1000).toFixed(0)} s; end ${g.s.px},${g.s.py} e${g.s.energy}`);
console.log(`bank ${pb} (PB1): ${await lat(pb)}; bank ${ob} (PB2): ${await lat(ob)}; lw_kbd now ${(await g.hex(`mem ${h(P.lw_kbd)} 17`)).toString("hex")}`);
if (REF) { const ref = fs.readFileSync(REF); const n = Math.min(N, ref.length / 10); let d = 0, fl = 0, first = -1;
  for (let i = 0; i < n; i++) { const x = rr.out.subarray(10 * i, 10 * i + 10), y = ref.subarray(10 * i, 10 * i + 10); if (x.compare(y)) { d++; if (x.compare(y, 0, 2, 0, 2)) fl++; if (first < 0) first = i; } }
  console.log(`against ${REF}: ${n} loops, ${d} differ (${fl} in fields or reads)${first >= 0 ? `, the first at loop ${first}` : ": IDENTICAL at every loop"}`); }
g.kill(); process.exit(0);
