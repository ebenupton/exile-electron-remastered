# Every (sprite, palette) the game can ask for: a conservative static analysis

From `tools/sprites/combos.py` over `src/exile.6502` (the handlers' reach by `tools/sprites/reach.py`: every branch
taken both ways, every subroutine entered).  It over-counts where a value depends on data it does not follow; it
does not under-count unless a write to the sprite or palette was missed (every store to them was read).

- **86 sprites** are drawn as objects (11 of them are also background tiles: &1A &23 &24 &25 &39 &3C &41 &45 &47 &60 &70).
- **949 (sprite, palette byte) pairs**; **949 distinct colourings** (palette bytes that give a sprite the same three colours are one).
- Without the coronium's random colour (2 sprites x 128 palette bytes) and the explosions' flicker: 444 pairs.
- Screen bytes if every distinct colouring were stored expanded, one way round: 43,424; the 86 sprites once: 4,514.

Mirrors are not analysed: assume all four for every sprite.

## What can set them

| what | types | sprites | palettes |
|---|---|---|---|
| made, converted, pulled in from the map | all | the type's base | the type's own (bit 7 off) |
| animation by velocity or timer | slimes, bullets, frogmen/worm/maggot, birds, nest dwellers | base + 0..2, ..3 or ..5 | - |
| the humanoid | player, crew, triax | &00-&07 | &33/&3E (player), own; EOR &0B damaged |
| imps, lightning, red slime | &29-&2D, &32, &09 | &64-&69, &6C-&70, &1C-&1F | - |
| damage / signal flash | chatter, robots, turrets, gargoyle, switch, maggot machine, destinator, capsule | - | own EOR &30 |
| a nest's child | types &00-&1F (the nest's data: 5 bits) | - | own EOR &3B |
| doors | &3C-&3F | - | 8 door palettes, and their low nibbles |
| colour cycles | grenade, hover ball, teleport beam | - | &52 &63 &35 &21 |
| others | yellow ball, chatter, fireballs, thruster, deadly sucker | - | &3C &39; &4B; &10 &34; &34 &00; 9 of the sucker's |
| coronium boulder and crystal | &55, &58 | - | **any of &00-&7F** (a timer, shifted) |
| explosion | any type that dies exploding becomes type &44 with the sprite it had | every such sprite | timer AND &13: &00-&03, &10-&13 |

## By sprite

