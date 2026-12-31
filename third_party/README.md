# third_party: pinned sources of the tools the build and the checks run

Each is a git submodule, fetched shallow by `make` the first time (`git submodule update --init --depth 1 PATH`), and built
into `build/tools/` or `emu/build/`. Nothing here is modified; nothing of them is linked into the game. They keep their own
licences.

| Path | What | Pinned at | Licence | Built by |
|---|---|---|---|---|
| `beebasm/` | BeebAsm, the 6502 assembler for every bank (https://github.com/stardot/beebasm) | ca2cc5f (1.11 and two fixes) | GPL-3.0 | `tools/build-beebasm.sh` |
| `cc65/` | cc65's ca65 and ld65, the playfield engine's assembler and linker (https://github.com/cc65/cc65) | V2.19 (5552824) | zlib | `tools/build-cc65.sh` |
| `CLK/` | Clock Signal by Thomas Harte, the Acorn Electron emulator core of the harness and the web page (fork with the headless Electron: https://github.com/ebenupton/CLK) | 32e9aa9 | MIT | `emu/` (cmake), `web/build-wasm.sh` |

Each pin is the version that produced the published discs and proofs: the build's outputs are byte-identical with it.
