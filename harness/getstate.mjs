// getstate.mjs OUT: boot the BBC port (beebjit) to intro1 and save the state the supervisor
// (ExileSR) left, which intro1 decrypts: &07F8-&0B75 (S.INIT's copy, 894 bytes).  The
// Electron build carries this file (it has no supervisor) and runs intro1 on it.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile";
const P = JSON.parse(fs.readFileSync(`${ROOT}/port/build/symbols.txt`, "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const cmd = `${ROOT}/port/beebjit/beebjit -0 ${ROOT}/port/build/exile-port.ssd -swram 6 -swram 7 -rom d ${ROOT}/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r <&0 2>/dev/null & while :; do sleep 100000; done`;
fs.mkdirSync(`${ROOT}/port/build/bjd`, { recursive: true });
const p = spawn("/bin/sh", ["-c", cmd], { cwd: `${ROOT}/port/build/bjd`, stdio: ["pipe", "pipe", "ignore"], detached: true });
const done = (code) => { try { process.kill(-p.pid, "SIGKILL"); } catch (e) { } process.exit(code); };
// and, with a second file name, the state decrypted (at teleport_fallback_wrong, intro1's end of
// decryption): emulators differ in the NMOS 6502's decimal mode on invalid BCD, which the
// decryption's running key meets, so the Electron's harness gives it the oracle's result
const outs = process.argv.slice(2);
readline.createInterface({ input: p.stdout }).on("line", (l) => {
  const m = /@m ([0-9a-f]*)$/.exec(l); if (!m) return;
  const f = outs.shift(); fs.writeFileSync(f, Buffer.from(m[1], "hex")); console.log(`state: ${m[1].length / 2} bytes -> ${f}`); if (!outs.length) done(0);
});
const boot = fs.readFileSync(`${ROOT}/bj/boot2.txt`, "utf8").trim().split("\n").filter((l) => !l.startsWith("xgo"));
p.stdin.write([...boot, `xgo ${P.intro1.toString(16)}`, `xm 7f8 37e`, ...(outs.length > 1 ? [`xgo ${P.teleport_fallback_wrong.toString(16)}`, `xm 7f8 37e`] : [])].join("\n") + "\n");
setTimeout(() => { console.log("timed out"); done(1); }, 120000);
