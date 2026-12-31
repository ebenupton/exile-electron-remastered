# Report: the tidy build (port4) against the baseline (`port` @ `5968c52`)

Date: 2026-12-27. Disc image: `dist/exile-electron.ssd` is **fin40** (md5 7b4a5334986f439746ac105831c03f24, tag `fin40`), and the same file for the card as `dist/debug/FOR-THE-CARD-fin40.ssd`, the only card image. Beside it `dist/exile-electron-fin39.ssd`, `-fin38.ssd` and `-fin37.ssd` (in dist/debug too, `fin37-the-trials-pair.ssd`: the image to compare the redraw trial with, which is built on it). `dist/exile-electron-fin35.ssd`, `-fin34.ssd`, `-fin31.ssd`: **all three have the fault described under fin37**; `-fin24s.ssd`, `-fin24.ssd`, `-fin12.ssd` have not. **fin18 to fin39 have the fault described under fin40** (objects at the view's edge not brought to life).

## fin40, installed (27 December): every square that comes into view brings its objects to life

The coordinator's ruling, not the user's. In Exile a switch, a door, a creature's nest or an item lying in the map comes to life when its square comes into view. Since fin18 a third of the squares coming into view did not (scripted pans, walks and flights: fin39 missed 469 of 1,683 columns and rows; the original's own camera and the old port miss none). Their objects came later, if the man was within three or four squares of them, or not at all: a transporter switch five squares east was never listed in twelve tries. Two causes: P89's slip in the path for every entering square (fin18-fin24; E93 cured it in fin31), and from fin31 on (E85) the original's one-strip rule applied to a view that follows the window's aim, which does not move as the original's camera does. Now (E102) a square crossed from anywhere but a square's edge, or on both axes at once, or by a whole square, or downwards, goes to the path that brings every entering square to life. Gate `gate/enter.sh`, 62 scenes: fin40 misses none of 1,677; fin39 fails it.

