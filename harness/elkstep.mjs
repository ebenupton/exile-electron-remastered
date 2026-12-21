// elkstep.mjs NAME[:SLOT] ...: boot the Electron build and report reaching each label in turn
import { ELK, HBANK, CBANK, EBANK } from "./elk.mjs";
const e = await ELK.create(); const P = e.P; const h = (n) => n.toString(16);
const ENG = Object.fromEntries((await import("fs")).readFileSync("/Users/ebenupton/exile/port4/build/engine.6502", "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
for (const a of process.argv.slice(2)) {
  const [n, s] = a.split(":"); const pc = P[n] ?? ENG[n] ?? parseInt(n, 16);
  const r = await e.cmd(`bp ${h(pc)} ${s ?? 99}`) && await e.cmd("run 300"); const g = await e.regs();
  console.log(`${n} (&${h(pc)}): ${r}  pc ${h(g.pc)} a ${g.a} x ${g.x} y ${g.y} s ${g.s} p ${g.p} slot ${g.slot} field ${g.fields}`);
  if (r !== "@hit 0" && !r.startsWith("@hit")) break;
}
e.close(); process.exit(0);
