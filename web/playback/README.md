# web/playback: the browser player's playback image

The browser player (`web/`) replays the recorded playthrough by booting a disc image in its emulator: the game's disc with a
reader added that feeds the recorded keys to the game. This directory builds that image (`make web-disc` ->
`build/web/playback.ssd`; `make web` copies it into the site). It is an input of the web player, not a disc for a real
machine: on a real Electron the replay parts from the recording. The design and its proofs in emulation are in
[`docs/playback-plan.md`](../../docs/playback-plan.md).

    sh web/playback/mkimage.sh [OUT]          the image from the committed inputs, no emulator (what make web-disc runs)
    sh web/playback/learn.sh KEYLOG OUT [WORK] the same from a key log, learning the divergence checks' values with the
                                               emulator (they are committed as checks.json)

**How it starts.** The image boots as the game's disc does: the loading screen, then the Supervisor's menu. After about ten
seconds on the menu the game starts by itself, as if the start key had been pressed, and the recording plays. A key
pressed before then means no playback: the menu and the game are the player's.

**Taking over.** The reader sees a key on its next hold read, and the keyboard has the game from two reads after that,
about two game loops after the press. The key is not swallowed: if it is still held then, the game acts on it. A key
already held when the playback starts does not count: it must be let go first.

## What is on the image

Every file of the game's disc (`exile-electron.ssd`) but GO is carried over byte for byte, and `*RUN EXILE` still plays the
game normally (the hook page is not marked on that path). The disc adds or changes:

- `!BOOT`: `*RUN DEMO`.
- `DEMO` (`boot.6502`). It finds the sideways RAM banks as the product's loader does, and wants six (the web player's
  machine has seven). It loads the game's four
  banks from the same files, then PB1 and PB2. It sets up the hook page (&0A00): an OS event handler, and the reader's 23
  bytes. It sets the interval timer, then `*RUN SUPER` as the product does. When the timer fires, if no key has been
  pressed, the handler puts "0" (the start key) into the keyboard buffer and marks the page.
- `GO`: the product's loader, with one change (`mkgo.py`). The last `JMP ld_go` of `ld_run`, the Supervisor's start, goes
  through 35 bytes in the loader's unused file names and its free tail. If the page is marked, they put the reader's bytes
  over `lw_kbd` in LOW's image and unmark it. The harness's way in and every other byte are the product's.
- `PB1`, `PB2`: the two playback banks.

## The playback banks

Each bank holds the reader (`reader.6502`), its tables and its half of the key stream. The stream is coded with the stream
study's lever A (`dict7.py`, `k7.py`). The reader takes the place of the matrix read: every path takes exactly the scan's 248
cycles, and it leaves `KB_BUF` exactly as the scan would have.

The game is fin40 unchanged, except for main memory's `lw_kbd` area (94 bytes, dead in playback). It holds:

- the trampoline, 8 bytes;
- the peek, 14 bytes: on a hold read, one read of the keyboard at &8000 (every column at once);
- the peek's byte.

**Take-over.** A key seen down after a read with no key down hands the game over. The reader puts the scan's bytes back over
two reads, and from the next read on the keys are the keyboard's.

**Divergence check.** Every 256 hold reads, the field count (the sound driver's LFSR at `&E3`, stepped every field) and the random seed (`&D9`, timer_1) are compared with
the values recorded. A mismatch hands over in the same way.

**The end.** At the end of the stream every key is let go and the game is handed over.

The reader's state is at &8000-&800B of each bank. The latch says why it handed over and at which check:

- `mode` (&8004): 3 once handed over;
- `lcause` (&8009): 1 a key, 2 a mismatch, 3 the end;
- `lci` (&800A): the check's index + 1.

## The tools

| File | Purpose |
|---|---|
| `mkbanks.py` | The banks from a key log and its record. |
| `play.mjs` | Plays banks on the harness's start, for calibration (`--tlog`: each path's cycles) and for learning the checks' values. |
| `bootplay.mjs` | THE PROOF: the image booted with SHIFT+BREAK and the keyboard empty, recorded loop by loop and compared with the recording. |
| `cmprec.py` | Compares two records. |
| `audit.py` | Every store the reader makes, and every ROMSEL value. |
| `mkssd.py` | The disc. |
| `pads.json` | The paths' pads, set by measurement. |
