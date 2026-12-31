# hot: the sprite bank (the blitter)

The sprite bank: the display interrupt's fixed-time slots, the render queue that draws the game's objects without flicker
(`dx.6502`, `ln.6502`), the plotter (`plot.6502`), the particles (`part.6502`) and the sprite images of the hot set, laid
out by `mksp.py` from the original's sprites (`sprites/`: `spdata.py` reads them from the original assembled from source;
`sprite-combos.json` is the set the game draws). `build.sh` assembles it into `build/sp/SP.bin`; the `*test.py` and `*check.py`
files are its unit checks (py65 models of the code). [`docs/render-queue.md`](../docs/render-queue.md) is the design.
