// mkbuild.mjs OUT [BUILD]: the site's build data from an installed build of the port (default port/build/min/e):
// OUT/build.json (the symbols the page needs, the ipc constants, the machine, every file's md5), the images and the
// disc, and the ROMs.  Run by build.sh.
//   env: ROMS (a directory with os.rom (MOS 1.00), basic.rom, DFS-1770-2.20.rom; default port/build/min/stage/ui/roms),
//        IPC (the build's ipc.6502: default BUILD/ipc.6502 if there, else port/pf/ipc.6502)
import fs from "fs"; import crypto from "crypto"; import path from "path";
const PORT = new URL("../..", import.meta.url).pathname;
const OUT = process.argv[2], B = process.argv[3] || `${PORT}build/min/e`;
const ROMS = process.env.ROMS || `${PORT}build/min/stage/ui/roms`;
const IPC = process.env.IPC || (fs.existsSync(`${B}/ipc.6502`) ? `${B}/ipc.6502` : `${PORT}pf/ipc.6502`);
const md5 = (b) => crypto.createHash("md5").update(b).digest("hex");
fs.mkdirSync(OUT, { recursive: true });
const sym = Object.fromEntries([...fs.readFileSync(`${B}/symbols.txt`, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const ipc = fs.readFileSync(IPC, "utf8"); const eq = (n) => { const m = new RegExp(`^${n}\\s*=\\s*&([0-9A-Fa-f]+)`, "m").exec(ipc); return m ? parseInt(m[1], 16) : undefined; };
const want = ["process_keys", "pk_exit", "kb_fire", "pk_dn8", "min_start", "game_time", "main_loop", "f9_save", "ld_go", "ld_start", "ld_bank",
  "player_object_number", "object_stack_x", "object_stack_x_low", "object_stack_y", "object_stack_y_low", "object_stack_energy", "object_stack_type",
  "pockets_used", "keys_collected", "weapon_energy", "weapon_energy_h"];
const S = {}; for (const n of want) if (sym[n] !== undefined) S[n] = sym[n];
for (const n of ["process_keys", "pk_exit", "kb_fire", "min_start", "game_time"]) if (S[n] === undefined) throw new Error(`symbol ${n} not in ${B}/symbols.txt`);
for (const n of ["KB_BUF", "KB_REQ", "KB_PREV", "KB_SO", "KB_PK", "KB_PKH"]) { const v = eq(n); if (v !== undefined) S[n] = v; }
for (const n of ["KB_BUF", "KB_REQ", "KB_PREV"]) if (S[n] === undefined) throw new Error(`${n} not in ${IPC}`);
const files = {}; const copy = (src, name) => { const b = fs.readFileSync(src); fs.writeFileSync(`${OUT}/${name}`, b); files[name] = { md5: md5(b), bytes: b.length }; };
for (const f of ["GAME.rom", "PF.bin", "SP.bin", "AUX.bin", "LOWIMG", "LOADER.bin"]) if (fs.existsSync(`${B}/${f}`)) copy(`${B}/${f}`, f);
const disc = fs.existsSync(`${B}/exile-min.ssd`); if (disc) copy(`${B}/exile-min.ssd`, "exile-min.ssd");
copy(`${ROMS}/os.rom`, "os.rom"); copy(`${ROMS}/basic.rom`, "basic.rom"); copy(`${ROMS}/DFS-1770-2.20.rom`, "dfs.rom");
if (files["os.rom"].md5 !== "4ff171eca1cc7fd17333fc0b8d1a3e75") console.warn(`mkbuild: os.rom is not the Electron MOS 1.00 (${files["os.rom"].md5})`);
const build = { made: new Date().toISOString(), from: path.resolve(B), symbols: S, files, disc,
  machine: { fs_slot: 7, ram_slots: "0123456", note: "the ElkSD128 layout (docs/minimal-port-plan.md 52.2): the DFS in slot 7, sideways RAM in 0-6, Plus 3 1770 hardware" },
  harness: { banks: files["AUX.bin"] ? [6, 5, 4, 7] : [6, 5, 4], note: "elkrun.mjs / autoplay/emu.mjs: playfield, sprites, game, AUX" },
  // the build as a key log names it: these files' md5s
  pin: Object.fromEntries(["GAME.rom", "PF.bin", "SP.bin", "LOWIMG", "LOADER.bin"].filter((f) => files[f]).map((f) => [f, files[f].md5])) };
fs.writeFileSync(`${OUT}/build.json`, JSON.stringify(build, null, 1));
console.log(`mkbuild: ${Object.keys(files).length} files, ${Object.keys(S).length} symbols -> ${OUT}`);
