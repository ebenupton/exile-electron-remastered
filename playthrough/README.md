# The playthrough: the recording the video shows and the browser player replays

A complete game, from the first loop to the destinator delivered to the ship, played on the playable build
(`exile-electron.ssd`) with its keys given through the Electron's keyboard matrix: 113,218 game loops, 312,940 fields,
104 minutes 19 seconds of play. The destinator is delivered at loop 113,055.

| File | What | Check |
|---|---|---|
| `run.keys.bin` | The key log: 39 bytes a loop, one a game key in `keys_to_check`'s order (`emu/js/keys.mjs` `GAME`); bit 7 set means down at that loop. The emulator's matrix is set from it at each `process_keys`. | md5 24e26f4bb0ad51d29bb7a6f90606ee46 |
| `run.loops.bin` | The record: 10 bytes a loop, taken at the next `process_keys`: the fields the loop took, the matrix reads in it, a 4-byte hash of the core state (the objects, the man, the fuel, the pockets, the keys) and a 4-byte hash of the whole state (the state block and zero page). `emu/js/record5.mjs` writes it; every proof compares against it. | sha1 451d9c2b0e477fbfc065e7afefadaf75d14f83a4 |
| `provenance.tar.gz` | How the log was made: each of the 20 routes' manifest and every step's provenance (the controller, its inputs, the forks tried), as the playthrough tools wrote them. | |

Replay the log yourself (the emulator first: `make emu`):

    node emu/js/record5.mjs playthrough/run.keys.bin build/replay.loops.bin    # the record, from the test harness's start
    make web-disc; sh check/replay.sh 0                                         # the browser player's image from SHIFT+BREAK, all of it

Known limits of the playthrough (also in the top-level README): three stretches where the man moves off the screen
because the view keys hold the view elsewhere (loops 16,851, 41,011 and 63,474, for 185, 348 and 576 loops).
