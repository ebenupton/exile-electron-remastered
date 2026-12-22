# The engine's interface (port4)

The engine is everything that is not Exile: the tile bank (elkgame and the playfield), the hot bank (the blitter),
the spr bank (sheet, particles, plot logic, map lookup), main memory's stubs and the loader. This file is the
interface as it stands in port4. The long account of each mechanism (the retained scene, the tail's budget, the
raster, the water, the Supervisor) is the previous build's `port/docs/engine-api.md`, which still describes
everything not listed as changed here; `docs/engine-patches.md` lists the changes one by one.

## 1. The game's calls (foreground, the game bank paged)

| call | where it goes | in | out |
|---|---|---|---|
| `JSR TH_SPDRAW` (thunk, &BFDB, the same bytes in every bank) with X = the object's slot (0-15) | **spr** `spr_po` (`spr/pl.6502`): the plot logic | the object in the game's zero page (`this_object_*`, old and new), the skip flags, the views `VW_*` | the skip flags, `this_sprite_width`, `plotter_x` as the original's plotter leaves them; and one act on the slot in the hot bank, or none |
| the same with X = &80 / &81 | **spr** `vw_go` / `vw_rd` (`spr/vw.6502`): `vw_make`'s long way, first part | the target (zero page), the published window `WP_*` | `VM_N`, `VM_M` (the two views), `VM_B` |
| `mx_sync` (cold, main memory): pages the hot bank itself, `JSR SP_DRAW_E` with X = &80, Y = the man's palette bit | **hot** `sp_act` -> `sp_dr`: a loop's start | | every op published two loops ago is drawn before it returns |
| `JSR TH_PFTARGET` | **tile** `pf_target` | `lw_tg` (4 bytes: byte column, line) | the window's target set |
| `JMP pq_push` (game bank) | the particles' request ring in main memory (`PQ_*`) | kind, count, the object | the spr bank's units make and move them |
| `JMP rd_map` (cold) | **spr**: the map's byte the pointer names | `map_address` | A |
| `play_sound` (the original's) | the sound tables in the game bank; `snd_act` set | | the driver's tick plays it |

The plot's acts (from the spr bank's plot logic, by `TH_ACT`: page the hot bank, `JMP SP_DRAW_E`; the hot bank's RTS
returns into `TH_SPDRAW`, whose bytes are the same in every bank): X = 0 **show** (`dw_show`: the slot shows the
object's whole image at its place, or nothing if the plot left it off the view), X = 1 **ensure** (`dw_ensure`: an
unchanged object: shown if it is not). What the hot bank reads of the plot: the game's zero page and `SH_FLIP`,
`SH_TW`, `SH_TH`, `SH_TA`, `SH_TB` (&5B-&5F).

Clipping has one owner each, as before: the logic clips to the game's views (in the spr bank now) for what the
logic reads; the hot bank's executor clips each record to the window and the ring when it draws.

## 2. The interrupt (display end, once a field)

`lw_irq` (main memory) -> the tile bank's frame (`PF_FIRQ`: the long slot, the lock, the three small slots, the
window) -> `lw_clr` -> then:
- a field that is only its frame (the tail's drawing was interrupted): the sound tick, out;
- **no playfield tail** (74% of fields; E3): `lw_ntx`: the tick's second divider, the tick with I set, and if no slot
  is dirty (`LW_WW`) out by `lw_iq`; else the hot bank's `SP_EXEC2`;
- else `PF_TAIL`, `PF_FREND` (-> the hot bank's `sp_field`), `lw_dr` -> the hot bank's `SP_EXEC`: the tick (interrupts
  on), then the dirty slots drawn within the tail's time (`xb`), rows handed to the units as jobs.

Slots (fixed time, the tile bank's schedule): units of exactly 506 cycles: in the long slot first the sound tick's
items when the tail handed the tick over (`SQ_N`; the spr bank's `sk_item` by `TH_SQ`: E16), then a line-loop job of
the hot bank (`kj_go`), else a particles' unit in the spr bank (`kp_unit`, by `TH_PU`); the keyboard's read in slot 7.
The game's side of the particles: `pq_tick` once a loop, which waits for a pass far behind (`pq_wait`, E19).
Never hold interrupts off in the foreground or the tail for more than a few cycles: page with `cur_bank`.
Rules unchanged: every published position is drawn, at most a loop late; the man first and never half drawn but
when forced; every screen write of a sprite in interrupt context; scrolling only by the tile bank.

## 3. Shared main memory (one writer a byte)

`TH_HOME`, `TH_CUR`, `TH_PFB`, `TH_SPB` (&0400-&0403); `AX_BANK` &2F00; `LW_WW` &2F01 (the hot bank's `W_w`: a slot
dirty); `LW_PRE`, `LW_XD`; the water levels `WL_*`; `FL_W`, `QK_EQ`; the keyboard `KB_*`; the published window
`WP_*`; `VM_N`, `VM_M`, `VM_B` &2F3C-&2F44; `SQ_N` &2F03 (the tick's items owed), `MX_ST` &2F05, `PQ_PS` &2F06; `E_GEN`, `E_VL`, `VW_DV`; the particles' ring `PQ_*`; the sheet span's
staged variables `xz_*` &0118-&011F and the particles' staged clip `PA_*` &0124-&012E; `VM_ML` &02D1 (vw_make's
leads and flags). All in `common/ipc.6502`.

## 4. Build and checks

`./build.sh`: the hot bank and the spr bank's sprite side (`hot/build.sh`), the tile bank (`tile/build.sh`, elkgame
from `tile/ek/`), then the game (`main/build.sh`: `main/mkbanks.py` joins the spr bank's pieces and checks the thunks and the
map's bytes; `game/streams.py` splits the source by area; `main/layout.6502`; the loader, the Supervisor, the disc).
`gate/` holds the gates (`all.sh`: timing-neutral whole recording and the 112 positions, the banks' tools, the edge
sweep, eqstick, the forced effects, uiflow on four machine models, the save proofs; `whole.sh`: the oracle's
binaries and trace, the keyboard test, pictures, particle fidelity; `snd.sh`: the effects' write sequences);
`bench/` the measurements (`measure.sh`, `wm.sh`, `prof.sh`).
