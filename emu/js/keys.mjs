// keys.mjs (the playthrough's autoplay/pin7/keys.mjs; made for pin5, fin39): a loop's keys given to the game THROUGH THE KEYBOARD'S MATRIX, the one injection point
// (docs/playback-plan.md): at the process_keys breakpoint the emulated Electron's fourteen matrix columns are set to
// the record's keys (bit 7 of each of the 39 bytes: down) and held until the next breakpoint.  The game's own read (the
// interrupt's slot 7: main/low.6502 lw_kbd, the first slot after process_keys has asked) takes them, makes its own history
// (KB_PREV, kb_fire) and summary (KB_SO, KB_PK, KB_PKH); process_keys uses them at the NEXT loop, as with the pokes of
// pin2-pin4 (whose `put`s were applied at the next breakpoint).  Nothing is written into the game's memory.
// Unlike pin4's hook: the fire key's history is the game's own (a loop later than the poked kb_fire), and Shift and the
// booster key are seen by the game's reads later in the loop (pin4 cleared KB_BUF at pk_exit).
// Bit 6 of a record's bytes (down at the loop before) is kept in the logs as before but not used here.
export const MATRIX = true;
export const EK = { SPACE: 0x08, COPY: 0x02, RIGHT: 0x01, DELETE: 0x18, RETURN: 0x14, DOWN: 0x12, LEFT: 0x11, COLON: 0x24, UP: 0x22, MINUS: 0x21, SLASH: 0x38, SEMICOLON: 0x34, P: 0x32, 0: 0x31,
  FULLSTOP: 0x48, L: 0x44, O: 0x42, 9: 0x41, COMMA: 0x58, K: 0x54, I: 0x52, 8: 0x51, M: 0x68, J: 0x64, U: 0x62, 7: 0x61, N: 0x78, H: 0x74, Y: 0x72, 6: 0x71, B: 0x88, G: 0x84, T: 0x82, 5: 0x81,
  V: 0x98, F: 0x94, R: 0x92, 4: 0x91, C: 0xa8, D: 0xa4, E: 0xa2, 3: 0xa1, X: 0xb8, S: 0xb4, W: 0xb2, 2: 0xb1, Z: 0xc8, A: 0xc4, Q: 0xc2, 1: 0xc1, SHIFT: 0xd8, CONTROL: 0xd4, FUNC: 0xd2, ESCAPE: 0xd1 };
export const GAME = ["COPY", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "9", "G", "SPACE", "I", "LEFT", "RIGHT", "UP", "DOWN", "K", "O", "SEMICOLON", "CONTROL", "FUNC", "Y", "U", "T", "R",
  "FULLSTOP", "M", "COMMA", "S", "V", "Q", "W", "P", "P", "L", "SHIFT"];
// the fourteen columns of a 39-byte record
export const columns = (rec) => { const buf = Buffer.alloc(14);
  for (let k = 0; k < 39; k++) if (rec[k] & 0x80) { const c = EK[GAME[k]] >> 4, m = EK[GAME[k]] & 15; buf[c] |= m; }
  for (const [a, b] of [[10, 11], [35, 36]]) if ((rec[a] ^ rec[b]) & 0x80) throw new Error(`keys ${a} and ${b} are one Electron key and differ in the record`);
  if (rec[0] & 0x80) throw new Error("COPY (pause) is not allowed in a playthrough: its wait makes reads of its own");
  if ((rec[38] & 0x80) && (rec[10] & 0x80)) throw new Error("SHIFT with 9 is not allowed in a playthrough: f9 with Shift saves and leaves for the Supervisor");
  return buf; };
export const keysetup = () => [];
export const keycmds = (P, GMB, rec) => [`kmat ${columns(rec).toString("hex")}`];
