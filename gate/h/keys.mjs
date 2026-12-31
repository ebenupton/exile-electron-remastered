// keys.mjs: a loop's recorded keys (39 bytes: build/min/loopkeys.bin: each key's history byte as the oracle's
// keys_pressed had it at process_keys: bit 7 down, bit 6 down at the loop before) given to the game at its next
// process_keys breakpoint, as elkx commands.
//  - a build with keys_pressed and kb_back (before docs/minimal-port-plan.md section 14): the 39 bytes, as they are;
//  - a build whose history is by column (section 14): the fourteen columns of the Electron's matrix as the slot's
//    read would leave them: KB_BUF from each key's bit 7, KB_PREV from its bit 6, the request answered (KB_REQ 0),
//    and the fire key's own history byte (kb_fire).  Two game keys on one Electron key (9: keys 10, 11; P: 35, 36)
//    are always down together in the recording (checked here).
import fs from "fs";
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, "");
const ipc = fs.readFileSync(`${ROOT}/common/ipc.6502`, "utf8"); const eq = (n) => parseInt(new RegExp(`^${n}\\s*=\\s*&([0-9A-Fa-f]+)`, "m").exec(ipc)[1], 16);
export const KB_BUF = eq("KB_BUF"), KB_REQ = eq("KB_REQ"), KB_PREV = /^KB_PREV/m.test(ipc) ? eq("KB_PREV") : null;
// docs/minimal-port-plan.md section 24: what the sprite bank's slot 7 works out after its read (hot/part.6502 kp_kbd), for the game's
// process_keys: KB_SO the summary (high four bits: the OR of columns 0-2, 5-10 and column 13 AND 6; low four: columns 3, 4, 11, 12
// ORed, AND 9), KB_PK the eight few-keys way's keys down (37 L, 36 P, 35 P, 34 W, 33 Q, 31 S, 21 ;, 20 O: bit 7 to 0), KB_PKH those
// held (KB_PK AND the KB_PK of the read before).  A build without them: null.
export const KB_SO = /^KB_SO/m.test(ipc) ? eq("KB_SO") : null, KB_PK = KB_SO === null ? null : eq("KB_PK"), KB_PKH = KB_SO === null ? null : eq("KB_PKH");
export const kbpack = (c) => ((c[4] & 4) << 5) | ((c[3] & 2) ? 0x60 : 0) | ((c[11] & 2) << 3) | ((c[12] & 2) << 2) | (c[11] & 4) | ((c[3] & 4) >> 1) | ((c[4] & 2) >> 1);
export const kbsum = (c) => ((((((c[13] & 6) | c[0]) << 1) | c[1] | c[2] | c[5] | c[6] | c[7] | c[8] | c[9] | c[10]) << 4) & 0xf0) | ((c[3] | c[4] | c[11] | c[12]) & 9);   // (WT10: column 0's bit 3, the fire key, shifted out: kp_kbd's ASL)
// the Electron's matrix: column * 16 + bit (the emulator's key codes), and the key each of the game's 39 is on (keys_to_check's order)
export const EK = { SPACE: 0x08, COPY: 0x02, RIGHT: 0x01, DELETE: 0x18, RETURN: 0x14, DOWN: 0x12, LEFT: 0x11, COLON: 0x24, UP: 0x22, MINUS: 0x21, SLASH: 0x38, SEMICOLON: 0x34, P: 0x32, 0: 0x31,
  FULLSTOP: 0x48, L: 0x44, O: 0x42, 9: 0x41, COMMA: 0x58, K: 0x54, I: 0x52, 8: 0x51, M: 0x68, J: 0x64, U: 0x62, 7: 0x61, N: 0x78, H: 0x74, Y: 0x72, 6: 0x71, B: 0x88, G: 0x84, T: 0x82, 5: 0x81,
  V: 0x98, F: 0x94, R: 0x92, 4: 0x91, C: 0xa8, D: 0xa4, E: 0xa2, 3: 0xa1, X: 0xb8, S: 0xb4, W: 0xb2, 2: 0xb1, Z: 0xc8, A: 0xc4, Q: 0xc2, 1: 0xc1, SHIFT: 0xd8, CONTROL: 0xd4, FUNC: 0xd2, ESCAPE: 0xd1 };
export const GAME = ["COPY", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "9", "G", "SPACE", "I", "LEFT", "RIGHT", "UP", "DOWN", "K", "O", "SEMICOLON", "CONTROL", "FUNC", "Y", "U", "T", "R",
  "FULLSTOP", "M", "COMMA", "S", "V", "Q", "W", "P", "P", "L", "SHIFT"];
const h = (n) => n.toString(16);
// once, before the run, for a build whose history is by column: at pk_exit -- where the build before scanned the matrix into its history, and
// the emulator's matrix has no key held -- the columns are cleared, so that what the game reads of the keys later in the loop (Ctrl for
// crawling, the booster for the jetpack's energy: KB_BUF's bits where they were keys_pressed's top bits) is what it read before: no key down
export const keysetup = (P, GMB) => bycolumn(P) ? [`pokeat ${h(P.pk_exit)} ${GMB} ${h(KB_BUF)} ${"00".repeat(14)}`] : [];
export function bycolumn(P) { return P.kb_back === undefined && P.kb_fire !== undefined; }
export const keycmds = (P, GMB, rec) => {
  if (!bycolumn(P)) return [`rput ${GMB} ${h(P.keys_pressed)} ${Buffer.from(rec).toString("hex")}`];
  const buf = Buffer.alloc(14), prev = Buffer.alloc(14);
  for (let k = 0; k < 39; k++) { const c = EK[GAME[k]] >> 4, m = EK[GAME[k]] & 15; if (rec[k] & 0x80) buf[c] |= m; if (rec[k] & 0x40) prev[c] |= m; }
  for (const [a, b] of [[10, 11], [35, 36]]) if ((rec[a] ^ rec[b]) & 0xc0) throw new Error(`keys ${a} and ${b} are one Electron key and differ in the recording`);
  const q = [`put ${h(KB_BUF)} ${buf.toString("hex")}`, `put ${h(KB_PREV)} ${prev.toString("hex")}`, `put ${h(KB_REQ)} 00`, `rput ${GMB} ${h(P.kb_fire)} ${h(rec[13]).padStart(2, "0")}`];
  if (KB_SO !== null && P.pk_dn8 !== undefined) { const hb = (v) => h(v).padStart(2, "0");   // (section 24: and what the slot would have worked out from those columns)
    q.push(`put ${h(KB_SO)} ${hb(kbsum(buf))}`, `put ${h(KB_PK)} ${hb(kbpack(buf))}`, `put ${h(KB_PKH)} ${hb(kbpack(buf) & kbpack(prev))}`); }
  return q;
};
