# Video and stills of the automatic playthrough

Everything here runs the wasm Electron in node (`../web/site/elkweb.wasm`, Clock Signal's core: the same core as the recording's
elkx, checked by `../web/tools/fidelity.mjs`), boots the demo disc with SHIFT+BREAK and lets the disc's own reader play.
The disc is `--disc SSD`, by default `build/stage/demo/demo.ssd` (the preliminary disc if that is missing).

## The video

    nice -n 10 node video/render.mjs OUT.mp4                    # the whole playthrough, to 6 s after the reader hands over
    nice -n 10 node video/render.mjs OUT.mp4 --fields 15000     # the first five minutes

- One continuous take from one emulator run, every emulated field one frame at 50 fps. It starts at power-on: the "Acorn
  Electron" banner and BASIC's prompt for 3 s (`--prompt S`). Then comes SHIFT+BREAK as a user does it: SHIFT down, BREAK
  pressed and released, SHIFT up 0.6 s later. After that, the disc's boot, the title, the menu (about ten seconds, then the
  game starts by itself) and the whole game. It ends 6 s (`--tail S`) after the reader hands over at the end of the stream.
- Scaling is by whole numbers with nearest neighbour, in a 1920 x 1080 frame:
  - before the game's first loop, the 640 x 256 active picture x2 across and x4 down (1280 x 1024);
  - from then on, the game's window x4 across and x8 down (1792 x 1024). The window is 448 x 128 at (128, 30) of the
    picture, and it is all the game draws.

  The game window fills the frame: the full picture would show the play at a quarter of the area, with black below it.
  Each Electron pixel row becomes 4 or 8 lines, so the shape is about 8% wider than a PAL screen's (1.25 or 1.75 against
  1.15 or 1.62). Every offset is even, so 4:2:0 chroma never mixes two source pixels and the colours stay exact. A field
  with anything lit outside the window is counted and reported. In the first five minutes there were two: the screen
  changing mode as the game starts, and a single glitched field at loop 716. `--frame full` keeps the whole picture at
  x2/x4 throughout. `--size 2160` doubles everything (3840 x 2160). YouTube streams 4K uploads at a higher bit rate, so
  the pixels stay sharper there, but the file is larger and slower to encode.
- The sound is the emulator's own speaker at 48 kHz, kept at 960 samples a field through a small queue, high-passed at
  10 Hz (the speaker's output sits at a DC offset of about 0.23 of full scale), and encoded as AAC at 192 kbit/s.
- Frames go to ffmpeg's stdin and sound to its fd 3. Nothing is written to disk except the mp4.
- Options: `--crf` (default 16), `--preset` (default medium), `--fields N` (stop after N fields).

## Stills and GIFs

    node video/cut.mjs still LOOP OUT.png              # the first complete field after loop LOOP starts
    node video/cut.mjs gif LOOP SECONDS OUT.gif        # every 2nd field (25 fps); --every 1 for all 50
    node video/cut.mjs sheet L0 L1 STEP OUT.png        # a labelled contact sheet, for choosing a loop

These tools run to the loop without making pictures (about 500 fields a second), then capture. By default they crop to the
game's window (448 x 128 at (128, 30) of the capture), scaled 2x4; `--crop full` keeps the whole 640 x 256 picture. GIF frames
are mapped exactly onto the Electron's eight colours, with no dithering (`gif.py`, PIL).
