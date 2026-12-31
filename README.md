# Exile for the Acorn Electron, remastered

Exile, Superior Software's 1988 game for the BBC Micro, running on an Acorn Electron with 64K of sideways RAM. It is the
original game's logic, byte for byte where it matters, with a hardware-scrolled playfield and sprites drawn in the
display's interrupt, so the picture is smooth and does not flicker.

<p align="center">
  <img src="docs/img/flooded.png" width="640" height="512" alt="The man at the surface of a flooded cavern, the water line across the window">
  <br><em>A flooded cavern, 97 minutes into the playthrough (loop 106,220): the cyan line is the water's surface.</em>
</p>
<p align="center">
  <img src="docs/img/play.gif" width="640" height="512" alt="Four seconds of play near the start of the game">
  <br><em>Four seconds of play, two minutes in (from loop 2,400).</em>
</p>

Both pictures are the Electron's whole screen from the playthrough, each screen line drawn twice; the game's window is the
middle 128 lines.

## The discs

| Disc | What it does |
|---|---|
| [`exile-electron.ssd`](exile-electron.ssd) | The game. It shows the loading screen, then the Supervisor's menu. Press 0 to play. |
| [`exile-electron-demo.ssd`](exile-electron-demo.ssd) | The whole game played by itself, from the loading screen to the end, from a recorded playthrough. Press any key at any time to take over from where it is. |

Both discs need an Electron with sideways RAM. The game needs four 16K banks (an ElkSD128, for example). The
playthrough disc needs six: the game's four, plus two for the recorded keys. Boot either disc with SHIFT+BREAK.

The keys are the original's:

| Key | Action |
|---|---|
| Q, W | left, right |
| P, L | up, down |
| SPACE | fire |
| `,` | pick up |
| S | pocket |
| G | get from a pocket |
| M | drop |
| R | remember a place |
| T | teleport to it |
| `;` | booster |
| cursor keys | look about |
| SHIFT+f9 | save the position, back in the Supervisor |

## The playthrough

`exile-electron-demo.ssd` replays a complete game: 113,218 game loops, about 104 minutes. It runs from the start to the
destinator delivered to the ship. The video of it, from the Electron's power-on prompt to the end, is at https://www.youtube.com/watch?v=CDEPNu23qcE.

The keys were recorded on the playable build through the keyboard's matrix. The playthrough disc gives them back through
a stand-in for the keyboard read that takes exactly the same time on every path. On an emulator, the disc booted from cold
plays the recorded game identically at every one of the 113,218 loops: the same fields, the same state. Every 256 hold
reads, it checks a field count and the game's random seed against the recording. If they ever differ, or at the end, it
hands over to the keyboard. See [`demo/README.md`](demo/README.md) and [`docs/playback-plan.md`](docs/playback-plan.md).

The key log and its record are in [`playthrough/`](playthrough/), with the provenance of every step.

### What you will see

- The disc boots as the playable one does: the loading screen, then the Supervisor's menu. After about ten seconds on the
  menu the game starts by itself. A key pressed on the loading screen or the menu means no playback: the menu and the game
  are yours.
- The key that takes over is not swallowed. If it is still held about two game loops (0.1-0.2 s) after the press, the game
  acts on it like any held key, so a normal press of a movement key or fire is your first action. A very short tap may only
  hand over.
- In three stretches the man is off the screen while he moves, because the view keys hold the view elsewhere. See the known
  limits below.
- At the end the man stands in the Perseus and the ship moves. Then the keyboard has the game.

## In a browser

[`web/`](web/) runs the playthrough disc in the browser on Clock Signal's Electron, compiled to WebAssembly. Any key takes
over. See `web/README.md`.

## How it is made

- **The game** is the original source plus a numbered series of patches. The source is `game/orig.6502`, Tom Seddon's
  disassembly, untouched. The patches are in `game/patches/` and listed in `docs/patches.md`. The result is
  `game/exile.6502`.
