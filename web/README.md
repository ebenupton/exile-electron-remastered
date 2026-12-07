# Exile on the Electron, in a web page (local only)

The Electron port of Exile (`port/build/min/e`), booted from its own disc, on Clock Signal's Electron compiled to
WebAssembly. You can play it, or watch a key log play back and take over at any point by pressing a key.

**Keep it local.** Exile and the Acorn ROMs are third-party copyright. The site serves them to 127.0.0.1 only. Nothing here
is published.

## Build

    cd port/web && ./build.sh

This runs three steps:

1. **The emulator.**
   - It copies Clock Signal from `~/elkgame/emu/clk` to `tools/clk`. That is the copy the port's emulators are built
     from: the `elk-headless` fork, with its working-tree changes, including the Electron sound-period fix (commit 79f5b9fca).
   - It applies `src/clk-patch/patch.py`, which makes two changes:
     - a task queue (`AsyncTaskQueue.hpp`) that runs on the caller's thread, so no threads are needed. Only Emscripten builds
       use it.
     - a fix in `PCMTrack::add_segment`. Two products there (a 32-bit `Time` length times a `size_t`, and a bit index times
       the track width) overflow where `size_t` is 32 bits, as in wasm32. A written sector then lands in the wrong place, and
       the next read fails with "Disc fault 18". The fix does the arithmetic in 64 bits. Native 64-bit builds are unaffected.
   - It compiles `src/elkweb.cpp` and the core with Emscripten (`tools/emsdk`, installed on first use) to
     `site/elkweb.mjs` and `site/elkweb.wasm`, about 230 KB.
   - The build includes only the Electron, its Plus 3 floppy controller, and the parts of the core they use.
2. **The build** (`tools/mkbuild.mjs`).
   - It copies the installed images (`GAME.rom PF.bin SP.bin AUX.bin LOWIMG LOADER.bin`) and the disc `exile-min.ssd`
     into `site/build`.
   - It copies the ROMs from `port/build/min/stage/ui/roms`: MOS 1.00, BASIC II and ACP 1770 DFS 2.20.
   - It writes `site/build/build.json`. This holds the symbols the page uses (`process_keys`, `pk_exit`, `kb_fire`,
     `min_start`, `game_time`, ...) from `symbols.txt`, the `KB_*` constants from `pf/ipc.6502`, every file's md5, and
     the machine layout.
3. **The key log** (`tools/mklog.mjs`). It writes `site/logs/stim-s01-s06.exklog`: the first six segments of the
   Electron stimulus (`min/stim/run.keys.bin`, loops 0-2,578). They cover the switch and the floor doors, the Pericles,
   the grenade, the teleport back, and the bridge roof door blown and dropped through. The log has a checkpoint every
   100 loops; it takes about a minute to build, because the checkpoints are worked out by playing the log in node.

   The regression recording (`build/min/loopkeys.bin`) is not used. `docs/recording-check.md` found that it does not play
   a real game on the port.

Options (environment variables):

| Variable | Effect |
|---|---|
| `BUILD=dir` | Use another installed build. |
| `CLK_SRC=dir` | Use another Clock Signal tree. |
| `SKIP_WASM=1` | Keep the existing `site/elkweb.*`. |
| `SKIP_LOGS=1` | Don't rebuild the key logs. |
| `CHECKS=n` | Space the sample's checkpoints `n` loops apart. |

## Serve

    python3 serve.py        # http://127.0.0.1:8642/

Any static server works if it serves `.mjs` as JavaScript and `.wasm` as `application/wasm`. You can't open the page as a
`file://` URL, because the browser won't fetch the module from there.

## The machine

The page emulates the port's machine, as in `docs/minimal-port-plan.md` 52.2:

- an Electron with MOS 1.00 and BASIC II;
- the Plus 3's 1770 controller, with ACP 1770 DFS 2.20 in slot 7;
- sideways RAM in slots 0-6 only.

That is the ElkSD128 layout, `ELKDISC`/`ELKFS=7`/`ELKRAM=0123456`. The disc's loader finds banks 4 5 6 0.

