# Sheet jobs in AUX's unit (gt-sj, 2026-12-22)

**Result: built, calibrated and gated; the gain is real but small: mean random 3.251 -> 3.249 fields a loop (-0.09%), worst windows
5.154 -> 5.147 (-0.13%), own worst 1% 11.634 -> 11.615 (-0.16%), torn 1.30% -> 1.26%, never 0.**  That is about half of what
`an-tail/02-sheet-jobs-aux.md` reckoned (220 / 600 cycles a loop = 0.16% / 0.28%), and well under section 75's 0.7% / 2.3%.
The tunings tried (JS_M 2 and 4, JQ_R 7, JQ_M 6) did not improve on the specified values.

## What was built

As the proposal, with four departures (marked *):

- **Hot bank** (`sp/sp.6502`, `sp/part.6502`, `sp/path.6502`, `sp/dx.6502`):
  - `jq_s` after `jq_g` (`si_d` clears it: `NSLOT + 4`); `ce_n`, `ce_t` (4) in the padding after `pm_n` (no bytes moved: `sp_data` stays &8520).
  - `xs_stg`'s end: the room staged (`xm_g` &012F = `jq_g`, or 0 while `ce_t` is full), `xm_q` &0130 zeroed, `JSR TH_SPAN`, then the room
    written back, the colour table listed and `jq_s`, `jq_n` counted up once an entry.  * `ce_add` is in line, and a table equal to the
    last one listed is not listed again (an op's erase and draw share a table: the four entries go further).
  - `ct_used` ends `JMP cu_q`; * `cu_q` is in the spare before &80F3 (&8093-&80A9), not in the gap before the loops' page.
  - `xe_run`'s first lines empty the list when `jq_s` is 0.
  - `kj_go`: `LDA jq_s : BNE kj_sh`; `kj_sh` (`DEC jq_s : DEC jq_n : JMP TH_KS`) is before `kj_go` in the job block.
  - `th_ks` at `TH_KS` = `TH_PA` + 50 (&BF67, 8 bytes; `TH_PA_END` + 8); `sp_init` writes AUX's number at `th_ks + 1`.
- **AUX**:
  - `sp/ax.6502`: the queue `sq_sl, sq_sh, sq_il, sq_ih, sq_m, sq_ct, sq_hf` (16 each), `sq_rd`, `sq_wr`, `ks_m` after the sheet
    (&976B-&97DD, one page); `a_qn` on the loop's `DEC a_cc`.
  - * `a_ph`'s one-read head is now `JMP a_p1`: the sheet loop's code ended at &8BFF with no byte spare before the colour tables'
    page, so the one-read set-up and the queueing are in the new `sp/sj.6502`, after the plot logic (3 cycles more a one-read column;
    23 bytes freed before &8C00).
  - `sp/sj.6502` (new, included after `sp/vw.6502`): `a_p1` (&AEF8) and the timed way `ks_go` .. `ks_pt` (&AF65-&AFDB).
    * It is not a `#PBLOCK` inside the particles' timed area: the plot logic's entry `SPR_PO` (&AAB0) is fixed 7 bytes above that
    area's end.  `ks_go` is in one page by its place; its own ASSERTs and `sp/patcheck.py` (taught the region `ks_tbeg`-`ks_tend`, the
    root `ks_go`, the bases `sq_*`, `ax_data`, &3000, `a_ctp`, `ks_pt`) check it.
  - `sp/pa.6502` `pa_init` zeroes `sq_rd`, `sq_wr` (with `sp_init`'s `jq_s`); `PAD_unit` 161 -> 155 (`sp/paplace.py`: the timed area
    ends at &A978 as before).
- **Tools**: `min/mkbanks.py` copies the thunks to `TH_PA` + 58; `sp/tcheck.py` follows them that far; `sp/mkvars.py` names
  `xm_g`, `xm_q`; `min/h/jcal.mjs` writes sheet entries into AUX's `sq_*` and `jq_s`, takes their images from AUX's sheet and their
  colours from `a_ctp`, and checks `jq_s` 0 and `sq_rd` after.