| sprite | size | palettes (colourings) | types | palette bytes |
|---|---|---|---|---|
| &00 | 13x9 | 20 (20) | 00 02 26 44 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E |
| &01 | 11x17 | 20 (20) | 00 02 26 44 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E |
| &02 | 6x20 | 21 (21) | 00 02 26 44 57 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E A2 |
| &03 | 10x19 | 20 (20) | 00 02 26 44 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E |
| &04 | 5x22 | 21 (21) | 00 02 26 44 5E | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E 7E |
| &05 | 6x21 | 20 (20) | 00 02 26 44 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E |
| &06 | 7x21 | 20 (20) | 00 02 26 44 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E |
| &07 | 5x21 | 20 (20) | 00 02 26 44 | 00 01 02 03 05 0E 10 11 12 13 15 1E 25 2E 32 33 35 38 39 3E |
| &08 | 3x2 | 15 (15) | 13 14 17 18 44 | 00 01 02 03 10 11 12 13 16 2A 2D 45 5F 64 7E |
| &09 | 3x2 | 15 (15) | 13 14 17 18 44 | 00 01 02 03 10 11 12 13 16 2A 2D 45 5F 64 7E |
| &0A | 3x3 | 15 (15) | 13 14 17 18 44 | 00 01 02 03 10 11 12 13 16 2A 2D 45 5F 64 7E |
| &0B | 3x4 | 15 (15) | 13 14 17 18 35 44 | 00 01 02 03 10 11 12 13 16 2A 2D 45 5F 64 7E |
| &0C | 2x4 | 15 (15) | 13 14 17 18 44 | 00 01 02 03 10 11 12 13 16 2A 2D 45 5F 64 7E |
| &0D | 2x4 | 15 (15) | 13 14 17 18 44 | 00 01 02 03 10 11 12 13 16 2A 2D 45 5F 64 7E |
| &0F | 4x4 | 9 (9) | 36 44 | 00 01 02 03 10 11 12 13 14 |
| &10 | 7x13 | 6 (6) | 06 07 08 | 05 0F 34 3E 53 68 |
| &11 | 6x16 | 6 (6) | 06 07 08 | 05 0F 34 3E 53 68 |
| &12 | 6x17 | 6 (6) | 06 07 08 | 05 0F 34 3E 53 68 |
| &13 | 6x20 | 17 (17) | 1C 1D 1E 44 | 00 01 02 03 10 11 12 13 1B 20 2B 4C 55 65 6E 77 7C |
| &14 | 9x16 | 4 (4) | 01 38 | 1B 20 2B 4B |
| &15 | 6x15 | 10 (10) | 21 44 | 00 01 02 03 10 11 12 13 42 72 |
| &16 | 6x20 | 12 (12) | 22 23 24 25 44 | 00 01 02 03 10 11 12 13 2E 33 77 7B |
| &17 | 12x19 | 9 (9) | 37 39 3B 44 | 00 01 02 03 10 11 12 13 34 |
| &1A (tile too) | 9x16 | 1 (1) | 40 | 31 |
| &1B | 6x14 | 10 (10) | 05 44 | 00 01 02 03 09 10 11 12 13 32 |
| &1C | 10x5 | 4 (4) | 09 0A | 12 14 29 2F |
| &1D | 8x6 | 4 (4) | 09 0A | 12 14 29 2F |
| &1E | 6x8 | 13 (13) | 04 09 0A 44 | 00 01 02 03 09 10 11 12 13 14 29 2F 32 |
| &1F | 4x10 | 4 (4) | 09 0A | 12 14 29 2F |
| &20 | 5x8 | 128 (128) | 0B 44 45 55 | all &00-&7F,  |
| &21 | 3x5 | 20 (20) | 12 15 16 19 44 50 | 00 01 02 03 07 0F 10 11 12 13 21 34 35 3C 52 54 5A 61 63 6F |
| &22 | 2x2 | 128 (128) | 44 49 57 58 | all &00-&7F,  |
| &23 (tile too) | 16x32 | 5 (5) | 02 24 25 57 | 75 78 8E 92 9B |
| &24 (tile too) | 16x32 | 2 (2) | 56 57 | 75 81 |
| &25 (tile too) | 8x14 | 1 (1) | 26 | 7E |
| &2E | 7x8 | 10 (10) | 42 44 | 00 01 02 03 10 11 12 13 15 25 |
| &39 (tile too) | 16x32 | 1 (1) | 3A | 0C |
| &3C (tile too) | 16x8 | 21 (21) | 3E 44 | 00 01 02 03 05 06 0B 0C 0D 0E 10 11 12 13 15 1C 26 2B 2D 42 4E |
| &41 (tile too) | 4x32 | 21 (21) | 3F 44 | 00 01 02 03 05 06 0B 0C 0D 0E 10 11 12 13 15 1C 26 2B 2D 42 4E |
| &45 (tile too) | 8x14 | 10 (10) | 28 44 | 00 01 02 03 10 11 12 13 44 74 |
| &47 (tile too) | 16x32 | 10 (10) | 44 48 | 00 01 02 03 10 11 12 13 52 62 |
| &4A | 16x8 | 22 (22) | 3C 44 | 00 01 02 03 05 06 0B 0C 0D 0E 10 11 12 13 15 1C 26 2B 2D 42 4E 6B |
| &4B | 4x32 | 22 (22) | 3D 44 | 00 01 02 03 05 06 0B 0C 0D 0E 10 11 12 13 15 1C 26 2B 2D 42 4E 6B |
| &4D | 5x6 | 6 (6) | 51 52 53 54 56 57 | 12 15 1C 26 2B 2D |
| &4F | 3x4 | 2 (2) | 11 | 47 7C |
| &50 | 5x3 | 2 (2) | 11 | 47 7C |
| &51 | 3x4 | 2 (2) | 11 | 47 7C |
| &52 | 6x5 | 3 (3) | 0F 27 | 0B 17 2C |
| &53 | 6x6 | 3 (3) | 0F 27 | 0B 17 2C |
| &54 | 4x9 | 3 (3) | 0F 27 | 0B 17 2C |
| &56 | 13x15 | 1 (1) | 46 | 33 |
| &57 | 5x7 | 9 (9) | 44 47 | 00 01 02 03 10 11 12 13 31 |
| &58 | 5x5 | 2 (2) | 4E 4F | 0E 65 |
| &59 | 3x5 | 4 (4) | 2E 2F 30 31 | 01 02 35 3C |
| &5A | 7x4 | 4 (4) | 2E 2F 30 31 | 01 02 35 3C |
| &5B | 7x4 | 4 (4) | 2E 2F 30 31 | 01 02 35 3C |
| &5C | 5x6 | 4 (4) | 2E 2F 30 31 | 01 02 35 3C |
| &5D | 16x13 | 1 (1) | 43 | 2E |
| &5E | 8x10 | 12 (12) | 1F 20 44 | 00 01 02 03 10 11 12 13 23 59 62 69 |
| &60 (tile too) | 8x12 | 2 (2) | 4A | 5B 6B |
| &61 | 10x12 | 2 (2) | 0E | 4C 77 |
| &63 | 4x4 | 3 (3) | 33 34 60 | 1C 4F 55 |
| &64 | 5x14 | 5 (5) | 29 2A 2B 2C 2D | 0D 2B 46 51 53 |
| &65 | 6x14 | 5 (5) | 29 2A 2B 2C 2D | 0D 2B 46 51 53 |
| &66 | 7x14 | 5 (5) | 29 2A 2B 2C 2D | 0D 2B 46 51 53 |
| &67 | 5x12 | 5 (5) | 29 2A 2B 2C 2D | 0D 2B 46 51 53 |
| &68 | 5x14 | 5 (5) | 29 2A 2B 2C 2D | 0D 2B 46 51 53 |
| &69 | 4x12 | 5 (5) | 29 2A 2B 2C 2D | 0D 2B 46 51 53 |
| &6B | 3x8 | 1 (1) | 59 | 31 |
| &6C | 4x6 | 4 (4) | 32 5A 5B 5D | 0E 35 60 70 |
| &6D | 4x10 | 1 (1) | 32 | 70 |
| &6E | 8x10 | 1 (1) | 32 | 70 |
| &6F | 12x10 | 1 (1) | 32 | 70 |
| &70 (tile too) | 16x10 | 12 (12) | 0C 0D 32 | 1E 25 2C 2F 51 56 5E 5F 65 6C 70 7C |
| &71 | 8x2 | 5 (5) | 41 | 21 35 52 63 6F |
| &72 | 6x7 | 10 (10) | 10 44 | 00 01 02 03 10 11 12 13 53 68 |
| &73 | 5x5 | 10 (10) | 10 44 | 00 01 02 03 10 11 12 13 53 68 |
| &74 | 6x6 | 10 (10) | 10 44 | 00 01 02 03 10 11 12 13 53 68 |
| &75 | 6x8 | 2 (2) | 03 | 49 72 |
| &76 | 4x15 | 2 (2) | 4C 4D | 0F 4F |
| &77 | 9x8 | 1 (1) | 64 | 71 |
| &78 | 4x7 | 15 (15) | 1A 1B 44 | 00 01 02 03 10 11 12 13 21 35 3B 52 5A 61 63 |
| &79 | 4x5 | 2 (2) | 5C 63 | 22 70 |
| &7A | 6x5 | 1 (1) | 5F | 63 |
| &7B | 6x5 | 2 (2) | 4B | 1F 2F |
| &7C | 5x5 | 2 (2) | 61 62 | 57 63 |

