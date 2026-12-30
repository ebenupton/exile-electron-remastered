# The automatic playthrough disc

`exile-electron-demo.ssd` plays the whole game by itself on a real Electron, from the keys recorded in the playthrough. Press
any key at any time and you take over from where it is. It needs six sideways RAM banks: the game's four, plus two for the
recorded keys.

The plan and its proofs are in `docs/playback-plan.md`. Build it with:

    demo/build.sh KEYLOG exile-electron-demo.ssd [WORK]

KEYLOG is the playthrough's key log: 39 bytes a loop, recorded on fin40 through the keyboard's matrix.

**How it starts.** As the playable disc does: the loading screen, then the Supervisor's menu. After about ten seconds on the
menu the game starts by itself, as if the start key had been pressed, and the recording plays. A key pressed before then,
on the loading screen or the menu, means no playback: the menu acts as on the playable disc and the game you start is yours.
The playable disc (`exile-electron.ssd`) is unchanged.

**Taking over.** The reader sees a key on its next hold read, and the keyboard has the game from two reads after that, about
two game loops (0.1-0.2 s) after the press. The key is not swallowed. If it is still held at that point, the game acts on it
like any held key, so a normal press of a movement key or fire is your first action. A tap shorter than about 0.15 s may be
over before the keyboard takes over, so it hands over without doing anything. A key already held when the demo starts does
not count: it must be let go first.

## What is on the disc

Every file of fin40's disc (`dist/exile-electron.ssd`) but GO is carried over byte for byte, and `*RUN EXILE` still plays the
game normally (the hook page is not marked on that path). The disc adds or changes:

- `!BOOT`: `*RUN DEMO`.
- `DEMO` (`boot.6502`). It finds the sideways RAM banks as the product's loader does, and wants six. It loads the game's four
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
| `mkdemo.py` | The banks from a key log and its record. |
| `play.mjs` | Plays banks on the harness's start, for calibration (`--tlog`: each path's cycles) and for learning the checks' values. |
| `bootdemo.mjs` | THE PROOF: the disc booted with SHIFT+BREAK and the keyboard empty, recorded loop by loop and compared with the recording. |
| `cmprec.py` | Compares two records. |
| `audit.py` | Every store the reader makes, and every ROMSEL value. |
| `mkssd.py` | The disc. |
| `pads.json` | The paths' pads, set by measurement. |
