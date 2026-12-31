# Notice: what is whose

The BSD 2-Clause licence in [`LICENSE`](LICENSE) covers **the port's own work** and nothing else. Everything listed under
the other headings below keeps its owners' copyright and terms; the BSD licence does not and cannot relicense it.

## The port's own work (BSD 2-Clause, Copyright (c) 2026 Eben Upton)

The Electron engine and banks, the changes the patch series makes to the game, the tools, the build, the gates and checks,
the playthrough's tooling and key log, the web page's own code, the video tools and the documentation. In paths:

- `tile/` (the playfield engine, elkgame, in `tile/ek/`, and its bank) except the generated and derived data named below,
  `spr/`, `hot/` (except `hot/sprites/` data derived from the original, below), `main/` except the files named below,
  `common/`
- the patch series in `game/patches/` **as changes** (each diff's added lines; its context lines are the original's), and
  `game/streams.py`, `game/gfx.6502`, `game/part.6502`, `game/sndg.6502`
- `demo/`, `emu/` (the harness program and its build; not the core in `third_party/CLK`), `check/`, `gate/` except
  `gate/oracle/exile.6502`, `bench/`, `tools/`, `video/`, `web/` except the emulator build and the ROMs and discs named
  below
- `playthrough/` (the recorded key log, its record and its provenance)
- `docs/`, `README.md`, this file, `Makefile`, `build.sh`

## Exile itself (Peter Irvin and Jeremy Smith; Superior Software, 1988)

The game's code, data, map, sprites, loading screen, Supervisor and font. They are included with the consent of the
person publishing this repository, and remain their owners' copyright. This covers the disassembly and every file derived
from it, and every disc and bank image (they contain the game):

- `game/orig.6502` (the disassembly), `game/exile.6502` (the original plus the patches), `game/series0/`,
  `gate/oracle/exile.6502`, `tile/mapsrc/exile.6502` and `tile/mapsrc/exilemc_data.dat`
- data taken from the original: `tile/data/` (the map's squares and tiles and the palette tables), `main/init.bin` (the
  game's first state), `main/ui/title.bin`, `main/ui/bar.rle`, `main/ui/font.bin`, `main/ui/font-c1.bin` (the loading
  screen, the Supervisor's title bar and font), `main/sv/gen_*.6502` (the original Supervisor's code)
- every disc and bank image: `exile-electron.ssd`, `exile-electron-demo.ssd`, `web/site/disc/`, and any image the build
  writes into `build/`
- the pictures in `docs/img/` and the playthrough video (screens of the game)

## Tom Seddon's disassembly

`game/orig.6502` is Tom Seddon's disassembly of Exile, used untouched as the base of the patch series. The copy held here
states no licence of its own; for its terms, see Tom Seddon's own repository of it.

## Third-party software, under its own licence

- **Clock Signal** by Thomas Harte (MIT licence): the git submodule `third_party/CLK` (a fork,
  https://github.com/ebenupton/CLK, pinned), and the WebAssembly built from it, `web/site/elkweb.wasm` and
  `web/site/elkweb.mjs`.
- **BeebAsm** (GNU General Public License v3): the git submodule `third_party/beebasm`
  (https://github.com/stardot/beebasm, pinned). It is only built and run; nothing of it is linked into the port.
- **cc65** (ca65 and ld65; the zlib licence): the git submodule `third_party/cc65` (https://github.com/cc65/cc65, pinned
  at V2.19). Only built and run.

## ROMs

`web/site/roms/os.rom` (the Electron's MOS 1.00) and `web/site/roms/basic.rom` (BASIC II) are Acorn's;
`web/site/roms/dfs.rom` (the 1770 DFS 2.20) is ACP's (Advanced Computer Products). They are used by the web page and,
copied at build time, by the harness emulator.
