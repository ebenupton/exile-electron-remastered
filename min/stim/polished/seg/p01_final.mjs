// s01 polished (thrust 0, 183 loops): replays the random-search candidate 69 (seed 5, rand.log), then writes run.keys.bin
import { Game } from "../../ctl.mjs"; import { isThrust, writeRun } from "../lib.mjs"; import fs from "fs";
const S = "/private/tmp/claude-501/-Users-ebenupton-exile/dc74e6d0-fe3f-4ad0-a4fc-a18ef6575404/scratchpad";
const line = fs.readFileSync(`${S}/rand.log`, "utf8").split("\n").find((l) => l.startsWith("cand 69 "));
const seq = line.split(" ").slice(6).join(" ").trim();
const g = await Game.create(); g.th = 0;
const sw = (s) => s.slots.find(o => o.type === 66);
for (const c of seq) { const names = c === "W" ? ["W"] : c === "Q" ? ["Q"] : []; const pyb = g.s.py; await g.step(names); g.th += isThrust(names, pyb, g.s) ? 1 : 0; }
console.log("loops", g.loops, "thrust", g.th, "end px", g.s.px, "py", g.s.py, "vx", g.s.vx, "vy", g.s.vy, "en", g.s.energy, "touched", (sw(g.s).flags & 0x80) !== 0, "pocket", g.s.pockets_used);
if (g.s.py >= 2000 && (sw(g.s).flags & 0x80)) writeRun(g, 0); else console.log("NOT at goal");
g.kill(); process.exit(0);
