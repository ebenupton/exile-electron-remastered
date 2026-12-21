// s40_probe.mjs: read-only probes from the end of s39: P for 15 loops (is the ship blocked above the Pericles?), and the view's objects.
import { loadTo, segEnd, opx, show } from "./lib.mjs";
const g = await loadTo(segEnd("s39_surface"));
const f = await g.fork(); for (let i = 0; i < 15; i++) { await f.step(["P"]); if (i % 3 === 2) console.log("P", i + 1, show(f.s)); } await f.close();
const f2 = await g.fork(); for (let i = 0; i < 15; i++) { await f2.step(["P", "W"]); } console.log("P+W 15", show(f2.s)); await f2.close();
const f3 = await g.fork(); for (let i = 0; i < 15; i++) { await f3.step(["L"]); } console.log("L 15", show(f3.s)); await f3.close();
g.kill(); process.exit(0);