**What changes in play**: objects at the edge come to life as in the original, so the game is not the one fin39 played: creatures and items fin39 left asleep wake (the man is moved at B2 place 27000, as with the original's camera; the view keys' gate was given more places to test from, by the coordinator's ruling). The view keys' pan is not changed (-2..+1 across: the user's own rule).

**The time** (product builds, loops both play alike; 95% ranges):

| fin40 against | set | mean loop | worst 1% | fastest quarter |
|---|---|---|---|---|
| fin39 | B2 | +0.44% (0.37 to 0.53) | +0.63% (-0.08 to 1.51) | -0.1% |
| | windows | +0.45% (0.34 to 0.56) | +0.96% (0.08 to 1.92) | -0.1% |
| fin13 (the user's yardstick) | B2 | -14.5% | -13.1% | -4.2% |
| | windows | -15.6% | -15.5% | -3.6% |
| | the whole recording (measuring build) | -12.4% | -12.1% | |

Inside the limits for one build (0.5%, 1.0%), with little to spare. A first form that ran the general path in every loop the view moved cost +0.9% and was not installed. Particles lost on the screen 872 (fin39 920, fin13 819). The man's slip: all motion down 17.5 to 17.2 lines a second, across 6.6 to 6.4 pixels; falls 32.8 to 31.3. Every gate and the whole audit pass in one run, but what fails on fin39 too, line for line. **Emulator only.**

**Not a fault**: the moving fireball at the lake door goes through rock in the original too (its handler moves it without the walls: game/orig.6502 handle_moving_fireball); the port's view, a square narrower, drops it one square sooner to the man's west.

## fin39, installed until fin40 (26 December): a lost field put right

fin38 and one thing (E101): if the picture ever loses a field (the interrupts off for half a field or more), the window is at its place again within six fields of the loss's end, and the view does not move. Before, it could stay a line too high and too low by turns until the window's next jump: a minute and more. The only cause known was cured in fin37; this is for causes not known. Forced in the emulator, 36 losses of 0.3 to 32 fields on three scenes: all come right; fin37 does not in 10 of 24. **Emulator only; never tried on a real machine.**

Installed on the coordinator's ruling, not the user's: it costs a little time and shows nothing in ordinary play.

**The time** (product builds, the loops both play alike; minus is faster; 95% ranges):

| fin39 against | set | mean loop | worst 1% | fastest quarter |
|---|---|---|---|---|
| fin38 | B2 | +0.13% (0.10 to 0.16) | +0.21% (-0.48 to 0.92) | |
| | windows | +0.15% (0.10 to 0.19) | +0.42% (-0.31 to 1.03) | |
| fin37 | B2 | +0.48% (0.37 to 0.61) | **+1.08%** (0.22 to 1.78) | -0.1% |
| | windows | **+0.55%** (0.42 to 0.68) | +0.63% (0.16 to 2.08) | +0.1% |
| **fin13** (the user's yardstick: 5% off the worst loops, the fastest no more than 5% slower) | B2 | -14.8% (-16.0 to -13.7) | **-13.5%** (-16.4 to -11.5) | **-4.0%** |
| | windows | -15.9% (-17.2 to -14.8) | **-16.3%** (-18.5 to -11.6) | **-3.4%** |
| | the whole recording (measuring build) | -12.7% | -14.0% | |

Each build is inside the limits for one build (0.5% on the mean, 1.0% on the worst 1%); **the two together, fin38 and fin39 over fin37, are a little over them in two places** (bold in the fin37 rows).

Particles lost on the screen 920 (fin38 931, fin37 2,042, fin13 819). The man's slip over the 220 scenes as fin37's: all motion down 17.6 to 17.5 lines a second, across 6.7 to 6.6 pixels; falls 0.5 better, diagonals down 0.8 worse (21.9 to 22.7). Every gate and the whole audit pass in whole runs, but what fails on fin37 and fin38 too, line for line (evenness against fin24; the outputs that differ from fin13 by design).

## fin38, installed until fin39 (26 December): fewer particles lost

When four or more requests for particles wait, the game's loop has not run for four fields already and enough of the field is left, five more of the particles' own steps are done in the time the drawing leaves (E99). **Emulator only**, over the 220 scenes, product builds, against fin37:

| | particles lost on the screen, as played | the mean loop, B2 / windows | the worst 1%, B2 / windows |
|---|---|---|---|
| fin13 | 819 | | |
| fin37 | 2,042 | 0 | 0 |
| **A, installed as fin38** (not in a loop of 4 fields or more) | **931** | +0.35% / +0.40% | +0.86% / +0.21% |
| B (5 fields or more) | 848 | +0.40% / +0.47% | +1.08% / +0.56% |
| C (7 fields or more) | 818 | +0.45% / +0.53% | +1.26% / +0.98% |
| the limits | 819 | +0.5% | +1.0% |

**The shortfall**: fin38 loses 112 more than fin13, the aim. By the share of what is asked for the two cannot be told apart (1.81% and 1.58%; the difference -0.37 to +0.79 points). None of six variants met the aim and the limits together; A is the one inside every limit. **For the user to overrule: B or C, for the time they cost.**

**The judder** over the same scenes: as fin37's, but diagonals slip back a little more downwards (21.9 to 22.5 lines a second, +0.0 to +1.2) and all motion down 17.6 to 17.7. **The sound**: the same writes in the timing-neutral run (939); in real play, as between any two builds whose loops fall differently, 7.5% of the sounds begin a field later and 8.0% sooner, 0.008 of a field sooner on the mean. All gates pass, but what fails on fin37 too, line for line (evenness against fin24; the outputs that differ from fin13 by design). The audit named one instruction that only the product's runs reached (the last of 32 like copies, spr `kf_cr`); it has its own check now, `hot/kfcrtest.py`.

## fin37, installed until fin38 (26 December): fin35 with a rare but bad fault cured

**The fault** (E100): the picture's window not shown for up to 32 fields (0.6 seconds) and then a line too high and too low by turns, until the window next jumps: 65 seconds in the one run that showed it. In **every build from fin25 to fin36**, so in the installed fin31, fin34 and fin35; fin24, fin24s and earlier have not got it. It came in with E75 (whole rows of large images left to the slot below the window). That slot has room for 145 units of work; with exactly 128 left, three rows of the giant wall were let in at a cost of 129, the count of the room went round from 0 to 255, and the slot was given more than it can draw. The game's own giant wall does it, if something else took 17 units first in the same field. **Never seen in play or in any run of an installed build**: found on 26 December by a fresh seed of the edge test, on the trial image below.

**fin37 is fin35 and that cure, nothing else**: six bytes changed, none added, no timed code. Over the 220 scenes every loop takes the same fields as fin35's; the sounds begin in the same fields; the same particles are refused (2,042: fin38 is for that). All gates pass; what fails is what failed on fin35, line for line (evenness against fin24, the outputs that differ from fin13 by design).

**New gates**: `hot/roomtest.py` (the room, every value 0 to 255 against every kind of row: 596,448 cases, and 29,776 of the game's images; fin35 fails in one case, room 128 and cost 252); `gate/ledger.sh` (the slot's work never more than it can draw: 79,671 slots over the scenes and the whole recording, the fullest 289 of 290; the faulty trial fails it); the edge test on 180 seeds, not 60.

**Also looked at**: whether each drawing's charge is at least its time. Over the 220 scenes on fin35: 107,348 drawings, none over, 5.7 units (of 32 microseconds) in hand at the least. fin36, the particle build, was refused for this: its edge test failed on images the game does not have (a large one upside down), and its cost was over the limit on the product builds.

**Emulator only**: nothing of this has been seen or tried on a real machine.

## A loss not reported until now: particles refused (found 25 December; in every installed build since fin15, fin35 among them)

The game asks for its particles (jetpack, explosions, plasma, stars ...) through a queue of eight, which the picture's spare slots empty. When it is full a request is lost. **Asked for on the screen and lost**, in real time over B2's 112 positions (**emulator only**; the range is from resampling the scenes):

| | the same game, loop for loop (measuring builds): 51,150 asked | as played (products): 51,550 asked |
|---|---|---|
| fin13 | 737, 1.4% (0.5 to 2.7) | 819, 1.6% |
| fin24 | 2,125, 4.2% (2.0 to 7.0) | |
| fin31 | 1,715, 3.4% | |
| fin35 (and fin37, the same) | 1,636, 3.2%: +1.8 points on fin13 (+0.9 to +2.7) | 2,042, 4.0%: +2.4 points (+1.3 to +3.6) |

More than half are stars. Most are in some twenty busy scenes (72209, 68541, 53906). Two steps brought it: **fin15** (loops a tenth shorter: the same requests, less time: 789 -> 1,319) and **fin21** (E67: particles are moved every three loops even while requests wait: 930 -> 2,098). E67 was not for nothing: without it each particle stood still longer.
**The cures, on the same game** (refused on the screen; time against fin35, mean and worst 1%; each particle standing still for 12 fields or more, share of its time in the eleven busiest scenes), for the user to overrule:

| | refused | mean | worst 1% | still |
|---|---|---|---|---|
| fin13 | 737 | | | 25.2% |
| fin35 | 1,636 | 0 | 0 | 16.4% |
| E98, chosen for fin36, which was refused (three particle units in the tail from four waiting) | 655 | +0.42% | +0.9% | 16.5% |
| E98, cheaper (two units) | 722 | +0.34% | +0.6% | 20.6% |
| the sound's work in the tail instead (dropped: 18% of sounds begin a field later) | 754 | +0.22% | +0.8% | 15.4% |

The figures first given (fin13 1.5%, fin35 4.7%) were not alike: since P92 the newer builds count requests off the screen as well. The gate that should have seen it runs in the measuring mode, whose queue has time to empty; bench/pdrops.sh and pdrops.py are the real-play gate now.

## For the user to try: the man redrawn between loops (a trial image, not installed)

`dist/debug/TRIAL-redraw-all-motion-on-fin37.ssd` (bfe928688fbcb5b91a3fce60d889cdad; build heldall4, tag trial-redraw-on-fin37; 26 December): fin37, and between two of the game's loops the man is drawn again where the window has moved to, so that on the screen he stands while the background goes by. Drawing only: the game does not know. (The image of 25 December has the fault of fin25 to fin36 and is renamed `FAULTY-do-not-use-redraw-all-motion.ssd`.)

How far he slips back a second on the 220 recorded scenes (199 of them with motion enough to compare; **emulator only**), against fin37, with the 95% range of the difference:

| | fin37 | trial | difference |
|---|---|---|---|
| all motion, down, lines | 17.6 | 14.8 | -2.8 (-3.8 to -1.9) |
| all motion, across, pixels | 6.7 | 6.2 | -0.6 (-0.9 to -0.3) |
| falls, down | 33.4 | 25.2 | -8.2 (-11.6 to -4.8) |
| climbs, down | 34.9 | 29.7 | -5.2 (-7.7 to -3.1) |
| fast across | 29.0 | 20.2 | -8.9 (-12.3 to -5.2) |
| diagonal, down | 21.9 | 19.0 | -2.9 (-5.7 to -0.7) |
| reversing, down | 11.8 | 7.5 | -4.2 (-9.3 to -0.5) |
| slow across | 7.6 | 7.8 | +0.2 (-0.2 to +0.6): no gain |
| diagonal, across | 18.3 | 19.1 | +0.8 (-0.3 to +1.9): no gain |

**The price, against fin37 on the loops both play alike** (product builds): the mean loop +2.2% (+1.8 to +2.6; B2) and +1.9% (+1.6 to +2.3; windows); the worst 1% +1.5% (+0.3 to +2.3) and +0.6% (+0.1 to +2.7); longest 16 fields in both. More than the 0.5% and 1.0% allowed for an installed build.

Passed: no flicker in any set; state identical over 115,570 loops and 112 positions; the edge test's 180 seeds; the room test; the ledger (79,327 slots, the scenes and the whole recording); all 68,123 particles on the screen in the strict gate, and in real play 1,790 refused for fin37's 2,042 (the difference -1.28 to +0.08 points: no worse); sound; start; &7E07; 56,057 pictures, 0 wrong, 3,111 with him moved. Not run on it: the save proofs, the controls, the disc's menus, the long-loop gate, the memory audit; the real machine.

## fin35, installed until fin37 (25 December, evening; HAS THE FAULT of the first section): fin34 with one rare flicker cured

- **The fault, in fin34 and before**: the store of ready-made images could give nothing with a place just come free; the image was then drawn from the sheet, which for two explosions changing colour together takes longer than a field has: one field with a part missing. No test set of fin34's shows it; a trial build with other timing did (docs/engine-patches.md E96). In 75,310 loops of the recording the store gave nothing twice, both times by this.
- **The game's output is fin34's**, event for event over the whole recording; the state identical. Judder: nothing in it is changed; fin34's figures below stand.
- **Speed against fin34**, the loops both play alike: B2 mean 0.0%, worst 1% -0.6%; windows 0.0%, 0.0%; longest 16 in both. Loops of ten fields or more are 44 for 39 and 40 for 34, of eight or more 245 for 261: some nines have become tens and other loops shorter; no scene's total is longer by more than a field where they differ.
- Every gate passes, and what stands from fin34 (evenness, targets, fin24's long loops) stands. Not run on the real machine.
- **The memory audit was mended**: it named some places by labels of the wrong bank, so a few things had been approved under wrong names. Each was looked at again under its own; nothing was wrong. A build known bad (fin30) still fails it.

## fin34, installed until fin35 (HAS THE FAULT of the first section; 25 December, afternoon): a little less judder in diagonals

How far the man slips back on the screen against his own motion, a second (220 recorded scenes; the range is the measure's noise: which scenes were taken; **emulator only**):

| | fin24 | fin31 | fin34 | fin34 less fin31 |
|---|---|---|---|---|
| diagonals, across, pixels | 15.3 | 22.3 | 18.3 | -4.0 (-6.1 to -2.2) |
| diagonals, down, lines | 15.7 | 24.3 | 22.3 | -2.0 (-3.7 to -0.4) |
| all motion, across | 10.9 | 7.0 | 6.7 | -0.4 (-0.6 to -0.1) |
| all motion, down | 14.4 | 18.4 | 17.6 | -0.8 (-1.2 to -0.4) |

- No kind of motion is worse than fin31 beyond the noise. Falls, climbs and level flight are as they were.
- **fin31's report did not say that it is worse than fin24 up and down and in diagonals by this measure**, for its evener scroll. fin34 wins back part of it. The rest is that he is drawn once a loop while the window steps every field: only drawing him again between his places takes it away, at a price (NOTES.md: the trials; not in this build).
- Slow scrolls across are no evener: 0.137 of a column (fin31 0.136, fin24 0.113).
- Speed against fin31, product builds, the loops both play alike: B2 mean 0.0%, worst 1% +0.1%; windows 0.0%, -0.2%; longest loop 16 in both.
- Every gate passes, but as with fin31: evenness in slow scrolls across fails against fin24 (accepted), the scroll's targets differ from fin13's by design, and five sets are worse than fin24 in long loops (for information).
- The memory explainer and map are fin31's: not made again for fin34, whose changes are in the tile bank's tail (docs/engine-patches.md E94).
- Not run on the real machine.

## fin31, installed until fin34 (HAS THE FAULT of the first section; 25 December, morning)

**What is new for the player, against fin24s:** long falls and climbs scroll evenly instead of in bursts; the man is followed as he moves and judders half as much against the picture in slow scrolls across; no displayed field in any of the test sets has a sprite with a part missing (fin24s: one); the black bars' byte, &7E07, is kept at zero (its price: that one
byte, line 7 of one cell, is black where the window shows it); the two faults below are cured. The real machine's start glitch stays cured.

**Speed, on the product builds, over the loops both play alike** (the windows 58%, B2 44%, B4 71% of the set):

| fin31 against | mean | worst 1% of loops | longest loop | loops of 10 fields or more, same loops |
|---|---|---|---|---|
| fin13, B2 / windows | -15.3% / -16.5% | -13.7% / -16.8% | 10 (12) | 3 (13) / 3 (24) |
| fin24, B2 / windows | +0.4% / +0.4% | -1.1% / -1.4% | 10 (11) | |

The whole recording (the measuring build, loop for loop; it does not count what the window's place costs): mean 2.323 (fin24 2.330, fin13 2.654), worst 1% 5.26 (5.45, 5.91), most 9 (9, 9).

**Every gate passes on this image.** Four gates had to be mended in the night, each with a build known bad still failing it: the particle requests, the long loops, the start, the pictures (&7E07). New ones: the player's controls, memory and paths (gate/audit.sh), the requests' and the placements' lists.

**What a pass does not show:**
- The long loops are held to fin13. Held to fin24, five of the sets are worse as they stand (the measuring build's scenes: 43 loops of 10 or more for 33): the games differ in the product's sets, and on the same loops the worst 1% is better, but fin24 is the better there by that count.
- Two loops are allowed as exceptions, each measured from one state in three builds: a fall down a shaft (16 fields; the 26 loops in 258 fields, fin24 267, fin13 335) and a stop at 72,569 that every build has (38 fields in all three).
- In a view the player has moved away the window may rest up to a square from where fin24's would: with the view moved two up he can be just out of sight where fin24 shows half of him.
- One field alone without a step of the scroll while it is behind: 3.5% of fields (fin24 0.05%), by design: the last lines of a scroll go at half pace.
- Not run on the real machine yet.

## Faults in fin24 and fin24s, installed until fin31 (found and cured 25 December)

1. **What should appear as its square comes into view may not** (P89, the bytes' round of 24 December; fin24, fin24s and fin25 to fin30). When the window lags behind, main/redraw.6502 works out which squares have entered it, to run their handlers. Entered with X = 1 it is right; since P89 X came as &FE, and it judged every square by old
   spans and wrote its own over &3C0-&3C9. On the 6502 model, with the X that came, it misses all that entered in 2,032 of 2,032 moves; fin13's, and fin31's with any X, are right in every one (gate/entered.py). The stores were seen in the installed image itself. No scene was found in which something failed to appear.
2. **A new game after another (F7, then F0) in one session has dead view keys, a camera that re-centres itself again and again, and wrong pocket state** (also in fin13; the same bytes are in fin12's image). The first game after the disc is loaded is right.
3. One particle request of the 68,123 on the screen is lost in the whole recording (fin12 179, fin13 4; fin31 as fin25: none is allowed).

## For the user to overrule: evenness against wobble in slow scrolls across

The window now goes as the man does, not as the original's camera. On the same loops of the same game, scrolls across of 0.15 to 0.3 columns a field:

| | fin24 | fin30 (fin31's camera) |
|---|---|---|
| the window's unevenness over five fields, columns (the best possible 0.07) | 0.12 | 0.13 to 0.15 |
| the man's reversals on the screen, a second | 12.05 | 6.18 |
| their size, pixels | 1.46 | 1.37 |
| pixels gone back, a second | 17.6 | 8.5 |

The coordinator has accepted it on the second to fourth lines. Falls, the same way: unevenness 1.29 -> 0.82 lines, the longest standstill 14 to 19 -> 5.5 fields.

## Withdrawn (25 December)

These were given for fin26 and fin27 and are wrong. They came from the measuring build, in which the game keeps its own camera's views and draws by them, so that what a window that follows the man costs in objects drawn did not show:

| said | withdrawn; the product builds, over the loops both play alike (bench/same.py) |
|---|---|
| fin27 against fin13: worst 1% of loops 10.1% better, mean 12.2% better | worst 1% 4.2% worse in B2, 2.2% worse in the windows; mean 12.2% and 13.2% better |
| fin27 against fin24: mean +0.5%, worst 1% +0.5 to +0.9% | mean +4.4%, worst 1% +20% (B2); +4.6%, +22.5% (windows) |
| "the window cannot alter the game's course" | it does: the screen decides what the game sees. In B2 fin24 stays on fin13's course for 33,896 loops of 34,008, fin27 for 13,772 |

fin27 also did not obey the player's view keys, and left the window up to 26 columns and 54 lines off after a teleport, a death or a new game's start. It was never installed. **Every speed claim against fin24 or fin13 is from now on bench/same.py's, on the product builds.**

## fin24s: the glitch of the real machine cured (24 December, night)

fin24 with one change (docs/engine-patches.md E81): the display start's two bytes are written 60 us earlier, clear of the point at which a real ULA takes them. The user, with the cure on: "Cure works". Through every gate on its own tree: the whole recording's state and pictures,
the four save proofs, taint, lateness, 60 edge seeds, the tools, sound, the long loops, the start's own gate (at three places a ULA may take it). Loops, lag and pauses are fin24's to the digit (B1 mean 2.330, worst 1% 5.452, longest 9).
**What it does not pass is what fin24 did not**: FLICK, one field (B2 53000, loop 249; seen again in the pieces). Known besides: 1.5% fewer particles at 53906; 91 still fields while behind.
Not in it: the scroll's bursts and the leak at &7E07, both next.

## The short of it

- **Speed: past the 10% target on every benchmark set.** Windows -12.52% mean random, -14.00% worst windows, -16.78% own worst 1%,
  -15.02% own worst 0.1%. The whole recording in real time (B1), the one that missed before: -10.76% mean, -10.76% own worst 1%, -10.91% own worst 0.1%.
- **The heaviest loops gained most**, as asked: the ten worst loops go from 113 fields at the baseline to 91 (-19.3% in cycles).
- **Every gate passes on the exact final build**, whose image is byte for byte the one in `dist/`.
- **Flicker: more than three quarters of it is gone, over two rounds.** Displayed fields that show a sprite with a part missing: windows 389 -> 71, B2 838 -> 202, B4 21 -> 1. The fifth round
  gave the medium sprites buffers in the hot bank; the sixth made the buffers one pool that also holds the boulder. The boulder still flickers, for one display at a time instead of two or
  three: it is held, but there is not yet the time to redraw it. See "The sixth round".
- **One figure is at its limit**: the windows' own worst 1% is 0.6% up on the last build as counted in fields, and 0.1% down in cycles.

## Measurement against the baseline (fields a loop)

| | baseline 5968c52 | fin7 (last report) | port4 now | change from the baseline |
|---|---|---|---|---|
| 108 windows, mean random | 3.426 | 3.068 | 2.997 | -12.52% |
| 108 windows, mean worst windows | 5.387 | 4.803 | 4.633 | -14.00% |
| windows, own worst 1% | 11.957 | 10.627 | 9.950 | -16.78% |
| windows, own worst 0.1% | 14.562 | 13.125 | 12.375 | -15.02% |
| windows, most fields in a loop | 16 | 14 | 14 |  |
| B2 (112 underground positions) mean / own 1% / 0.1% | 4.098 / 10.976 / 13.676 | 3.689 / 9.821 / 12.265 | 3.571 / 9.297 / 11.676 | -12.85% / -15.30% / -14.62% |
| B4 (30 endgame positions) mean / own 1% / 0.1% | 6.248 / 13.568 / 16.000 | 5.442 / 12.000 / 14.750 | 5.250 / 11.341 / 13.500 | -15.97% / -16.42% / -15.62% |
| B1 (whole recording, real time) mean / own 1% / 0.1% | 2.789 / 6.515 / 8.287 | 2.544 / 6.198 / 7.678 | 2.489 / 5.814 / 7.383 | -10.76% / -10.76% / -10.91% |
| timing-neutral free cycles, whole recording | 3,199,657,853 | 2,905,273,249 | 2,857,116,915 | -10.71% |
| positions never shown | 0 | 0 | 0 |  |
| most loops late, all updates / the man's | 1 / 1 | 1 / 1 | 1 / 1 |  |
| ops half drawn (the baseline's figure is the coordinator's bar) | 1.38% | 1.06% | 0.19% (the man's 0.03%) |  |

**B1, like for like.** B1 is played by a measuring build that works the view out every loop, where the product does in a third of them. Profiled over the whole recording: that work costs
1,062 cycles a loop in the baseline's measuring build and 1,126 in this one (at fin9), against 376 and 398 in the two products (random windows). So the measuring build carries 686 extra
cycles in the baseline and 728 here: **none of the gain comes from it; it hides a little.** With the extra taken out of both (at 12,160 cycles of the game's time a field) B1's mean reads
2.789 -> 2.489 becomes 2.733 -> 2.429: **-11.1%**, against -10.76% as measured. The last report guessed the opposite; the guess was wrong. What is true is that about 0.6 points of the step from fin7's -8.81% were E32 giving back a handicap
of about 200 cycles a loop that E6 and E9 had put on this side's measuring build alone.

## The ten worst loops, before and after

Fields each loop takes (its cycles / 40,000 in brackets). Field counts are whole and flip on small timing changes: the last column, the foreground logic timing-neutral, is exact.

| loop | scene | baseline | E28 (start of this round) | now | logic, cycles: baseline -> now |
|---|---|---|---|---|---|
| 01 | quake-vscroll | 14 (13.85) | 11 (11.16) | 11 (10.92) | 86,617 -> 82,047 (-5.3%) |
| 02 | hscroll-crowd | 13 (13.09) | 11 (11.02) | 11 (11.00) | 99,430 -> 95,497 (-4.0%) |
| 03 | still-crowd | 12 (12.02) | 11 (10.91) | 9 (9.08) | 110,249 -> 95,079 (-13.8%) |
| 04 | vscroll-draw | 10 (9.85) | 8 (8.06) | 8 (8.03) | 62,223 -> 58,190 (-6.5%) |
| 05 | quake-hscroll | 10 (10.07) | 9 (9.13) | 9 (9.15) | 78,214 -> 73,159 (-6.5%) |
| 06 | quake-diag | 10 (10.11) | 9 (9.14) | 9 (9.03) | 80,917 -> 75,844 (-6.3%) |
| 07 | vscroll-ai | 11 (10.97) | 9 (9.07) | 9 (8.95) | 87,544 -> 77,922 (-11.0%) |
| 08 | logic-wall-ai | 12 (12.00) | 10 (10.25) | 8 (8.06) | 103,338 -> 80,573 (-22.0%) |
| 09 | sheet-draw | 10 (10.03) | 9 (8.96) | 8 (8.10) | 74,705 -> 77,328 (+3.5%) |
| 10 | quake-flood | 11 (11.02) | 10 (9.80) | 9 (8.90) | 83,420 -> 76,764 (-8.0%) |
| **sum** | | **113** (113.0) | 97 (97.5) | **91** (91.2) | 866,657 -> 792,403 (-8.6%) |

## What was kept in this round

Each committed on its own, state-identical on the 112 positions (P52 and P53: but for dead scratch), measured in order; windows' mean random / mean worst / own worst 1%.

| step | what | after it |
|---|---|---|
| start (E28) | | 3.043 / 4.765 / 10.460 |
| P42-P44 | 215 game-bank bytes freed (the key stubs, a memo table and a helper to main memory) | 3.050 / 4.773 / 10.466 |
| P45-P47 | far objects rejected before the angle and distance; the line of sight's water test skipped when it cannot matter | 3.047 / 4.762 / 10.342 |
| E29 | the dry plot's fast accept, one axis at a time | 3.039 / 4.741 / 10.236 |
| P48, E30, E31, P49 | small ones; the earthquake's rectangle; the redraw's row test | 3.038 / 4.739 / 10.236 |
| P50, E32, E33 | `vw_make`'s long way whole in the game bank; the sheet loop rewritten | 3.029 / 4.721 / 10.193 |
| E34 | small ones in the hot bank and the sheet span's set-up | 3.026 / 4.715 / 10.180 |
| E35-E37, P51, P52 | the palette copy initialised; particle requests refused earlier; **a suck's cheap tests before its line of sight (dead scratch)** | 3.020 / 4.699 / 10.112 |
| P53 | thirteen stores nothing reads (dead scratch; twelve since P57) | 3.006 / 4.675 / 10.068 |
| P54 + E38 | the fire key keeps the few-keys way | 3.006 / 4.673 / 10.031 |
| P55 + E39 | the placement climb; the palette turn out of the hot bank, four more hot images | 3.003 / 4.665 / 10.031 |
| P56 | the line of sight's start square kept | 2.999 / 4.658 / 9.882 |
| P57 | P53's fault put right | 3.001 / 4.661 / 9.932 |
| **round four:** P58 + E40 | the glue's paged halves in the game bank | 2.999 / 4.658 / 9.901 |
| **round five:** E42 | the buffers: medium sheet images made hot when published | 2.997 / 4.641 / 9.888 |
| **round six:** E43 | one pool for them and the boulder | the table above |

## Dropped, with the numbers

| what | why |
|---|---|
| random wind's early exit (finding 25, approved as dead scratch) | not dead: it would leave `angle` stale, and a bullet's trail and some particle kinds read it. No proof, so no patch; 2,775 cycles forgone in W01 |
| the sheet's cost model (gt-ws 06) | own worst 1% +0.31%, 0.1% +0.50% |
| the window's catch-up at 12 lines, not 8 (gt-wk 04) | the ten loops 93 -> 95 fields, own worst 0.1% +1.01%, and more scroll lag (mean -0.12%) |
| gt-h2's step 04 (five handler groups back in the bank) | superseded by the climb: the bytes earn more elsewhere |

## The eighth round: no flicker, the worst loops, nothing given for them

The goal, in the user's words: "zero flickers anywhere, performance up by another 5% on the worst loops without sacrificing more than 5% on the fastest loops ... no other sacrificing (including audio) to get there". The reference is the last round's build, fin13. The build reported here is **fin24, commit 50ec5b5. It is installed as an INTERIM build** (`dist/exile-electron.ssd`, tag `fin24`; fin12's image is kept as `dist/exile-electron-fin12.ssd`). It misses two things: one known flicker (the flicker gate fails by one update), and the scroll pauses for two or three fields running 7 times in the scroll set, which fin13 never does. Both below.

| the long loops, by set | fin13: longest / of 10 fields or more / own worst 1% | now | own worst 1% |
|---|---|---|---|
| 108 windows | 14 / 95 / 9.94 | 11 / 12 / 8.46 | -14.8% |
| B2, 112 underground positions | 14 / 101 / 9.34 | 11 / 13 / 7.90 | -15.4% |
| B4, 30 endgame positions | 14 / 105 / 11.27 | 12 / 22 / 9.68 | -14.1% |
| the playthrough in 45 pieces | 36 / 69 / 8.06 | 36 / 14 / 6.93 | -14.0% |
| B1, the whole recording | 9 / 0 / 5.91 | 9 / 0 / 5.45 | -7.7% |

(The two loops of 36 fields in the pieces are the game's own, the same in fin12 and fin13.) B1's mean is 12.2% down (2.654 to 2.330 fields). The lightest quarter of the windows' loops is 6.6% faster taken build by build, 10.6% like for like: the fastest loops gained too.

- **Flicker: one update in 288,508 (windows, B2, B4, B1, the playthrough's pieces), so the zero gate FAILS.** It is the boulder of B2's scene 53000, loop 249, seen in two of the sets: one column past a map square's edge and cut by the scroll's edge, so that its two parts have different lines (30 and 32). Drawn in two runs it takes 232 units; the longest gap has 192. fin23,
  the build before, did not meet that position. fin12 shows 71 such fields in the windows, 202 in B2 and 1 in B4.
- **How.** An update is begun only in a gap of the display that is proven to hold it; else it waits. That needed three things: a true bound of what each image costs; whole images drawn by a queue in the fixed-time slot below the window at 20 cycles a line, with nothing padded; and ready-made copies of every image too dear to draw from the sheet.
- **What that nearly cost.** The wait was at first as long as the scrolling took to catch up. The windows were 15% better and hid it; the whole recording had 45 loops of 11 to 30 fields that fin13 does not have, and its worst 1% was 12% WORSE. Two builds that had passed nearly everything were refused for it. Now a wait ends within four fields by
  construction, and the long loops of all five sets are a gate.
- **"Can you reorder the queue rather than waiting?"** Built twice, before the render queue and on top of it: no gain either time (mean +0.2%, waits the same within 2%). What waits is an update too long for the gap, and there is seldom a shorter one behind it that would have fitted. Branches `reorder`, `reorder2`.
- **The game's own logic** gave most of the speed: 37 patches (P60 to P96), above all work whose result nobody used (the largest: the original's look-ups of the squares that enter the screen, which here the display bank draws by itself).
- **A teleport** takes 13 fields, not 25.

### Not met: "zero flickers anywhere"
Two pairs of 16 x 32 images can still take longer than the longest gap (192 units of 64 cycles) in some places; the first of them did, once, in fin24's runs. Measured on the model over random positions (`hot/gianttest.py`):

| | in full view | cut by the scroll's edge | most |
|---|---|---|---|
| the boulder, moving | 0 to 0.35% of positions too long | 2 to 7% | 277 |
| the maggot machine changing colour, twice every 64 loops while on the screen | about 10% (95% before this round) | 20 to 29% | 312 |

What each would take:
- **Both, by one means: draw the old and the new image in one pass.** Taking the old off and putting the new on touches the same bytes twice; a line loop that works out both together touches them once, about 40% less time (estimated from the loop's cycle counts, not built). The boulder moving by a few lines needs a loop that reads its image at two lines at once; the machine needs its two colours' images side by side, which
  the pool now has. About 150 to 200 bytes of the hot bank (estimated), which is full: some 3 or 4 ready-made images fewer, 0.1% of speed or so.
- **The machine alone, more simply:** one ready-made image that is the difference of its two colours, drawn once at each change: about 130 units, always inside the gap. Some 60 to 80 bytes (estimated).

### Files changed outside port4
One of the night's helpers ran the tile bank's build without telling it where port4's own copy of the engine is. That rebuilt seven generated files in `~/exile/elkgame/build/pfw` at 01:43 on 24 December: `elk.bin`, `.dbg`, `.lbl`, `.lst`, `.map`, `.o` and `defines`. The directory is ignored by git and no source was touched.
Only the baseline's build (`~/exile/port/pf/build.sh`) uses them, and it runs `make` there first with the same options. What was rebuilt is what the baseline was made from: its bank of 15 December differs from the new `elk.bin` in three small segments, by 10, 6 and 2 bytes, exactly where and by as many bytes as port4's own bank differs from port4's own file: those are the places the image tool
fills in. Nothing needs doing.

### What was given for it, item by item, against fin13
| | fin13 | fin24 | |
|---|---|---|---|
| scroll: lines behind, mean | 0.704 | 0.665 | better |
| ... 16 lines or more behind | 0.37% of fields | 0.47% | slightly worse |
| ... columns behind, mean a field | 0.083 | 0.100 | the same summed over the scenes (16,600 and 16,700), in 17% fewer fields |
| ... standing still while behind | 41 fields of 200,483, never two running | 91 of 166,778; two or three running 7 times | **worse**: the window is held for an update the game waits for (E69) |
| particles moved a field, 108 scenes, 3 seeds a build | | +19% in all | lower in no scene by more than the seeds differ |
| particles made a field | | +19% in all | 1.5% lower in one scene |
| particles moved a loop | | -3% in all | 21 scenes lower, at most 23%: the loops are shorter |
| particles asked for, whole recording | 68,123 | 68,123 | the same |
| sound: calls over the recording; the forty effects' writes | 33,339 | the same, to the byte | sounds that found a free channel: 4,228 and 4,233 |
| key press to the display, fastest loops / all | 66 / 89 ms | 62 / 80 ms | better |
| updates late by more than one loop | 0 | 0 | the man's late by one: 3.6% of his (windows) |
| state over the recording | | identical to the original, 115,570 loops; 0 of 2,007 pictures wrong | |

The outputs that a comparison of the state cannot see (sound calls, objects shown, the scroll's target, water, earthquake, particle requests) are compared by checksum over the recording since this build (`gate/outs`). **The flash is not covered by it: there is none in the recording**; three runs of 6,000 loops with forced flashes are its only test.


## The sixth round: the boulder's space

The user, on the four buffers: could they not be one contiguous pool; then "Do the space then we'll worry about the time".

| | fin10 | fin11 (last report) | now |
|---|---|---|---|
| fields showing a sprite with a part missing: windows / B2 / B4 | 389 / 838 / 21 | 164 / 449 / 1 | 71 / 202 / 1 |
| ops with a display in them: windows / B2 / B4 | 306 / 627 / 21 | 78 / 230 / 1 | 71 / 199 / 1 |
| of them the boulder's, by sprite: windows / B2 | 61 / 167 | 61 / not logged | 54 / 144 |

- **The pool** is 544 bytes: two pages and 32 bytes. A page holds two medium images or one of the boulder's two alignments. First come, first served; nothing on the screen or queued to be drawn is ever
  taken, and the sheet's image is used when there is no room. The boulder and medium sheet images never met in the recording's sets.
- **The fill** is 14,000 to 15,400 cycles, once for an alignment and only when it is wanted: two or three in a scene, and no loop with one is more than a field longer. The scenes are faster for it: the busiest
  goes from 3.31 to 2.27 fields a loop, since the game no longer waits while the boulder is drawn from the sheet twice.
- **The price**: 242 bytes of small hot images out, and 287 bytes of others in: two packed pages waste less than four half-used ones did.
- **Own worst 1%, windows**: 9.888 -> 9.950, +0.63%. It is not chance: over four copies of each build with the timing a hair apart it is +0.52% +/- 0.13%. Measured in cycles it is -0.12% +/- 0.05%.
  Over the whole recording (B1) it is 5.810 -> 5.814. The usual figure counts display ends, so a loop of 9.3 fields counts 9 or 10 by where in a field it starts, and that has moved.
- **What the boulder still lacks**: taking the old image off and putting the new one on is 188 units (12,000 cycles); the best tail has 187 and half have 159 or less in their budget. It needs to be about 100 to 120.
  The figures for that round are in `docs/history/audits/boulder-time.md`: the time left, the moves (never more than one pixel across), and the bytes that really change.

## The fifth round: flicker

The user: "can we get rid of some flicker by making some room in the hot bank and selectively adding a few large sprites to the hot set?" A sprite flickers when a display falls while
the interrupt has taken its old image off and not yet put the new one on. Nearly always that was an image drawn from the sheet, too slow to finish in the time after a window.

| | before (fin10) | fin11 |
|---|---|---|
| fields showing a sprite with a part missing: windows / B2 / B4 | 389 / 838 / 21 | 164 / 449 / 1 |
| the same, a minute of play | 17 / 20 / 3 | 7 / 11 / 0 |
| ops with a display in them: windows / B2 / B4 | 306 / 627 / 21 | 78 / 230 / 1 |

| asked | outcome |
|---|---|
| **1. The explosion (&17) as one indexed copy** | **Not built: counted, it does not fit with margin.** Its rows cannot be line jobs, so erase + draw is 8.7K cycles upright and 9.4K up-down; a tail that has stepped has 9.9K, one that made a map square 7.9K. **Built instead: four buffers (E42).** When the game publishes a medium sheet image (40 to 133 bytes) it colours it once into a buffer in the hot bank, and from then on it is a hot image, jobs and all: 5.8K cycles for the pair. The coloured &10 and &34 copies stay |
| **2. &5D hot, &4B indexed, and what else pays** | The buffers take them all, with no bytes of their own: torn ops on the windows &5D 34 -> 3, &4B 22 -> 2, &17 148 -> 2, &70, &41 and &14 14 -> 0 |
| **3. The boulder (&39)** | **Not built: it does not fit, and it remains.** 61 of the 71 torn ops left on the windows (two scenes). Hot, its pair is 10.9K to 12.3K cycles against 12.0K at the very most, for 544 bytes; one pass over the union of old and new is about 11K for the same bytes |
| the split exchange (tried first) | Parked on a branch: a shear in place of the gap, own worst 1% +3.89%, one update two loops late |

The price: 15 small hot images went to make room (125 -> 110), and a fill costs the game 2,900 to 7,400 cycles, less than drawing the same image from the sheet twice did. The ten
worst loops' logic is 1.9% longer for it and their total 1.7% shorter. Own worst 0.1% on the windows is 12.250 -> 12.375: two fields among 16 loops; B4's own worst 1% is 0.8% to 1.1% up, on 44 loops, inside the noise (-2.2% to +1.6%). On B2 the torn ops left were not logged by sprite; before, 167 of its 618 were the boulder's.

## The fourth round

| asked | outcome |
|---|---|
| **1. The climb over all four banks** | Finished, by arithmetic and one build. Ceilings: all the game's cold code costs 195 cycles a loop of some 57,000 in the worst windows, and only 13.5 of that is code that could run from another bank at all; every thunk instruction in the machine is 420, and removing a plot's crossing needs 1,450 to 1,500 bytes that cost 290 to 306. **One thing paid: E40**, the glue that pages the game's bank and then ran on in main memory: -0.07% / -0.08%, own worst 1% -0.31% |
| **2. Hot images re-ranked, held out** | **No change.** 205,965 draws logged on the final code. A free re-rank gains 37 cycles a field in sample (0.3%) and **loses 54 held out**; swaps that every training fold agrees on gain 14 and lose 34. The set in use had seen all these scenes, which favours it; but the in-sample figure is the most there is |
| **3. The sound tick in stepping fields** | **Dropped, not built.** The earlier estimate (2% to 3%) was wrong. Counted: only 0.60 of the 1.44 tail ticks a loop are before a stepping slot. The full form is worth at most 0.40% on the worst windows and must write inside the interrupts-off span at display end, so a margin shrinks; the form that touches no margin is worth at most 0.16%. The raster-timed code is unchanged, so its margins are too |
| **4. B1's fairness** | Measured: above |
| **5. Finding 25 with a guard** | **Dropped.** 0.13 rejected winds a loop at about 90 cycles: 12 cycles, 0.03%, at the very most; a guard for the one type that matters nets about 6 for 30 to 50 bytes worth 5 to 9 |

## The byte trade and the climb (`docs/history/byte-budget.md`)

Game bank against main memory is a knapsack (game code sees both, so calls cost nothing extra), solved exactly on per-window profiles; the model gives the
bank's measured cycles within 0.8%. The first round gained 39 cycles a loop, a re-solve afterwards 2 (-1.3 on the held-out windows). A byte is worth 0.1 to 0.2 cycles in the game bank,
and nothing in the tile and spr banks, which have room and nothing to put in it. **45 handler entries (1,834 bytes)** are in main memory, listed with calls a loop and cost a call; the dearest adds 105 cycles a call.

## Banks: bytes free (`python3 tools/mapreport.py`, which now reckons its own totals)

| bank | free | where |
|---|---|---|
| game | 29 | 29 at &BFBE (before the thunks) |
| tile | 88 | 24 at &8BDF (before pf_target), 64 at &BA40 (before the stub's half page) |
| spr | 111 | 27 at &8BE5 (before the colour tables), 4 at &97FC (before the particles), 8 at &AFF8 (before the UI), 8 at &B1F8 (before the way out's copier), 40 at &B3D8 (before the saved position), 10 at &B9F6 (before the default position), 6 at &BF1A (before TH_MAP), 8 at &BFD3 (before the thunks) |
| hot | 32 | 32 at &BC77 (before the timed code) |
| main memory | 67 | 35 at &04B9 (before snd_w1), 19 at &0505 (before the cold area), 13 at &27F3 (before the hot bank's start-up code) |

The game bank must keep 24 free: the gates' SUBSQ=1 build uses them.

## Gates on the final build (`tree-fin12`)

| gate | result |
|---|---|
| state against the reference and the oracle, all 115,570 loops, timing-neutral | IDENTICAL at every loop, but for the twelve dead-scratch bytes |
| dead scratch, all 115,570 loops / the 142 positions | 0 faults / 0 faults |
| 112 positions, timing-neutral | 0 not identical |
| `gate/whole.sh` (oracle binaries and trace, keyboard, state in real time, pictures, particle fidelity) | GATE PASS over the whole recording; 4,033 pictures, 0 wrong; particle steps thrust 0.96, wind 0.79 (floors 0.90 / 0.70) |
| lateness, windows / B2 / B4 (new) | at most 1 loop, every update drawn |
| edge sweep 301-360 | 0 not clean |
| eqstick, forced effects A / B / C, uiflow on four models | PASS / 0 wrong / 28 ok, 0 FAIL each |
| the banks' tools and unit timing | 0 wrong |
| sound: forty effects' write sequences | identical |
| save and restore proofs at 3,000 / 20,000 / 60,000 / 100,000 | PROOF PASS at all four |

The timing-neutral gate now leaves out twelve zero-page bytes, each with a static argument and a run-time proof (`docs/history/audits/dead-scratch.md`): the user's ruling. At
every loop of every run all twelve are tainted, and a read before the next write fails the gate. The checker was itself checked: two seeded reads, caught in 142 of 142 runs.

## Faults found and fixed in this round

- **P53 dropped a store that is read** (`this_object_timer_old`, by the teleport shrink, through an index). The 112 positions could not see it; the whole recording's taint
  run did. Put right by P57, and `gate/taint/indexed.py` now lists the indexed reads a search by name misses.
- **`MX_ST` was never initialised** (E35): the hot bank was entered at the start of most loops for nothing, or, the other way round, the man's hot images would never be
  swapped to the palette he wears. In fin5, fin7 and the image in `dist/` until now.
- **"Updates two loops late" was the measuring tool, not the engine.** `bench/o4an.py` took the loop's boundary at one place for the baseline and another for port4. By one yardstick
  the baseline and every kept port4 build, fin5 and fin7 included, have no update more than one loop late. (Measured from the loop's start for all, the baseline has 25 and port4 6 to 10.)
  `gate/late.sh` now checks it on the windows, B2 and B4.

## Not done, and not verified

- The boulder still flickers: the time round is not begun.
- Nothing else worthwhile that was asked for is left undone that I know of. The logic is flat (no routine over 3.7% of the ten worst loops), placement is at its optimum, and the banks are full.
- The windows are the scenes the work was aimed at. The climb and the image re-rank were checked on held-out scenes; the logic patches were not, though B2, B4 and B1 were never picked on.
- B1's fair figure converts cycles to fields at one rate; it was not measured as a build of its own.
- No test on real hardware.