## What the recorded game plots (dynamic)

`tools/sprites/hotlog.mjs` replays the whole recorded game (115,548 loops, to the end) on the enhanced BBC build and
reads every live object's sprite, palette and mirrors from the object stack at each loop.

- On screen: 4.30 objects a loop; 2.96 of them have moved or changed and must be redrawn.
- **589 (sprite, palette) pairs** are seen, all within the static list (949); 998 with the mirror across told apart;
  80 of the 86 sprites.
- Screen bytes redrawn over the run: 15,927,057 (138 a loop, each drawn twice: off and on).

### Coverage against bytes kept pre-expanded

Ranked by redraws (the bytes saved per byte kept).  One pixel alignment; both alignments double the bytes.

| copies kept | bytes | share of all bytes redrawn |
|---|---|---|
| 1 | 8 | 1.4% |
| 2 | 74 | 9.2% |
| 4 | 158 | 16.2% |
| 8 | 386 | 28.8% |
| 12 | 519 | 34.9% |
| 16 | 807 | 46.4% |
| 24 | 1,248 | 60.9% |
| 32 | 1,504 | 65.9% |
| 48 | 2,593 | 80.0% |
| 64 | 3,496 | 87.6% |
| 96 | 4,523 | 92.4% |
| 128 | 5,317 | 93.9% |
| 200 | 8,365 | 96.9% |
| 998 | 29,342 | 100.0% |