- **The engine** is elkgame: a scrolling tiled playfield, sprite slots in the display's interrupt, and exact cycle
  budgets. It is in `tile/ek/`, `tile/`, `spr/` and `hot/`.
  - `docs/engine-api.md` is its interface.
  - `docs/memory-map.md` shows what is in each bank.
  - `docs/engine-patches.md` lists every change.
- **The banks.** The game runs in four 16K sideways RAM banks by role: the game, the tiles, the sprites and the hot
  blitter. Main memory, at 1 MHz, keeps the cold code.
- **The checks.** `gate/` holds every gate the builds pass: state against the BBC Micro original, flicker, timing, the
  memory audit and others. `docs/history/REPORT.md` has the measurements and `docs/history/NOTES.md` is the working log.
- `docs/tree.md` is the guide to the tree (formerly this README).

Building needs make and a C++ compiler (for the assembler), python3 with numpy, and node. The assembler, BeebAsm, is a
submodule; fetch it shallow, then build:

    git submodule update --init --depth 1 third_party/beebasm
    ./build.sh

The build makes `build/tools/beebasm` from the submodule with BeebAsm's own makefile (`tools/build-beebasm.sh`, a few
seconds, once) and every script runs it through `tools/beebasm-path.sh`. `BEEBASM=path` chooses another assembler;
with no submodule checked out, `beebasm` on PATH is used.

The tests and proofs run on elkx, Clock Signal's Electron driven over stdin, built from source in `emu/` (cmake, a C++20
compiler and zlib; about a minute). Its core is the submodule `third_party/CLK`:

    git submodule update --init --depth 1 third_party/CLK
    sh emu/build.sh                  # or: make emu

That writes `emu/build/elkx`, `emu/build/elkx-tn` (the timing-neutral emulator) and `emu/build/roms`; `emu/README.md`
has the details. The gates also need instruments that are not in this repository: the reference traces and the
previous build's emulators.

## Known limits

- Only the two current discs are in the tree. Earlier builds, trial discs and debug discs are in the history; all of them
  have faults that the current build cures, so use the current discs.

- The playthrough has three blind stretches, where the man moves while the view keys hold the view away from him. They are
  at about 15:43-15:52, 36:48-37:06 and 58:00-58:29 of game time (loops 16,851, 41,011 and 63,474, for 185, 348 and 576
  loops). The disc and the video show them as they are.
- The window scrolls at most two pixels a field across. In the fastest flights the man can reach the edge of the picture
  before the window catches up.
- The view keys look two squares left and one right, as the port's Model B rule has it (the original allows two each way).
- The playthrough disc has been proven on an emulator only. The real ULA's timing is assumed to be the emulator's, as the
  engine itself assumes. If a check ever trips, the disc hands the game to the keyboard and the man stops.

## Licence

The port's own work is under the BSD 2-Clause licence ([`LICENSE`](LICENSE)). That does not cover Exile itself (the
original game's code, data, map, sprites, loading screen and font, by Peter Irvin and Jeremy Smith, published by Superior
Software), which is included with consent and remains its owners' copyright, nor the disassembly, the third-party
software in `third_party/` (under its own licences) or the ROMs. [`NOTICE.md`](NOTICE.md) lists every path in each class.

## Credits

- **Exile** (1988) by Peter Irvin and Jeremy Smith, published by Superior Software. The game's code, data, map, sprites,
  loading screen, Supervisor and font are theirs. This repository contains them, in the disassembly and in the disc images.
- **The disassembly** (`game/orig.6502`) is by Tom Seddon.
- **Clock Signal** (Thomas Harte) is the Electron emulator behind the tests and the web page, under the MIT licence:
  the submodule `third_party/CLK` is the fork https://github.com/ebenupton/CLK (branch elk-headless) at commit 32e9aa9.
- **BeebAsm** is the assembler, built from its source: the submodule `third_party/beebasm` is
  https://github.com/stardot/beebasm at commit ca2cc5f (version 1.11 and two later fixes). BeebAsm is free software under
  the GNU General Public License v3.
- The Acorn MOS, BASIC and the ACP 1770 DFS ROMs are Acorn's and ACP's. They are used by the web page and, copied at build time, by the harness emulator.
- The Electron port, the engine and the playthrough: Eben Upton, with Claude.
