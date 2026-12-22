# WM: "water is big; can you squeeze it somehow to fit the map lookup in there"

Short answer: **no, the map lookup does not fit in the tile bank, and not by a little.** The water can be squeezed, and
has been (620 bytes at no cost in cycles, built and gated here; another 234 bytes of its second page were never used),
but the lookup needs 2,662 and the tile bank ends up with 887 free. With no water at all the bank would still be short.
Speed does not argue either way: the playfield calls the lookup 0.6 times a loop.

What was built in this copy is the water's squeeze alone (`WM.patch`): the lookup stays in spr.

## 1. Byte budget

### What is needed: the map lookup, `spr/aux.6502`, &8000-&8A66

| piece | bytes |
|---|---|
| entry `aux_map`, `pf_plot`'s end, 11 variables | 30 |
| the generator: the background-object search 136, `determine_background` 647, a 3-byte table | 786 |
| a square's sprite, mirrors and palette (`setup_background_sprite_values_from_08_09`) | 145 |
| tables: `background_objects_x_lookup` 255, `background_objects_handler_lookup` 255, palettes 64, `background_lookup` 45, eight small ones 57 | 676 |
| the map's bytes (`map_data`: E1/P01's one copy) | 1,024 |
| end | 1 |
| **all** | **2,662** |

So 961 of code and variables, 676 of tables, 1,024 of map.

### What the tile bank has, and what each squeeze gives