The ROM is MOS 1.00, not MOS 3.00. Clock Signal's Electron accepts only MOS 1.00 (it asks for `AcornElectronMOS100`), and
MOS 1.00 is what elkx and every test in section 52 run. `electron64.zip`'s `os_300.rom` is not used.

The harness start (below) uses elkx's machine without a disc: sideways RAM in every free slot.

## Controls

The page maps keys by their place on the keyboard, whatever the layout:

| Electron | PC |
|---|---|
| A-Z, 0-9, SPACE, RETURN | the same keys |
| f0-f9: the Electron's 0-9, which is how the port reads them | 0-9, or F1-F9, with F10 for 0 |
| SHIFT+f9 (save the position) | Shift+9 or Shift+F9 |
| cursor keys | arrow keys |
| `:` `;` `-` `,` `.` `/` | `'` `;` `-` `,` `.` `/` |
| DELETE | Backspace or Delete |
| ESCAPE | Esc |
| COPY | Tab or End |
| CTRL | Ctrl |
| FUNC | Caps Lock or Alt |
| BREAK | F12 or Pause. Shift+F12 is SHIFT+BREAK, which boots the disc. |

The game's keys are the original's: Q and W move left and right, P and L up and down. SPACE fires. The comma picks up,
S pockets, G gets from a pocket and M drops. R remembers a place and T teleports to it. `;` is the booster. The cursor
keys look about.

To save a position:

1. In the game, press SHIFT+f9. The game returns to the Supervisor, which shows "Unsaved".
2. Press F5, type a name, then press RETURN.
3. Press RETURN again to take drive 0.

To restore it, press F4 and type the name. F3 shows the catalogue, and F0 runs the game.

The panel's buttons do the following:

| Button | What it does |
|---|---|
| **Boot disc** | Power on with SHIFT held. |
| **BREAK** | Press and release BREAK. |
| **Pause** | Pause the machine. |
| **Turbo** | Run as fast as the browser can. |
| **Sound on** / volume | Switch the sound on or off, and set its level. |
| **Download disc** | Download the disc as it is now. |
| **Reset disc** | Forget the disc saved in this browser. |

## The disc in the browser

