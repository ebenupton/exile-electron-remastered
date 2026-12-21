import fs from "fs";
const ROOT = "/Users/ebenupton/exile/port4";
export function esvars() { const eng = Object.fromEntries(fs.readFileSync(`${ROOT}/build/engine.6502`, "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
  const V = {}; for (const l of fs.readFileSync(`${ROOT}/src/engs.6502`, "utf8").split("\n")) { const m = /^(\w+)\s+= ES_V([01]) \+ (\d+)/.exec(l); if (m) V[m[1]] = eng.ENG_HBUF + 160 + 256 * +m[2] + +m[3]; } return V; }
