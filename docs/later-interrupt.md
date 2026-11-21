# A later interrupt: the idea, not yet tried

The game gets the field from the window's exit (line 190) to display end (line 255): 65 lines of
312. From display end to line 0 the engine holds the CPU for about 7,100 cycles (57 lines), of
which only about 1,500 are real work when hosting Exile (the queue pops, the notch's stores,
`setup_frame`, `ula_apply`); the rest is delay. It is delay because display end is the last
event the ULA can interrupt on, and the lock at line 0 needs the engine to arrive within about
20 us.

If something could interrupt the game at about line 300 instead, the game would run 110 lines a
field and not 65: about 70% more game time, more than everything else in the speed push together.

**The candidate: the cassette transmit-empty interrupt as a timer.** With the ULA in cassette
output mode (&FE07 bits 1-2 = 10), a byte written to &FE04 is shifted out at 1200 baud and the
transmit-empty interrupt is raised when it has gone: a fixed number of bit periods after the
write. Clock Signal models this (Tape.cpp: nine bit ticks after `set_data_register`).

What would have to be true, and is not known:
- **The bit clock's phase against the raster.** If the bit clock is 16 MHz / (13 x 1024) =
  1201.9 Hz, a bit is 832 us (13 lines), and a frame of 625 lines (40 ms) is 48 bits and exactly
  one line: the phase would slip one line a frame, predictably. The interrupt can then only fall
  on a 13-line lattice that slides a line a frame, so the engine would pad by a known, per-frame
  amount (a table by frame count modulo 13) after it. The game's end would vary between about
  line 287 and line 300.
- **Whether the write restarts the bit clock** on the real ULA, or only loads the shifter (the
  FPGA ULA's HDL would say; the Ferranti chip may differ, as it does for the 40-column address
  phase).
- **Cassette output mode's side effects**: every &FE07 write the engine makes (several a line)
  would carry bits 1-2 = 10; sound is then unavailable (it is mode 01), and the cassette output
  carries the bytes.
- **The emulator's model** of all of this would need checking against the HDL and a real machine
  before it could be trusted as an oracle for the timing.

So this needs the ULA notes' kind of work (a probe program on a real Electron) before any code.

# The other way round: the engine starts on the RTC interrupt (`RTC=1`): built, and it works

Measured on the display-end build (3,000 loops): the game runs 81k cycles a loop and gets 64
lines a field (8.2k cycles); the engine holds the other 79% of the machine.

The ULA has a second interrupt: the RTC, at line 99 of every field (at the line's start in one
field, its middle in the other; exactly 20 ms apart). `NVH=4 RTC=1 ELK=1 ./build.sh` builds the
game on an engine (elkgame's `RTCSTART=1 WINH=128 Y0=16`, `docs/elkgame-hosted.diff`) that is
woken by it:

    line  99        the RTC interrupt: the host's handler pages the engine, gives it the ring's
                    position as it is now (mx), and calls frame_irq
    line 0-103      MODE 4 and black: thirteen 8-line rows of 320 bytes, so line 104 starts a row,
                    as line 0 does, with the address 4,160 bytes on (the screen start is set that
                    much earlier; it stays above &1BC0)
    line 103        the top mode (MODE 1) written at S + 17 us, after the row counter has rolled
                    over (before it, a MODE 3 row would run on two blank lines, and the lock's
                    reads would not stall); half a line of padding in the field whose interrupt
                    is the earlier (CAL_RPAR, CAL_RT1, CAL_RT2 in cal.inc)
    line 104-119    frame_top: the lock, two MODE 4 rows (Y0 = 16: the game's wy is always 0, so
                    there is no band of 10-line rows, and the strip build fits in two rows'
                    time), the palette line
    line 120-247    the window: 128 lines, the whole 7 x 4-square view (`NVH=4`: the standard
                    Exile's height)
    line 248        the exit returns to the host: the window's position, the palette, then
                    frame_fixed (the next field's parameters), with the notch's stores and the
                    padding delays gone: nothing after it is timed
    line ~252-98    the game: about 158 lines a field

Two things differ from the display-end build's hosting:
- **The idle strip's stores.** In every window line the engine stores a zero into a gap cell of
  each row, at column mx + 64. The game scrolls between the exit (where the window's position
  for the next field is taken) and the next window, so the handler sets mx again at the RTC:
  with the old one, a scroll left of a square put the zeros in the new view's first column.
- **The leaving rows are cleared by the game** (not queued for the notch's stores): the time
  below the window is the game's anyway, and the stores cost twice a plain loop's.

Results. Fields a loop depend on what the game is doing, and the harness lines the stimulus
up with wherever the oracle build first stops (loop 8, 3 or 30 in tonight's three oracle builds),
so the game plays out differently after each oracle rebuild: only rows measured against one
oracle compare exactly. The measure that does not depend on any of that is the game's share of
the field: **64 lines of 312 on the display-end build, about 158 on this one (2.5 times)**.

| build | window | oracle (starts at loop) | fields a loop, first 3,000 | whole stimulus |
|---|---|---|---|---|
| display end, 7 x 5 view | 160 lines, 30-189 | 7 x 5 (8) | 9.9 | 8.5 |
| RTC, 7 x 5 view, 120-line window (shows 120 of 160 lines) | 134-253 | 7 x 5 (8) | 4.8 | |
| display end, 7 x 5 view | 160 lines, 30-189 | 7 x 5, rebuilt (3) | 8.4 | 8.5 |
| RTC, 7 x 4 view, 120-line window | 134-253 | 7 x 4 (30) | 4.1 | 4.1 |
| RTC, 7 x 4 view, 128-line window, rows cleared directly | 128-255 | 7 x 4 (30) | 3.6 | 3.6 |
| the same, two rows above the window (Y0 = 16) | 120-247 | 7 x 4 (30) | 3.4 | 3.4 |

The whole-stimulus runs (32,166 loops) are identical to their oracles, the last three with the
screen compared at every loop.

Every field locks: the palette line at 119/712 and the exit at 248/8 in all of them; the lock's
marker read lands at 104/416-640 (the interrupt's latency: it can only be late, and the lock
takes 20 us).

The costs: the view is 4 squares high and not 5, and the window is low in the frame (lines
120-247 of the 256 displayed). The emulator is the only witness so far: the row counter's
rollover point on line 103 and the RTC's position in each field want checking on a real Electron
and on the FPGA ULA (ULA-NOTES 3 has the RTC a microsecond apart between them).

The display-end build is unchanged (`ELK=1 ./build.sh`: its engine is byte-identical; its oracle
is built without NVH).
