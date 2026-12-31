// menutime.mjs SSD SETUP_PC: when the demo disc's timer is set (SETUP_PC, hex: DEMO's last stage), its menu is first up
// (sv_m2, the Supervisor's key wait: &1DC7) and the game starts (process_keys, &8784 in the game bank's slot 6), in emulated
// seconds from SHIFT+BREAK: to choose TCS
import { spawn } from "child_process"; import readline from "readline";
const EMU = new URL("../../emu/build/", import.meta.url).pathname; const [SSD, SETUP] = process.argv.slice(2);   // (the harness emulator, emu/: ELKX, ELKROMS another)
const ep = spawn(process.env.ELKX || `${EMU}elkx`, [process.env.ELKROMS || `${EMU}roms`], { stdio: ["pipe", "pipe", "inherit"], env: { ...process.env, ELKDISC: SSD, ELKRAM: "0123456", ELKFS: "7" } });
const w = []; readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (l.startsWith("@")) w.shift()(l); });
const cmd = (c) => { ep.stdin.write(c + "\n"); return new Promise((r) => w.push(r)); };
const T = async () => +(await cmd("now")).split(" ")[1] / 16e6;
await cmd("shiftbreak"); const t0 = await T(); const out = {};
for (const [pc, slot, what] of [[SETUP, 99, "setup"], ["1dc7", 99, "menu"], ["8784", 6, "game"]]) {
  await cmd(`bp ${pc} ${slot}`); let ok = false;
  for (let i = 0; i < 400 && !ok; i++) { const r = await cmd("run 25"); if (r.startsWith("@hit")) ok = true; }
  out[what] = ok ? +((await T()) - t0).toFixed(3) : null;
}
console.log(JSON.stringify(out), "menu shown for", out.game && out.menu ? (out.game - out.menu).toFixed(2) : "?", "s before the game's first loop");
ep.kill(); process.exit(0);