### The hottest

| # | sprite | size | palette | across | types | redraws | bytes | running bytes | running share |
|---|---|---|---|---|---|---|---|---|---|
| 1 | &0B | 3x4 | &00 | no | 35 44 | 26,998 | 8 | 8 | 1.4% |
| 2 | &04 | 5x22 | &3E | yes | 00 | 18,912 | 66 | 74 | 9.2% |
| 3 | &04 | 5x22 | &3E | no | 00 | 13,864 | 66 | 140 | 14.9% |
| 4 | &53 | 6x6 | &0B | yes | 27 | 11,412 | 18 | 158 | 16.2% |
| 5 | &60 | 8x12 | &5B | yes | 4A | 9,856 | 48 | 206 | 19.2% |
| 6 | &53 | 6x6 | &0B | no | 27 | 8,996 | 18 | 224 | 20.2% |
| 7 | &01 | 11x17 | &3E | yes | 00 | 8,556 | 102 | 326 | 25.7% |
| 8 | &16 | 6x20 | &33 | no | 25 | 8,216 | 60 | 386 | 28.8% |
| 9 | &63 | 4x4 | &4F | no | 34 | 7,724 | 8 | 394 | 29.2% |
| 10 | &01 | 11x17 | &3E | no | 00 | 7,405 | 102 | 496 | 33.9% |
| 11 | &63 | 4x4 | &1C | no | 33 | 7,102 | 8 | 504 | 34.3% |
| 12 | &52 | 6x5 | &0B | yes | 27 | 6,820 | 15 | 519 | 34.9% |
| 13 | &16 | 6x20 | &33 | yes | 25 | 6,434 | 60 | 579 | 37.3% |
| 14 | &02 | 6x20 | &3E | yes | 00 | 6,354 | 60 | 639 | 39.7% |
| 15 | &56 | 13x15 | &33 | no | 46 | 6,325 | 105 | 744 | 43.9% |
| 16 | &00 | 13x9 | &3E | no | 00 | 6,267 | 63 | 807 | 46.4% |
| 17 | &02 | 6x20 | &3E | no | 00 | 6,107 | 60 | 867 | 48.7% |
| 18 | &00 | 13x9 | &3E | yes | 00 | 6,067 | 63 | 930 | 51.1% |
| 19 | &52 | 6x5 | &0B | no | 27 | 5,339 | 15 | 945 | 51.6% |
| 20 | &16 | 6x20 | &7B | yes | 23 49 | 5,336 | 60 | 1,005 | 53.6% |
| 21 | &16 | 6x20 | &7B | no | 23 49 | 5,257 | 60 | 1,065 | 55.6% |
| 22 | &56 | 13x15 | &33 | yes | 46 | 5,043 | 105 | 1,170 | 58.9% |
| 23 | &60 | 8x12 | &5B | no | 4A | 4,568 | 48 | 1,218 | 60.3% |
| 24 | &76 | 4x15 | &4F | no | 4D | 3,497 | 30 | 1,248 | 60.9% |
| 25 | &21 | 3x5 | &34 | no | 19 | 3,425 | 10 | 1,258 | 61.2% |
| 26 | &20 | 5x8 | &4B | yes | 45 49 55 | 3,279 | 24 | 1,282 | 61.6% |
| 27 | &03 | 10x19 | &3E | yes | 00 | 3,060 | 95 | 1,377 | 63.5% |
| 28 | &03 | 10x19 | &3E | no | 00 | 3,033 | 95 | 1,472 | 65.3% |
| 29 | &71 | 8x2 | &35 | no | 41 | 3,009 | 8 | 1,480 | 65.4% |
| 30 | &71 | 8x2 | &21 | no | 41 | 2,988 | 8 | 1,488 | 65.6% |
| 31 | &71 | 8x2 | &52 | no | 41 | 2,984 | 8 | 1,496 | 65.7% |
| 32 | &71 | 8x2 | &63 | no | 41 | 2,971 | 8 | 1,504 | 65.9% |
| 33 | &08 | 3x2 | &7E | yes | 13 44 | 2,681 | 4 | 1,508 | 65.9% |
| 34 | &04 | 5x22 | &33 | yes | 00 49 5E | 2,675 | 66 | 1,574 | 67.1% |
| 35 | &0D | 2x4 | &7E | no | 13 44 | 2,543 | 4 | 1,578 | 67.1% |
| 36 | &58 | 5x5 | &65 | no | 4E | 2,487 | 15 | 1,593 | 67.4% |
| 37 | &01 | 11x17 | &33 | no | 00 | 2,338 | 102 | 1,695 | 68.9% |
| 38 | &00 | 13x9 | &33 | no | 00 | 2,287 | 63 | 1,758 | 69.8% |
| 39 | &04 | 5x22 | &33 | no | 00 49 5E | 2,226 | 66 | 1,824 | 70.7% |
| 40 | &58 | 5x5 | &0E | no | 4F | 2,189 | 15 | 1,839 | 70.9% |
| 41 | &5D | 16x13 | &2E | no | 43 | 2,139 | 104 | 1,943 | 72.3% |
| 42 | &76 | 4x15 | &4F | yes | 4D | 2,010 | 30 | 1,973 | 72.7% |
| 43 | &01 | 11x17 | &33 | yes | 00 | 1,968 | 102 | 2,075 | 73.9% |
| 44 | &20 | 5x8 | &4B | no | 45 49 55 | 1,939 | 24 | 2,099 | 74.2% |
| 45 | &39 | 16x32 | &0C | no | 3A | 1,888 | 256 | 2,355 | 77.2% |
| 46 | &17 | 12x19 | &10 | no | 37 39 44 | 1,879 | 114 | 2,469 | 78.6% |
| 47 | &16 | 6x20 | &2E | no | 22 44 | 1,872 | 60 | 2,529 | 79.3% |
| 48 | &3C | 16x8 | &4E | yes | 3E | 1,833 | 64 | 2,593 | 80.0% |

