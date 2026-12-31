# The re-pick on the final code: hot sprites and hot code

Part 1 is the hot sprite set (E22); part 2 the code placement (P35, E24). Both were picked on the final code from the
enhanced-edition playthrough, weighted to the heaviest frames.

# Part 1: the hot sprite set

# The hot sprite set re-picked from the playthrough, on the final build

Date: 2026-12-22. Work copy: `build/stage/gt-rp` (a `gate/gcopy.sh` copy of the tree at P27 + E19). Change:
`hot/mksp.py`, `hot/hotuse.json` (no 6502 source changes). Patch: `RP.patch`.

## The short of it

- The hot set was last ranked on an older build, by **bytes plotted x the loop's fields**, with the benchmark's windows
  left out. Measured on the final build that ranking is wrong in two ways: it prices a draw by its bytes, when
  the sheet costs a fixed 700 cycles a draw over the hot path before any byte is counted, and it never saw the heavy
  scenes (the windows were left out of it, and the endgame was not in its data). The current set holds 87% of the
  worth of being hot in a mean loop but only **62% in the playthrough's worst 1% of loops** and 63% in the windows'
  own worst 1%.
- Re-ranked by measured cycles saved, weighted to the heavy frames, with three free tightenings of the data
  (below), the hot set goes from **95 images to 121** in the same bank: 47 enter, 21 leave.
- **Measured (108 windows): 3.149 / 4.958 / 10.975 / 13.438 -> 3.139 / 4.905 / 10.739 / 13.125
  (-0.34% mean random, -1.07% worst windows, -2.15% own worst 1%, -2.33% own worst 0.1%); ops half drawn 1.26% -> 1.09%;
  never shown 0.** On the base's own worst 1% of loops, like for like: -7.0%.
  The whole playthrough in 99 pieces (98,104 loops): mean 3.256 -> 3.247 (-0.27%), own worst 1% 9.659 -> 9.387 (-2.81%),
  0.1% 12.510 -> 12.357 (-1.22%).
- **Much of that is the pick having seen the scenes it is measured on.** A set picked from the odd-thousand pieces
  alone and measured on the even ones gives +0.02% mean and -0.75% own worst 1% (-1.05% outside the windows); on the
  windows, which it never saw, -0.27% / -0.57% / -0.23% / -0.47%. B1 (a different game: section 2) moves +0.18%. So: little
  at the mean, by any measure; at the heavy end about 1% for a stretch the pick has not seen and 2% to 3% for one it
  has. The scenes it was picked on are the game's own, start to finish, which is the case for installing it.
- Gates on the recommended build: tcheck, ebtest, pslot_t, jcal 0 wrong; `gate/whole.sh 3000` GATE PASS (pictures 0
  wrong, pfid PASS); `gate/edge.sh rp 301 312 4` 12 seeds, 0 not clean; `gate/posab.sh` 112 positions, 34,382 loops, 0 not
  identical (the VWM=1 game ROM is byte for byte the reference's: only the hot bank differs).

## 1. What a hot image is, and what a place in the set costs

`hot/mksp.py` builds the hot bank's image data. A **hot image** is a sprite in one palette, one way round across
(mirrored or not; up-down costs nothing: the rows are taken in reverse), stored as the screen's own bytes at **both**
pixel alignments: `((W + 1) / 2 + (W + 2) / 2) x H` bytes for a W x H sprite, and 6 bytes of tables (`sp_hs`, `sp_hp`,
two addresses in `sp_hl` / `sp_hh`). Everything else is drawn from the **sheet** (86 sprites, 2,667 bytes in the spr
bank, two bits a pixel, through a colour table made for the palette: `spr/ax.6502`'s loop). The man's sixteen images
(sprites 0-7, both ways) are forced in first and live in a block of their own (`MX_LO`-`MX_HI`, 2,576 bytes) that
`mx_go` (`hot/po.6502`) re-colours in place between his two steady palettes &3E and &33: one copy serves both.

The hot bank as built (`hot/sp.6502`): entries and small tables &8000-&8092; **spare &8093-&80F2 (96 bytes)**; variables,
the two size tables, `xs_stg`, `ct_used` &8100-&82B1; **spare &82B2-&82FF (78 bytes)**; the line loops' page &8300; the
slot arrays and the job queue; `sp_data` from &8520 (8,620 bytes for the 95 images); the tables; record building, the
executor, `sp_field` to &BC72; **spare &BC72-&BC97 (38 bytes)**; the timed code &BC98-&BEE0; the thunks. Three
corrections to what is on record:
- The "51 free" the build prints after the timed code is not free: `GATE6 - 121 - kp_tend` is the spr bank thunks'
  own 51 bytes (`TH_AX` = `kp_tend` = &BEE0). The bank has 38 bytes free at its end, not 38 + 51.
- The gap before the loops' page starts at &82B2, not &82AF (`tools/mapreport.py` adds 9 to `cu_3`; `ct_used` ends
  12 bytes after it). `mksp.py`'s check caught it when a rectangle was first placed there.
- `HOTBYTES` (9,100) is not the bank's limit. It sums each image's bytes + 6 and ignores the padding the one-page
  rule costs (a rectangle may not cross a page: 91 bytes for the 95 images). With more, smaller images the sum
  passes and the assembly fails (`ASSERT P% <= KP_TB`: it did, at 121 images). The real limit is
  **`sp_data` as placed + 6 x images <= 9,228** (8,620 + 570 + the 38 spare), and **127 images** (the tables' index: `sp_hx`'s
  bit 7 means none). `mksp.py` now picks against those two (`HOTCAP`).

## 2. Measurement

**`hot/hotuse.py` no longer measures anything on this tree.** It reads elkrun's `PLOG` log at `q_all`; the label is
still there and the log is written, but the two size columns it multiplies (`q_n`, `q_hc`) have been aliases of a
scratch byte since the records came (`hot/mkvars.py`: "gone; the name for the harnesses"): every hot line reads 0 x 0.
The installed `hot/hotuse.json` was not made by it either: it is `hotwP1.json` of the previous build's plan, section 90
(`weight: fields**1.0`): the section-89 build, p20 in 44 real-time pieces of 2,000 loops, an image's bytes as clipped
x its loop's fields, every loop inside the 108 windows left out.

**What was measured instead: every op the executor drew, with its time.** `bench/mkblog.py` (with `RP=1`) adds four
loggers to the emulator's own (`blog`, as `bench/wm.sh` uses): at `xe_slot` the op's slot, its two records (the drawn
one it takes off and the wanted one it draws: columns, lines, hot flag, stored column, colour table), the time left and
the jobs' room; at `xr_7` its end; at `dw_bs` and `q_all` a record's building. `bench/rpan.py` names each record's
image from the bank's own tables (a hot record's stored column lies in one image's rectangle at one alignment; a sheet
record's in one sprite's, its palette from its colour table, its alignment from its first pair), pairs each op with
its end (its time, and whether a display end fell in it) and with its loop (`gfx_sync` to `gfx_sync`: the fields that
loop took). One row an image drawn: 271,617 in the pieces, 71,006 in the windows. Logging does not change the run:
`bench/wm.sh rp0 rp0` with the loggers gives the reference 3.149 / 4.958 / 10.975 / 13.438, torn 1.26%.

**Which run.** Three were made on the untouched build (`rp0`):

| run | loops | fields a loop | images drawn a loop | from the sheet | used for |
|---|---|---|---|---|---|
| B1: the 115,570-loop recording in real time, VWM=1 build (`bench/rpb1.sh`) | 115,487 | 2.594 | 0.88 | 4.4% | nothing (below) |
| the playthrough in 99 pieces: p20's keys from the position at every 1,000th loop, 1,000 loops each (`bench/rppt.sh`) | 101,301 | 3.291 | 2.68 | 16.7% | rankings a, b, the pieces' worst 1% |
| the 108 windows (`bench/posset.sh w`) | 16,712 | 4.306 | 4.25 | 21.1% | the worst windows, the windows' own worst 1% |

**B1 is not the playthrough, and was not used.** In real time the game leaves the recording's path at loop 4,456 (the
man's place first differs there) and the keys then play on a game that has gone elsewhere: 0.88 images a loop against
2.7 in the pieces, 54 images in the last 10,000 loops, the man's block never turned. Its figures are reported for the
recommended build because the benchmark has them, not because they say anything about the pick.

The pieces are the previous pick's method on twice as many starts: positions at 1,000 .. 87,000 by odd thousands were on
file (`port/build/min/stage/hot/pos`); 2,000 .. 86,000 and 88,000 .. 99,000 were harvested for this study with the same
tool (`hot/tools/harvest.mjs`, pin3 replayed read-only; into `build/stage/rp/pos`). The last 11,500 loops (the endgame,
4.09 fields a loop against 3.26 overall) were in no earlier pick's data and in no window (the windows end at 87,228).
The pieces' own worst 1% is the 1,095 loops of 9 fields or more (mean 11.2); the windows' is 255 loops of 10 or more
(mean 11.8). 745 kinds of image (sprite, palette, way round) are drawn in the pieces, 794 with the windows.

## 3. What a draw costs, hot and from the sheet

All of a sheet draw is variable time (the tail's, taken from the game): the sheet jobs of `docs/history/experiments/sheet-jobs` were
not merged. A hot image's cell rows of six lines or more (three for the objects other than the man, while room is
left: E12) are queued as jobs and drawn by the long slot's idle units, which costs the game nothing; the measured op
time is the tail's own, so it already leaves the jobs' share out.

The model is fitted to **pure ops**: not torn, and either one image alone or an erase and a draw of the same size by
the same path (125,523 of 176,936 ops). The median time of each (path, the man's slot or another's, columns x lines,
one or two images) cell with 8 or more samples; an image's cost = a + b x bytes, by least squares on the cells' medians
weighted by the root of their counts. (A regression over all untorn ops gave the same slopes but a negative cost a column
for the sheet: torn ops are the big ones, and leaving them out bends the fit.)

| | cells | samples | cost of an image drawn or taken off (cycles) | median error |
|---|---|---|---|---|
| hot, the man's op | 24 | 41,986 | 306 + 18.8 a byte | 16% |
| hot, another slot's | 60 | 61,692 | 571 + 16.9 a byte | 14% |
| sheet, another slot's | 67 | 21,601 | 959 + 58.9 a byte | 9% |
| sheet, the man's | 7 | 78 | 1,028 + 54.4 a byte | 12% |
| building the record (`dw_bs` to `dw_mark`, median) | | 142,275 hot / 30,560 sheet | 579 hot, 894 sheet | |

So one image moved from the sheet to the hot set saves, for each time it is drawn or taken off, **388 + 42.0 x bytes**
cycles in the tail (722 + 35.6 x bytes for the man), and 315 more in the foreground each time its record is built (the
colour table's search, the sheet's set-up). For a 2 x 4 bullet that is 724 + 315 of the sheet's 1,430 + 894; for a 3 x 20
body 2,900 of 4,500. The executor's own cost model (`xr_ci`: hot 512 + 28 a byte, sheet 640 + 64 a column + 52 a byte,
measured on an older build) is close on the sheet's slope and high on the hot one, which the jobs have since cut.
Some cells, measured against the model (two images: an erase and a draw):

| | size | images | measured | model | samples |
|---|---|---|---|---|---|
| hot | 2 x 4 | 2 | 1,466 | 1,412 | 19,226 |
| sheet | 2 x 4 | 2 | 2,650 | 2,860 | 1,039 |
| hot | 3 x 8 | 2 | 1,724 | 1,954 | 1,848 |
| sheet | 3 x 8 | 2 | 4,889 | 4,747 | 8,712 |
| hot | 6 x 19 | 2 | 5,725 | 5,004 | 1,470 |
| sheet | 6 x 19 | 1 | 8,993 | 7,678 | 373 |
| hot, the man | 3 x 22 | 2 | 3,034 | 3,100 | 13,140 |
| hot, the man | 6 x 17 | 2 | 4,588 | 4,457 | 11,816 |

The model is linear and the truth is not quite (a big sheet image costs up to 18% more than the line says): it
under-values the largest candidates a little. What it leaves out altogether: a publish that waits for its slot's last
op, the man's margin (a sheet image makes his op wait for a longer tail), tearing. The builds measure those.

**What being hot is worth now, and what is left on the sheet** (cycles a loop, by population):

| population | mean fields | the current set saves | draws still on the sheet would save | the current set's share |
|---|---|---|---|---|
| a: the pieces, every loop | 3.29 | 5,755 | 881 | 87% |
| b: the pieces, a loop weighted by its fields | | 6,871 | 1,442 | 83% |
| c1: the pieces' own worst 1% | 11.2 | 10,353 | 6,326 | 62% |
| c2: the 68 worst windows | 4.94 | 8,304 | 2,267 | 79% |
| w1: the windows' own worst 1% | 11.8 | 14,933 | 8,841 | 63% |

Set against the builds' results, a field of a loop is worth roughly 12,000 to 18,000 of these cycles. The mean loop has 881
cycles left on the sheet, spread over 662 kinds of image: no pick gets more than a quarter of that. The heavy loops
have seven to ten times as much, and it is concentrated: that is where a re-pick can pay.

## 4. The rankings

An image's **benefit** under a weighting is the sum over its draws of weight x saving (above), whether it is hot now
or not; its **price** is its bytes + 6; the set is filled best benefit a byte first, the man's sixteen first as before
(under e each of his earns 0.07 to 0.94 a byte against 0.02 for the last image admitted: none should leave).

- **a**: every draw of the pieces equal (cycles a loop).
- **b**: each draw weighted by its loop's fields (**bx**: the same with every loop inside the windows left out).
- **c**: heavy frames only: the pieces' worst 1% (c1), the worst windows (c2) and the windows' own worst 1% (w1), each
  as cycles a field of its own loops, averaged.
