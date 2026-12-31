# web: Exile on the Electron in a browser

The page boots a disc on Clock Signal's Acorn Electron compiled to WebAssembly, and runs it at real time (50 fields a second)
with sound.

- **playthrough** (the default, `/`): `site/disc/playback.ssd`, the recorded playthrough (`playback/`: the game's disc with
  a reader that replays the recorded keys). The image boots as the plain disc does: the
  loader, the title screen, then the Supervisor's menu. About ten seconds into the menu, an OS timer types "0" and the game
  starts by itself (about 50 s after the boot). The disc's own reader, held in two sideways RAM banks, then replays the
  recorded keys, and the emulated keyboard stays empty. Press any key in the game and the reader sees it and hands the game
  over within about two game loops. The man stops, and from then on the keyboard drives. A key during the title or the menu
  disarms the playback instead: the menu and the game are the player's, with no playback.
- **play** (`/?play`): `site/disc/exile-electron.ssd`, fin40's ordinary disc (md5 7b4a5334986f439746ac105831c03f24).

A bar above the picture shows **playthrough** or **you have control**, with the reason. The states come from:

- the title and the menu: the disc's hook page in main memory. `&0A01` (hk_arm) is 1 while the playback is armed, and `&0A00` is
  &A5 once the timer has fired and the game starts with playback. If arming was seen and then cleared before &A5, a key
  disarmed the playback: "you have control, no playback". Both flags are latched once seen, because the game may reuse the page.
- in the game: the reader's state bytes. The first playback bank is the slot the trampoline at lw_kbd (&040C) pages
  (`LDA #bank` at &040C, so its number is at &040D). It is latched once seen, because after the take-over the scan's own bytes
  are back there, and they also begin LDA #8 : STA &FE05. Byte 0 of that bank is the second bank's number. `mode` (byte 4)
  and the cause (byte 9: 1 a key, 2 a failed check, 3 the end of the recording) are read from both banks, and the larger mode
  wins.

Keys pressed while the disc is still loading, before the playback is armed, are not passed on. Every key stays down for at least
four fields, so a very quick tap (down and up within one browser frame) still reaches the machine.

Sound starts at the first click or key press, because browsers allow audio only after a gesture. A click does not take over.

The server listens on 127.0.0.1 only. Exile and the ROMs keep their owners' copyright (`../NOTICE.md`).

## Serve

    make web                        # puts the two discs built from source into site/disc/
    python3 web/serve.py            # http://127.0.0.1:8651/   (http://127.0.0.1:8651/?play for the plain disc)

## The site (`site/`)

| File | What |
|---|---|
| `index.html` | the page: the bar and the canvas |
| `main.js` | boot, the 50 Hz loop, picture, keyboard, sound, the indicator |
| `elkplayer.mjs` | the emulator's C API wrapped, the disc boot, the reader's state (also used by the node tools and `../video`) |
| `audio-worklet.js` | the sound queue (an AudioWorklet; `main.js` falls back to a ScriptProcessor) |
| `elkweb.mjs`, `elkweb.wasm` | the emulator (`build-wasm.sh`); `elkweb-source.txt` names the core's commit |
| `roms/os.rom`, `basic.rom`, `dfs.rom` | MOS 1.00, BASIC II, ACP 1770 DFS 2.20 (the same files as the playthrough's emulator used; `emu/` copies them into `emu/build/roms` at build time) |
| `disc/playback.ssd`, `disc/exile-electron.ssd` | the playback image and the game's disc, put there by `make web` (not in git) |

The machine matches the ElkSD128's layout: the Plus 3's 1770 controller, the DFS in slot 7, and sideways RAM in slots 0-6.
The playback image needs six banks. Its boot finds 4 5 6 0 1 2: playfield, sprites, game, AUX, then the two playback banks.

## The emulator

    web/build-wasm.sh

This compiles `src/elkweb.cpp` and Clock Signal from the submodule `third_party/CLK` (commit 32e9aa9f9, the core
`emu/build/elkx`, the harness emulator, is built from; fetched shallow if it is empty). Built so, `site/elkweb.wasm` and
`site/elkweb.mjs` are byte-identical to the committed ones. It applies `src/clk-patch` (a task queue
without threads, and a 32-bit overflow fix in disc writing), and uses the emsdk in port/web/tools/emsdk read only. The
compiler's cache is copied once to `.build/emcache`, so everything written stays in `web/.build`.

## Checks

    nice -n 10 node web/tools/fidelity.mjs site/disc/playback.ssd 113300 REC [--prompt]   # fields a loop and whole-state hash against a record; --prompt boots as the video does
    nice -n 10 node web/tools/audiotest.mjs site/disc/playback.ssd 6000    # the sound path, in node
    node web/tests/pwtest.mjs http://127.0.0.1:8651/ DIR    # the page in headless Chromium (needs Playwright: npm install playwright)
