# tools/scroll: the background-square renderer's reference model

`sqmodel.py` renders an Exile background square from its parameters (as `plot_background_square`
receives them: zero page &71 flips, &73 palette, &75 sprite, &4F/&51 x/y low, &53/&55 x/y) and
the sprite sheet, and checks the result against a capture of the oracle's strips
(`harness/elkloop.mjs` `CAPT=file:loops`; `file.mem` is the oracle's memory with the cold bank
paged). The rule it establishes, exact on every byte of 300 sampled strips (12,612 bytes):
- size: width `(sprite_width_lookup & &F0) >> 4` + 1 pixels, height
  `(sprite_height_lookup & &F8) >> 3` + 1 lines;
- flips: `(width bit 0) << 7 | (height bit 0) << 6` EOR the square's flags; plain mirrors;
- sheet: 32 bytes a line, `ABCDabcd` = 4 pixels (index `A*2+a`, ...), the start pixel
  `((a AND 7) << 2 | a >> 6) * 4 + ((a >> 4) AND 3)`, the start line
  `((b >> 3) AND 31) + 32 * (b AND 3)` (a, b = `sprite_offset_a/b_lookup`);
- colours: 0 black, 1 = pair's right pixel, 2 = pair's left pixel, 3 = `pixel_table[palette >> 4]`;
  pair = `palette_value_to_pixel_lookup[palette AND 15] AND sprite_and`;
- position: x pixel `x * 16 + (x_low >> 4)`, y line `y * 32 + (y_low >> 3)`;
- a byte two squares share: bit 7 set, stored; else EOR (the overwrite mode).