## Calibration

| constant | before | now | how |
|---|---|---|---|
| `KJ_P` | 33 | 27 | the hot way is 6 cycles longer; `SHEET=0 jcal`: every unit 506 |
| `KS_P` | 21 (unused) | 13 | the sheet way measured 514 with 21 (`SHEET=2 jcal`), 506 with 13; `KS_N` 6 as before |
| `KP_TB` | &BCA3 | &BC91 | `sp/place.py` (timed code 591 bytes, order job keys) |
| `PAD_unit` | 161 | 155 | `sp/paplace.py` |

`pcal.mjs` does not measure `KJ_P` or `KS_P` (it forces the particles' ways); it confirms those and the slots are unchanged.
`sp/costs-bg0.6502` (BG8=0, already uncalibrated for `kj_first`) was not touched.

## Tests (final build: SP.bin ba365840.., AUX.bin f2c529bb.., GAME.rom 6a485c40..)

| test | result |
|---|---|
| `sp/tcheck.py` + `patcheck.py` | tcheck 263 instructions, 23 branches: 0 wrong; patcheck 757 instructions, 50 branches, 148 indexed: 0 wrong |
| `node min/h/pcal.mjs 6` | every way through a unit 506; slot 6 1171, slot 7 (window still) 1273, slot 8 1235, long slot 6821; exit 0 |
| `jcal.mjs 200`, SHEET=0 / 1 / 2 | units not 506: 0; slots not of their length: 0; 5494 / 3761 / 2366 screen bytes, 0 not as the model; queue wrong 0 |
| `pslot_t.mjs` | 1040 slots timed: 0 not of their length |
| `pstep_t.mjs 2000` | 2000 steps: 0 wrong |
| `pmake_t.mjs` | 600 / 600 / 600: 0 wrong |
| `sp/lwtest.py` | 2415 return addresses (6 sent back), 0 wrong |
| `sp/ebtest.py 5000` | 0 wrong |
| `sp/fatest.py 5000` | 0 wrong |
| `sp/kftest.py 20000 8000 ..` | 0 differences |
| `gate/whole.sh 3000` | GATE PASS 3000 loops; 3.12 fields a loop; VWM=1 identical to the reference; pictures 0 wrong; pfid PASS |
| `gate/edge.sh sj 301 312 4` | 12 seeds, 0 not clean |
| `bench/vbuild.sh sj1` + `gate/posab.sh sj1 sj0` | 112 positions, 34382 loops; 0 not identical |

## Windows (`bench/wm.sh`, 108 playthrough windows)

| set | mean random | worst windows | own worst 1% | own worst 0.1% | torn | never |
|---|---|---|---|---|---|---|
| sj0 (untouched copy) | 3.251 | 5.154 | 11.634 | 14.250 | 1.30% | 0 |
| **sj1 (delivered: JS_M 3, JQ_M 5, JQ_R 4)** | **3.249 (-0.09%)** | **5.147 (-0.13%)** | **11.615 (-0.16%)** | 14.250 (0.00%) | **1.26%** | 0 |
| sj2: JS_M 2 | 3.248 (-0.09%) | 5.147 (-0.13%) | 11.615 (-0.16%) | 14.250 | 1.28% | 0 |
| sj3: JS_M 4 | 3.248 (-0.09%) | 5.148 (-0.12%) | 11.621 (-0.11%) | 14.250 | 1.27% | 0 |
| sj4: JQ_R 7 (more room kept from short hot rows) | 3.250 (-0.06%) | 5.149 (-0.10%) | 11.727 (+0.80%) | 14.250 | 1.27% | 0 |
| sj5: JQ_M 6 | 3.251 (0.00%) | 5.150 (-0.08%) | 11.683 (+0.43%) | 14.312 (+0.44%) | 1.26% | 0 |

On sj0's own worst loops sj1 is lower: its worst 1% (161 loops) 11.634 -> 11.366 (-2.30%), its worst 0.1% 14.250 -> 13.812; most
fields in a loop 16 -> 15.  The "own worst" figures move little because other loops take their place.

Where the one-read columns went (`bench/prof.sh sj1`, a loop, random / worst windows): 2.27 / 6.01 one-read columns; **queued 1.17 /
2.98 (52% / 50%)**; not queued: no room 0.16 / 0.57, up-down 0.29 / 0.87, under 4 lines 0.65 / 1.57, page-crossing 0.006 / 0.025.
Two-read columns (0.62 / 1.75) are drawn by the tail as before.  So the queue takes what the proposal expected; the saving a
column is smaller than its 205 cycles.  JS_M makes no difference because a 3-line column saves about nothing after its queueing.

## Bytes

| where | before | now |
|---|---|---|
| hot bank below the timed code | 42 free | 16 free (timed +14, `xe_run` +8, 4 lost to page placement) |
| hot bank, gap before the loops' page | &82AF-&82FF (81) | &82ED-&82FF (19) |
| hot bank, spare before &80F3 | &8093-&80F2 | &80AA-&80F2 (`cu_q` 23) |
| hot bank thunks | to &BF66 | to &BF6E (`th_ks` 8) |
| AUX after the plot logic | 264 free | 36 free (`a_p1` 109, `ks_go` 119) |
| AUX cold area after the sheet | 149 free | 34 free (the queue 115); 23 freed before &8C00 |
| main memory | | &012F, &0130 (no source names them; the stack's least pointer is &D8) |

## Unfinished or doubtful

- **The gain is small** and close to the measure's resolution; whether 26 hot-bank bytes and 343 AUX bytes are worth 0.1% is the
  caller's call.  Up-down sheet columns (15% of one-read) cannot be added to `ks_go`: 2 cycles a row more is 16, and `KS_P` is 13.
- Not run: the whole recording (TN identity, pictures), `gate/quick.sh`, `gate/tools.sh` as a whole (its sprite-bank and unit tests
  were run singly, above; the playfield's sim / pftb were not: the playfield bank is byte-identical), the save/restore proofs, the
  stepped-slot check (`scal`), the Supervisor round trip (F0 after the overlay: `ld_run` reloads AUXC and `sp_init` / `pa_init`
  zero `jq_s`, `sq_rd`, `sq_wr`, by reading only).
- A sheet entry is counted (`jq_s`, `jq_n`) when its span returns, not as it is written: a display end inside the span does not
  draw that span's entries until the next field.  Gates and "never 0" saw nothing wrong from it.
- The copy's `min/build.sh` named `../disc/Exile.ssd`, which does not exist relative to the copy: `gate/whole.sh` failed at the
  oracle build until the line was pointed at `/Users/ebenupton/exile/disc/Exile.ssd` (original kept as `min/build.sh.copyfix0`).
  That is the copy's re-rooting, not the feature: **it is not in SJ.patch**.
- The copy has no `docs/`: `engine-api.md`, `memory-map.md`, `engine-patches.md` are not updated.
- BG8=0 (`sp/costs-bg0.6502`) not calibrated.

## Files

- Patch: `/Users/ebenupton/exile/port4/build/stage/gt-sj/SJ.patch` (`diff -ruN FILE.orig0 FILE` for 14 files, and the new
  `sp/sj.6502`).  Pristine copies: `FILE.orig0` beside each.
- Logs: `build/stage/sjt/*.log` (tools), `build/stage/sj1-gate.log`, `sj-edge.log`, `sj1-posab.log`, `sj{0..5}-wm.log`,
  `sj1-profan.log`; snapshots `build/stage/bench/tree-sj{0..5}`, `tree-sj{0,1}v`.
