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
- The framing is the Electron's whole active display, the 640 x 256 picture a monitor shows, black border included. It is
  scaled x2 across and x4 down with nearest neighbour to 1280 x 1024, at one scale from power-on to the end, and centred in
  1920 x 1080 with black bars (28 lines top and bottom, 320 columns each side). These are the largest whole-number factors
  that fit 1080 lines. Each Electron pixel row becomes four lines, so the shape is close to a PAL screen's (1.25 against
  1.15). A 4:3 1440 x 1080 file would hold the same 1280 x 1024 picture with narrower bars, but 1920 x 1080 is the standard
  16:9 frame, which YouTube and players show without reprocessing. Every offset is even, so 4:2:0 chroma never mixes two
  source pixels and the colours stay exact. The capture outside the 640 x 256 picture is checked every 5th field, and any
  lit pixel there would be reported (none in the samples). `--size 2160` doubles everything (2560 x 2048 in 3840 x 2160).
  `--frame game` is the earlier crop to the game's 448 x 128 window at x4/x8.
- The sound is the emulator's own speaker at 48 kHz, kept at 960 samples a field through a small queue, high-passed at
  10 Hz (the speaker's output sits at a DC offset of about 0.23 of full scale), and encoded as AAC at 192 kbit/s.
- Frames go to ffmpeg's stdin and sound to its fd 3. Nothing is written to disk except the mp4.
- Options: `--crf` (default 16), `--preset` (default medium), `--fields N` (stop after N fields).

## Stills and GIFs

    node video/cut.mjs still LOOP OUT.png              # the first complete field after loop LOOP starts
    node video/cut.mjs gif LOOP SECONDS OUT.gif        # every 2nd field (25 fps); --every 1 for all 50
    node video/cut.mjs sheet L0 L1 STEP OUT.png        # a labelled contact sheet, for choosing a loop

These tools run to the loop without making pictures (about 500 fields a second), then capture. By default they show the
whole 640 x 256 picture scaled 2x4 (1280 x 1024); `--crop game` crops to the game's 448 x 128 window. GIF frames
are mapped exactly onto the Electron's eight colours, with no dithering (`gif.py`, PIL).

## The opening's timeline

    nice -n 10 node video/timeline.mjs 3200 [--stills DIR]

This boots as the render does and prints each stage with its field and video time: the screen mode the OS keeps (&0282), the
demo's armed state and the game's first loop. On the final disc: the prompt from 0:00, SHIFT+BREAK at 0:03, the title from
0:23.9 to 0:33.5, the menu from 0:33.5 to 0:47.3, and the first game field at 0:51.94 (field 2,598).