- **d**: a, c1, c2 and w1 the same way, one vote each. **e**: the same with the mean loop counted five times (the mean
  has half the say, the three heavy populations the other half). d and e are not in the brief: c gives the mean away
  (below) and a and b do not reach the windows' heavy loops; e is the one recommended.

With many small images the count of 127 binds before the bytes do, and bytes are left unused. The ranking's price is
therefore bytes + `LAM` (20): the set then fills both. (At `LAM` 0, ranking b stops at 127 images with 380 bytes
empty and measures worse: rp7 below.)

**Within the bank as it is** (9,228 for data and tables, no tightening; the model's gain against the current set in
each population, cycles a loop; "T": the current ranking with the tightenings alone; "X+": bx, tightened):

| set | ranking | images | data bytes | enter | leave | a: mean loop | b: field-weighted | c1: pieces' worst 1% | c2: worst windows | w1: windows' worst 1% |
|---|---|---|---|---|---|---|---|---|---|---|
| A | a SP_CAP=9228 SP_DEDUP=0 SP_ROOMS=0 | 112 | 8518 | 29 | 12 | +160 | +317 | +2294 | +449 | +459 |
| B | b SP_CAP=9228 SP_DEDUP=0 SP_ROOMS=0 | 115 | 8518 | 36 | 16 | +150 | +340 | +2797 | +508 | +769 |
| C | c SP_CAP=9228 SP_DEDUP=0 SP_ROOMS=0 | 113 | 8518 | 58 | 40 | -249 | -128 | +2910 | +577 | +5932 |
| D | d SP_CAP=9228 SP_DEDUP=0 SP_ROOMS=0 | 115 | 8518 | 55 | 35 | -65 | +68 | +2954 | +600 | +5555 |
| E | e SP_CAP=9228 SP_DEDUP=0 SP_ROOMS=0 | 117 | 8518 | 44 | 22 | +85 | +242 | +2636 | +600 | +4799 |
| T | old SP_LAM=0 | 104 | 8602 + 174 | 9 | 0 | +33 | +44 | +90 | +56 | +77 |
| X+ | bx  | 118 | 8518 + 174 | 36 | 13 | +160 | +338 | +3093 | +285 | +553 |

**With the tightenings of section 5** (the sets as built):

| set | ranking | images | data bytes | enter | leave | a: mean loop | b: field-weighted | c1: pieces' worst 1% | c2: worst windows | w1: windows' worst 1% |
|---|---|---|---|---|---|---|---|---|---|---|
| A+ | a  | 121 | 8500 + 174 | 36 | 10 | +192 | +365 | +2425 | +523 | +633 |
| B+ | b  | 121 | 8500 + 174 | 40 | 14 | +175 | +381 | +2897 | +562 | +844 |
| C+ | c  | 124 | 8479 + 174 | 67 | 38 | -201 | -54 | +3049 | +720 | +6048 |
| D+ | d  | 125 | 8476 + 174 | 63 | 33 | -27 | +126 | +3057 | +705 | +5857 |
| E+ | e  | 121 | 8500 + 174 | 47 | 21 | +112 | +283 | +2717 | +641 | +5071 |