Saving writes to the emulated disc (`/disc.ssd` in the module's file system). Clock Signal writes the changed tracks when
the drive's motor stops.

Once a second the page checks whether the disc has changed. If it has, the page stores the disc in IndexedDB (database
`exile-web`, store `discs`, keyed by the build disc's md5). After a reload, the next boot uses the stored disc, so saved
positions survive. A new build, with a new disc md5, starts from its own disc.

## Playback and takeover

To play a log:

1. Choose a log: one of the built-in ones, or your own file through the picker or by dropping it on the page.
2. Choose how it starts: as the log says, from the disc, or from the harness.
3. Press **Play from the start**.

The page restarts the machine and starts the game the way the log asks:

- **boot** (the default). The page presses SHIFT+BREAK, waits for the title, and skips it with SPACE. When the options
  screen has been up for 2 s, it types F0. This runs at turbo speed.
- **ld_go** (the harness's start, from `min/h/elkrun.mjs` without `BOOTDISC`, and `autoplay/emu.mjs`):
  1. Run 2.5 s from power on.
  2. Load the banks (playfield, sprites, game, AUX at 6 5 4 7, or as the log's `banks` say), `LOWIMG` at &1D00, the loader
     and its bank numbers.
  3. Type `CALL &ld_go`.

  There is no disc in this machine, so saving doesn't work after a takeover in this mode.

The page then plays the log exactly as the harness does (`min/h/keys.mjs` keycmds and keysetup):

- **Where the input goes in.** The breakpoint is on `process_keys` in the game's bank. The page finds that bank by
  looking for `GAME.rom`'s bytes in the slots.
- **Counting loops.** It counts the hits from 0 at each game start (each fetch of `min_start`).
- **What it writes.** At hit `first_hit + i`, before the game runs on, it writes record `i` (whole 32-cycle slices, as
  elkx runs):
  - `KB_BUF` (each key's bit 7) and `KB_PREV` (bit 6), by the Electron's matrix columns;
  - `KB_REQ` = 0;
  - `kb_fire` in the game bank (record byte 13);
  - `KB_SO`, `KB_PK` and `KB_PKH`, as the sprite bank's slot would work them out.
- **pk_exit.** While playback runs, `KB_BUF` is cleared at each `pk_exit`.

The run is deterministic, and it matches the native tools. From either start it matches `elkrun.mjs` byte for byte (see
the tests).

The badge at the top right shows who is in control:

| Badge | Meaning |
|---|---|
| **STIMULUS** *n / N* (amber) | The log is playing. |
| **STIMULUS: booting** (blue) | The automatic boot is running. |
| **PLAYER** (green) | The keyboard is in control. |

**Takeover.** Pressing any mapped key during playback, including during the automatic boot, stops playback at once:

- the input armed for the next `process_keys` is cancelled;
- the `pk_exit` patch is turned off;
- the key goes to the machine, so the game carries on from exactly the state the log left it in.

**Take over** does the same without sending a key.

**Resume playback** hands control back to the log at the next loop. It is offered only while nothing has diverged. The
page checks this at every loop after the takeover:

- the input the game saw at `process_keys` must equal what the log would have put there;
- no key may be held there.

This check is conservative: it may refuse a resume that would have been safe, but it never offers one that isn't.

**Checkpoints.** If the log carries checkpoints, the status panel counts how many match the run.

## The key log

A file ending `.exklog` has this layout (all numbers little-endian):

| Offset | Content |
|---|---|
| 0 | `EXKLOG1\n` (8 bytes) |
| 8 | length L of the header (uint32) |
| 12 | the header: L bytes of UTF-8 JSON |
| 12 + L | `loops` records of 39 bytes |

Each record is one game loop. Byte `k` is game key `k`'s history in `keys_to_check`'s order: bit 7 means down at this
loop, bit 6 means down at the loop before. This is the oracle's `keys_pressed`, as in `loopkeys.bin`, `run.keys.bin` and
`min/h/keys.mjs`. The order is COPY, f0-f9 (f9 twice), G, SPACE, I, the four cursor keys, K, O, @, CTRL, TAB, Y, U, T, R,
`.`, M, `,`, S, V, Q, W, P (twice), L, SHIFT.

The header's fields:

| Field | Meaning |
|---|---|
| `format` | `"exile-keylog"` |
| `version` | `1` |
| `record_bytes` | `39` |
| `loops` | the number of records |
| `first_hit` | the `process_keys` hit, counted from 0 at the game's start, that takes record 0. It must be 1 or more. `autoplay/emu.mjs` and `min/stim/ctl.mjs` logs use 1, because their loop 0 is the first hit, with no keys. `elkrun.mjs`'s key files use 6, because the oracle's trace starts 5 loops in. |
| `start` | `"boot"` or `"ld_go"` |
| `banks` | optional, for `ld_go`: the playfield, sprites, game and AUX slots |
| `build` | the md5s of the build the log was made on: `GAME.rom`, `PF.bin`, `SP.bin`, `LOWIMG`, `LOADER.bin` |
| `checks` | optional: `[{loop, logic}]`. `logic` is the CRC-32 (8 hex digits) of the loop's trace record at `process_keys` (zero page &00-&DF, then the state block from `game_time+1`, &379 bytes) with `elkcore.mjs`'s exemptions zeroed: the bank numbers &70-&73, `elkrun.mjs`'s ignored bytes, section 14's real-time bytes, and `game_time`. |
| `source`, `note`, `made` | free text |

If the `build` md5s don't match the site's build, the page warns that the log won't play the same.

A file that is only whole 39-byte records is taken as a bare log, with `first_hit` 1 and start `boot`, and the page warns
that its build is unknown.

### Dropping in the full playthrough

The playthrough from `autoplay/` (`runs/<route>/run.keys.bin`) is made on the pinned build in `autoplay/pin`. It starts
like `emu.mjs`: the harness's `ld_go` start, banks 6 5 4, no AUX, first hit 1.

1. Convert it:

       node tools/mklog.mjs ../../autoplay/runs/ROUTE/run.keys.bin site/logs/playthrough.exklog \
         --start ld_go --banks 6,5,4 --first-hit 1 --pin ../../autoplay/pin/build \
         --source "autoplay ROUTE, run.keys.bin sha1 ..."

2. Add it to `site/logs/index.json` so it is listed, or drop the file on the page.

The page compares the log's md5s with its own build's. To play the log as it was made, build the site from the build it was
pinned to:

- run `BUILD=...` with that build's images and symbols;
- point `IPC` at its `ipc.6502`;
- the pinned build has no disc, so use the `ld_go` start.

When the log's build is the site's, you can add `--checks 500` to give it checkpoints.

## Tests

The tests use Playwright, installed in `tools/pw` (`npm i playwright`, then
`PLAYWRIGHT_BROWSERS_PATH=tools/pw/browsers npx playwright install chromium`):

    python3 serve.py &
    PLAYWRIGHT_BROWSERS_PATH=$PWD/tools/pw/browsers node tests/web.mjs [boot playback takeover save]

| Test | What it checks |
|---|---|
| boot | Boot to the title, the Supervisor and the game. The player's keys move the player. The speed. |
| playback | The sample from a boot: its checkpoints, and the whole trace record at loop 2,500 against `elkrun.mjs`'s `TRACEOUT` (TRACE=...). |
| takeover | The button, resume, and a key. |
| save | SHIFT+f9, F5 and a name. The file is still on the disc after a reload. F3 and F4. |

Screenshots go to `tests/shots/`.

To make the reference trace (`elkrun.mjs` applies records from the game's 6th `process_keys`, the stimulus from its 1st,
and the stimulus's first records are empty, so drop five):

    python3 -c "d=open('port/min/stim/run.keys.bin','rb').read(); open('/path/stim-from5.bin','wb').write(d[5*39:])"
    cd port && KEYS=/path/stim-from5.bin TRACEOUT=/path/elkrun-stim.trace PIC=0 node min/h/elkrun.mjs 2600

Record `j` of that trace is the log's loop `j + 5`.

Tests in node, on the same module:

| Command | What it does |
|---|---|
| `START=boot TRACE=... node tests/probe-stim.mjs N` | The stimulus against its segments' end states and an `elkrun.mjs` trace. |
| `node tests/probe-harness.mjs N` (TRACE=...) | The harness start, with `loopkeys.bin`, against a trace. |
| `node tests/probe-boot.mjs N` | The boot from the disc. |
| `node tests/probe-autoboot.mjs N` | The page's automatic boot. |

## Files

| File | What it is |
|---|---|
| `src/elkweb.cpp` | the C API: machine, run, frame, audio, keys, memory, breakpoint and injection |
| `src/CMakeLists.txt` | the WebAssembly build |
| `src/clk-patch/` | `patch.py`: the task queue without threads, and the 64-bit fix to disc writing |
| `site/elkcore.mjs` | the module wrapper, the key log, the session (starts, playback, takeover, checksums); runs in node as well |
| `site/main.js`, `site/index.html`, `site/style.css`, `site/audio-worklet.js` | the page |
| `tools/mkbuild.mjs`, `tools/mklog.mjs` | the site's build data and key logs |
| `tests/` | the Playwright test, the node probes, the screenshots |

## Limits

- **Sound.** The ULA's square wave comes from Clock Signal's speaker (6 kHz low-pass), with the period fix. It plays
  through an AudioWorklet at about 60 ms latency. The emulator runs on the page's clock, not the sound card's, so the queue
  drops or holds a sample when the two drift. The sound starts only after a click or a key, because browsers require that.
- **Timing.** The page runs 50 fields a second against `requestAnimationFrame`. A display at 60 Hz shows a field twice now
  and then, so smooth scrolling judders slightly. The machine stops when the tab is hidden.
- **State snapshots.** There are none. Clock Signal's Electron has no serialisation, so resume works by staying in step
  with the log, not by rewinding.
- **Browsers.** The page needs WebAssembly, ES modules, AudioWorklet and IndexedDB: current Chrome, Edge, Firefox or Safari.
  It has been tested in Playwright's Chromium.
