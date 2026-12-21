// tsum.mjs: stdin = a checker's output: its "timing:" line summed up: lock range, and each (palette, exit) position's count
import fs from "fs";
for (const l of fs.readFileSync(0, "utf8").split("\n")) { if (!l.startsWith("timing:")) { if (l.trim()) console.log(l.slice(0, 400)); continue; }
  const pe = new Map(); let lmin = 1e9, lmax = -1, nolock = 0, late = 0, n = 0;
  for (const m of l.matchAll(/\[lock (-?\d+)\/(-?\d+) pal (-?\d+)\/(-?\d+) exit (-?\d+)\/(-?\d+)\]x(\d+)/g)) { const c = +m[7]; n += c; if (+m[1] === 1) late += c; if (+m[1] !== 0 && +m[1] !== 1) nolock += c; else if (+m[1] === 0) { lmin = Math.min(lmin, +m[2]); lmax = Math.max(lmax, +m[2]); }
    const k = (+m[1] !== 0 && +m[1] !== 1) ? "unlocked" : `pal ${m[3]}/${m[4]} exit ${m[5]}/${m[6]}`; pe.set(k, (pe.get(k) || 0) + c); }
  console.log(`timing: ${n} fields; lock ${lmin}-${lmax}; locked a line late (the handler ran into the next interrupt) ${late}; not locked ${nolock}; ` + [...pe].sort((a, b) => b[1] - a[1]).map(([k, c]) => `${k} x${c}`).join("; ")); }