### By sprite, any palette

| sprite | size | share of bytes redrawn |
|---|---|---|
| &04 | 5x22 | 16.0% |
| &01 | 11x17 | 13.1% |
| &16 | 6x20 | 10.8% |
| &56 | 13x15 | 7.5% |
| &00 | 13x9 | 6.5% |
| &02 | 6x20 | 6.0% |
| &17 | 12x19 | 5.3% |
| &03 | 10x19 | 4.9% |
| &60 | 8x12 | 4.5% |
| &39 | 16x32 | 3.0% |
| &53 | 6x6 | 2.4% |
| &20 | 5x8 | 1.8% |
| &5D | 16x13 | 1.4% |
| &0B | 3x4 | 1.4% |

## The proposed hot set

**40 (sprite, palette) pairs of 26 sprites: 6,998 bytes, 85.7% of the bytes redrawn in the recorded game.**

Each pair is kept as screen bytes at both pixel alignments, and both ways round across unless the sprite is
only ever drawn one way (under a fifth of its redraws the other way).  Chosen by bytes redrawn per byte kept, to a
7,000-byte budget.  The pairs marked * are the core (23 pairs, 3,654 bytes, 68.8%): what to keep if the bank is short.
Everything else takes the generic path: the other 46 sprites, the rarer palettes of these, the coronium's random
colours and the explosions' flicker.

