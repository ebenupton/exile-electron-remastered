# emu: the harness emulator, elkx

elkx is an Acorn Electron, driven over stdin one command a line, that every test and proof of the port
runs on: the gate, the benches, the playthrough's recording and its playback, the web player's checks.
It is Clock Signal's Electron with a small C++ driver (`elkx.cpp`); the commands are listed at the top
of that file.

## Credit and licence

The emulation is [Clock Signal](https://github.com/TomHarte/CLK) by Thomas Harte, under the MIT licence
(`third_party/CLK/LICENCE`). The submodule `third_party/CLK` is the fork
[ebenupton/CLK](https://github.com/ebenupton/CLK), branch `elk-headless`, pinned at
`32e9aa9f9977270d5b52f6e13630f30dfde38395`: stock Clock Signal with a headless build, hooks to reach
the machine's state, and the ULA fixes the port depends on. Every proof of the port was made on exactly
this core.

## Building

Needs cmake (3.19 or later), a C++20 compiler, zlib and Python 3.

    git submodule update --init --depth 1 third_party/CLK
    cmake -S emu -B emu/build -DCMAKE_BUILD_TYPE=Release
    cmake --build emu/build -j

or `sh emu/build.sh`, which does all three. About a minute on an Apple M-series machine.

The build writes:

| file | what |
| --- | --- |
| `emu/build/elkx` | the harness emulator |
| `emu/build/elkx-tn` | the timing-neutral emulator (`tn.py`: the foreground takes no time; `gate/h/mkelkx-tn.sh` explains it) |
| `emu/build/libclkcore.a` | Clock Signal's core, for the private instrumented variants some gate and bench scripts build (`env.sh`) |
| `emu/build/roms` | the ROM directory elkx takes as its argument: `web/site/roms` under the names Clock Signal looks for (`os.rom`: MOS 1.00, `basic.rom`: BASIC II, `DFS-1770-2.20.rom`: the ACP 1770 DFS) |

Run it as `emu/build/elkx emu/build/roms`; set `ELKDISC=disc.ssd` for a machine with the Plus 3 and
the DFS (slot `ELKFS`, default 7; sideways RAM in the slots `ELKRAM`, default `0123456`).

## Files

- `elkx.cpp`: the driver, the one source of the emulator. It is the playthrough's emulator: the gate's
  emulator, plus the commands `gate/h/mkelkx.sh` used to patch in, plus the playthrough tools' commands
  (fork, exit, kmat, tlog, cnt, cntget, now) and the disc machine. Built on macOS arm64 it is byte-identical
  to the binary that made the recording.
- `machine.hpp`: Clock Signal's Electron compiled into the driver, so the driver can reach its state.
- `tn.py`: writes elkx-tn's sources (a patched copy of the Electron, and the driver with the `tn`,
  `tnz` and `tnlog` commands) into the build directory.
- `env.sh`: paths and flags for scripts that compile their own variants against `libclkcore.a`.
- `CMakeLists.txt`, `build.sh`: the build.
- `js/`: the playthrough's JavaScript harness (from autoplay/): `emu.mjs` (the game booted on elkx from the game's build,
  `build/min/e`, made by `./build.sh`; one loop a step, keys through the keyboard's matrix, `fork`), `keys.mjs` (the
  matrix injection) and `record5.mjs` (`node emu/js/record5.mjs KEYS OUT [N]`: ten bytes a loop, as
  `playthrough/run.loops.bin` has them). `web/playback/play.mjs` and `web/playback/bootplay.mjs` use them. ELKX, ELKROMS and
  EXILE_BUILD choose another emulator, ROM directory and build.

## Variants

The gates ran on emulators of their own: the harness's driver as it was when each gate was written, or with
instruments added. `emu/variants/build.sh NAME...` builds each from the source the gates ran (copied here, or made
by a patch whose output was checked byte for byte against the install's source), against `emu/build/libclkcore.a`:

| name | binary | what |
| --- | --- | --- |
| tn43 | `emu/build/elkx-tn43` | the timing-neutral emulator the gates and benches ran (`bench/env.sh` ELKX_TN): `variants/tn43-elkx.cpp` on `tn.py`'s Electron in its `inirq` form |
| o4 | `emu/build/elkx-o4` | the benches' real-time emulator, with the loggers `blog` and `blogend` (ELKX_RT): `variants/o4-elkx.cpp` |
| fs, tnfs | `emu/build/elkx-fs`, `elkx-tnfs` | the UI tests' disc machine (gate/ui), and its timing-neutral form (gate/proofs.sh) |
| sd | `emu/build/elkx-sd` | the ElkSD128's own paging latch (`ELKSD128=1`): the Electron with `variants/sd-electron.patch`, driver o4's |
| snd | `emu/build/elkx-snd` | the sound effects' capture (gate/snd) |
| w10, y | `build/stage/an-worst/emu/elkx-w10*`, `build/stage/jank/elkx-y` | bus counters (bench/worst10/mkemu.sh); y adds the loggers' Y item (gate/enter.sh) |
| (glitch) | `build/stage/glitch/elkx-g`, `elkx-s` | gate/glitch/mk.sh: sd's Electron and tnfs's driver with the display's registers logged and faults injected (gate/glitch/start.sh) |
| taint, outs, et | `build/stage/taint/elkx-taint`, `build/stage/outs/elkx-outs`, `build/min/edgetest/elkx-et` | gate/taint/mktaint.sh, gate/outs/mkouts.sh, gate/edgetest/mkelkx-et.sh |

The sources these were copied from were written for a core that still had a switch for the ULA's lead-in phase
(`realula`); this core has the real phase only, and the build takes the switch's two lines out, as
gate/taint/mktaint.sh always did.

## Platforms

Tested on macOS arm64. On Apple platforms Clock Signal's FIR filter uses Accelerate, which
CMakeLists.txt links there only. Elsewhere (Linux x86_64 and arm64) the same build should work with
the filter's portable code. That path is untested here; it is the one the WebAssembly build
(`web/build-wasm.sh`) uses.
