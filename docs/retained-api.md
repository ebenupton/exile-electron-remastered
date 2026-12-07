# The retained sprite and scroll API: design memo, with prototype prices

Work area `build/min/stage/ret/` (resume note `RESUME.md`; trees `tree-*`, runs `tn-*`, `prof-*`, `full-*`, the bed's
`w1/bed/runs/re*` and `l*`).  Base: the installed build of plan section 58 (`st/tree-t1`), rebuilt byte for byte as `ret/tree-c0`.
Nothing committed.  Cycles are 2 MHz cycles; "a loop" is `process_keys` to `process_keys`; every figure here is measured [M] on a
built prototype unless marked [E] (an estimate, with its basis).

## 0. Summary

**The user's model.**  The engine owns a scene; the game describes it and never draws or erases.  A per-slot sprite descriptor
(image, world place, ways round, shown or hidden, a teleporting object's rectangle), written by the game when the object changes
and hidden explicitly when it goes; each field the engine makes the screen match the table within its time, by exclusive-or, only
the latest state counting, perhaps the player first.  The camera, the map's changes, the water, the flash and the shudder as
published state with written rules.

**What the measurements say.**  Fourteen prototype builds were made (the main ones measured in full), each run over the whole recording timing-neutrally (trace and
`free_cycles`), over 8,000 loops in real time with the per-PC profile, and on the bed (section 4).  Three design questions decide the
price, and each has a measured answer:

1. **Where a descriptor is digested into something drawable.**  Kept as the game's fields and digested by the tail (P-full,
   `tree-f1`): **+114.9 cycles a loop** timing-neutral, +0.45% fields in real time, 1.0% of the hot set lost (the 12 bytes a slot of
   game-form descriptors), because the fields are copied twice (written by the foreground, read back by the tail) and nothing is
   saved: a slot's descriptor is rewritten before a tail takes it in only 1.7% of writes (110 of 6,505 in 8,000 loops).  Digested in
   the call that writes it (P-eager, every other tree): the cost of today's write path.  **P-eager.**
2. **How the engine finds what changed.**  A comparison of wanted against drawn: never fires usefully (a compare at the write was
   built, `tree-e2`: no op in 8,000 loops leaves its record unchanged, since the logic's change test and the record use the same
   pixel and line bits) and costs bytes.  A dirty bitmap: costs within a few cycles of a dirty list (below).  **A dirty set.**
