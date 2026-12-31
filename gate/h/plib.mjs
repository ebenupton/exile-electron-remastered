// plib.mjs -- for the particles' tests (pcal, pslot_t, pstep_t, pmake_t): the minimal port's Electron build on
// the emulated Electron (as gate/h/elkrun.mjs starts it, no keys), stopped before a slot above the window (section 32: the
// slots have gates of their own and no common hand-over: slot 6 at the engine's setup_frame, in the frame's bottom before
// it; slot 7 at slot 6's return and slot 8 at slot 7's, 39 cycles and more before the sprite bank's first look at its
// state: elkx stops up to 32 late), where the particles' state is written as a test wants it.  The slots' lengths are
// the engine's own (elkx espan: from its JSR to the return): SLOTLEN.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
export const ROOT = process.env.PROOT || new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), R = `${ROOT}/build/min`   // (pt: the tree this file is in: a candidate tree's pcal writes its own hot/costs.6502)
export const _r0 = 0, B = process.env.BUILD || `${R}/e`;
export const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
export const h = (n) => n.toString(16), hx = (a) => Buffer.from(a).toString("hex"), Rn = (n) => Math.random() * n | 0;
export const PFB = 6, SPB = 5, GMB = 4;
// the engine's slots, from its JSR's fetch to the return's (2 MHz cycles; before section 32's gates as after): the three above the window; below it
// (from the JSR of pf_slot: as long as low's stub is short, section 32) idle, and the least after a column step and after a vertical one
export const SLOTLEN = JSON.parse(fs.readFileSync(`${ROOT}/gate/h/slotlen.json`, "utf8"));
export const PQ = { HEAD: 0x2f70, TAIL: 0x2f71, LOOP: 0x2f72, WSEL: 0x2f73, WL: 0x2f74, DROP: 0x2f78, Q: 0x2f80 };
export const KTAB = [0x0F,0x1E,0x0F,0x0A,0x91,0x02,0xA0,0x1F,0x1F,0x03,0x03, 0x0F,0x03,0x0F,0x18,0x86,0x01,0xED,0x00,0x00,0x03,0x03, 0xFF,0x00,0x00,0x00,0x91,0x46,0x2A,0x00,0x00,0x2F,0x2F,
  0x07,0x05,0x07,0x0A,0x81,0x02,0x20,0x7F,0x3F,0x00,0x00, 0x07,0x02,0x0F,0x03,0x82,0x01,0x2A,0x00,0x00,0x03,0x03, 0x0F,0x14,0x0F,0x1E,0x81,0x42,0x00,0x00,0x00,0x0F,0x03, 0x03,0x10,0x01,0x3F,0xA8,0x07,0x2D,0x00,0x00,0x00,0x01,
  0x1C,0x08,0x00,0x00,0x88,0x47,0x00,0xFF,0xFF,0x00,0x00, 0x0F,0x14,0x07,0x0A,0x97,0x41,0x22,0x00,0x00,0x03,0x03, 0x07,0x0A,0x03,0x06,0x97,0x41,0x01,0x00,0x00,0x0F,0x03, 0x07,0x0A,0x0F,0x28,0x97,0x41,0x00,0xFF,0xFF,0x03,0x03];
