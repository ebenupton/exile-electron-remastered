# The sound tick in stepping fields (worst-ten finding 6): what it is worth, and a design. NOT BUILT

On P56's predecessor (c2) the tick run in the tail costs 34,740 cycles over the ten worst loops, 3,474 a loop, 0.29 of a field in 9.2: a ceiling of about 3%, perhaps 2%
in practice, on the vertical-scroll clusters. It is the largest single item left. Why the tail runs it: in a field whose window steps the long
slot has 0-2 units, and the divider's write (`SND_W1`) is at slot 7's start, before the other five.

Design (from `hot/part.6502`, `main/sndl.6502`, `spr/sndk.6502` as they stand):
1. **The items in slots 6, 7 and 8's five units**, through the job hook, not a new test: slot 8 has no slack (`KP_S8` 0, `KP_S6` 4), but `kj_first`
   already tests `jq_n`, which is 0 in every stepping field. `sq_end`, for a stepping field with no job queued, sets `jq_n` to 1 and `kj_t`'s JMP operand
   to an item way with its own counter (not `SQ_N`, which `sl_0` takes). The last item puts both back.
2. That way is about 18 cycles longer than a unit's budget: take it from the items' end pads (`SK_PC` 80, `SK_PD` 50) and give the long slot's
   way (`sl_it`) a pad of the same.
3. **The keyboard**: slot 7 would read it in place of a unit. While items are owed, `ss_7`'s `LDA KB_REQ` operand points at a zero byte (the same 1 MHz
   access); `sq_end` does not hand over when `KB_REQ` is already up, so a request waits one field at most and cannot starve.
4. **The write**: `sq_end` sets `snd_wx` 0, so slot 7's `SND_W1` does nothing; `main/lwaft.6502`, at display end, calls `SND_W1` when `snd_sync` is 0 and
   `snd_wx` is not (a write worked out after slot 7). No flag is needed, and the register's sequence of values is unchanged.
Costs: about 20 timed bytes in the hot bank (an image or two), a few cycles in every field, and up to five units a stepping field from the
particles (`gate/pfid.sh` decides; only while no pass is in hand, if it must). Proof: tkcal's model extended to the new way, pcal, pslot_t, `gate/snd.sh`.
