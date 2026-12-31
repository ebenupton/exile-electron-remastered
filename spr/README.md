# spr: the fourth bank (AUX)

The bank of slow paths and support: the sprite sheet operations (`ax*.6502`), the particle placement (`pa*.6502`), the
plot logic (`pl.6502`), the map lookup the playfield reaches through a thunk (`aux.6502`), the Supervisor's helpers
(`uiaux.6502`) and the sound's key clicks (`sndk.6502`). It is assembled with the hot bank by `hot/build.sh`.