| sprite | size | what | palettes | ways round | bytes | share |
|---|---|---|---|---|---|---|
| &04 | 5x22 | player, protection suit | &3E* &33* | both | 528 | 14.7% |
| &01 | 11x17 | player | &3E* &33 | both | 816 | 12.2% |
| &16 | 6x20 | cyan clawed robot, magenta clawed robot, red clawed robot | &33* &7B* &2E | both | 840 | 12.1% |
| &56 | 13x15 | cannon | &33* | both | 420 | 7.0% |
| &02 | 6x20 | player | &3E* &33 | both | 560 | 6.4% |
| &00 | 13x9 | player | &3E* &33 | both | 504 | 6.1% |
| &60 | 8x12 | destinator | &5B* | both | 216 | 4.6% |
| &17 | 12x19 | engine thruster, fireball, moving fireball | &10 &34 | both | 988 | 4.0% |
| &03 | 10x19 | player | &3E* | both | 418 | 3.8% |
| &39 | 16x32 | giant wall | &0C | one | 544 | 2.9% |
| &53 | 6x6 | maggot | &0B* | both | 84 | 2.5% |
| &5D | 16x13 | chest | &2E | one | 221 | 1.3% |
| &0B | 3x4 | engine fire | &00* | one | 16 | 1.3% |
| &52 | 6x5 | maggot | &0B* | both | 70 | 1.3% |
| &76 | 4x15 | full flask | &4F* | both | 150 | 1.1% |
| &63 | 4x4 | blue mushroom ball, red mushroom ball | &4F* &1C* | one | 40 | 0.9% |
| &20 | 5x8 | coronium boulder, rock | &4B* | both | 96 | 0.7% |
| &3C | 16x8 | horizontal stone door | &4E | one | 136 | 0.7% |
| &58 | 5x5 | cannon control device, remote control device | &65 &0E | both | 120 | 0.6% |
| &71 | 8x2 | teleport beam | &35* &21* &52* &63* | one | 72 | 0.6% |
| &21 | 3x5 | active grenade, inactive grenade, plasma ball | &34* &6F | one | 40 | 0.3% |
| &0D | 2x4 | icer bullet | &7E* | both | 24 | 0.2% |
| &08 | 3x2 | icer bullet | &7E | both | 16 | 0.1% |
| &7B | 6x5 | energy capsule | &1F | one | 35 | 0.1% |
| &5B | 7x4 | green/yellow bird | &35 | one | 32 | 0.1% |
| &22 | 2x2 | coronium crystal | &03 &11 | one | 12 | 0.0% |
