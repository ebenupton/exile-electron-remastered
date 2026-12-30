# Video and stills of the automatic playthrough

Everything here runs the wasm Electron in node (`../web/site/elkweb.wasm`, Clock Signal's core: the same core as the recording's
elkx, checked by `../web/tools/fidelity.mjs`), boots the demo disc with SHIFT+BREAK and lets the disc's own reader play.
The disc is `--disc SSD`, by default `build/stage/demo/demo.ssd` (the preliminary disc if that is missing).

## The video

    nice -n 10 node video/render.mjs OUT.mp4                    # the whole playthrough, to 10 s after the reader hands over
    nice -n 10 node video/render.mjs OUT.mp4 --fields 15000     # the first five minutes

- Every emulated field is one frame at 50 fps, from power-on (the disc's loading screens included).
- The 640 x 256 active picture is scaled x2 across and x4 down (nearest neighbour) to 1280 x 1024, centred in 1920 x 1080 with
  black bars. These are the largest whole-number factors that fit 1080 lines. Each Electron pixel row becomes four lines, so the
  shape is close to a PAL screen's (1.25 against 1.15). The offsets (320, 28) are even, so 4:2:0 chroma never mixes two
  source pixels: the colours stay exact. `--size 2160` gives x4/x8 = 2560 x 2048 in 3840 x 2160. YouTube streams 4K uploads at
  a higher bit rate, so the pixels stay sharper there, but the file is about three times larger and slower to encode.
- The sound is the emulator's own speaker at 48 kHz, kept at exactly 960 samples a field, and encoded as AAC at 192 kbit/s.
- Frames go to ffmpeg's stdin and sound to its fd 3. Nothing is written to disk except the mp4.
- Options: `--crf` (default 16), `--preset` (default medium), `--tail S`.

## Stills and GIFs

    node video/cut.mjs still LOOP OUT.png              # the first complete field after loop LOOP starts
    node video/cut.mjs gif LOOP SECONDS OUT.gif        # every 2nd field (25 fps); --every 1 for all 50
    node video/cut.mjs sheet L0 L1 STEP OUT.png        # a labelled contact sheet, for choosing a loop

These tools run to the loop without making pictures (about 500 fields a second), then capture. By default they crop to the
game's window (448 x 128 at (128, 30) of the capture), scaled 2x4; `--crop full` keeps the whole 640 x 256 picture. GIF frames
are mapped exactly onto the Electron's eight colours, with no dithering (`gif.py`, PIL).