export async function boot() {
  const P = symf(`${B}/symbols.txt`), S = symf(process.env.SPSYM || `${ROOT}/build/sp/symbols.txt`), F = symf(process.env.PFSYM || `${ROOT}/build/pf/symbols.txt`);
  const EN = Object.fromEntries(fs.readFileSync(process.env.PFENG || `${ROOT}/build/pf/engine.6502`, "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
  const ep = spawn(process.env.ELKX || new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"] });
  const kill = () => { try { ep.kill("SIGKILL"); } catch (e) { } }; process.on("exit", kill);
  const waiters = [], lines = [];
  readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; if (l.startsWith("@err")) console.error("elkx:", l); const w = waiters.shift(); if (w) w(l); else lines.push(l); });
  const reply = () => new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); });
  const cmd = (l) => { ep.stdin.write(l + "\n"); return reply(); };
  const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
  const tmp = `${process.env.PICTMP || "/tmp"}/plib-${process.pid}.bin`;
  await cmd("boot 2.5");
  await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
  fs.writeFileSync(tmp, Buffer.from([PFB, SPB, GMB, 7])); await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${tmp}`);
  await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
  const C = { P, S, F, EN, cmd, hex, kill, reply, send: (l) => ep.stdin.write(l + "\n") };
  { const ipc = fs.readFileSync(`${ROOT}/common/ipc.6502`, "utf8"), g = (n) => 0xbfcf - +new RegExp(`^${n}\\s*=\\s*IPC - (\\d+)`, "m").exec(ipc)[1]; C.GATE7 = g("GATE7"); C.GATE7S = /^GATE7S/m.test(ipc) ? g("GATE7S") : C.GATE7; }
  C.sp = (a, n) => hex(`romm ${SPB} ${h(a)} ${h(n)}`);                                   // the sprite bank, read; written
  C.spw = (a, bytes) => cmd(`romput ${SPB} ${h(a)} ${hx(bytes)}`);
  const PAB = S.pa_lo !== undefined ? 7 : SPB;                                            // (pa: the particles' state is AUX's, spr/pa.6502)
  C.pa = (a, n) => hex(`romm ${PAB} ${h(a)} ${h(n)}`); C.paw = (a, bytes) => cmd(`romput ${PAB} ${h(a)} ${hx(bytes)}`);
  C.mem = (a, n) => hex(`mem ${h(a)} ${h(n)}`);                                          // main memory, read; written (at once)
  C.memw = async (a, bytes) => { fs.writeFileSync(tmp, Buffer.from(bytes)); await cmd(`ram ${h(a)} ${tmp}`); };
  C.regs = async () => { const f = (await cmd("regs")).split(" "); return { pc: parseInt(f[1], 16), a: parseInt(f[2], 16), x: parseInt(f[3], 16), y: parseInt(f[4], 16), fields: +f[8], v: +f[9] }; };
  // run to just before a slot above the window: 6, 7 or 8 (want); with none, to the interrupt's end (low's lw_iq: every slot of the field done and counted)
  let at = 0; const to = async (pc, bank) => { await cmd(`bp ${h(pc)} ${bank}`); const r = await cmd("run 50"); if (!r.startsWith("@hit")) throw new Error("no slot: " + r); };
  C.slot = async (want) => {
    if (!want) { await to(P.lw_de !== undefined && P.lw_dr !== undefined ? P.lw_de + 9 : P.lw_iq, 99); at = 0; return 0; }   // (s47: the interrupt's slots all done: low2's return from the engine's frame (lw_de + 9), before the tail and its drawing, which leaves by lw_ep and never reaches lw_iq; low's lw_iq in a build without low2)
    // (ipc_back: a linked sprite bank's slot returning: after the frame's setup_frame the first is slot 6's, the next slot 7's.  A start's
    // or a jump's first field, whose slots the playfield burns itself, comes to setup_frame from pf_init, with the playfield unlinked: passed over)
    const s6 = async () => { for (;;) { await to(EN.ENG_SETUP_FRAME, PFB); if ((await hex(`romm ${PFB} ${h(F.pf_lk)} 1`))[0] !== 0xff) return; } };
    if (want === 6) await s6();
    else if (want === 7) { await s6(); await to(S.ipc_back, SPB); await cmd(`romput ${PFB} ${h(EN.ENG_PFHB_J + 1)} ${h(C.GATE7 & 255)}`); }   // (slot 7 of the kind with one unit, the strip build in it (ss_7): either kind is right in any field; pslot_t forces the other too)
    else { if (at !== 7) { await s6(); await to(S.ipc_back, SPB); } await to(S.ipc_back, SPB); }
    at = want; return want; };
  // elkx espan: the engine's slots (0 the one below the window, 1-3 slots 6, 7, 8), from its JSRs to their returns, by the marked PCs passed (up to 16)
  C.espan = (marks) => cmd(`espan ${[EN.ENG_PFSLOT_J, EN.ENG_PFHA_J, EN.ENG_PFHB_J, EN.ENG_PFHC_J].map((a) => `${h(a)}:${h(a + 3)}`).join(" ")} m ${marks.map(h).join(" ")}`);
  C.espanlog = async () => { const o = {}; C.send("espanlog"); for (;;) { const l = await reply(); if (l.startsWith("@ok")) break; const m = /span (\d+) marks (\w+): (\d+) x(\d+)/.exec(l); if (m) o[`${m[1]}:${m[2]}:${m[3]}`] = +m[4]; } return o; };
  C.lspanlog = async () => { const o = {}; C.send("lspanlog"); for (;;) { const l = await reply(); if (l.startsWith("@ok")) break; const m = /path (\w+): (\d+) x(\d+)/.exec(l); if (m) o[`${m[1]}:${m[2]}`] = +m[3]; } return o; };
  // the window and the clip, as the sprite bank has them
  C.win = async () => { const w = await C.sp(S.w_x, 6), v = async (n, k = 1) => { const b = await (["cl_pa", "p_hold"].includes(n) ? C.pa : C.sp)(S[n], k); return k === 1 ? b[0] : b[0] | b[1] << 8; };
    return { wx: w[0] | w[1] << 8, wy: w[2] | w[3] << 8, pa: w[4] | w[5] << 8, cl_x: await v("cl_x"), cl_w: await v("cl_w"), cl_r: await v("cl_r"), cl_n: await v("cl_n"), cl_pa: await v("cl_pa", 2), hold: await v("p_hold") }; };
  // the particles' state, written: st = { n (last particle, -1 none), idx, left, seen, wl, crn, crph, cr: {...}, rng: [4], parts: [[8 bytes], ...] by place, cache: [[lo, hi, bits], ...],
  //   head, tail, loop, wsel, wls: [lo0, lo1, hi0, hi1], q: [16 bytes] at the tail, hold }
  C.force = async (st) => { const b1 = (n, v) => S[n] === undefined ? null : C.paw(S[n], [v & 255]);   // (kp_n8, kp_idx: not in the builds after section 23)
    await C.memw(0x2f6b, [0]);   // (KB_REQ, common/ipc.6502: the game's request for the keyboard read is taken off: a forced slot 7 does its unit, not the read)
    if (st.hold !== undefined) await b1("p_hold", st.hold);
    if (st.n !== undefined) { await b1("kp_n", st.n & 255); await b1("kp_n8", (8 * st.n) & 255); }
    if (st.idx !== undefined) await b1("kp_idx", st.idx); if (st.left !== undefined) await b1("kp_left", st.left); if (st.seen !== undefined) await b1("kp_seen", st.seen);
    if (st.wl !== undefined) await C.paw(S.kp_wl, [st.wl & 255, st.wl >> 8]);
    if (st.crn !== undefined) await b1("cr_n", st.crn); if (st.crph !== undefined) await b1("cr_ph", st.crph);
    for (const [k, v] of Object.entries(st.cr || {})) await C.paw(S["cr_" + k], Array.isArray(v) ? v : [v]);
    if (st.rng) await C.paw(S.cr_rng, st.rng);
    if (st.parts) for (const [k, p] of Object.entries(st.parts)) await C.paw(S.kp_s + 8 * k, p);
    if (st.cache) for (const [k, p] of Object.entries(st.cache)) await C.paw(S.kp_c + 8 * k, p);
    if (st.head !== undefined) await C.memw(PQ.HEAD, [st.head]); if (st.tail !== undefined) await C.memw(PQ.TAIL, [st.tail]); if (st.loop !== undefined) await C.memw(PQ.LOOP, [st.loop]);
    if (st.wls) { await C.memw(PQ.WSEL, [st.wsel || 0]); await C.memw(PQ.WL, st.wls); }
    if (st.q) await C.memw(PQ.Q + (st.tail || 0), st.q); };
  C.state = async () => { const one = async (n) => S[n] === undefined ? undefined : (await C.pa(S[n], 1))[0]; const q = await C.mem(PQ.HEAD, 16);
    return { n: await one("kp_n"), n8: await one("kp_n8"), idx: await one("kp_idx"), left: await one("kp_left"), seen: await one("kp_seen"), crn: await one("cr_n"), crph: await one("cr_ph"), hold: await one("p_hold"),
      wl: (await C.pa(S.kp_wl, 2)).readUInt16LE(0), rng: [...await C.pa(S.cr_rng, 4)], s: await C.pa(S.kp_s, 256), c: await C.pa(S.kp_c, 256), head: q[0], tail: q[1], loop: q[2], wsel: q[3], wls: [...q.subarray(4, 8)] }; };
  // a particle's record at a place of the world: velocity, x (16 bits: squares and 256ths), y, life, type
  C.rec = (vx, vy, x, y, ttl, ty) => [vx & 255, vy & 255, x & 255, y & 255, (x >> 8) & 255, (y >> 8) & 255, ttl & 255, ty & 255];
  // the world place (x, y: 16 bits) of the clip's cell column dc, row rr, at a random pixel of the cell
  C.at = (w, dc, rr) => { const col = (w.wx & ~255) + ((w.cl_x + dc) & 255) + ((((w.cl_x + dc) & 255) < (w.wx & 255)) ? 256 : 0), row = (w.wy >> 3 & ~255) + ((w.cl_r + rr) & 255) + ((((w.cl_r + rr) & 255) < ((w.wy >> 3) & 255)) ? 256 : 0);
    return { x: ((col << 5) + Rn(32)) & 0xffff, y: ((row << 6) + Rn(64)) & 0xffff }; };
  return C;
}
// the particles' own random numbers: the next
export const rnd = (S) => { let a = S[3] + S[0]; S[0] = a & 255; a = S[0] + S[2] + (a >> 8); S[2] = a & 255; a = S[2] + S[1] + (a >> 8); S[1] = a & 255; a = S[1] + S[3] + (a >> 8); S[3] = a & 255; return S[3]; };
export const sat = (a, b, c) => { const s = a + b + c, r = s & 255; return (~(a ^ b) & (a ^ r) & 0x80) ? (0x7f + (s >> 8)) & 255 : r; };
export const sx = (v) => v & 0x80 ? v - 256 : v;