3. **In what order the engine serves dirty slots.**  By slot number with the player first (`tree-e3`, `e10`): the cycles pass
   (`e10`: -4.9 a loop timing-neutral) but **the bed's throughput under load falls** (load8 -2.4%, load16 -0.9%, means over six seeds
   each; lower on five of the six load8 seeds and all six load16): the low slots are served again and again while a high slot's
   requests are superseded before they are drawn.  (The longest latency moves with any timing change and is no measure: 36-83
   fields in the main mix's seeds on installed builds, `stc0`, `stt1`, as on these.)  A round after a tail runs out of time (`e5`, `e6`) recovers part of it
   (load8 -2.6% on one seed) but its code takes 68-104 bytes of the hot set, which timing-neutrally costs +20 to +24 cycles a
   loop.  **Oldest first** (the order in which slots became dirty) maximises completed requests (a request superseded before it is
   drawn is not completed) and is what the installed ring already gives, at the lowest price: `tree-q3`, **-13.9 cycles a loop**
   timing-neutral, -41 a loop and -30 fields in 8,000 loops, the bed's load throughput within 0.3%.  **The player first**, as an
   exception to the age order (its slot dirty by `D_c` alone, never in the ring, taken first by every tail: `tree-q5`), is cheaper
   still, **-19.7 cycles a loop**: most ops are the player's, and they skip the ring's append and advance.

**Recommendation, built and installed: `q3`** (as `r1`, the API's names on it, byte for byte).  The player first (`q5`) is faster
still, but it costs 1.2% of the bed's load8 throughput (six-seed mean, lower on five seeds of six): the player's op, served before
the others under saturation, lets more of their requests be superseded.  That trips the throughput bar, so it was left to the user
(section 3.2).  **The user accepted that trade: the player first is installed** (plan section 60, 2026-12-06: `q5`, rebased on `r1`'s
sources as `ret/tree-mp`, built as `p1`, `sp/SP.bin` byte for byte `q5`'s and `r2`'s, gated in full); the ring stays the dirty set's
order for every other slot.  `q3` was the retained model in every rule the game sees (sections 1-3), and the installed build
keeps all of them but the order (the player's slot first, then oldest first):

- one descriptor a slot (its wanted record), written only by the game, in three acts (show, hide, ensure) at the end of the hosted
  plot logic, never drawn half written (the write guard `W_own`), latest state wins, never a queue of operations;
- the engine reconciles every dirty slot each field within its time (oldest dirty first; since section 60 the player's slot before
  them), by exclusive-or, and redraws from the
  table after a jump or a restore (refilled by one loop of the game's own logic: the saved position has no table);
- the scroll side's published state has written rules (section 1.5), and the map's tiles are shown to be immutable (nothing writes
  them; doors, switches and the rest are objects, drawn through the descriptor table).

**What goes**: the commit protocol's last remnant, `LW_DQ` (written at every commit, cleared at every tail, read by nothing since
plan section 58: replaced by `W_w`, a work flag in the sprite bank that the tail itself tests, one test instead of two); the
vocabulary of operations (commit, queue, pending): the names become the API's (`W_own`, `dw_show`, `dw_hide`, `dw_ensure`,
`dw_mark`).  **What stays, and why**: the dirty set's ring `D_q` and flags `D_c` (the set's age order: it is not a queue of
operations, each slot is in it at most once and only its latest state is drawn; the alternatives cost throughput or cycles, item 3);
the record pair a slot (a copy-free double buffer of the wanted and the drawn record); the time rule; the L job; whole-image
world-terms records (plan section 53).

**Bar** (the user's: no slower than installed), and the method (section 4.1): timing-neutral `free_cycles` compared only between
builds with section 58's sound tick and the same number of timing-neutral fields (335,162 in every build here), so the tick's cycles,
which section 58 made "free", are the same in all and cancel; the 8,000-loop profile with one tool; the bed with section 58's image
contract, emulator and seeds against the installed build's runs (`stt1-*`), and six seeds of each load run against the installed
images (`lc0-*`).

| | installed (`c0`) | `q3` = `r1` (installed in section 59) | **`q5` = `r2` = `p1` (the player first; installed in plan section 60)** |
|---|---|---|---|
| timing-neutral trace (against `clip/tn-c12`) | — | identical, 115,570 loops | identical |
| timing-neutral `free_cycles` | 3,138,479,845 | **3,136,869,869 (-13.93 a loop)** | 3,136,202,157 (-19.71 a loop) |
| 8,000 loops: fields; fg + tail a loop | 24,657; 36,274 | **24,627; 36,233** | 24,621; 36,213 |
| bed: load8 / load16 throughput, six seeds | 1.0888 / 1.3548 | **1.0855 / 1.3538** | 1.0757 / 1.3538 (load8 -1.2%) |
| bed: all classes, 50,000 fields a main seed | section 58's `stt1` | (`r1`) N1, BG, lit 0; main 0.713 (0.713); classes within ~2% (section 5) | (`r2`) N1, BG, lit 0; main 0.714 (0.713); classes within ~2%; load8 one seed 1.228 |
| hot set; coverage | 3,971 B; 93.28% | 3,987 B; 93.31% | 3,963 B; 93.27% |

---

## 1. The API, formally

### 1.1 The sprite descriptor table

**Layout** (sprite bank).  For each slot k = 0..15 (the game's object-stack slot, `current_object`; slot 0 is the player):

| element | where | what |
|---|---|---|
| **descriptor k** (logical) | the slot's **wanted record** | the object's image (sprite, palette, way round across, up-down), its whole extent at its world place (x, x low, y, y low), a teleporting object's rectangle (as the plotter's resize leaves it), shown or hidden |
| the wanted record | record entry `2k + 1 - D_b,k` while k is dirty, else entry `2k + D_b,k` (the drawn one) | the descriptor in the engine's form: first byte column in the world (`R_cl`, low byte; bits 3-5 its class), first world line (`R_wl`, `R_wh`), lines (`R_hc`), the image's row for the first line (`R_r0`), byte columns (`R_n`: **0 = hidden**), the image (`R_cpl`/`R_cph` stored column, `R_h` rows, `R_f` kind and ways, `R_k`, `R_ct` sheet pair and colour table), `R_cs` the engine's cost cache |
| the dirty set | `D_c,k` (16 bytes), and its order: the ring `D_q` (32) from `q_rd` to `q_wr` | `D_c,k` not 0 ⇔ k dirty ⇔ k in the ring exactly once; the ring holds the dirty slots in the order they became dirty |
| the work flag `W_w` | sprite bank, 1 byte | not 0 ⇔ a slot is dirty (or the game is marking one) |
| the write guard `W_own` (was `fg_busy`) | sprite bank, 1 byte | the slot whose descriptor the game is writing (&FF: none) |
| the drawn record | entry `2k + D_b,k` | what the ring holds of slot k (with the L job: exactly) |
| `D_b,k`; the drawn list `D_l`, `D_lp`, `D_ln`; the L job's `xl_*` | sprite bank | the engine's bookkeeping |

**Owner.**  The descriptor (the wanted record), `W_own`, `D_c` set, the ring's tail (`D_q[q_wr]`, `q_wr`) and `W_w` set: the game.
The drawn record, `D_b`, the drawn list, `q_rd`, `D_c` clear, `W_w` clear, the L job: the engine.  (`sp_init`, called with
interrupts off by `pf_start`, resets both sides.)

**Who writes it, and when.**  Only the end of the hosted plot logic (`plot_object` → `TH_SPDRAW` → `sp_po` → Exile's
`plot_sprite`, which first makes the logic outputs against the game's own view E), in exactly one of three acts:

| act | the logic's outcome | what is written |
|---|---|---|
| **show** (`dw_show`) | an op (the object changed, or its clip by E did), or nothing to do because both images are off E; **and the new image is on E** | `W_own` = k; the wanted record := the object's whole image at its place now (`dp_new`); mark |
| **hide** (`dw_hide`) | as show, but the new image is off E, or the object invisible | `W_own` = k; the wanted record hidden (`R_n` 0); mark, if the slot is dirty or has an image drawn |
| **ensure** (`dw_ensure`) | the object unchanged and on E (Exile has nothing to do, or makes a strip) | if the wanted record is hidden (only after `sp_init`: a start, a restore, a jump): show |
| mark (`dw_mark`, `dw_rel`) | the end of show and hide | if `D_c,k` = 0: `D_c,k` = 1, k appended at `q_wr`; `W_own` = &FF; `W_w` = &FF |

The game's own off-screen reject and its `&F0` path (`plot_object`, which do not call `TH_SPDRAW`) skip only objects whose
descriptor is already hidden, so a shown descriptor always reflects its object's last plot.  The engine never writes a descriptor.

**When the engine reads it.**  Every tail (`sp_exec`, from `lw_dr`, interrupts on after its prologue): if neither `W_w` nor the L
job's `xl_f` is set, nothing; else the L job, then (plan section 60) the player's slot if `D_c,0` is set (it is never in the ring),
then each dirty slot from `q_rd`, oldest first, within the time rule (1.3): the drawn
record off, the wanted record on (both exclusive-or, cut to the ring), `D_b,k` flipped, the old drawn entry emptied, the drawn list
kept, `D_c,k` cleared, `q_rd` advanced (not for the player's slot); `W_w` cleared when the ring is empty (the player's slot drawn
or clean).

**Ordering and atomicity, without SEI.**
1. *Nesting is one way.*  The tail runs only inside the display-end interrupt, over a suspended foreground, and is never
   interrupted by it; so the tail sees the game's memory as it stood at an instruction boundary, and the game sees each tail as one
   step.
2. *The guard.*  The game stores k in `W_own` before it reads `D_b,k` or writes any byte of slot k's wanted record, and stores &FF
   only after its last write for the slot (`D_c,k`, `D_q`, `q_wr` included).  The tail stops at a dirty slot equal to `W_own` and
   leaves it, and every slot after it, for the next tail.  **So a descriptor is never read half written**: the torn case (the game
   interrupted between two bytes of the record) is exactly the case the guard excludes.
3. *The wanted record is never on the screen.*  The game writes only entry `2k + 1 - D_b,k`, which the engine has not drawn (the
   last drawn entry, emptied; or a wanted record not yet drawn, which may be overwritten in place: it was never shown).  `D_b,k`
   changes only in the tail, so the game's read of it under the guard stays true until the guard is released.
4. *The set.*  `D_c,k` is set before k is appended and cleared by the engine only after k is drawn: each slot is in the ring at most
   once, and the ring (32) cannot overflow with 16 slots.  `q_wr` is the game's, `q_rd` the engine's; each is one byte stored once,
   after the entry it covers.
5. *The work flag.*  The game stores `W_w` after the append; the engine clears it only when it finds the ring empty.  A game that
   is interrupted between the append and the store has `W_own` = k, so the tail cannot draw k then anyway; a store after the clear
   sets it again.
6. *Colour tables* are made only by the game's digestion (`ct_get`) and replaced only when no non-empty record uses them
   (`ct_used`; the limitation of `engine-api.md` 2.7 unchanged: never reached in the recording).

### 1.2 What the engine guarantees

- After a tail that empties the ring, every slot's drawn record equals its descriptor, and the window's held cells hold the map
  exclusive-or every drawn record cut to them (the L job keeps the cells each step brings in).
- A descriptor is drawn by the first tail after its write that has the time for it (in the first 8,000 loops: 6,505 marks, 6,395
  ops drawn, 491 tail ends with work left, `q3`); a descriptor superseded before a tail took it is never drawn.
- The player's slot first (plan section 60), then oldest first.  The order cannot change the picture (exclusive-or; a slot's records
  are its own); it decides only which slot waits when time runs out.

### 1.3 Scheduling in the tail; large images

Unchanged from the installed build: the L job first (every erase must find exactly what it drew); then, for each dirty slot, its
op's cost (`xr_ci`: the drawn record's and the wanted one's, in 64-cycle units, cached in `R_cs`) against the time left before
display end (`xb`, set by `sp_field` from what the playfield's tail did: `XB_ID` 171 idle .. `XB_SQ` 134 a square, less the L job's
and the tail's own step's); an op that does not fit ends the tail (it and the slots after it stay dirty), unless it is at least
`XB_BIG` (150 units, 9,600 cycles: no tail could hold it), which is drawn at once and shown half drawn for one field; a display end
during the drawing resets the budget to the next field's.  Every op under `XB_BIG` fits an idle tail, so none waits for ever.

**Large images.**  Split, deferred, or drawn whole next field?  Deferred to a tail with the time (the rule above) is what
installed does and what the retained model keeps; an image over `XB_BIG` is drawn whole at once.  Splitting an op over tails (a
part of the new image, or the erase in one tail and the draw in the next) shows a part of the object, or none, for a field: the bed
counts it as wrong either way (S or ST), so it trades one wrong frame for another and adds per-op state; not built.

**ST** (a frame shown while a tail's drawing was interrupted) comes from display ends landing inside a tail's drawing: the budget
`xb` is a model of the time left, not a clock (the Electron has no readable raster counter), and the L job's draws are not costed
against it.  The retained model does not change that model, so **it does not reduce ST by construction**, and the bed shows ST as
installed within the movement any timing change brings (section 5).  What would reduce it is a draw order that never leaves half an
image at a display end (an op's columns drawn erase-and-draw together, so that an interrupted op shows the object part at its old
place and part at its new rather than torn; or ops confined to cells the window does not show in this field): executor changes,
not API changes (section 6).

### 1.4 Redraw after a step, restore, and objects leaving the view

- **After a scroll step** (the L job, unchanged): `sp_field` plans it when the window steps (`xl_mk`); the next tail draws, from
  every drawn record that meets the column or strips the step brought into the ring, its cells there, before any op.  The ring's step
  is held off while a tail's drawing is interrupted (`pf_hold`).
- **A jump, a start and a restore** go through `pf_start` → `sp_init`, which empties every record and the dirty set (`pf_init`
  clears the ring), and `p_es_forget`/`E_GEN`, which make the game work every object out afresh.  The game's next loop then shows
  every object on E (an op) or ensures it (the unchanged path), and the engine draws them all: the full redraw is from the table,
  refilled by one loop of the game's own logic.  After a restore that is the only possible source (the saved position has no sprite
  table); after a jump it costs nothing extra (the game works every object out afresh anyway).  Keeping the table across a jump and
  redrawing it at once was considered and not built: `sp_init` would have to tell a jump from a start (the sprite bank's memory
  outlives SHIFT+f9 and F0, so a start would redraw the previous game's objects) for no gain (the game redescribes every object in
  the loop after a jump; 5 jumps in 3,000 loops).
- **Objects leaving the view: no stale-image hole.**  A descriptor is shown exactly while its object's last plot had the new image
  on E.  The plot that takes it off E, or makes it invisible, hides it; no drawn image outlives its object's last plot (the bed's
  stale-byte class `Sx` stays 0, plan section 53.4).  What the window still shows of an object off E (the window lagging its target)
  is not drawn, as on the BBC.

### 1.5 The scroll side: published state

Each item: layout and owner; writer and when; ordering and atomicity; reader and when.  They exist in the installed build; the
retained API states their rules together and adds no code (`docs/engine-api.md` 2.1, 2.6, 2.11, 2.12 hold the details).

| state | layout, owner | writer, when | atomicity (no SEI) | reader, when |
|---|---|---|---|---|
| **camera target** | `TH_TG` &0407-&040A: byte column 0-2047, line 0-8191 even; the game | `gfx_sync`, at the main loop's top when the view moved, then `TH_PFTARGET` (`pf_target`: copies it to `pf_ng`) | `pf_target`: `LSR pf_nf`, the copy, `INC pf_nf`: the tail never takes a half copy (none while `pf_nf` = 0); the latest wins | the playfield's tail: seeks it, a column or two lines a field |
| **jump** | the target far (>= 9 columns or 33 lines) | `gfx_sync`, the loop after the far target | the protocol's one SEI: `pf_start` restarts both banks with interrupts off, emptying the table (1.4) | — |
| **the map's tiles** | AUX's `aux_map`, built from the game's `map_data`, `background_lookup` and hash tables | **nobody: immutable.**  No store in the game writes `map_data` or `background_lookup`; the hash's only stores are its search's sentinel (`bgx_save`: pushed and put back within the search); plan section 14 item 2's audit | — | the playfield's tail, as squares enter the ring |
| ... doors, switches, transporters, collected things | background **objects**; their state is the game's | the game: the squares' handlers, run by `redraw_screen` as squares enter its view, make the objects | as objects, through the descriptor table | the engine, as sprites |
| ... a changed tile (none exists) | reserved: a ring of squares for the playfield bank to render again where held (`MAP_DQ`); not built | — | — | — |
| **water levels** | `WL_L` (4), `WL_H` (4), `WL_SEQ` &2F08-&2F10; the game | the water loop, each loop the original writes a level's low byte; `wl_pubh` on a high byte's change | a sequence count: `INC WL_SEQ`, both bytes, `INC WL_SEQ`; a reader that finds it odd keeps the pair it read last | `pf_water`, every field, the slot below the window |
| **flash** | `FL_W` &2F11; the game | `process_screen_background_flash`, each of its loops (16 white, 0) | one byte; the stub takes and clears it with I set in one go: a write after the take is the next window's | the stub (`pf_fl`), for the next window |
| **shudder** | `QK_R2` &2F12; the game | the earthquake, each shuddering loop (&5A, &5B), with `lw_nq` set | one byte; the last value stays (as the CRTC's R2) | the playfield's tail (`pt_re`): the column target one less while &5A |
| **view count** | `E_GEN` &2F7A; the game | `elk_soff_done` (a refocus that scrolls, the first after one), `min_start` | foreground only | `sp_po` (the views), `plot_object` (the skip of unchanged objects) |

---

## 2. The game-side change

**`plot_object` (game bank) is unchanged**: the off-screen reject and dry plot, the skip of unchanged objects keyed on `E_GEN`,
`TH_SPDRAW` otherwise, the on-screen flag from the skip flags.  This is the logic half; `GAME.rom` is byte for byte the installed
one, and so are `PF.bin`, `AUX.bin` and `LOADER.bin`.

**`sp_po`, the hosted logic, keeps its logic half unchanged** (`e_view`, `sp_eb`, Exile's `plot_sprite` cut to the logic: skip flags,
`this_sprite_width`, `plotter_x`, the teleport shrink, against E and the original's old view).  **Its drawing half is the
descriptor write**: the three acts of 1.1.  Against the installed code:

| installed (section 53) | retained |
|---|---|
| `on_draw` → `dp_new` → `on_cm` ("commit": queue the slot, `fg_busy` = &FF, `LW_DQ` = &FF) | `dw_show` → `dp_new` → `dw_mark` (mark the slot dirty, `W_own` = &FF, `W_w` = &FF) |
| `on_nn` (no new image: queue if queued or drawn) | `dw_hide` |
| `on_chk` (drawn or pending record empty → `on_draw`) | `dw_ensure` |
| `fg_busy` | `W_own` |
| `LW_DQ` (&2F00: set by the commit, cleared by every `sp_exec`, set by the L job and by an early stop; read by nothing since section 58) | **gone**; `W_w` in the sprite bank, set by the mark, cleared by the tail when the ring is empty, tested by the tail with `xl_f` (one test where installed made two) |

**Deleted**: every store of `LW_DQ` (the foreground's, `sp_exec`'s clear, `xl_mk`'s and the early stop's) and its name
(`pf/ipc.6502`; &2F00 free); the second half of the tail's work test (`q_rd` against `q_wr`).  **Kept, and why**:
- the ring `D_q` and `D_c`: they are the dirty set and its age order (section 0, item 3: by number costs 2.4% of the bed's load
  throughput; with a round, 20-24 cycles a loop);
- the record pairs: the table's double buffer (a single wanted table and the drawn records need a 13-byte copy at every draw, about
  110 cycles an op in the tail [E: 13 x (4 + 5) + loop], or P-full's second form);
- the per-call decisions (installed D1-D3): they are the three acts, named as the API's;
- the game's skip of unchanged objects (`p_es_*`): it is the logic's (it skips the logic outputs' computation, which the game reads).

**Exile's source** (`min/exile.6502`): no change.  The harness needs none either (`D_c` still means "a slot dirty").

---

## 3. The engine side

### 3.1 Change detection

| way | built | measured |
|---|---|---|
| compare wanted against drawn, per field | no (in the form of a compare at the write: `e2`) | the compare never fires (no op leaves its record unchanged, 8,000 loops); 114 bytes of hot set (-0.5% coverage), about 20 cycles an op; a per-field pass over 16 records would add 16 x (10-20) cycles a tail [E] |
| dirty bitmap `W_m` (2 bytes), served by number, player first | `e1`, `e3`, `e10` | `e3` +1.23 a loop TN; `e10` (with `W_w`) -4.92; throughput under load -2.4% (load8) |
| dirty bitmap with a round after a tail runs out of time | `e5`, `e6`, `e9` | `e5` +23.6, `e6` +19.6 a loop TN (the round's 68-104 bytes cost the hot set); load8 -2.6% (one seed) |
| **dirty set as the age-ordered ring** (`D_c` + `D_q`), `W_w` | **`q3`** | **-13.93 a loop TN**; throughput as installed |

### 3.2 Scheduling, the player first

Oldest dirty first is the bed's best order (it completes the most requests: a request superseded before it is drawn is not
completed) and the cheapest.  The player first was built two ways: by number with the player at 0 (`e1`-`e10`: the order's
throughput loss above), and as an exception to the age order (`q4`: the player's slot is dirty by `D_c` alone, never in the ring, and
each tail takes it first): built first as `q4`, it cost **+25.2 cycles a loop** timing-neutrally, because the player's op lost the time rule's shortcut for
an op alone in its tail (the shortcut tested "one entry in the ring", and the player's op is never in the ring: every player op was
costed, `xr_ci` +80 a loop in the profile); with the test made "the ring empty" for the player (one `CPX #1`, `q5`) it costs
**-19.7 a loop** against installed and -5.8 against `q3`: the player's ops, which are many, skip the ring's append in the
foreground and its advance in the tail.  But on the bed it costs load8 throughput: six-seed mean 1.0757 against installed 1.0888
(-1.2%; lower on five seeds of six), load16 1.3538 (equal): under saturation the player's op is always served first and more of the
others' requests are superseded before they are drawn.  Not installed at first (the throughput bar); for the user: it trades about 6
cycles a loop and the player's latency for that load8 figure.  **The user accepted the trade: installed in plan section 60** (`p1`,
gated in full; the bed's twelve runs on it reproduce `r2`'s exactly, its bed image being byte for byte `r2`'s).

### 3.3 The tail's budget

Unchanged (1.3).

---

## 4. Prices from the prototypes

### 4.1 Method

- **Builds** (`ret/tree-*`, each with its hot set fitted again by `fit.sh`; every one's game, playfield, AUX and loader images byte
  for byte the installed ones):

| tree | what |
|---|---|
| `c0` | installed (section 58), rebuilt byte for byte |
| `e1` | dirty bitmap `W_m`, served by number (player first); queue, `D_c` gone; `LW_DQ` kept |
| `e2` | e1 + `LW_DQ` gone + the compare at the write |
| `e3` | e1 + `LW_DQ` gone |
| `e5` | e3 + a byte-index table for the bitmap, the tail ending when the last bit clears, a round after a tail runs out of time (tables) |
| `e6` | e5 with the round's tables computed and its self-modified jump replaced by a test |
| `e4` | e3 + a round-robin pointer at every op (8k only: 24,660 fields, 36,282 a loop) |
| `e7`, `e9` | e6 + `W_w` (`e7` with a fault: a dropped L job left `W_w` set; `e9` fixed, not measured) |
| `e8` | `e10`'s first form, with `e7`'s fault (its run stopped) |
| `e10` | e3 + `W_w` |
| `f1` | P-full on e1: the game's fields as descriptors (`W_v`, `W_s`, `W_p`, `W_fl`, `W_x`, `W_xl`, `W_y`, `W_yl`, `W_tw`..`W_tb`), `dp_new` run by the tail from a copy |
| **`q3`** | installed + `W_w` for `LW_DQ` (the ring kept as the dirty set's order) |
| `q4` | q3 + the player first (outside the ring) |
| `q5` | q4 with the time rule's shortcut for an op alone in its tail kept for the player's op |
| `r2` | q5 with the API's names (`W_own`, `dw_*`) and comments: byte for byte q5; not installed (stage C's stop rule) |
| `r1` | q3 with the API's names (`W_own`, `dw_*`) and comments: **byte for byte q3; gated in full and installed** (plan section 59) |

- **Timing-neutral** (`ret/tn.sh`: s43's TN emulator, the whole 115,570-loop recording; the trace compared with
  `clip/tn-c12/tn.trace` and the oracle variant `clip/otrace-p1b.bin`; `game_time` with `st/tn-t1/gt.bin`, section 58's own clock).
  `free_cycles` counts every cycle run with interrupts enabled: the foreground, the tail's drawing, and since section 58 the sound
  tick.  Every build here has section 58's tick and **the same number of timing-neutral fields (335,162)**, so the tick's cycles are
  equal in all and cancel: the differences are the sprite protocol's own.  Installed: 3,138,479,845 (27,156.6 a loop, `st/tn-t1`).
  No work was moved into the interrupts-off span (where the emulator would not count it).
- **8,000 loops in real time** (`ret/p8k.sh`: clip's `prof.mjs`, elkx's per-PC profile and call contexts; `ctx.py` counts the tail's
  drawing, the tick included, as time the game loses).  The real-time game is the timing-neutral game (section 53).
- **Bytes.**  The sprite bank is full by construction: the hot set takes what code leaves, so a byte of code costs a byte of hot
  set.  The timing-neutral measure turns out very sensitive to it: `e3` → `e5` lost 0.38% of coverage (25,812 rectangle bytes over the
  recording, drawn twice each: off and on, at about 30 cycles a byte more from the sheet) and that alone is about 15 of its +22 a loop.
  Roughly **0.3 cycles a loop per byte of sprite-bank code** [E: from e3/e5/e6].
- **The bed**: `ret/bedx.sh` (section 58's emulator and seeds, 50,000 fields a main seed; `w1/bed/runs/re*`), against `stt1-*`
  (section 58's installed run on the same emulator and seeds); and `ret/loadx.sh`: load8 and load16, six seeds each (207..707,
  206..706; 10,000 fields), because one load run moves by up to 1.6% with any timing change (section 58.4's two installed runs).

### 4.2 Results

| tree | TN trace | TN `free_cycles` | a loop vs installed | 8k fields | 8k fg + tail a loop | hot B; covered | load8 / load16 (6 seeds) |
|---|---|---|---|---|---|---|---|
| `c0` | — | 3,138,479,845 | 0 | 24,657 | 29,502 + 6,772 = 36,274 | 3,971; 6,404,907 | 1.0888 / 1.3548 |
| `e1` | identical | 3,139,296,613 | +7.07 | 24,654 | 29,495 + 6,775 = 36,270 | 3,947; 6,403,303 | — |
| `e2` | — | — | — | 24,656 | 29,527 + 6,742 = 36,269 | 3,869; ~92.8% | — |
| `e3` | identical | 3,138,621,549 | +1.23 | 24,632 | 29,494 + 6,744 = 36,238 | 3,963; 6,404,419 | 1.0632 / 1.3433 |
| `e5` | identical | 3,141,209,005 | +23.61 | 24,640 | 29,490 + 6,757 = 36,247 | ~3,870; 6,378,607 | (load8 s207 1.205, load16 s206 1.367) |
| `e6` | identical | 3,140,748,653 | +19.63 | 24,635 | 29,490 + 6,749 = 36,238 | 3,903; 6,399,371 | — |
| `e7` (fault) | identical | 3,141,062,605 | +22.35 | 24,687 | 29,498 + 6,833 = 36,331 | 6,396,999 | — |
| `e10` | identical | 3,137,911,469 | **-4.92** | — | — | 3,955; 6,404,267 | (order as e3) |
| `f1` | identical | 3,151,759,333 | **+114.90** | 24,768 | 29,147 + 7,308 = 36,455 | 3,644; 6,339,141 | — |
| **`q3`** | **identical** | **3,136,869,869** | **-13.93** | **24,627** | **29,496 + 6,738 = 36,233** | **3,987; 6,407,503** | **1.0855 / 1.3538** |
| `q4` | identical (both) | 3,141,391,917 (`q4`); **3,136,202,157 (`q5`)** | +25.21 (`q4`); **-19.71 (`q5`)** | 24,690 (`q4`); **24,621 (`q5`)** | 29,486 + 6,840 = 36,326 (`q4`); **29,486 + 6,727 = 36,213 (`q5`)** | 3,963; 6,404,419 (both) | 1.0757 / 1.3538 (`q5`) |

Every build's `game_time` checked (`e1`: identical to `st/tn-t1`'s at every loop; the rest by the same field count).  Every build's
3,000-loop real-time run: about 460 pictures, 0 wrong.  `SPLOW` 295-301 bytes in all (153 free at its end before; no growth).

### 4.3 Where the cycles are (8k profile, cycles a loop)

| | installed | `e3` (bitmap) | `f1` (P-full) | `q3` |
|---|---|---|---|---|
| the game's mark (`on_cm`/`dw_mark`, `on_q`/`dw_rel`) | 48.0 | 35.0 | 35 | 48 (the store moved to the bank) |
| the game's acts' tests (`on_nn`, `on_chk`, `oc_x` …) | 27.4 | 34.2 (the bitmap's tests) | 37 + the write `on_wr`, `wr_*` 69 | 27 |
| the digestion (`dp_new` .. `qm_x`, `q_locate`, `ct_get`) | about 340, fg | the same | the same in the tail + the copy `tr_*` 93 | the same |
| the tail's work test (`xr_q`) | 60.0 | 54.2 | 52.7 | 41.9 |
| the tail's choice and clear (`xr_1`, `xr_7`, `xs_k`; e: `xr_1`, `xr_b*`, `xr_h`, `xr_g`, `xk_*`) | 86.9 | 96.1 | 96 | as installed |
| hot-set coverage, line loops | — | as installed | 1% more of the rectangles from the sheet | +0.04% hot |

---

## 5. The bed

The bed (`world/bed`), 50,000 fields a main seed, section 58's emulator, seeds and options (`ret/bedx.sh`); per 100,000 checked
frames: wrong / S / SL / ST; requests completed a field.  N1, BG and lit **0 in every run of every build**.  Installed: section 58's
`stt1-*` runs (the same images as `ret/tree-c0`'s bed variant: `SP.bin` md5 equal).

| run | installed (`stt1`) | **`r1` (= `q3`; installed now)** | `e3` (bitmap by number) | `e5` (bitmap with the round) |
|---|---|---|---|---|
| main (4 seeds) | 18,368 / 8,277 / 2,503 / 8,179; 0.713 | **18,377 / 8,248 / 2,493 / 8,218; 0.713** | 18,359 / 8,258 / 2,499 / 8,188; 0.713 | 18,390 / 8,267 / 2,496 / 8,210; 0.712 |
| osc | 24,213 / 7,772 / 7,152 / 10,243; 0.755 | **24,125 / 7,840 / 7,180 / 10,054; 0.754** | 24,129 / 7,744 / 7,180 / 10,187; 0.752 | 23,968 / 7,724 / 7,152 / 10,106; 0.750 |
| hfast | 35,099 / 6,169 / 5,944 / 24,476; 0.454 | **35,244 / 6,213 / 6,009 / 24,536; 0.455** | 35,296 / 6,233 / 5,956 / 24,604; 0.455 | 35,296 / 6,157 / 5,980 / 24,657; 0.455 |
| vert | 38,505 / 25,091 / 1,111 / 12,819; 0.691 | **38,521 / 25,421 / 1,119 / 12,517; 0.696** | 38,227 / 24,897 / 1,115 / 12,747; 0.695 | 38,320 / 25,034 / 1,095 / 12,706; 0.694 |
| part | 16,369 / 6,856 / 2,928 / 7,038; 0.693 | **16,454 / 6,835 / 3,074 / 7,005; 0.693** | 16,405 / 6,815 / 3,017 / 7,001; 0.692 | 16,394 / 6,795 / 2,985 / 7,062; 0.692 |
| follow | 20,037 / 6,782 / 640 / 12,753; 0.746 | **19,756 / 6,529 / 619 / 12,733; 0.747** | 19,763 / 6,561 / 648 / 12,683; 0.743 | 19,855 / 6,566 / 619 / 12,783; 0.745 |
| load16 (seed 206) | 25,590 / 3,918 / 4,042 / 18,528; 1.382 | **25,302 / 4,320 / 3,980 / 17,961; 1.380** | 25,198 / 3,918 / 3,980 / 18,177; 1.366 | 26,191 / 4,455 / 4,011 / 18,674; 1.367 |
| load8 (seed 207) | 18,497 / 3,095 / 3,449 / 12,464; 1.237 | **17,920 / 2,594 / 3,146 / 12,659; 1.219** | 18,996 / 2,136 / 3,199 / 14,046; 1.191 | 18,779 / 2,928 / 2,980 / 13,287; 1.205 |
| still | 10,033 / 0 / 8 / 10,025; 0.719 | **9,953 / 0 / 8 / 9,945; 0.720** | 10,017 / 16 / 8 / 9,993; 0.719 | 9,993 / 0 / 8 / 9,985; 0.719 |
| load8, six seeds (mean) | 1.0888 | **1.0855 (`q3`)** | 1.0632 | — |
| load16, six seeds (mean) | 1.3548 | **1.3538 (`q3`)** | 1.3433 | — |

- **Throughput**: `r1` equal to installed in the main mix (0.713) and within 0.3% in the six-seed load means; one load run alone
  moves by up to 1.6% with any change of timing (section 58.4: 1.257 → 1.237 for a change that drew nothing differently), so the
  single-seed load8 figure (1.219) is not a loss.  Served by number (`e3`), the load means fall 2.4% and 0.9%, on five of six and six
  of six seeds: the order, not noise.
- **ST, S, SL**: within about 2% of installed either way in every run, as with any change of timing; the retained model leaves the
  tail's time model as it was, so ST is not expected to move (1.3).
- **The longest latency** is no measure: 36-83 fields in the main mix's seeds on the installed builds (`stc0`, `stt1`) and on these.


---

## 6. Risks, the staged build, stop rules

**Risks.**
1. *The trace*: nothing of the logic is touched; the gate's timing-neutral comparison proves it (identical in every build here).
2. *`W_w`*: a slot dirty with `W_w` clear would never be drawn.  The game sets `W_w` after every append and before releasing the
   guard; the engine clears it only when it finds the ring empty (1.1 rule 5); `sp_init` clears both.  The 3,000-loop runs and the
   whole recording's picture check (phase 2) test it.
3. *Throughput*: any change of timing moves the bed's figures by about 1-2%; the six-seed load means are the measure.
4. *The tools*: none reads `LW_DQ` (min/h, min/edgetest, world/bed, the ui tests); the harness's `D_c` test still holds.

**Staged build** (each stage gated in full before the next):
- **Stage A** (`q3`): `W_w` for `LW_DQ`.  Stop if: the timing-neutral trace is not identical, or `free_cycles` is above installed;
  8,000-loop fields above installed by more than 0.2%; a wrong picture; N1, BG or lit in the bed; the load means lower by more than
  1% or the main mix's throughput lower.  **Passed** (sections 4, 5).
- **Stage B** (`r1`): the API's names and comments.  Stop if the images are not stage A's byte for byte.  **Passed** (identical).
- **Stage C** (`q5` → `r2`): the player first, outside the ring.  The same stop rules as stage A.  Timing-neutral and 8k passed;
  **the load8 mean fell 1.2%: the throughput stop rule tripped**; not installed (its gate stopped there).  The user then accepted
  the load8 loss: rebased on `r1`'s sources (`tree-mp`: `sp/dx.6502`, `sp/plot.6502`, `HOTBYTES` 4,200), built as `p1`, gated in
  full and installed (plan section 60, `ret/install2.sh p1 mp`).
- **Install** (done, 2026-12-06: `ret/install.sh r1 mr`): `docs/engine-api.md` brought to the retained model (a new section 2.0,
  the API; 0, 1.1, 1.2, 1.3, 2.1, 2.4-2.7, 3.1, 4.1 and 5.2 in its terms), plan section 59 with the gate's results.

**Not built** (for the user): P-full; the bitmap order and its rounds; keeping the table across a jump; split ops and ST-reducing
draw orders (1.3); a changed-tile channel (no tile changes).
