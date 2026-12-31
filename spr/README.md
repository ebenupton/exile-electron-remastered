# spr: the fourth bank (AUX)

The bank of slow paths and support: the sprite sheet's cold path (`ax.6502`, `ax2.6502`) and the particles (`pa.6502`,
with `paplace.py` laying out their timed blocks), the plot logic (`pl.6502`), the playfield's copy of the map lookup
(`aux.6502`, reached through a thunk), the sound driver's tick as fixed-time items (`sndk.6502`), the AUX bank's control
bytes and the way out to the Supervisor (`uiaux.6502`), and the thunks into this bank (`axth.6502`, `path.6502`). It is
assembled with the sprite bank by `hot/build.sh`.