Every ranking agrees on the bulk: the man's eight images in his two rare palettes (&35, &38: 1,462 bytes for 2.5% of his
draws) leave, and small, often-drawn images enter: the destinator both ways (1,753 draws in the endgame's pieces, every
one from the sheet), birds, imps, wasps and piranhas in the palettes the playthrough meets, bullets and engine fire in
more palettes, the clawed robot in palette &33. a and b then differ from c, d, e by the scenes: the heavy loops want
the sucker in palette &5F (both ways, 352 bytes: drawn 235 times in the windows and never in the pieces, which says
the pieces, run in real time for 1,000 loops from each start, do not always stay on the playthrough's path: the reason
the windows' own draws are in rankings c, d, e), the imps in palette &0D, the stone door; the mean wants the doors,
worms and chatter that c throws out.

### What entered and left (the recommended set, E+, against the current one)

Entered (47):

| image | name | bytes | draws in the pieces (hot / sheet) | in the windows (hot / sheet) | d a byte |
|---|---|---|---|---|---|
| &60 &5B m | destinator | 114 | 0 / 937 | 0 / 0 | 0.2183 |
| &79 &22 | discharge device / radiation immunity pull | 31 | 0 / 0 | 0 / 191 | 0.1778 |
| &50 &47 m | wasp +1 | 24 | 0 / 78 | 0 / 140 | 0.1761 |
| &51 &47 m | wasp +2 | 22 | 0 / 72 | 0 / 128 | 0.1585 |
| &4F &47 | wasp | 22 | 0 / 53 | 0 / 102 | 0.1583 |
| &60 &5B | destinator | 114 | 0 / 816 | 0 / 0 | 0.1381 |
| &50 &47 | wasp +1 | 24 | 0 / 59 | 0 / 94 | 0.1297 |
| &64 &0D | red/magenta imp / red/yellow imp / blue/cyan | 90 | 0 / 25 | 0 / 149 | 0.1261 |
| &22 &7E m | placeholder / coronium crystal | 12 | 0 / 338 | 0 / 96 | 0.1232 |
| &5B &3C | green/yellow bird / white/yellow bir +2 | 38 | 0 / 974 | 0 / 509 | 0.1205 |
| &4F &47 m | wasp | 22 | 0 / 36 | 0 / 101 | 0.1183 |
| &51 &47 | wasp +2 | 22 | 0 / 66 | 0 / 100 | 0.1141 |
| &70 &5F m | sucker / deadly sucker | 176 | 0 / 0 | 0 / 119 | 0.1090 |
| &70 &5F | sucker / deadly sucker | 176 | 0 / 0 | 0 / 116 | 0.1073 |
| &09 &7E m | icer bullet / tracer bullet / red bu +1 | 14 | 0 / 322 | 0 / 102 | 0.0903 |
| &66 &0D | red/magenta imp / red/yellow imp / b +2 | 118 | 0 / 6 | 0 / 106 | 0.0898 |
| &69 &0D | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 192 | 0 / 102 | 0.0893 |
| &65 &0D | red/magenta imp / red/yellow imp / b +1 | 104 | 0 / 16 | 0 / 96 | 0.0877 |
| &0C &7E | engine fire +1 | 18 | 0 / 166 | 0 / 6 | 0.0873 |
| &0B &7E | engine fire | 22 | 0 / 302 | 0 / 28 | 0.0870 |
| &69 &2B m | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 398 | 0 / 230 | 0.0762 |
| &59 &3C | green/yellow bird / white/yellow bird / red/ | 26 | 0 / 478 | 0 / 246 | 0.0710 |
| &72 &53 m | pirahna | 55 | 0 / 140 | 0 / 174 | 0.0686 |
| &0A &7E m | icer bullet / tracer bullet / red bu +2 | 18 | 0 / 212 | 0 / 19 | 0.0680 |
| &69 &2B | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 400 | 0 / 261 | 0.0670 |
| &5C &3C | green/yellow bird / white/yellow bir +3 | 42 | 0 / 504 | 0 / 274 | 0.0666 |
| &73 &53 m | pirahna +1 | 36 | 0 / 96 | 0 / 170 | 0.0632 |
| &4F &7C | wasp | 22 | 0 / 180 | 0 / 66 | 0.0618 |
| &16 &33 m | magenta clawed robot / cyan clawed robot / g | 146 | 0 / 340 | 0 / 0 | 0.0582 |
| &0C &11 m | engine fire +1 | 18 | 0 / 662 | 0 / 79 | 0.0570 |
| &78 &52 | hover ball / invisible hover ball | 41 | 0 / 204 | 0 / 158 | 0.0561 |
| &58 &65 m | remote control device / cannon control devic | 36 | 0 / 999 | 0 / 138 | 0.0549 |
| &74 &53 | pirahna +2 | 48 | 0 / 88 | 0 / 146 | 0.0538 |
| &5A &3C | green/yellow bird / white/yellow bir +1 | 38 | 0 / 508 | 0 / 301 | 0.0536 |
| &64 &51 m | red/magenta imp / red/yellow imp / blue/cyan | 90 | 0 / 422 | 0 / 311 | 0.0531 |
| &51 &7C | wasp +2 | 22 | 0 / 166 | 0 / 53 | 0.0511 |
| &78 &63 | hover ball / invisible hover ball | 41 | 0 / 212 | 0 / 166 | 0.0434 |
| &69 &0D m | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 230 | 0 / 81 | 0.0429 |
| &0A &11 | icer bullet / tracer bullet / red bu +2 | 18 | 0 / 282 | 0 / 0 | 0.0419 |
| &41 &42 | vertical stone door | 166 | 0 / 96 | 0 / 77 | 0.0408 |
| &08 &11 | icer bullet / tracer bullet / red bullet / p | 14 | 0 / 70 | 0 / 24 | 0.0407 |
| &65 &51 m | red/magenta imp / red/yellow imp / b +1 | 104 | 0 / 319 | 0 / 255 | 0.0393 |
| &16 &33 | magenta clawed robot / cyan clawed robot / g | 146 | 0 / 384 | 0 / 0 | 0.0392 |
| &08 &12 | icer bullet / tracer bullet / red bullet / p | 14 | 0 / 34 | 0 / 30 | 0.0381 |
| &68 &51 m | red/magenta imp / red/yellow imp / b +4 | 90 | 0 / 273 | 0 / 228 | 0.0322 |
| &53 &0B m | worm / maggot +1 | 48 | 0 / 737 | 0 / 0 | 0.0283 |
| &53 &0B | worm / maggot +1 | 48 | 0 / 485 | 0 / 23 | 0.0210 |

Left (21):

| image | name | bytes | draws in the pieces (hot / sheet) | in the windows (hot / sheet) | d a byte |
|---|---|---|---|---|---|
| &59 &02 | green/yellow bird / white/yellow bird / red/ | 26 | 242 / 0 | 6 / 0 | 0.0283 |
| &7B &1F | energy capsule | 41 | 305 / 0 | 100 / 0 | 0.0279 |
| &0F &14 | red drop | 26 | 0 / 0 | 140 / 0 | 0.0269 |
| &52 &17 m | worm / maggot | 41 | 240 / 0 | 81 / 0 | 0.0209 |
| &0A &2D | icer bullet / tracer bullet / red bu +2 | 18 | 347 / 0 | 34 / 0 | 0.0178 |
| &4A &0B | horizontal door | 142 | 235 / 0 | 38 / 0 | 0.0163 |
| &5A &02 | green/yellow bird / white/yellow bir +1 | 38 | 252 / 0 | 8 / 0 | 0.0152 |
| &0C &2D m | engine fire +1 | 18 | 214 / 0 | 60 / 0 | 0.0137 |
| &14 &4B m | active chatter / inactive chatter | 166 | 331 / 0 | 58 / 0 | 0.0123 |
| &01 &38 m | the man, image 1 | 210 | 293 / 0 | 66 / 0 | 0.0100 |
| &01 &38 | the man, image 1 | 210 | 347 / 0 | 18 / 0 | 0.0086 |
| &53 &17 | worm / maggot +1 | 48 | 286 / 0 | 16 / 0 | 0.0064 |
| &04 &35 m | the man, image 4 | 138 | 186 / 0 | 26 / 0 | 0.0062 |
| &03 &35 m | the man, image 3 | 215 | 92 / 0 | 63 / 0 | 0.0054 |
| &52 &17 | worm / maggot | 41 | 173 / 0 | 8 / 0 | 0.0047 |
| &4B &0D | vertical door | 166 | 273 / 0 | 1 / 0 | 0.0044 |
| &00 &35 | the man, image 0 | 132 | 162 / 0 | 2 / 0 | 0.0036 |
| &00 &35 m | the man, image 0 | 132 | 88 / 0 | 2 / 0 | 0.0029 |
| &20 &57 | yellow ball / rock / coronium boulder | 54 | 111 / 0 | 18 / 0 | 0.0028 |
| &01 &35 m | the man, image 1 | 210 | 177 / 0 | 4 / 0 | 0.0027 |
| &03 &35 | the man, image 3 | 215 | 60 / 0 | 2 / 0 | 0.0012 |

(Names: the object types whose first sprite it is in `object_sprite_lookup`, or the nearest type below with "+n" for
a later frame: a guide, not a census. "m": mirrored across. Bytes include the 6 of tables.)

### The table

Every image that is in the current set or in any ranking's: draws in the pieces and the windows on the reference
build, its benefit (a, b: cycles a loop; c, d: cycles a field) and where it is. Sorted by d a byte.

| image | name | bytes | draws: pieces (hot / sheet) | windows (hot / sheet) | a | b | c | d | d a byte | now | A+ | B+ | C+ | D+ | E+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| &0B &00 m | engine fire | 22 | 27445 / 0 | 6044 / 0 | 238.8 | 363.2 | 96.96 | 90.86 | 4.1299 | in | in | in | in | in | in |
| &08 &7E | icer bullet / tracer bullet / red bullet / p | 14 | 3464 / 0 | 2468 / 0 | 24.4 | 41.2 | 32.96 | 26.57 | 1.8979 | in | in | in | in | in | in |
| &08 &7E m | icer bullet / tracer bullet / red bullet / p | 14 | 4275 / 0 | 1925 / 0 | 30.1 | 54.9 | 23.34 | 19.80 | 1.4139 | in | in | in | in | in | in |
| &0D &7E | engine fire +2 | 18 | 604 / 0 | 233 / 0 | 4.8 | 11.6 | 20.09 | 15.43 | 0.8572 | in | in | in | in | in | in |
| &21 &34 | active grenade / cannonball / blue death bal | 26 | 3905 / 0 | 1885 / 0 | 37.2 | 60.0 | 23.07 | 20.13 | 0.7742 | in | in | in | in | in | in |
| &63 &4F | red mushroom ball / blue mushroom ball / mus | 26 | 6608 / 0 | 2748 / 0 | 62.3 | 95.6 | 17.70 | 18.01 | 0.6926 | in | in | in | in | in | in |
| &02 &3E m | the man, image 2 | 146 | 17672 / 64 | 3098 / 0 | 583.0 | 625.5 | 72.35 | 98.55 | 0.6750 | in | in | in | in | in | in |
| &02 &3E | the man, image 2 | 146 | 15793 / 24 | 2665 / 0 | 520.2 | 569.6 | 55.26 | 80.96 | 0.5545 | in | in | in | in | in | in |
| &01 &3E | the man, image 1 | 210 | 12659 / 100 | 2543 / 1 | 551.0 | 623.2 | 98.42 | 115.67 | 0.5508 | in | in | in | in | in | in |
| &04 &3E m | the man, image 4 | 138 | 13296 / 51 | 2914 / 1 | 411.2 | 417.0 | 58.73 | 75.28 | 0.5455 | in | in | in | in | in | in |
| &01 &3E m | the man, image 1 | 210 | 14284 / 16 | 2568 / 0 | 629.6 | 727.5 | 87.26 | 113.27 | 0.5394 | in | in | in | in | in | in |
| &04 &3E | the man, image 4 | 138 | 15292 / 18 | 2535 / 0 | 462.4 | 451.6 | 32.75 | 59.68 | 0.4325 | in | in | in | in | in | in |
| &08 &2D | icer bullet / tracer bullet / red bullet / p | 14 | 2664 / 0 | 1687 / 0 | 18.8 | 23.6 | 5.85 | 5.82 | 0.4154 | in | in | in | in | in | in |
| &00 &3E | the man, image 0 | 132 | 6650 / 94 | 1547 / 4 | 202.1 | 234.2 | 46.61 | 50.31 | 0.3811 | in | in | in | in | in | in |
| &09 &7E | icer bullet / tracer bullet / red bu +1 | 14 | 692 / 0 | 298 / 0 | 4.9 | 10.8 | 5.47 | 4.47 | 0.3195 | in | in | in | in | in | in |
| &00 &3E m | the man, image 0 | 132 | 6640 / 22 | 1182 / 0 | 199.4 | 219.1 | 30.18 | 37.78 | 0.2862 | in | in | in | in | in | in |
| &16 &2E m | magenta clawed robot / cyan clawed robot / g | 146 | 690 / 0 | 315 / 0 | 22.9 | 49.3 | 41.57 | 32.92 | 0.2255 | in | in | in | in | in | in |
| &0C &7E m | engine fire +1 | 18 | 227 / 0 | 140 / 0 | 1.8 | 4.3 | 5.21 | 4.04 | 0.2247 | in | in | in | in | in | in |
| &60 &5B m | destinator | 114 | 0 / 937 | 0 / 0 | 26.2 | 63.8 | 30.53 | 24.89 | 0.2183 | - | in | in | in | in | in |
| &17 &10 | fireball / moving fireball / engine thruster | 253 | 1848 / 0 | 638 / 0 | 87.3 | 142.4 | 63.76 | 54.45 | 0.2152 | in | in | in | in | in | in |
| &63 &1C | red mushroom ball / blue mushroom ball / mus | 26 | 1341 / 0 | 1024 / 0 | 12.9 | 20.2 | 6.09 | 5.55 | 0.2133 | in | in | in | in | in | in |
| &17 &34 m | fireball / moving fireball / engine thruster | 253 | 1268 / 0 | 693 / 0 | 70.3 | 119.4 | 56.75 | 47.90 | 0.1893 | in | in | in | in | in | in |
| &09 &2D m | icer bullet / tracer bullet / red bu +1 | 14 | 1502 / 0 | 431 / 0 | 10.6 | 13.2 | 2.42 | 2.62 | 0.1870 | in | in | in | in | in | in |
| &17 &34 | fireball / moving fireball / engine thruster | 253 | 1186 / 0 | 635 / 0 | 66.0 | 109.4 | 55.72 | 46.80 | 0.1850 | in | in | in | in | in | in |
| &03 &3E m | the man, image 3 | 215 | 3203 / 56 | 689 / 0 | 144.3 | 177.1 | 36.63 | 38.43 | 0.1788 | in | in | in | in | in | in |
| &79 &22 | discharge device / radiation immunity pull | 31 | 0 / 0 | 0 / 191 | 0.0 | 0.0 | 7.35 | 5.51 | 0.1778 | - | - | - | in | in | in |
| &50 &47 m | wasp +1 | 24 | 0 / 78 | 0 / 140 | 0.7 | 1.0 | 5.56 | 4.23 | 0.1761 | - | - | - | in | in | in |
| &03 &3E | the man, image 3 | 215 | 2985 / 24 | 730 / 0 | 126.3 | 167.0 | 37.61 | 37.80 | 0.1758 | in | in | in | in | in | in |
| &17 &10 m | fireball / moving fireball / engine thruster | 253 | 1432 / 0 | 512 / 0 | 80.6 | 132.0 | 50.49 | 43.99 | 0.1739 | in | in | in | in | in | in |
| &0A &7E | icer bullet / tracer bullet / red bu +2 | 18 | 326 / 0 | 199 / 0 | 2.6 | 5.5 | 3.65 | 2.93 | 0.1629 | in | in | in | in | in | in |
| &16 &7B | magenta clawed robot / cyan clawed robot / g | 146 | 1336 / 0 | 432 / 0 | 32.9 | 54.4 | 27.94 | 23.45 | 0.1606 | in | in | in | in | in | in |
| &76 &0F | empty flask / full flask | 81 | 1619 / 0 | 770 / 0 | 34.2 | 44.9 | 13.80 | 12.94 | 0.1598 | in | in | in | in | in | in |
| &20 &4B m | yellow ball / rock / coronium boulder | 54 | 2568 / 0 | 741 / 0 | 39.4 | 50.8 | 7.44 | 8.57 | 0.1588 | in | in | in | in | in | in |
| &51 &47 m | wasp +2 | 22 | 0 / 72 | 0 / 128 | 0.6 | 0.9 | 4.59 | 3.49 | 0.1585 | - | - | - | in | in | in |
| &4F &47 | wasp | 22 | 0 / 53 | 0 / 102 | 0.5 | 0.6 | 4.60 | 3.48 | 0.1583 | - | - | - | in | in | in |
| &71 &21 | teleport beam | 24 | 2929 / 0 | 439 / 0 | 25.5 | 26.9 | 2.34 | 3.69 | 0.1537 | in | in | in | in | in | in |
| &16 &2E | magenta clawed robot / cyan clawed robot / g | 146 | 1205 / 0 | 314 / 0 | 34.6 | 54.3 | 24.60 | 21.08 | 0.1444 | in | in | in | in | in | in |
| &60 &5B | destinator | 114 | 0 / 816 | 0 / 0 | 22.7 | 52.6 | 18.69 | 15.74 | 0.1381 | - | in | in | in | in | in |
| &0B &7E m | engine fire | 22 | 299 / 0 | 261 / 0 | 2.6 | 5.3 | 3.72 | 2.99 | 0.1357 | in | in | in | in | in | in |
| &71 &63 | teleport beam | 24 | 2909 / 0 | 450 / 0 | 25.3 | 26.0 | 1.77 | 3.25 | 0.1354 | in | in | in | in | in | in |
| &71 &35 | teleport beam | 24 | 2935 / 0 | 448 / 0 | 25.5 | 26.2 | 1.73 | 3.24 | 0.1350 | in | in | in | in | in | in |
| &71 &52 | teleport beam | 24 | 2928 / 0 | 435 / 0 | 25.5 | 26.5 | 1.59 | 3.13 | 0.1303 | in | in | in | in | in | in |
| &50 &47 | wasp +1 | 24 | 0 / 59 | 0 / 94 | 0.5 | 0.9 | 4.10 | 3.11 | 0.1297 | - | - | - | in | in | in |
| &64 &0D | red/magenta imp / red/yellow imp / blue/cyan | 90 | 0 / 25 | 0 / 149 | 0.6 | 1.2 | 15.08 | 11.35 | 0.1261 | - | - | - | in | in | in |
| &08 &2D m | icer bullet / tracer bullet / red bullet / p | 14 | 988 / 0 | 355 / 0 | 7.0 | 7.5 | 1.63 | 1.75 | 0.1251 | in | in | in | in | in | in |
| &22 &7E m | placeholder / coronium crystal | 12 | 0 / 338 | 0 / 96 | 2.4 | 4.2 | 1.73 | 1.48 | 0.1232 | - | in | in | in | in | in |
| &0D &7E m | engine fire +2 | 18 | 306 / 0 | 24 / 0 | 2.4 | 5.0 | 2.70 | 2.21 | 0.1227 | in | in | in | in | in | in |
| &5B &3C | green/yellow bird / white/yellow bir +2 | 38 | 0 / 974 | 0 / 509 | 11.7 | 18.4 | 4.92 | 4.58 | 0.1205 | - | in | in | in | in | in |
| &4F &47 m | wasp | 22 | 0 / 36 | 0 / 101 | 0.3 | 0.4 | 3.44 | 2.60 | 0.1183 | - | - | - | in | in | in |
| &51 &47 | wasp +2 | 22 | 0 / 66 | 0 / 100 | 0.6 | 0.8 | 3.29 | 2.51 | 0.1141 | - | - | - | in | in | in |
| &70 &5F m | sucker / deadly sucker | 176 | 0 / 0 | 0 / 119 | 0.0 | 0.0 | 25.57 | 19.18 | 0.1090 | - | - | - | in | in | in |
| &70 &5F | sucker / deadly sucker | 176 | 0 / 0 | 0 / 116 | 0.0 | 0.0 | 25.18 | 18.89 | 0.1073 | - | - | - | in | in | in |
| &76 &0F m | empty flask / full flask | 81 | 1459 / 0 | 612 / 0 | 30.4 | 34.7 | 7.41 | 7.87 | 0.0972 | in | in | in | in | in | in |
| &09 &7E m | icer bullet / tracer bullet / red bu +1 | 14 | 0 / 322 | 0 / 102 | 2.3 | 4.1 | 1.46 | 1.26 | 0.0903 | - | in | in | in | in | in |
| &66 &0D | red/magenta imp / red/yellow imp / b +2 | 118 | 0 / 6 | 0 / 106 | 0.2 | 0.3 | 14.12 | 10.60 | 0.0898 | - | - | - | in | in | in |
| &69 &51 m | red/magenta imp / red/yellow imp / b +5 | 66 | 1135 / 0 | 506 / 0 | 19.9 | 30.2 | 5.88 | 5.92 | 0.0898 | in | in | in | in | in | in |
| &69 &0D | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 192 | 0 / 102 | 3.4 | 7.0 | 7.52 | 5.90 | 0.0893 | - | - | in | in | in | in |
| &16 &7B m | magenta clawed robot / cyan clawed robot / g | 146 | 441 / 0 | 176 / 0 | 15.2 | 24.5 | 15.75 | 12.97 | 0.0888 | in | in | in | in | in | in |
| &65 &0D | red/magenta imp / red/yellow imp / b +1 | 104 | 0 / 16 | 0 / 96 | 0.4 | 0.8 | 12.12 | 9.12 | 0.0877 | - | - | - | in | in | in |
| &0C &7E | engine fire +1 | 18 | 0 / 166 | 0 / 6 | 1.3 | 3.1 | 1.96 | 1.57 | 0.0873 | - | in | in | in | in | in |
| &0B &7E | engine fire | 22 | 0 / 302 | 0 / 28 | 2.6 | 5.1 | 2.29 | 1.91 | 0.0870 | - | in | in | in | in | in |
| &69 &51 | red/magenta imp / red/yellow imp / b +5 | 66 | 975 / 0 | 667 / 0 | 17.5 | 28.5 | 5.69 | 5.60 | 0.0848 | in | in | in | in | in | in |
| &0A &2D m | icer bullet / tracer bullet / red bu +2 | 18 | 458 / 0 | 167 / 0 | 3.6 | 5.3 | 1.59 | 1.47 | 0.0815 | in | in | in | in | in | in |
| &07 &3E m | the man, image 7 | 132 | 1731 / 0 | 434 / 0 | 52.2 | 56.5 | 8.78 | 10.55 | 0.0799 | in | in | in | in | in | in |
| &69 &2B m | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 398 | 0 / 230 | 7.5 | 13.2 | 5.95 | 5.03 | 0.0762 | - | in | in | in | in | in |
| &06 &3E m | the man, image 6 | 174 | 1840 / 0 | 436 / 0 | 68.7 | 75.9 | 9.60 | 12.41 | 0.0713 | in | in | in | in | in | in |
| &0D &2D m | engine fire +2 | 18 | 1004 / 0 | 203 / 0 | 8.0 | 10.4 | 0.90 | 1.28 | 0.0712 | in | in | in | in | in | in |
| &59 &3C | green/yellow bird / white/yellow bird / red/ | 26 | 0 / 478 | 0 / 246 | 4.6 | 7.1 | 2.00 | 1.84 | 0.0710 | - | in | in | in | in | in |
| &76 &4F | empty flask / full flask | 81 | 2970 / 0 | 488 / 0 | 64.5 | 64.6 | 0.96 | 5.62 | 0.0693 | in | in | in | - | in | in |
| &72 &53 m | pirahna | 55 | 0 / 140 | 0 / 174 | 2.2 | 5.1 | 4.81 | 3.77 | 0.0686 | - | - | in | in | in | in |
| &0A &7E m | icer bullet / tracer bullet / red bu +2 | 18 | 0 / 212 | 0 / 19 | 1.7 | 3.0 | 1.46 | 1.22 | 0.0680 | - | in | in | in | in | in |
| &0D &2D | engine fire +2 | 18 | 412 / 0 | 239 / 0 | 3.3 | 4.0 | 1.30 | 1.22 | 0.0677 | in | in | in | in | in | in |
| &69 &2B | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 400 | 0 / 261 | 7.3 | 11.8 | 5.16 | 4.42 | 0.0670 | - | in | in | in | in | in |
| &5C &3C | green/yellow bird / white/yellow bir +3 | 42 | 0 / 504 | 0 / 274 | 6.5 | 10.4 | 3.08 | 2.80 | 0.0666 | - | in | in | in | in | in |
| &05 &3E m | the man, image 5 | 153 | 1903 / 0 | 381 / 0 | 61.5 | 66.1 | 7.29 | 10.14 | 0.0663 | in | in | in | in | in | in |
| &58 &65 | remote control device / cannon control devic | 36 | 654 / 0 | 301 / 0 | 7.6 | 10.1 | 2.41 | 2.38 | 0.0661 | in | in | in | in | in | in |
| &73 &53 m | pirahna +1 | 36 | 0 / 96 | 0 / 170 | 1.1 | 2.6 | 2.92 | 2.28 | 0.0632 | - | - | - | in | in | in |
| &4F &7C | wasp | 22 | 0 / 180 | 0 / 66 | 1.6 | 2.3 | 1.65 | 1.36 | 0.0618 | - | - | - | in | in | in |
| &64 &51 | red/magenta imp / red/yellow imp / blue/cyan | 90 | 774 / 0 | 456 / 0 | 17.7 | 30.5 | 5.46 | 5.43 | 0.0604 | in | in | in | in | in | in |
| &16 &33 m | magenta clawed robot / cyan clawed robot / g | 146 | 0 / 340 | 0 / 0 | 11.8 | 28.4 | 10.13 | 8.49 | 0.0582 | - | in | in | in | in | in |
| &0C &11 m | engine fire +1 | 18 | 0 / 662 | 0 / 79 | 5.4 | 8.1 | 0.82 | 1.03 | 0.0570 | - | in | in | in | in | in |
| &78 &52 | hover ball / invisible hover ball | 41 | 0 / 204 | 0 / 158 | 2.6 | 4.6 | 2.80 | 2.30 | 0.0561 | - | in | in | in | in | in |
| &58 &65 m | remote control device / cannon control devic | 36 | 0 / 999 | 0 / 138 | 11.6 | 16.1 | 1.46 | 1.98 | 0.0549 | - | in | in | in | in | in |
| &07 &3E | the man, image 7 | 132 | 1340 / 0 | 284 / 0 | 40.1 | 44.4 | 5.60 | 7.25 | 0.0549 | in | in | in | in | in | in |
| &5A &47 m | green/yellow bird / white/yellow bir +1 | 38 | 0 / 37 | 0 / 68 | 0.3 | 0.4 | 2.74 | 2.08 | 0.0546 | - | - | - | in | in | - |
| &74 &53 | pirahna +2 | 48 | 0 / 88 | 0 / 146 | 1.3 | 2.9 | 3.32 | 2.58 | 0.0538 | - | - | - | in | in | in |
| &5A &3C | green/yellow bird / white/yellow bir +1 | 38 | 0 / 508 | 0 / 301 | 6.1 | 9.4 | 2.10 | 2.04 | 0.0536 | - | in | in | in | in | in |
| &64 &51 m | red/magenta imp / red/yellow imp / blue/cyan | 90 | 0 / 422 | 0 / 311 | 9.6 | 17.4 | 5.39 | 4.78 | 0.0531 | - | in | in | in | in | in |
| &0D &12 | engine fire +2 | 18 | 0 / 6 | 0 / 18 | 0.0 | 0.1 | 1.25 | 0.94 | 0.0521 | - | - | - | in | in | - |
| &51 &7C | wasp +2 | 22 | 0 / 166 | 0 / 53 | 1.4 | 2.1 | 1.35 | 1.12 | 0.0511 | - | in | - | in | in | in |
| &65 &51 | red/magenta imp / red/yellow imp / b +1 | 104 | 608 / 0 | 364 / 0 | 15.6 | 26.2 | 5.47 | 5.28 | 0.0508 | in | in | in | in | in | in |
| &76 &4F m | empty flask / full flask | 81 | 2769 / 0 | 320 / 0 | 54.1 | 44.7 | 0.00 | 4.11 | 0.0508 | in | in | in | - | in | in |
| &0D &13 | engine fire +2 | 18 | 0 / 22 | 0 / 20 | 0.2 | 0.3 | 1.20 | 0.91 | 0.0506 | - | - | - | in | in | - |
| &05 &3E | the man, image 5 | 153 | 1287 / 0 | 277 / 0 | 44.5 | 49.6 | 5.76 | 7.70 | 0.0503 | in | in | in | in | in | in |
| &50 &7C | wasp +1 | 24 | 0 / 148 | 0 / 60 | 1.3 | 2.0 | 1.46 | 1.20 | 0.0498 | - | in | - | in | in | - |
| &06 &3E | the man, image 6 | 174 | 1328 / 2 | 267 / 0 | 50.8 | 56.9 | 5.76 | 8.17 | 0.0470 | in | in | in | in | in | in |
| &0D &01 | engine fire +2 | 18 | 0 / 16 | 0 / 14 | 0.1 | 0.3 | 1.09 | 0.83 | 0.0461 | - | - | - | in | in | - |
| &09 &2D | icer bullet / tracer bullet / red bu +1 | 14 | 467 / 0 | 124 / 0 | 3.3 | 3.5 | 0.51 | 0.63 | 0.0452 | in | in | in | - | - | in |
| &78 &63 | hover ball / invisible hover ball | 41 | 0 / 212 | 0 / 166 | 2.6 | 4.4 | 2.11 | 1.78 | 0.0434 | - | in | in | in | in | in |
| &08 &02 | icer bullet / tracer bullet / red bullet / p | 14 | 0 / 38 | 0 / 38 | 0.3 | 0.6 | 0.78 | 0.60 | 0.0431 | - | - | - | in | - | - |
| &69 &0D m | red/magenta imp / red/yellow imp / b +5 | 66 | 0 / 230 | 0 / 81 | 4.1 | 8.7 | 3.36 | 2.83 | 0.0429 | - | in | in | in | in | in |
| &0A &11 | icer bullet / tracer bullet / red bu +2 | 18 | 0 / 282 | 0 / 0 | 2.2 | 4.1 | 0.78 | 0.75 | 0.0419 | - | in | in | - | in | in |
| &41 &42 | vertical stone door | 166 | 0 / 96 | 0 / 77 | 3.1 | 5.7 | 8.73 | 6.78 | 0.0408 | - | - | - | in | in | in |
| &08 &11 | icer bullet / tracer bullet / red bullet / p | 14 | 0 / 70 | 0 / 24 | 0.5 | 1.3 | 0.71 | 0.57 | 0.0407 | - | - | - | - | - | in |
| &65 &2B m | red/magenta imp / red/yellow imp / b +1 | 104 | 0 / 36 | 0 / 82 | 0.9 | 1.7 | 5.48 | 4.18 | 0.0402 | - | - | - | in | in | - |
| &66 &51 | red/magenta imp / red/yellow imp / b +2 | 118 | 549 / 0 | 342 / 0 | 15.7 | 26.8 | 4.65 | 4.68 | 0.0397 | in | in | in | in | in | in |
| &73 &53 | pirahna +1 | 36 | 0 / 118 | 0 / 60 | 1.4 | 2.6 | 1.76 | 1.42 | 0.0395 | - | - | - | in | in | - |
| &65 &51 m | red/magenta imp / red/yellow imp / b +1 | 104 | 0 / 319 | 0 / 255 | 8.3 | 14.8 | 4.61 | 4.09 | 0.0393 | - | in | in | in | in | in |
| &16 &33 | magenta clawed robot / cyan clawed robot / g | 146 | 0 / 384 | 0 / 0 | 7.6 | 17.3 | 6.86 | 5.72 | 0.0392 | - | - | in | in | in | in |
| &74 &53 m | pirahna +2 | 48 | 0 / 110 | 0 / 50 | 1.6 | 3.4 | 2.33 | 1.87 | 0.0389 | - | - | - | in | in | - |
| &5C &02 | green/yellow bird / white/yellow bir +3 | 42 | 250 / 0 | 30 / 0 | 3.2 | 6.2 | 1.84 | 1.63 | 0.0387 | in | in | in | in | in | in |
| &50 &7E m | wasp +1 | 24 | 0 / 204 | 0 / 26 | 1.6 | 3.0 | 1.07 | 0.92 | 0.0384 | - | - | in | in | in | - |
| &08 &12 | icer bullet / tracer bullet / red bullet / p | 14 | 0 / 34 | 0 / 30 | 0.2 | 0.5 | 0.69 | 0.53 | 0.0381 | - | - | - | - | - | in |
| &78 &63 m | hover ball / invisible hover ball | 41 | 0 / 122 | 0 / 117 | 1.5 | 2.6 | 1.87 | 1.52 | 0.0370 | - | - | - | in | in | - |
| &21 &6F m | active grenade / cannonball / blue death bal | 26 | 668 / 0 | 306 / 0 | 6.4 | 7.4 | 0.62 | 0.95 | 0.0366 | in | in | in | - | - | in |
| &0D &00 | engine fire +2 | 18 | 0 / 12 | 0 / 12 | 0.1 | 0.2 | 0.86 | 0.65 | 0.0362 | - | - | - | in | - | - |
| &5B &02 | green/yellow bird / white/yellow bir +2 | 38 | 440 / 0 | 16 / 0 | 5.3 | 9.8 | 1.28 | 1.36 | 0.0359 | in | in | in | - | in | in |
| &64 &2B m | red/magenta imp / red/yellow imp / blue/cyan | 90 | 0 / 48 | 0 / 76 | 1.1 | 1.8 | 4.18 | 3.22 | 0.0357 | - | - | - | in | in | - |
| &67 &2B m | red/magenta imp / red/yellow imp / b +3 | 78 | 0 / 40 | 0 / 98 | 0.8 | 1.6 | 3.55 | 2.73 | 0.0350 | - | - | - | in | in | - |
| &53 &17 m | worm / maggot +1 | 48 | 386 / 0 | 119 / 0 | 5.4 | 6.7 | 1.65 | 1.64 | 0.0342 | in | in | in | in | in | in |
| &70 &1E | sucker / deadly sucker | 176 | 0 / 136 | 0 / 4 | 5.2 | 13.0 | 7.46 | 6.00 | 0.0341 | - | - | - | in | in | - |
| &78 &52 m | hover ball / invisible hover ball | 41 | 0 / 104 | 0 / 104 | 1.3 | 2.2 | 1.73 | 1.39 | 0.0340 | - | - | - | in | in | - |
| &72 &53 | pirahna | 55 | 0 / 159 | 0 / 47 | 2.5 | 4.5 | 2.22 | 1.85 | 0.0337 | - | - | in | in | in | - |
| &0D &02 | engine fire +2 | 18 | 0 / 6 | 0 / 10 | 0.0 | 0.1 | 0.78 | 0.59 | 0.0329 | - | - | - | in | in | - |
| &5B &35 | green/yellow bird / white/yellow bir +2 | 38 | 1132 / 0 | 72 / 0 | 13.6 | 16.5 | 0.27 | 1.24 | 0.0326 | in | in | in | - | - | in |
| &68 &51 m | red/magenta imp / red/yellow imp / b +4 | 90 | 0 / 273 | 0 / 228 | 7.3 | 13.1 | 3.13 | 2.90 | 0.0322 | - | in | in | in | in | in |
| &15 &72 m | hovering robot | 111 | 1365 / 0 | 33 / 0 | 37.0 | 48.9 | 0.92 | 3.50 | 0.0315 | in | in | in | - | in | in |
| &50 &7C m | wasp +1 | 24 | 0 / 242 | 0 / 40 | 2.2 | 3.3 | 0.76 | 0.74 | 0.0308 | - | in | in | - | in | - |
| &67 &2B | red/magenta imp / red/yellow imp / b +3 | 78 | 0 / 158 | 0 / 92 | 3.2 | 5.9 | 2.81 | 2.35 | 0.0301 | - | - | - | in | in | - |
| &68 &2B m | red/magenta imp / red/yellow imp / b +4 | 90 | 0 / 38 | 0 / 70 | 0.9 | 1.7 | 3.50 | 2.69 | 0.0299 | - | - | - | in | in | - |
| &51 &7C m | wasp +2 | 22 | 0 / 198 | 0 / 41 | 1.7 | 2.5 | 0.70 | 0.66 | 0.0298 | - | in | in | - | - | - |
| &15 &72 | hovering robot | 111 | 674 / 0 | 152 / 0 | 17.9 | 23.2 | 2.60 | 3.30 | 0.0298 | in | in | in | - | in | in |
| &78 &21 | hover ball / invisible hover ball | 41 | 0 / 201 | 0 / 125 | 2.5 | 4.1 | 1.36 | 1.21 | 0.0296 | - | in | in | in | - | - |
| &20 &4B | yellow ball / rock / coronium boulder | 54 | 450 / 0 | 146 / 0 | 6.9 | 8.4 | 1.41 | 1.58 | 0.0292 | in | in | in | - | - | in |
| &70 &1E m | sucker / deadly sucker | 176 | 0 / 109 | 0 / 0 | 4.2 | 11.1 | 6.39 | 5.11 | 0.0290 | - | - | - | in | in | - |
| &59 &02 | green/yellow bird / white/yellow bird / red/ | 26 | 242 / 0 | 6 / 0 | 2.3 | 4.3 | 0.75 | 0.74 | 0.0283 | in | in | in | - | - | - |
| &53 &0B m | worm / maggot +1 | 48 | 0 / 737 | 0 / 0 | 10.4 | 14.5 | 0.76 | 1.36 | 0.0283 | - | in | in | - | - | in |
| &67 &51 | red/magenta imp / red/yellow imp / b +3 | 78 | 0 / 220 | 0 / 158 | 4.5 | 8.6 | 2.48 | 2.20 | 0.0282 | - | in | in | in | - | - |
| &7B &1F | energy capsule | 41 | 305 / 0 | 100 / 0 | 3.9 | 5.6 | 1.13 | 1.14 | 0.0279 | in | in | in | - | - | - |
| &0F &14 | red drop | 26 | 0 / 0 | 140 / 0 | 0.0 | 0.0 | 0.93 | 0.70 | 0.0269 | in | - | - | - | - | - |
| &67 &53 m | red/magenta imp / red/yellow imp / b +3 | 78 | 0 / 66 | 0 / 66 | 1.3 | 3.1 | 2.51 | 1.99 | 0.0255 | - | - | - | in | - | - |
| &13 &1B | magenta robot / red robot / blue robot | 146 | 585 / 0 | 75 / 0 | 20.3 | 24.3 | 2.89 | 3.70 | 0.0254 | in | in | in | - | - | in |
| &41 &4E | vertical stone door | 166 | 0 / 31 | 0 / 39 | 1.0 | 1.5 | 5.45 | 4.16 | 0.0251 | - | - | - | in | - | - |
| &4A &0B m | horizontal door | 142 | 606 / 0 | 39 / 0 | 20.1 | 24.4 | 2.55 | 3.44 | 0.0242 | in | in | in | - | - | in |
| &17 &00 m | fireball / moving fireball / engine thruster | 253 | 0 / 233 | 0 / 80 | 12.8 | 22.2 | 6.49 | 5.84 | 0.0231 | - | - | in | - | - | - |
| &56 &33 | cannon | 216 | 746 / 0 | 0 / 0 | 36.5 | 48.4 | 2.85 | 4.91 | 0.0227 | in | in | in | - | - | in |
| &53 &0B | worm / maggot +1 | 48 | 0 / 485 | 0 / 23 | 6.9 | 10.1 | 0.65 | 1.01 | 0.0210 | - | in | in | - | - | in |
| &52 &17 m | worm / maggot | 41 | 240 / 0 | 81 / 0 | 3.0 | 3.9 | 0.84 | 0.86 | 0.0209 | in | in | in | - | - | - |
| &21 &6F | active grenade / cannonball / blue death bal | 26 | 0 / 239 | 0 / 102 | 2.3 | 2.9 | 0.44 | 0.50 | 0.0194 | - | in | in | - | - | - |
| &56 &33 m | cannon | 216 | 535 / 0 | 94 / 0 | 23.6 | 33.2 | 2.83 | 3.92 | 0.0181 | in | in | in | - | - | in |
| &66 &51 m | red/magenta imp / red/yellow imp / b +2 | 118 | 0 / 190 | 0 / 134 | 5.4 | 9.6 | 2.30 | 2.14 | 0.0181 | - | - | in | - | - | - |
| &0A &2D | icer bullet / tracer bullet / red bu +2 | 18 | 347 / 0 | 34 / 0 | 2.7 | 2.8 | 0.15 | 0.32 | 0.0178 | in | in | in | - | - | - |
| &59 &35 | green/yellow bird / white/yellow bird / red/ | 26 | 560 / 0 | 34 / 0 | 5.3 | 6.5 | 0.08 | 0.46 | 0.0178 | in | in | in | - | - | in |
| &52 &0B m | worm / maggot | 41 | 0 / 404 | 0 / 0 | 5.1 | 6.9 | 0.41 | 0.70 | 0.0170 | - | in | in | - | - | - |
| &61 &77 m | big fish | 138 | 0 / 319 | 0 / 96 | 10.5 | 10.9 | 2.00 | 2.29 | 0.0166 | - | in | - | - | - | - |
| &4A &0B | horizontal door | 142 | 235 / 0 | 38 / 0 | 7.8 | 11.5 | 2.29 | 2.31 | 0.0163 | in | in | in | - | - | - |
| &13 &1B m | magenta robot / red robot / blue robot | 146 | 0 / 242 | 0 / 56 | 8.4 | 10.3 | 2.28 | 2.35 | 0.0161 | - | in | - | - | - | - |
| &5A &35 | green/yellow bird / white/yellow bir +1 | 38 | 546 / 0 | 31 / 0 | 6.6 | 8.1 | 0.12 | 0.59 | 0.0155 | in | in | in | - | - | in |
| &5A &02 | green/yellow bird / white/yellow bir +1 | 38 | 252 / 0 | 8 / 0 | 3.0 | 5.5 | 0.46 | 0.58 | 0.0152 | in | in | in | - | - | - |
| &0C &2D m | engine fire +1 | 18 | 214 / 0 | 60 / 0 | 1.7 | 2.2 | 0.16 | 0.25 | 0.0137 | in | in | in | - | - | - |
| &5C &35 | green/yellow bird / white/yellow bir +3 | 42 | 544 / 0 | 40 / 0 | 7.0 | 8.6 | 0.03 | 0.56 | 0.0132 | in | in | in | - | - | in |
| &14 &4B m | active chatter / inactive chatter | 166 | 331 / 0 | 58 / 0 | 12.8 | 12.6 | 1.44 | 2.05 | 0.0123 | in | in | - | - | - | - |
| &52 &0B | worm / maggot | 41 | 0 / 293 | 0 / 10 | 3.8 | 5.6 | 0.23 | 0.46 | 0.0111 | - | in | in | - | - | - |
| &01 &38 m | the man, image 1 | 210 | 293 / 0 | 66 / 0 | 7.8 | 9.2 | 2.01 | 2.10 | 0.0100 | in | - | - | - | - | - |
| &0B &2D m | engine fire | 22 | 258 / 0 | 8 / 0 | 2.2 | 2.2 | 0.04 | 0.20 | 0.0093 | in | in | - | - | - | in |
| &3C &4E | horizontal stone door | 142 | 0 / 201 | 0 / 36 | 6.7 | 11.2 | 1.06 | 1.30 | 0.0092 | - | - | in | - | - | - |
| &01 &38 | the man, image 1 | 210 | 347 / 0 | 18 / 0 | 13.5 | 14.1 | 1.05 | 1.82 | 0.0086 | in | in | - | - | - | - |
| &53 &17 | worm / maggot +1 | 48 | 286 / 0 | 16 / 0 | 4.0 | 4.9 | 0.00 | 0.31 | 0.0064 | in | in | in | - | - | - |
| &04 &35 m | the man, image 4 | 138 | 186 / 0 | 26 / 0 | 5.9 | 6.5 | 0.53 | 0.85 | 0.0062 | in | - | - | - | - | - |
| &03 &35 m | the man, image 3 | 215 | 92 / 0 | 63 / 0 | 4.3 | 5.8 | 1.10 | 1.15 | 0.0054 | in | - | - | - | - | - |
| &52 &17 | worm / maggot | 41 | 173 / 0 | 8 / 0 | 2.2 | 2.5 | 0.04 | 0.19 | 0.0047 | in | - | - | - | - | - |
| &4B &0D | vertical door | 166 | 273 / 0 | 1 / 0 | 8.7 | 9.8 | 0.09 | 0.73 | 0.0044 | in | in | - | - | - | - |
| &00 &35 | the man, image 0 | 132 | 162 / 0 | 2 / 0 | 4.7 | 6.0 | 0.15 | 0.47 | 0.0036 | in | - | - | - | - | - |
| &00 &35 m | the man, image 0 | 132 | 88 / 0 | 2 / 0 | 2.3 | 2.8 | 0.29 | 0.39 | 0.0029 | in | - | - | - | - | - |
| &20 &57 | yellow ball / rock / coronium boulder | 54 | 111 / 0 | 18 / 0 | 1.2 | 1.3 | 0.08 | 0.15 | 0.0028 | in | - | - | - | - | - |
| &01 &35 m | the man, image 1 | 210 | 177 / 0 | 4 / 0 | 6.0 | 7.0 | 0.14 | 0.56 | 0.0027 | in | - | - | - | - | - |
| &03 &35 | the man, image 3 | 215 | 60 / 0 | 2 / 0 | 2.7 | 3.2 | 0.06 | 0.26 | 0.0012 | in | - | - | - | - | - |

The best images still in no set (the giant wall does not fit a page; the fireballs are 253 bytes in ten palettes):

| image | name | bytes | pieces sheet draws | windows sheet draws | a | b | c | d | d a byte |
|---|---|---|---|---|---|---|---|---|---|
| &39 &0C | giant wall | 550 | 189 | 123 | 22.6 | 42.0 | 22.06 | 18.26 | 0.0332 |
| &17 &13 m | fireball / moving fireball / engine thruster | 253 | 150 | 69 | 8.5 | 15.1 | 7.25 | 6.08 | 0.0240 |
| &17 &01 m | fireball / moving fireball / engine thruster | 253 | 134 | 50 | 7.5 | 15.2 | 6.94 | 5.78 | 0.0228 |
| &17 &02 m | fireball / moving fireball / engine thruster | 253 | 174 | 52 | 8.4 | 15.7 | 6.76 | 5.71 | 0.0226 |
| &17 &11 | fireball / moving fireball / engine thruster | 253 | 106 | 22 | 6.0 | 11.3 | 6.60 | 5.40 | 0.0214 |
| &17 &03 m | fireball / moving fireball / engine thruster | 253 | 110 | 40 | 6.2 | 12.1 | 6.18 | 5.10 | 0.0202 |
| &17 &12 m | fireball / moving fireball / engine thruster | 253 | 123 | 58 | 6.9 | 12.9 | 6.06 | 5.08 | 0.0201 |
| &17 &13 | fireball / moving fireball / engine thruster | 253 | 134 | 32 | 7.7 | 15.6 | 5.85 | 4.97 | 0.0196 |
| &17 &01 | fireball / moving fireball / engine thruster | 253 | 102 | 50 | 5.7 | 11.1 | 5.87 | 4.84 | 0.0191 |
| &17 &03 | fireball / moving fireball / engine thruster | 253 | 152 | 42 | 8.7 | 16.1 | 4.35 | 3.93 | 0.0155 |
| &17 &00 | fireball / moving fireball / engine thruster | 253 | 144 | 50 | 8.0 | 14.4 | 4.17 | 3.73 | 0.0148 |
| &17 &02 | fireball / moving fireball / engine thruster | 253 | 112 | 26 | 6.4 | 11.8 | 3.87 | 3.38 | 0.0134 |

## 5. More room

| option | frees | costs | done |
|---|---|---|---|
| **A rectangle whose bytes are another's stored once** (`DEDUP`): a sprite that is its own mirror image kept both ways round, or two palettes that colour its pixels alike | 294 bytes in the current set, 248 in the new one | nothing: two table entries hold one address | yes |
| **The bank's two spare runs hold rectangles** (`ROOMS`: &8093-&80F2, &82B2-&82FF; each within a page, as the jobs need) | 174 bytes (96 + 72 + 6 used) | nothing; `mksp.py image` checks the runs are spare (`sp_bank`, `cu_3`, the loops' page) and empty | yes |
| **The pick made against the placed size** (`HOTCAP` 9,228) instead of `HOTBYTES` | the 38 spare bytes, and no failed builds | the constant must follow the hot bank's code, as `HOTBYTES` did (the build fails loudly if it is too big) | yes |
| The three together, with the current ranking (set T) | 95 -> 104 images | | measured: nothing (rp10) |
| The man's block packed tighter (a page is filled with the best subset of his rectangles: 72 bytes of padding in 2,576; the others' padding is 10) | up to about 50 | a better packing search in `mksp.py` | no |
| An alignment that is never drawn not stored (objects that sit on the map's grid are only ever at one) | 144 bytes in the current set, 338 in the new one (the sucker 180, the stone door 96) | code in the hot bank's record building (the image is found before its alignment is known: `q_locate`, then `dp_new`): a missing rectangle must fall back to the sheet, with its colour table: about 30 bytes and a new way through a path every plot takes. The alignment is the playthrough's, not a property of the object: a wrong guess must still draw | no |
| A rectangle that is part of another's bytes placed inside it | 48 | a search in `mksp.py` | no |
| The man's rare palettes (&35, &38) served by his block | 1,400 (they leave the set anyway) | a third and fourth state of `mx_go`, which re-colours 2,576 bytes (about 60,000 cycles) each change (he changed between &3E and &33 twice in 101,301 loops; how often &35 and &38 come and go was not measured) | no |
| Images kept for flips that never occur | 0: the unit of the set is already one way round, and up-down is free | | |
| The 6 bytes of tables an image | 127 x 2 if the two alignments' addresses were made from one | code in `q_locate` | no |
| The "51 free" after the timed code | 0: it is the thunks | | |

The tightenings alone are worth almost nothing with the old ranking (nine more of its next-best images: rp10 moves
-0.13% on the worst windows and nothing else). Their worth is that the heavy scenes' images come in without the mean's
going out.

## 6. The builds, measured

`bench/rpvar.sh NAME USEFILE [SP_X=V ..]`: the use file installed, `./build.sh`, `hot/tcheck.py`, `hot/ebtest.py`,
`gate/h/pslot_t.mjs`, `SHEET=0 gate/h/jcal.mjs` (0 wrong in every variant), then `bench/wm.sh NAME rp0`. Never shown: 0
in all.

| build | set | images | mean random | worst windows | own worst 1% | own worst 0.1% | ops half drawn |
|---|---|---|---|---|---|---|---|
| rp0 | the current set | 95 | 3.149 | 4.958 | 10.975 | 13.438 | 1.26% |
| rp10 | T: the current ranking, tightened | 104 | 3.150 (+0.03%) | 4.952 (-0.13%) | 10.957 (-0.17%) | 13.438 (0) | 1.24% |
| rp8 | A+: every draw equal | 121 | 3.143 (-0.19%) | 4.914 (-0.88%) | 10.969 (-0.06%) | 13.438 (0) | 1.18% |
| rp11 | B+: weighted by the loop's fields | 121 | 3.140 (-0.29%) | 4.910 (-0.97%) | 10.957 (-0.17%) | 13.625 (+1.40%) | 1.15% |
| rp12 | X+: b with the windows' loops left out | 118 | 3.148 (-0.04%) | 4.930 (-0.56%) | 11.012 (+0.34%) | 13.438 (0) | 1.16% |
| rp9 | C+: heavy frames only | 124 | 3.175 (+0.83%) | 4.899 (-1.20%) | 10.696 (-2.55%) | 13.000 (-3.26%) | 1.15% |
| rp5 | D+: one vote each | 125 | 3.148 (-0.03%) | 4.900 (-1.17%) | 10.683 (-2.66%) | 13.062 (-2.79%) | 1.15% |
| **rp6** | **E+: the mean five votes, the heavy three** | **121** | **3.139 (-0.34%)** | **4.905 (-1.07%)** | **10.739 (-2.15%)** | **13.125 (-2.33%)** | **1.09%** |
| rp13 | split half: ranking e without the windows, from the odd-thousand pieces only | 118 | 3.141 (-0.27%) | 4.930 (-0.57%) | 10.950 (-0.23%) | 13.375 (-0.47%) | 1.06% |

Earlier builds on half the data (the 44 odd pieces, before the endgame's were harvested): rp1 (b, no tightening)
-0.38% / -0.68% / +0.34% / +0.47%, torn 1.10%; rp2 (d, no tightening) -0.11% / -1.19% / -3.00% / -3.72%, 1.05%; rp3 (c)
+0.78% / -1.17% / -3.23% / -4.19%, 1.01%; rp4 (d, tightened) -0.08% / -1.35% / -3.06% / -2.79%, 1.03%. rp7 (b on all the
pieces at `LAM` 0: 127 images, 380 bytes unused) -0.05% / -0.87% / +0.40% / +1.40%, 1.25%.

Reading it:
- The mean of the random windows is 5,873 loops and moves by 0.15% between sets that the model calls equal there (A+
  and X+: +192 and +160 cycles a loop, -0.19% and -0.04%). Differences under 0.3% there are not findings.
- a and b (the brief's first two) improve the worst windows by 0.9% and leave the heaviest loops where they were:
  weighting by fields is not enough to reach them, because the worst 1% of loops are only 3.4% of the fields.
- c reaches them and pays 0.8% of the mean for it. d does not pay; e gains at both ends and is the only set
  that improves all four figures.
- The man is not hurt by losing his rare palettes: his ops half drawn 25 -> 28 of 11,780 (0.21% -> 0.24%), his lateness
  1.25 -> 1.26 fields; all ops' lateness 1.16 fields in both.

**rp6 beyond the windows:**

| | rp0 | rp6 | |
|---|---|---|---|
| the playthrough in 99 pieces, 98,104 loops: mean / own worst 1% / 0.1% | 3.256 / 9.659 / 12.510 | 3.247 / 9.387 / 12.357 | -0.27% / -2.81% / -1.22% |
| the same outside the windows (82,717 loops) | 3.095 / 9.423 / 12.048 | 3.087 / 9.141 / 11.855 | -0.25% / -2.99% / -1.60% |
| loops 88,001 on (the endgame, 11,456 loops) | 4.088 / 11.548 / 13.273 | 4.034 / 11.130 / 13.364 | -1.32% / -3.61% / +0.68% |
| the windows, the base's own worst 1% (161 loops), like for like | 10.975 | 10.205 | -7.02% |
| B1 (not the playthrough: section 2) | 2.594 / 6.330 / 7.852 | 2.598 / 6.337 / 7.852 | +0.18% / +0.11% / 0 |

**How much is fitted.** rp6 is picked on the pieces and the windows and measured on them. The split-half build rp13
(ranking e without its window terms, from the 50 odd-thousand pieces) measured on the 49 even-thousand pieces it never
saw: mean 3.270 -> 3.270 (+0.02%), own worst 1% 9.236 -> 9.166 (-0.75%), 0.1% unchanged; outside the windows 0 / -1.05% /
+0.22%; the endgame's even pieces -0.56% / -5.70% / 0. On the same even pieces rp6 gives -0.33% / -1.09% / 0. So a pick
that has not seen a stretch still takes about 1% off its heavy loops and nothing off its mean; the rest of rp6's gain
is from having seen the scene. That is the nature of the thing (a scene's heavy loops are heavy because of the objects
in it, and the hot set either has their images or not), and the argument for picking on the whole playthrough
rather than a sample: the scenes are the game's, and any player meets them.

## 7. Gates on the recommended build (rp6; the copy's tree is left as this build)

| gate | result |
|---|---|
| `hot/tcheck.py` | 256 instructions, 23 branches, 26 indexed: 0 wrong (the timed code did not move: `KP_TB` &BC98) |
| `hot/ebtest.py` | 20,000 plots: 0 wrong |
| `node gate/h/pslot_t.mjs` | 1,040 slots timed: 0 not of their length |
| `SHEET=0 node gate/h/jcal.mjs` | units, slots, screen bytes, queue: 0 wrong |
| `bench/wm.sh rp6 rp0` | above; torn 1.09% (limit 1.38%), never 0 |
| `gate/whole.sh 3000` | GATE PASS 3,000 loops, 3.04 fields a loop; pictures 0 wrong; pfid PASS |
| `gate/edge.sh rp 301 312 4` | 12 seeds, 0 not clean |
| `bench/vbuild.sh rp6` + `gate/posab.sh rp6` (reference traces: the live tree's `b2-basev-tn`, read only) | 112 positions, 34,382 loops; 0 not identical. The VWM=1 `GAME.rom` has the reference's own md5 |

Not run: the whole-recording gates (`gate/all.sh`, `gate/whole.sh` at 115,570), the save proofs, uiflow, the sound
gate. Nothing they test was touched (the game, the tile and spr banks and main memory are byte for byte the same; the
hot bank's untimed code is the same source assembled 36 bytes higher, behind the longer tables; its timed code is at the same
addresses), but the merge
should run them. E19's note applies: **rerun `gate/pfid.sh` on the merged build** (it passed here inside
`gate/whole.sh 3000`; its margin is thin and this is a speed-up).

## 8. Recommendation

Install **E+** (rp6): `hot/hotuse.json` = ranking e, `hot/mksp.py` with `HOTCAP` 9,228, `LAM` 20, `DEDUP`, `ROOMS` as its
defaults (`RP.patch`). 121 images of 82 sprite-and-palette pairs: 8,840 bytes of rectangles, 8,592 once the identical
ones are stored once, 8,500 in `sp_data` and 174 in the two rooms, 726 of tables: 9,226 of 9,228; 2 bytes free
before the timed code.

It is a small result at the mean (-0.3%, at the edge of what the windows can resolve) and a real one where the
directive points: -2% at each run's own worst 1%, -3% over the whole playthrough's worst 1%, -7% on the loops that
were the worst before, with tearing down from 1.26% to 1.09%. It does not get the project's missing 2% at the mean:
the mean loop has 881 cycles left on the sheet, in 662 kinds of image.

To carry with it:
- `HOTCAP` is now the constant to retune when the hot bank's code changes size (9,228 = the 9,190 in use + the 38
  spare); the old `HOTBYTES` path is kept (`SP_CAP=0`).
- The sample is one playthrough. B1's +0.18% is what the pick costs a game that does not go where the playthrough
  goes; a second route through the game would say how much of the heavy end is the route's.
- `docs/memory-map.md`, `REPORT.md` and `tools/mapreport.py` say 95 images, "38 + 51 free" and a gap at &82AF: 121, 2
  (the 51 never were), and none (both spare runs are data now).
- `hot/hotuse.py` should go or be rewritten on `bench/rpan.py`'s logs; `PLOG`'s size columns are dead.

Next, if more is wanted from the hot set: the unused alignments (338 bytes, a dozen more small images, for about 30
bytes of code); the sheet's per-draw overhead itself (959 cycles before a byte is
drawn, and 315 more to build the record, against 571 and 0: the colour table's search and the span's staging through the
thunk), which is paid by every one of the 660 kinds that will never be hot.

## 9. Files (in the copy)

| file | what |
|---|---|
| `RP.patch` | `diff -u` against `FILE.orig0` of `hot/mksp.py`, `bench/mkblog.py`, `hot/hotuse.json` |
| `hot/mksp.py` | `HOTCAP`, `LAM`, `DEDUP`, `ROOMS` (and `SP_CAP`, `SP_LAM`, `SP_DEDUP`, `SP_ROOMS`, `SP_HOTUSE` in the environment for trials; `SP_CAP=0 SP_LAM=0 SP_DEDUP=0 SP_ROOMS=0` with `hot/hotuse.json.orig0` is the old pick exactly: 95 images, 8,620 bytes); `mksp.py pick` prints the set |
| `hot/hotuse.json` | ranking e: for each image `bytes` = its benefit x 10^6 (the name is `mksp.py`'s) |
| `bench/mkblog.py` | `RP=1`: the study's four loggers (without it, as before) |
| `bench/rpb1.sh`, `bench/rppt.sh` | B1 and the playthrough in pieces with the loggers |
| `bench/rpan.py` | logs -> one row an image drawn (`build/stage/bench/rp-pt.npz`, `rp-win.npz`, `rp-b1.npz`, `rp-ptodd.npz`) |
| `bench/rprank.py` | the cost model, the benefits, the use files (`build/stage/bench/rk1/`: `rank.json`, `hotuse-{a,b,bx,c,d,e,f}.json`; `rkodd/` for the split half; `rk0/` the first half's) |
| `bench/rppick.py`, `bench/rptab.py` | each ranking's set against the current one; this document's tables (`rk1/tables.md`) |
| `bench/rpvar.sh` | a variant built, checked and measured (`build/stage/bench/rpvar-NAME.txt`) |
| `bench/rpptan.py` | fields a loop over the pieces (`PIECES=even` / `odd`) |
| `build/stage/rp/pos`, `posall` | the harvested positions; all 99 |

To do it again after a change to the blitter: `bench/snap.sh rp0; RP=1 bench/wm.sh rp0 rp0; bench/rppt.sh rp0
$PWD/build/stage/rp/posall 1000 7 $(seq 1000 1000 98000)`; `bench/rpan.py` on each set; `bench/rprank.py PT.npz WIN.npz
OUT`; `bench/rpvar.sh NAME OUT/hotuse-e.json`.

# Part 2: the code placement (hot = the game bank, cold = main memory)

Measured after the merge (windows, fields a loop): P35 (the game's cold groups) 3.095 / 4.848 -> 3.095 / 4.846;
E24 (`vw_make`'s long way) 3.077 / 4.815 -> 3.073 / 4.811. The move is small because a routine in main memory costs
only its non-zero-page cycles again: all 5,177 bytes of the game's cold code that runs at all would save about
154 / 235 cycles a loop. "Handlers hot unless proven dead" cannot be met in full: 27 cold handler groups run somewhere
in the profiles (1,957 bytes; bringing all back would save 45 / 67 cycles a loop) and the bank has 69 bytes free;
the four that pay most are back (coronium, cannon, worm, explosion_type_00); dead in every profile:
handle_chatter_active's group and the green_slime / mysterious_weapon / yellow_ball group.

What follows is the analysis as delivered (its "before" is the build after the byte grind, P34).

# A: the placement re-pick (prof-by on tree-by; source copy src0.6502)

## Bottom line
- The game's own cold code runs **483 / 755 cycles a loop** in main memory (random / worst); moving every byte of it that runs (5,177 bytes) would save only about **154 / 235**. Of that, mx_sync's call (32) and rd_map (19 / 20) page banks and must stay.
- With the bank's 745 spendable bytes shared with part B, the pick is **341 bytes of game code (`A-placement.diff`, tags only) + `main/vwe.6502` (151 bytes, `A-glue-vwe.diff`)**: about **108 / 139 cycles a loop** less. Part B's 05 takes mx_sync's test into the bank as well (23 / 23, 24 bytes).
- The other direction is finished: only 37 bytes of whole blocks in the bank run at most 0.03 times a loop in all five grind profiles and prof-by (`hotrare.py`): scream (20), plot_sprite_resize_if_teleporting (5), convert_to_coronium_boulder (5), handle_explosion_type_80 (3), no_imp_gift (3), scroll_screen (1). Not worth a tag.
- "Handlers hot unless proven dead" cannot be met in full: 27 cold handler groups run somewhere (1,957 bytes; moving all saves 45 / 67). Four are picked (105 bytes); the table lists the rest with their executions in every profile. Dead in all seven columns: handle_chatter_active's group (61 bytes) and handle_green_slime / handle_mysterious_weapon / handle_yellow_ball's (114).

## Main memory's 1 MHz code, before and after (cycles a loop, random / worst)
| what | before | after the pick | bytes to the bank | note |
|---|---|---|---|---|
| game cold blocks picked | 133 / 216 | 0 (91 / 148 in the bank) | 341 | `A-placement.diff`: saves 42 / 68 |
| mx_sync's test | 62 / 62 | 0 | 24 | B 05: saves 23 / 23 |
| mx_go (was p_mx_go), rd_map | 78 / 77 | 78 / 77 | - | MUST stay: they page banks |
| the other game cold blocks | 210 / 400 | 210 / 400 | (4,700) | would save about 62 / 115 more |
| **game cold, total** | **483 / 755** | **288 / 477** | | |
| glue: main/vwe.6502 (vw_make's long way) | 189 / 201 | 0 (122 / 130 in the bank) | 151 | `A-glue-vwe.diff`: saves 67 / 71 |
| glue: main/redraw.6502 | 84 / 81 | 84 / 81 | (280) | pages nothing; would save 35 / 34: next in line if bytes appear |
| glue: main/wpub.6502 (lw_pp) | 53 / 59 | same | - | MUST stay: runs in the interrupt with the playfield bank paged |
| glue: sd_1, sq_del, sd_x (game/sndg.6502's main-memory part) | 179 / 325 | same | - | the sound queue; the live tree has already taken sq_del into the bank |
| glue: gfxc, sndc | 3 / 16 | same | | |
| **cold area &0518-&27FF, total** | **991 / 1,437** | **607 / 958** | **516** | |
| elsewhere in main memory: low &0400 (lw_kbd 248: the keyboard hides every bank), &2800+ (the interrupt's stub, the sound driver, lowsd) | 1,694 / 2,434 | same | - | MUST stay |

"A move saves" is each instruction's measured 1 MHz ticks less its cost in the bank (program cycles 1, main-memory data cycles 2, 0.45 allowed for the phase wait): about a third of the cycles, not half, because zero-page and stack cycles cost the same in both places (`cold.py`).

## What `A-placement.diff` moves (33 hunks, `; Area:` lines only: `diff` of the two files without their tag lines is empty)
compare_extra_with_a_and_f, get_biggest_velocity, get_biggest_of_a_and_y, return_sign_as_01_or_ff (75 bytes: 17 / 41); move_up, or_extra_with_0f, use_booster, double_acceleration, play_whistle_1/2, whistle_sound, play_whistle_sound (73: 9 / 9); handle_coronium_crystal, handle_coronium_boulder, no_explosion, coronium_on_player, no_damage_from_coronium (51: 4.5 / 2.9); handle_explosion_type_00 (23); handle_cannon (19: 3.1 / 1.6); set_object_x_y_tx_ty_to_square_x_y (19); does_it_collide_with_bullets(_2) (18); make_firing_erratic_at_low_energy (17); do_we_have_a_target (16); convert_object_to_range(_a) (12); handle_worm (12); compare_extra_with_1_and_f (6). Groups are closed under fall-through and relative branches (`place.py`), made with tools/retag.py from the mirror build's block list.

Verified by mirror build (`bld.sh`, as before): streams accepts it (no error line), bank 805 -> 464 free, cold 114 -> 455 free. With the glue move: 313 free. With all of part B as well (`all-new.6502`, `LAYOUT=layout-new.6502`): **69 free**, cold 627 free; VWM=1 assembles (107 free).

## `A-glue-vwe.diff` (against main/layout.6502: one INCLUDE moved)
main/vwe.6502 says its 150 bytes "are worth more to code that runs every object": true when the bank was full. It runs in a third of the loops at 1 MHz (189 / 201 cycles a loop), is entered from the bank (`JMP vm_ep` in game/gfx.6502, and `JMP vm_st` from main/redraw.6502) and pages nothing itself (its `JSR TH_SPDRAW` is the thunk plot_object uses). Not sure of: nothing I ran exercises it; the gate must.

## Data: what the bank would save on main-memory tables (`dataplace.py`, not in the diff)
| table | bytes | reads a loop | saves | why not |
|---|---|---|---|---|
| object_gravity_flags | 101 | 23 / 34 | 32 / 47 | a stray type reads 154 bytes past it, and object_palette_lookup's strays read into it: needs 255 bank bytes with a copy of the tail and a copy left in main memory, or the whole run object_sprite_lookup .. background_palette_lookup (700 bytes: 52 / 82) |
| object_handler_lo, _hi | 512 | 18 / 28 | 26 / 41 | 0.06 a byte |
| sound_channel_counters, sound_duration(_low), ... | 45 | 20 / 49 | 33 / 80 | P20 put them in main memory for the spr bank's units (`ASSERT sound_duration < &8000`) |
| background_sprite_lookup, _y_offset_lookup | 128 | 7 / 13 | 12 / 21 | inside the 276 bytes object_handler_table_h's strays read |
| background_wall_y_start_base_lookup | 64 | 3.7 / 6.7 | 3.7 / 6.7 | movable alone; small |
| background_wall_y_start_lookup, background_objects_data_offset, _type_offset | 61 | 8.7 / 16 | 12 / 22 | the first is read up to 23 bytes past its 40, into the next two: the three move together or not at all, and what follows them changes: not sure it is safe |
object_gravity_flags is the best use of the next 255 bytes, ahead of any more handler code.

## Every cold code group that runs (or holds a handler), by cycles saved a byte
| group (first labels) | bytes | run in main memory: cycles a loop | a move saves | most-run instruction, executions a loop: whole recording / e17b random / e17b worst / B4 / B2 / by random / by worst | handler | picked |
|---|---|---|---|---|---|---|
| mx_sync | 45 | 84.6 / 82.3 | 31.7 / 30.9 | 1.023 / 1.038 / 1.044 / 1.015 / 1.032 / 1.038 / 1.044 |  | MUST STAY (pages a bank) |
| rd_map | 42 | 55.0 / 57.1 | 19.2 / 19.9 | 0.354 / 0.462 / 0.479 / 0.953 / 0.425 / 0.462 / 0.479 |  | MUST STAY (pages a bank) |
| compare_extra_with_a_and_f, get_biggest_velocity, get_biggest_of_a_and_y, return_sign_as_01_or_ff | 75 | 53.4 / 129.1 | 16.9 / 40.9 | 0.494 / 0.607 / 1.563 / 0.879 / 0.862 / 0.607 / 1.563 |  | **yes** |
| convert_object_to_range, convert_object_to_range_a | 12 | 3.8 / 8.5 | 1.7 / 3.8 | 0.004 / 0.142 / 0.335 / 0.154 / 0.189 / 0.142 / 0.335 |  | **yes** |
| set_object_x_y_tx_ty_to_square_x_y | 19 | 6.0 / 7.3 | 2.2 / 2.6 | 0.113 / 0.120 / 0.146 / 0.117 / 0.129 / 0.120 / 0.146 |  | **yes** |
| move_up, or_extra_with_0f, use_booster, double_acceleration ... | 73 | 31.4 / 30.4 | 8.9 / 8.5 | 0.245 / 0.362 / 0.372 / 0.633 / 0.345 / 0.362 / 0.372 |  | **yes** |
| handle_cannon | 19 | 8.7 / 4.5 | 3.1 / 1.6 | 0.318 / 0.288 / 0.149 / 0.399 / 0.200 / 0.288 / 0.149 | handle_cannon | **yes** |
| do_we_have_a_target | 16 | 2.5 / 5.8 | 0.7 / 1.7 | 0.039 / 0.069 / 0.160 / 0.218 / 0.099 / 0.069 / 0.160 |  | **yes** |
| compare_extra_with_1_and_f | 6 | 0.8 / 3.3 | 0.2 / 0.7 | 0.005 / 0.031 / 0.123 / 0.059 / 0.052 / 0.031 / 0.123 |  | **yes** |
| does_it_collide_with_bullets_2, does_it_collide_with_bullets | 18 | 2.6 / 5.5 | 0.9 / 1.9 | 0.002 / 0.054 / 0.123 / 0.035 / 0.070 / 0.054 / 0.123 |  | **yes** |
| handle_flask, handle_flask_full, handle_hover_ball, handle_hover_ball_invisible ... | 88 | 17.1 / 33.9 | 4.2 / 8.9 | 0.452 / 0.759 / 0.644 / 0.332 / 0.692 / 0.759 / 0.644 | L43AD, handle_flask, handle_flask_full ... |  |
| make_firing_erratic_at_low_energy | 17 | 2.5 / 3.7 | 0.9 / 1.4 | 0.073 / 0.086 / 0.123 / 0.124 / 0.096 / 0.086 / 0.123 |  | **yes** |
| handle_coronium_crystal, handle_coronium_boulder, no_explosion, coronium_on_player ... | 51 | 14.8 / 9.6 | 4.5 / 2.9 | 0.000 / 0.203 / 0.131 / 0.000 / 0.162 / 0.203 / 0.131 | handle_coronium_boulder, handle_coronium_crystal | **yes** |
| o_c22, handle_bird_red, handle_bird_invisible, handle_bird ... | 192 | 24.9 / 57.9 | 6.6 / 15.4 | 0.292 / 0.329 / 0.658 / 0.477 / 0.422 / 0.329 / 0.658 | handle_bird, handle_bird_invisible, handle_bird_red ... |  |
| take_damage, no_daze, no_protection_suit, suit_working ... | 112 | 11.2 / 21.8 | 4.2 / 8.3 | 0.090 / 0.100 / 0.206 / 0.069 / 0.100 / 0.100 / 0.206 |  |  |
| handle_worm | 12 | 1.7 / 2.2 | 0.6 / 0.8 | 0.000 / 0.060 / 0.076 / 0.000 / 0.048 / 0.060 / 0.076 | handle_worm | **yes** |
| o_b24, door_palettes, o_b16, handle_maggot ... | 189 | 29.7 / 39.3 | 8.8 / 11.6 | 0.078 / 0.145 / 0.187 / 0.617 / 0.144 / 0.145 / 0.187 | handle_maggot |  |
| handle_explosion_type_00 | 23 | 4.6 / 5.9 | 1.1 / 1.4 | 0.003 / 0.210 / 0.267 / 0.519 / 0.179 / 0.210 / 0.267 | handle_explosion_type_00 | **yes** |
| count_objects_of_type_a_in_stack | 9 | 1.0 / 2.7 | 0.2 / 0.6 | 0.001 / 0.029 / 0.076 / 0.102 / 0.058 / 0.029 / 0.076 |  |  |
| mark_this_object_for_removal | 10 | 1.0 / 3.6 | 0.2 / 0.7 | 0.003 / 0.022 / 0.082 / 0.070 / 0.048 / 0.022 / 0.082 |  |  |
| store_velocities_in_stack | 11 | 0.5 / 2.6 | 0.2 / 0.8 | 0.004 / 0.013 / 0.065 / 0.044 / 0.036 / 0.013 / 0.065 |  |  |
| fire_weapon, fire_icer, fire_pistol, reduce_weapon_energy ... | 95 | 7.1 / 14.6 | 2.8 / 5.7 | 0.078 / 0.097 / 0.133 / 0.192 / 0.100 / 0.097 / 0.133 |  |  |
| can_we_pick_up_object | 12 | 1.9 / 2.1 | 0.5 / 0.6 | 0.020 / 0.068 / 0.076 / 0.004 / 0.049 / 0.068 / 0.076 |  |  |
| enemy_fire_velocity_calculation, create_child_object | 199 | 8.2 / 38.7 | 2.8 / 13.3 | 0.031 / 0.044 / 0.198 / 0.406 / 0.104 / 0.044 / 0.198 |  |  |
| change_angle_if_wall_collision | 11 | 0.5 / 2.5 | 0.1 / 0.6 | 0.000 / 0.017 / 0.087 / 0.000 / 0.033 / 0.017 / 0.087 |  |  |
| setup_bullet_velocities, setup_bullet_velocities_with_velocities | 39 | 2.2 / 9.3 | 0.5 / 2.1 | 0.018 / 0.017 / 0.073 / 0.064 / 0.040 / 0.017 / 0.073 |  |  |
| handle_fluffy, handle_active_grenade, grenade_still_active, grenade_still_ticking | 158 | 19.1 / 21.6 | 5.4 / 6.1 | 0.111 / 0.112 / 0.157 / 0.083 / 0.135 / 0.112 / 0.157 | handle_active_grenade, handle_fluffy |  |
| handle_frogman_red, handle_frogman_cyan, handle_frogman_green, not_touching_player ... | 109 | 5.8 / 12.6 | 2.2 / 4.4 | 0.078 / 0.145 / 0.217 / 0.617 / 0.153 / 0.145 / 0.217 | handle_frogman_cyan, handle_frogman_green, handle_frogman_red ... |  |
| get_object_x_y_to_tx_ty | 250 | 23.6 / 47.2 | 4.9 / 10.1 | 0.440 / 0.250 / 0.577 / 0.698 / 0.424 / 0.250 / 0.577 |  |  |
| zero_velocities | 7 | 0.5 / 1.1 | 0.1 / 0.3 | 0.014 / 0.018 / 0.041 / 0.029 / 0.026 / 0.018 / 0.041 |  |  |
| o_b8b | 23 | 1.9 / 1.9 | 0.6 / 0.6 | 0.027 / 0.029 / 0.030 / 0.011 / 0.029 / 0.029 / 0.030 |  |  |
| handle_remote_control, handle_energy_capsule, handle_destinator, handle_giant_wall | 88 | 8.0 / 8.1 | 2.3 / 2.3 | 0.224 / 0.282 / 0.280 / 1.123 / 0.255 / 0.282 / 0.280 | handle_destinator, handle_energy_capsule, handle_giant_wall ... |  |
| switch_effects_table, handle_switch, switch_not_pressed, can_object_trigger_switch ... | 195 | 11.5 / 16.7 | 3.6 / 5.2 | 0.387 / 0.126 / 0.204 / 0.387 / 0.226 / 0.126 / 0.204 | handle_switch |  |
| o_b7 | 37 | 2.7 / 2.5 | 0.9 / 0.8 | 0.016 / 0.047 / 0.044 / 0.070 / 0.045 / 0.047 / 0.044 |  |  |
| set_object_velocities | 11 | 0.7 / 0.8 | 0.2 / 0.2 | 0.013 / 0.017 / 0.022 / 0.046 / 0.019 / 0.017 / 0.022 |  |  |
| keep_within_range, keep_within_range_rts | 24 | 1.4 / 2.1 | 0.3 / 0.5 | 0.010 / 0.026 / 0.040 / 0.081 / 0.033 / 0.026 / 0.040 |  |  |
| o_y23 | 10 | 0.1 / 0.9 | 0.0 / 0.3 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.003 / 0.026 |  |  |
| o_b14 | 30 | 1.8 / 1.9 | 0.5 / 0.5 | 0.000 / 0.023 / 0.024 / 0.000 / 0.010 / 0.023 / 0.024 | p_sx_4E23 |  |
| o_y10 | 20 | 0.6 / 0.9 | 0.3 / 0.4 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.013 / 0.018 |  |  |
| handle_engine_thruster, turn_thruster_off | 101 | 2.3 / 6.1 | 0.7 / 2.0 | 0.308 / 0.048 / 0.037 / 0.084 / 0.039 / 0.048 / 0.037 | handle_engine_thruster, p_sx_4C1D |  |
| handle_red_bullet | 7 | 0.0 / 0.3 | 0.0 / 0.2 | 0.000 / 0.000 / 0.024 / 0.000 / 0.010 / 0.000 / 0.024 | handle_red_bullet |  |
| mark_stack_object_as_teleporting | 14 | 0.6 / 0.6 | 0.2 / 0.2 | 0.013 / 0.013 / 0.013 / 0.000 / 0.013 / 0.013 / 0.013 |  |  |
| handle_nest | 100 | 3.9 / 7.2 | 0.9 / 1.8 | 0.133 / 0.103 / 0.114 / 0.000 / 0.071 / 0.103 / 0.114 | handle_nest |  |
| enemy_fire, in_enemy_fire | 63 | 0.9 / 4.2 | 0.2 / 1.2 | 0.004 / 0.005 / 0.025 / 0.051 / 0.013 / 0.005 / 0.025 |  |  |
| handle_explosion_type_40, handle_explosion_type_c0, explode_object, explode_without_sound ... | 47 | 0.5 / 3.2 | 0.1 / 0.9 | 0.003 / 0.009 / 0.054 / 0.032 / 0.027 / 0.009 / 0.054 | handle_explosion_type_40, handle_explosion_type_c0 |  |
| o_b12 | 31 | 1.1 / 1.1 | 0.4 / 0.4 | 0.016 / 0.016 / 0.016 / 0.003 / 0.016 / 0.016 / 0.016 |  |  |
| o_b17 | 24 | 0.6 / 1.2 | 0.2 / 0.3 | 0.000 / 0.010 / 0.020 / 0.030 / 0.016 / 0.010 / 0.020 |  |  |
| o_b20 | 20 | 0.2 / 1.1 | 0.1 / 0.3 | 0.000 / 0.003 / 0.019 / 0.006 / 0.007 / 0.003 / 0.019 |  |  |
| handle_background_object_from_data | 16 | 0.2 / 0.7 | 0.1 / 0.2 | 0.000 / 0.009 / 0.032 / 0.003 / 0.016 / 0.009 / 0.032 | handle_background_object_from_data |  |
| o_y24, q_y24 | 17 | 0.0 / 1.1 | 0.0 / 0.3 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.021 |  |  |
| o_y04 | 41 | 0.7 / 1.8 | 0.2 / 0.6 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.006 / 0.020 |  |  |
| o_y05 | 12 | 0.2 / 0.5 | 0.1 / 0.2 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.008 / 0.018 |  |  |
| o_y03 | 19 | 0.5 / 1.0 | 0.1 / 0.3 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.007 / 0.014 |  |  |
| o_y07, no_target_27e7, no_second_find, no_absorb_find ... | 76 | 1.7 / 3.5 | 0.5 / 1.0 | 0.005 / 0.012 / 0.022 / 0.005 / 0.013 / 0.012 / 0.022 |  |  |
| reset_gun_aim, raise_gun_aim, lower_gun_aim, display_gun_particles ... | 46 | 0.8 / 2.7 | 0.2 / 0.6 | 0.012 / 0.017 / 0.056 / 0.075 / 0.028 / 0.017 / 0.056 |  |  |
| o_b11 | 31 | 0.2 / 1.3 | 0.1 / 0.4 | 0.002 / 0.004 / 0.023 / 0.017 / 0.009 / 0.004 / 0.023 |  |  |
| o_b5 | 38 | 1.2 / 0.4 | 0.6 / 0.2 | 0.015 / 0.033 / 0.010 / 0.005 / 0.006 / 0.033 / 0.010 |  |  |
| o_y09, not_player4 | 20 | 0.5 / 0.5 | 0.2 / 0.2 | 0.014 / 0.015 / 0.015 / 0.006 / 0.014 / 0.015 / 0.015 |  |  |
| o_b9 | 28 | 0.3 / 1.4 | 0.1 / 0.3 | 0.000 / 0.004 / 0.017 / 0.003 / 0.007 / 0.004 / 0.017 |  |  |
| handle_tracer_bullet | 13 | 0.0 / 0.6 | 0.0 / 0.2 | 0.000 / 0.000 / 0.029 / 0.000 / 0.016 / 0.000 / 0.029 | handle_tracer_bullet |  |
| pick_up_object, drop_object, throw_object | 82 | 2.1 / 2.3 | 0.5 / 0.6 | 0.021 / 0.066 / 0.072 / 0.004 / 0.047 / 0.066 / 0.072 |  |  |
| handle_red_slime, no_red_drop, no_red_drop2 | 60 | 0.9 / 1.0 | 0.4 / 0.4 | 0.000 / 0.013 / 0.014 / 0.000 / 0.005 / 0.013 / 0.014 | handle_red_slime |  |
| o_b2 | 69 | 1.4 / 1.7 | 0.4 / 0.4 | 0.012 / 0.019 / 0.022 / 0.007 / 0.016 / 0.019 / 0.022 |  |  |
| flash_palette, flash_palette_eor | 14 | 0.0 / 0.4 | 0.0 / 0.1 | 0.000 / 0.000 / 0.009 / 0.975 / 0.008 / 0.000 / 0.009 |  |  |
| o_y06, dws_wn, leave_supporting | 49 | 1.7 / 0.0 | 0.9 / 0.0 | 0.000 / 0.052 / 0.000 / 0.069 / 0.027 / 0.052 / 0.000 |  |  |
| o_b6a | 25 | 0.3 / 0.5 | 0.1 / 0.1 | 0.000 / 0.011 / 0.018 / 0.095 / 0.017 / 0.011 / 0.018 |  |  |
| o_b23 | 23 | 0.1 / 0.4 | 0.0 / 0.1 | 0.003 / 0.003 / 0.009 / 0.015 / 0.005 / 0.003 / 0.009 |  |  |
| o_b1 | 94 | 0.9 / 1.1 | 0.4 / 0.5 | 0.011 / 0.018 / 0.023 / 0.022 / 0.021 / 0.018 / 0.023 |  |  |
| handle_gargoyle | 27 | 0.0 / 0.5 | 0.0 / 0.2 | 0.000 / 0.000 / 0.014 / 0.032 / 0.019 / 0.000 / 0.014 | handle_gargoyle |  |
| o_b19 | 21 | 0.2 / 0.3 | 0.1 / 0.1 | 0.000 / 0.004 / 0.005 / 0.052 / 0.005 / 0.004 / 0.005 |  |  |
| o_c39 | 15 | 0.0 / 0.3 | 0.0 / 0.1 | 0.000 / 0.000 / 0.006 / 0.003 / 0.002 / 0.000 / 0.006 |  |  |
| swap_direction | 7 | 0.1 / 0.1 | 0.0 / 0.0 | 0.003 / 0.003 / 0.005 / 0.006 / 0.005 / 0.003 / 0.005 |  |  |
| do_wind_motion_hot | 23 | 0.6 / 0.0 | 0.2 / 0.0 | 0.192 / 0.011 / 0.000 / 0.059 / 0.000 / 0.011 / 0.000 |  |  |
| o_b3 | 37 | 1.0 / 0.0 | 0.3 / 0.0 | 0.250 / 0.013 / 0.000 / 0.064 / 0.001 / 0.013 / 0.000 |  |  |
| elk_ssk_blk | 16 | 0.1 / 0.2 | 0.0 / 0.0 | 0.001 / 0.002 / 0.003 / 0.001 / 0.002 / 0.002 / 0.003 |  |  |
| mark_stack_object_for_removal | 9 | 0.1 / 0.1 | 0.0 / 0.0 | 0.000 / 0.002 / 0.002 / 0.000 / 0.002 / 0.002 / 0.002 |  |  |
| o_c37 | 22 | 0.1 / 0.2 | 0.0 / 0.1 | 0.003 / 0.001 / 0.005 / 0.006 / 0.003 / 0.001 / 0.005 |  |  |
| o_y20, q_y20 | 29 | 0.1 / 0.3 | 0.0 / 0.1 | 0.000 / 0.001 / 0.003 / 0.001 / 0.002 / 0.001 / 0.003 | p_sx_3E33, p_sx_3E3E |  |
| o_b22 | 16 | 0.1 / 0.1 | 0.0 / 0.0 | 0.000 / 0.002 / 0.003 / 0.001 / 0.002 / 0.002 / 0.003 |  |  |
| o_c23, o_b15a | 66 | 0.0 / 0.4 | 0.0 / 0.1 | 0.000 / 0.001 / 0.004 / 0.000 / 0.001 / 0.001 / 0.004 |  |  |
| store_object, store_object_five_pockets, pocket_object, actually_retrieve_object | 113 | 0.5 / 0.4 | 0.2 / 0.2 | 0.003 / 0.006 / 0.004 / 0.001 / 0.007 / 0.006 / 0.004 |  |  |
| teleport_player, mark_this_object_as_teleporting | 50 | 0.2 / 0.2 | 0.1 / 0.1 | 0.001 / 0.002 / 0.003 / 0.007 / 0.002 / 0.002 / 0.003 |  |  |
| fireball_palettes, o_c21 | 47 | 0.0 / 0.3 | 0.0 / 0.1 | 0.000 / 0.000 / 0.003 / 0.000 / 0.001 / 0.000 / 0.003 |  |  |
| o_c30c | 16 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.002 / 0.004 / 0.003 / 0.000 / 0.002 |  |  |
| retrieve_object | 7 | 0.0 / 0.0 | 0.0 / 0.0 | 0.001 / 0.001 / 0.001 / 0.000 / 0.001 / 0.001 / 0.001 |  |  |
| o_c24 | 36 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.002 / 0.002 / 0.000 / 0.005 / 0.002 / 0.002 |  |  |
| scroll_viewpoint, store_teleport, fix_teleport_last | 77 | 0.2 / 0.2 | 0.1 / 0.1 | 0.001 / 0.002 / 0.002 / 0.003 / 0.002 / 0.002 / 0.002 |  |  |
| accelerate_object | 168 | 0.0 / 0.5 | 0.0 / 0.2 | 0.000 / 0.000 / 0.003 / 0.000 / 0.001 / 0.000 / 0.003 |  |  |
| o_y22 | 21 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.002 |  |  |
| store_stack_pointer_and_pull_in_tertiary_object | 8 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.001 / 0.001 / 0.003 / 0.000 / 0.001 / 0.001 |  |  |
| o_y08 | 21 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.001 / 0.002 / 0.001 / 0.000 / 0.001 |  |  |
| generate_lightning, add_weapon_discharge, add_weapon_discharge_y_velocity | 9 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.002 / 0.004 / 0.003 / 0.000 / 0.002 |  |  |
| o_c35 | 25 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.001 / 0.001 / 0.000 / 0.000 / 0.001 / 0.001 |  |  |
| o_b10 | 27 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.001 / 0.001 / 0.000 / 0.001 / 0.001 / 0.001 |  |  |
| clawed_robot_minimum_energy_lookup, o_c28a | 22 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.001 / 0.004 / 0.001 / 0.000 / 0.001 |  |  |
| o_c32 | 21 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| unused_object_handler | 87 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.003 / 0.000 / 0.004 / 0.000 / 0.003 | unused_object_handler |  |
| o_y01 | 21 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| handle_cannonball | 3 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_cannonball |  |
| handle_death_ball_blue | 3 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_death_ball_blue |  |
| o_b18, bullet_particle_colour_table, handle_crew_member, crew_pal_go ... | 200 | 0.1 / 0.1 | 0.0 / 0.0 | 0.000 / 0.001 / 0.002 / 0.000 / 0.001 / 0.001 / 0.002 | handle_crew_member, handle_triax |  |
| o_b4 | 38 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| flash_screen_background | 5 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_c20a | 18 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | p_sx_4328 |  |
| change_to_weapon, transfer_energy | 70 | 0.0 / 0.0 | 0.0 / 0.0 | 0.001 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| toggle_door_locked_state | 44 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_b13 | 33 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_c20b, handle_maggot_machine | 92 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.012 / 0.000 / 0.000 / 0.000 | handle_maggot_machine |  |
| o_y30, pk_age | 20 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| reduce_weapon_energy_high | 12 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_c12a | 38 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.012 / 0.000 / 0.000 / 0.000 |  |  |
| handle_mysterious_weapon, handle_green_slime, unfed_slime, handle_yellow_ball | 114 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_green_slime, handle_mysterious_weapon, handle_yellow_ball ... |  |
| handle_chatter_active, no_enemies_for_chatter, no_chatter_song, no_whistle2 | 61 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_chatter_active |  |

