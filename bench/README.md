# bench: the measurement benches

The tools that measured each build while the port was made: frame rates over fixed sets of saved positions, timing-
neutral traces, profiles, and the analyses behind the decisions in [`docs/history/`](../docs/history/). The gates
([`gate/`](../gate/README.md)) use some of them; the rest are kept so that the history's measurements can be repeated.

Everything here writes under `build/stage/` (`env.sh`: `R` is the repository, `BS` is `build/stage/bench`), and no
more than `EMU_JOBS` emulators run at once (`limit.sh`).

| Path | What |
|---|---|
| `snap.sh`, `vbuild.sh` | a build kept as `tree-NAME`; its VWM=1 build `tree-NAMEv` (the view forced to Exile's own: the oracle-equivalent build) |
| `measure.sh`, `wm.sh`, `table.py` | the measurement table: the 108 windows, B2 and B4 in real time, against the base and the previous build |
| `b1.sh`, `tn.sh` | the whole recording in real time (B1), and timing-neutral (`tn`, the state trace the gates compare) |
| `prof.sh`, `why.py`, `worst10/` | profiles per slot and PC; every operation a display fell in; the ten worst loops |
| `pos-win/`, `pos-b2/`, `pos-b4/`, `pos-exc/` | the saved positions: the 108 windows, B2's 112 and B4's 30 scenes |
| `*-list.txt` | the lists of positions and loop counts each set runs |
| `try.sh` | one candidate source built and checked at one position |

The scripts' first lines say what each takes and writes.
