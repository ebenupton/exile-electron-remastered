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

## The disc

[`exile-electron.ssd`](exile-electron.ssd) is the game. It shows the loading screen, then the Supervisor's menu; press 0 to
play. It needs an Electron with four 16K banks of sideways RAM (an ElkSD128, for example). Boot it with SHIFT+BREAK.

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

A complete game, from the first loop to the destinator delivered to the ship, was recorded on the playable build: 113,218
game loops, about 104 minutes of play. Watch it in the video, from the Electron's power-on prompt to the end:
https://www.youtube.com/watch?v=CDEPNu23qcE. In three stretches the man moves off the screen, because the view keys hold the
view elsewhere (see the known limits below). The key log and its record are in [`playthrough/`](playthrough/), with the
provenance of every step.

## In a browser

[`web/`](web/) runs the game in the browser on Clock Signal's Electron, compiled to WebAssembly. By default it plays the
recorded playthrough from boot; press any key at any time and you have the game from where it is. See
[`web/README.md`](web/README.md).

## Build and check

    git clone https://github.com/ebenupton/exile-electron-remastered && cd exile-electron-remastered
    make            # build/exile-electron.ssd, byte for byte the committed exile-electron.ssd
    make check      # the quick checks (a few minutes): a PASS/FAIL table
    make check-full # every check (hours)

`make` fetches the pinned tools the first time (shallow git submodules in [`third_party/`](third_party/README.md):
BeebAsm, cc65, Clock Signal) and builds them. It needs git, make, a C and C++ compiler, cmake and zlib (for the
emulator), python3 (3.9 or later; the checks also need numpy, py65 and Pillow) and node (18 or later); it runs on macOS (arm64) and Linux (CI runs `make check` on
every push). Other targets: `make emu` (the harness emulator, [`emu/`](emu/README.md)), `make web` (the browser
player's site, [`web/`](web/README.md)), `make explainer` (the memory map page). [`check/`](check/README.md) lists every
check and what it proves.

## How it is made

- **The game** is the original source plus a numbered series of patches. The source is `game/orig.6502`, Tom Seddon's
  disassembly, untouched; the patches are in `game/patches/` and listed in [`docs/patches.md`](docs/patches.md); the
  result is `game/exile.6502`, which the build assembles.
- **The engine** is elkgame (a scrolling tiled playfield, in `tile/ek/`) and the banks built on it: the playfield
  (`tile/`), the sprites and their render queue in the display's interrupt (`hot/`), and the support bank (`spr/`), with
  exact cycle budgets. [`docs/engine-api.md`](docs/engine-api.md) is its interface and
  [`docs/engine-patches.md`](docs/engine-patches.md) lists every change.
- **The banks.** The game runs in four 16K sideways RAM banks by role: the game, the playfield, the sprites and the
  support bank; main memory, at 1 MHz, keeps the cold code. [The memory map](docs/explainer-memory/index.html) draws
  every byte; [`docs/memory-map.md`](docs/memory-map.md) describes it.
- **The checks** in `check/` and `gate/`: the state against the BBC Micro original, flicker, timing, the memory audit
  and others. [`docs/`](docs/README.md) is the documentation's index; [`docs/history/`](docs/history/) keeps the working
  log, the measurements of each build and the design history.

## Known limits

- Only the current disc is in the tree. Earlier builds, trial discs and debug discs are in the history; all of them have
  faults that the current build cures, so use the current disc.
- The playthrough has three blind stretches, where the man moves while the view keys hold the view away from him. They are
  at about 15:43-15:52, 36:48-37:06 and 58:00-58:29 of game time (loops 16,851, 41,011 and 63,474, for 185, 348 and 576
  loops). The video and the browser player show them as they are.
- The window scrolls at most two pixels a field across. In the fastest flights the man can reach the edge of the picture
  before the window catches up.
- The view keys look two squares left and one right, as the port's Model B rule has it (the original allows two each way).
- The recorded playthrough replays exactly in emulation only (the video and the browser player); on a real Electron the
  replay parts from the recording, so it is not offered as a disc.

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
- **cc65** (its ca65 and ld65) assembles the playfield engine, built from its source: the submodule `third_party/cc65`
  is https://github.com/cc65/cc65 at V2.19, under the zlib licence.
- The Acorn MOS, BASIC and the ACP 1770 DFS ROMs are Acorn's and ACP's. They are used by the web page and, copied at
  build time, by the harness emulator.
- The Electron port, the engine and the playthrough: Eben Upton, with Claude.
