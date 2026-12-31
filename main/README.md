# main: main memory, the loader and the disc

Main memory's code and data (1 MHz): the display-end interrupt's stub (`low*.6502`), the inter-bank calls, the keyboard
scan (`low.6502` `lw_kbd`), the redraw (`redraw.6502`), the sound driver (`snd*.6502`), the cold game code the placement put
here, and the start (`start.6502`). Then the loader (`boot.6502`, `loader.6502`), the title and the Supervisor (`super.6502`,
`sv*.6502`, `ui/`), and the last link step: `layout.6502` places main memory and the game bank, `build.sh` assembles them,
`mkgame.py` makes the game bank's image and the disc (`build/min/e/exile-min.ssd`). `init.bin` is the game's first state
(the original's, from the oracle). `ui/` and `sv/gen_*.6502` hold the original's loading screen, font and Supervisor.