| source | bytes | cycles | risk | state |
|---|---|---|---|---|
| free rows before (2 + 21 + 1 + 8 + 1) | 33 | - | - | as found |
| **water: `pw_cls` and `pw_dh` (a page each) made code** in `pf_water`: three balanced ways of 13 cycles, then 32: the same 45 as the two table reads | 492 | 0 | fixed-time code changed: measured | **built, gated** |
| **water: `pw_g` (144) made `w + pw_gh[w mod 16]`** (16 bytes); two `CLC`s that were never needed pay for it | 128 | 0 | as above | **built, gated** |
| (the split between the two is approximate; 620 together, measured: the tables are reordered so that their `ALIGN`s' pads, 248 bytes on the first try, are not needed) | | | | |
| **water's second page**: the step tables reach only 22 bytes into it; &BE16-&BEFF was never used | 234 | 0 | none (now a checked free row) | **found, checked** |
| **free now** | **887** | | | |
| the map thunk `TH_MAP`, if the lookup were local | 30 | 0 | | not built |
| water: `pw_y8l`, `pw_y8h` (8 x the window's line + 1) computed | about 240 | +8 to +10 in `pf_water` | `PF_W_PAD` is 0 and `PW_R` is at its cap (5): the long slot would lose a unit every field, and the units' costs would need calibrating again | not built |
| water: `pw_tla` / `pw_tlb` overlapped | 16 | 0 | | not worth it |
| untimed start-up code to main memory: `pf_init` 328, `pf_lnk`/`pf_unl` 86, `pf_cprows`/`pf_want` 79 | about 490 | 0 a loop (start-up at 1 MHz) | takes most of main memory's 627; moves tile's own function out of tile | not built |
| tiles: `es_ca`/`es_cb` hold 4-bit values in 4,096 bytes | 2,048 | a mask in every read of the fixed-time column and row kernels | the hottest timed code in the bank | no |
| elkgame, the line tails (192), the tail's entry, the grid, the timed steps | 0 | | nothing unused found in the audit's rows; the engine is raster-locked | no |

### Does it close?

| variant | needs | has | short by |
|---|---|---|---|
| the whole lookup in tile | 2,662 | 887 + 30 | **1,745** |
| the same with the water deleted outright (its code 414, variables 23, tables 1,336, pages 512, dummy tail 12 = 2,297; the 192 of line tails are the engine's) | 2,662 | 33 + 2,297 + 30 = 2,360 | 302 |
| code and tables in tile, the map's 1,024 bytes left in spr (one paged read on the 10% of calls that are mapped) | 1,638 + about 20 | 917 | about 740 |
| code in tile, tables shared with the game's own copy in main memory, map bytes in spr | about 1,000 | 917 | about 85-115 |
| code or data in main memory instead | 688 free there in all (627 in one run) | | the tables' 676 or the map's 1,024 do not fit |

The water alone cannot do it, squeezed or deleted. Nothing else in the bank is slack: the audit's rows are engine,
tile data, timed code, and the tail.

### The nearest alternative, and why it is not built

Code in tile; the tables not copied at all, read from the game's own in main memory (`background_objects_x_lookup`
&0A00, `background_objects_handler_lookup` &0B00, `background_palette_lookup` &0968, `background_lookup` &0C91: the
game keeps them there, visible from every bank); the map's bytes still in spr behind a paged read. It would free 1,638
bytes in spr and remove 628 bytes stored twice. It is short by about 100 bytes in tile, which the start-up code's
move to main (or the `pw_y8` tables at a cycle cost) would cover. Estimated cycles: 30 saved on each of 0.6 calls a
loop, 30 paid on the mapped tenth, about 3 for 1 MHz table reads: about 14 cycles a loop in 130,000, noise.

Not built, by judgement:
- it needs a **game patch**: the game's search writes a sentinel into `background_objects_x_lookup` (the next range's
  first entry) with interrupts on; the tail, in the interrupt, would read that entry wrong unless the game publishes
  the saved byte and its place. That is new shared state between the logic and the interrupt, for a role's sake;
- the map's bytes stay in spr, so the "not as pure" item would shrink, not go;
- it spends tile's and main memory's last free bytes on it.
It deserves its own memo if wanted; the 887 bytes now free are what makes it nearly possible.

## 2. The four questions

**(a) The water.** `tile/water.6502` is fixed-time raster code: `pf_water` (the slot below the window: the waterline's
line in the window, its class, which two of the sixteen line tails to patch), `pf_haw` (slot 6: the palette line's
values, the step tables' operands), `pf_hcw` (slot 8: two tails put back, two patched). The "two pages" at &BD00 are
step tables the patched tails read by `ldx STEP,y`: 180 bytes used, an entry every sixteen. The other 1,336 bytes were
lookup tables for `pf_water`, three of them plain arithmetic bought with bytes: the class by n (256), n's high bits by a
high byte (256), block counts (144). Those three are code now. Moving tables to main memory or spr was not needed and
would not be free: `pf_water` has no pad left (`PF_W_PAD` 0) and its slot's unit count is at its cap, so a 1 MHz
stretch has nowhere to go; spr is not paged there.

**(b) The lookup.** 961 code, 676 tables, 1,024 map (above). The code is Exile's own generator, cut by
`tile/mkpfmap.py`, with its speed-ups; there is no slack of the size needed. Reads a call, from the profile:
4.4-4.8 table reads, 0.10-0.12 map reads. So data elsewhere would be cheap in cycles; it is bytes that are missing
(main memory has 688 free).

**(c) Stored twice?** The playfield has no map of its own: its map *is* the lookup, and the grid (384 bytes at &A500)
is a cache of the squares about the window. What is stored twice is the lookup's code and tables against the game's
own: the game's generator in the game bank (&8D4F-), its tables in main memory (&0968-&0CC6). E1 shared only the
map's bytes. The tile data (blocks, block columns, column pixels, palette tables) has no duplicate: 256 of 256 column
numbers used, 68 distinct palette tables.

**(d) Cycles** (profile `bench/prof-by`, random / worst windows):

| | a loop |
|---|---|
| the playfield's lookup calls (the tail, by `TH_MAP`) | 0.60 / 0.62 |
| cycles in the lookup | 213 / 238 (355 / 386 a call) |
| the crossing today (`TH_MAP`, both banks' halves) | 18.0 / 18.5 (30 a call) |
| of those calls, mapped (one read of the map's bytes) | 0.059 / 0.074 |
| the game's `rd_map` (main memory, pages spr) | 0.46 / 0.48 calls, 37 / 39 cycles |
| the game's own generator (game bank, never pages) | 4.0 / 5.5 calls |
| anything in spr calling the lookup | none (entries at &8000 = `TH_MAP`'s executions) |

With the lookup in tile the playfield would save 18 cycles a loop of about 130,700 (0.014%); `rd_map` would page tile
instead of spr, the same. The move is a question of bytes and roles only.

## 3. What was built: the water, 620 bytes smaller, the same cycles

Files (each with `FILE.orig0` beside it): `tile/water.6502`, `tile/mkpf.py`; new `tile/weq.py`;
`docs/explainer-memory/gen.py` (and its outputs `check.txt`, `index.html`, `snap/`). Only the tile bank's image
changes (and `PF_FL`'s address in the low code's constants); `GAME.rom` is byte for byte the same
(md5 0d5c8ec01150e6782e1e659cbc411bb1).

- `pf_water`, the class: `TAX : BCC pw_b : CPX #4 : BCS pw_h : NOP : BCC pw_m` with X left as D's high byte (0-3),
  4 (below the window) or 5 (the borrow: above), 13 cycles each way; then `pw_l >> 3 ORA pw_d6,X` and the class as
  `(pw_c6,X + (n >= 1)) x 2`. 45 cycles, as the two tables' way was.
- `pf_water`, the tail's Y: `w + pw_gh[w mod 16]` for `pw_g[w]`; the indices swapped between X and Y so that no load
  is added; two `CLC`s dropped where C is 0 by construction. 44 cycles, as before.
- The tables in an order that needs no pad, each `ASSERT`ed inside one page (`PW_1P`).
- `tile/mkpf.py`: fills `pw_gh`, checks it against the old `pw_g` for every w, and asserts the water's second page is
  zeros from +278.
- `tile/weq.py OLD NEW [N]`: the three water routines of two builds on a bare 6502 with the same inputs: cycles and
  everything the screen or the particles see.

Where things are now (tile bank):

| range | bytes | what |
|---|---|---|
| &B4F9-&B69E | 422 | water split: code (`pf_slw` &B4F9, `pf_water` &B4FC, `pf_haw` &B5DB, `pf_hcw` &B622, `pw_reset` &B694) |
| &B69F-&B6C7 | 41 | `pf_fl`, water variables |
| &B6C8-&B98B | 708 | water split: tables (was 1,336): `pw_rt` &B6C8, `pw_p8` &B700, `pw_tcx` &B780, `pw_tla` &B7C0, `pw_tlb` &B800, `pw_y8l` &B840, `pw_t0o` &B8D0, `pw_gh` &B8F0, `pw_y8h` &B900, `pw_d6` &B980, `pw_c6` &B986 |
| **&B98C-&BBFF** | **628** | **free** (was 8) |
| &BC00-&BCFF | 256 | line tails, dummy tail, the tail's entry (unchanged) |
| &BD00-&BE15 | 278 | water's step tables |
| **&BE16-&BEFF** | **234** | **free** (always was; now a row of the audit, checked zeros) |
| &BF00- | | `eq_rnd`, `TH_MAP`, the jobs' entries, gates, thunks (unchanged) |

Free rows in the tile bank: 33 before, **887** now (628 + 234 + 21 at &8BE2 + 2 + 1 + 1).
Freed in spr: nothing; the lookup has not moved.

## 4. Gates

Baseline (`wm0`, the untouched copy) and the build (`wm1`):

| gate | result |
|---|---|
| `./build.sh` | builds; `playfield bank &8CAD-&B98C free 1459 and 21` |
| `tools/mapreport.py` | `tile bank: the engine &8000-&8CAC, the playfield &8CAD-&B98C; largest spans 1459 (NOT free: ...) and 21` |
| audit (`docs/explainer-memory/gen.py` on a fresh snapshot) | `ALL CHECKS PASS`; `tile: 57 regions ... no gap or overlap`; `free rows in the whole bank 887` |
| `tile/weq.py` old against new, 48,192 cases | cycles (294, 93, 161) both; `0 DIFFERENT in what the screen or the particles see` |
| `gate/tools.sh wm1` against `wm0` | every line the same but the two tests that draw random cases (`pstep`: 2000 steps 0 wrong; `jcal`: 0 not as the model) |
| - sim, four ways | logs byte for byte the baseline's: `20000 fields, 0 wrong`; slot cycles 6446 / 6110 / 5947-5952 |
| - pftb, eight ways | each `0 with ring errors; picture: 3999 compared, 0 wrong`; the `timing:` and `lock:` lines identical to the baseline's (`0 not on line 0`) |
| `bench/vbuild.sh wm1; gate/posab.sh wm1` | `posab wm1 base: 112 positions, 34382 loops; 0 not identical (or of another length)` |
| `gate/whole.sh 3000` | `GATE PASS 3000 loops; 2.99 fields a loop`; pictures 0 wrong |
| `gate/pfid.sh` | `pfid: PASS` |
| `gate/edge.sh wm1 301 312 4` | `edge 301-312: 12 seeds, 0 not clean` |
| `gate/quick.sh wm1` | eqstick rt and tn `EQSTICK PASS`, pictures 0 wrong; fxt A, B, C (forced water, flash, earthquake) 0 with something wrong; uiflow def, 45, p3, sd `28 ok, 0 FAIL; PASS`. The nine lines equal the baseline's, and the three fx logs differ only in elapsed seconds |
| `node gate/h/pslot_t.mjs` | `1040 slots timed: 0 not of their length` |
| `node gate/h/tkcal.mjs 300` | `units 522 x300, 523 x3000; the long slot not 6821: 0; state not as the model after 0` |
| `python3 hot/tcheck.py` | `256 instructions ... 0 wrong` |
| `python3 spr/patcheck.py` | `708 instructions from &A267 to &A978 ... 0 wrong` (the spr bank is untouched) |

Speed:

```
wm0: vs wm0: rand (+0.00%) 3.068 | worst (+0.00%) 4.803 | 1% (+0.00%) 10.627 | 0.1% (+0.00%) 13.125 | torn (1.06%), the never 0
wm1: vs wm0: rand (+0.00%) 3.068 | worst (+0.00%) 4.803 | 1% (+0.00%) 10.627 | 0.1% (+0.00%) 13.125 | torn (1.06%), the never 0
```

## 5. What to update in `docs/memory-map.md` if the patch is taken

The tile row's contents, replacing "the water's raster split, the line tails":

> the water's raster split (code &B4F9, tables &B6C8-&B98B, step tables &BD00-&BE15), the line tails; 887 bytes free
> (&B98C-&BBFF, &BE16-&BEFF, 21 at &8BE2)

The spr row is unchanged (the map lookup is still at &8000-&8A66).

The item under "What is not as pure as the roles say":

> - The **map lookup** is the tile bank's function but lives in spr: its 2,662 bytes (961 of code, 676 of tables,
>   the map's 1,024) do not fit. The tile bank has 887 bytes free since the water's tables were squeezed (WM);
>   with no water at all it would have 2,360. Speed is not the reason either way: the playfield calls the lookup 0.6
>   times a loop, and the crossing is 18 cycles a loop. (`mapreport.py`'s span, now 1,459 at &B98C-&BF3E, still
>   counts the line tails, the tail's entry, the water's step tables, `eq_rnd` and the map thunk: 596 in use.)
>   The nearest way to bring the code home (tables shared with the game's in main memory, the map's bytes left in
>   spr) is about 100 bytes short and needs a game patch for the search's sentinel: `WM-REPORT.md`.

## 6. Doubts

- `weq.py` samples (every window line x block phase x row start, then 40,000 random cases); it is not exhaustive.
  The pftb pictures and the forced-water runs agree with it.
- In classes 0 and 3 (no surface in the window), and for tail A in class 1, the working bytes `pw_ya`, `pw_yb`,
  `pw_ra`, `pw_oa`, `pw_ob` differ from the old build's: there the old code read past `pw_g`'s end. They go only
  into the dummy tail, which is never run.
- The tables have no pads now. A change to the water's code size will fail a `PW_1P` assert at build time and want
  the order looked at again; it will not go wrong silently.
- `gen.py` needed two small changes to run on a fresh snapshot at all: `tools/mapreport.py`'s wording has changed
  since the audit was written (the tile line, and the game bank's 64). They are in the patch, marked `wm`.
- The byte estimates for what was not built (`pw_y8`, the start-up code, the shared-tables variant) are counts
  from the listings, not builds.
- The gate chain ran on a machine under heavy load from other jobs; all results are emulated time, so that changes
  nothing but how long it took.
