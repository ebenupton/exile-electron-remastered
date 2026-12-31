# tools: the build's shared tools

| Tool | What |
|---|---|
| `beebasm-path.sh`, `build-beebasm.sh`, `build-cc65.sh` | The assemblers, built from `third_party/` into `build/tools/`. |
| `compat/md5` | The macOS `md5` command, for Linux: put on `PATH` by `check/run.py` and `bench/env.sh` only where `md5` is missing. |
| `series.py` | The game as the original plus its patch series: `check`, `new`, `doc` (`docs/patches.md`). |
| `mkdisc.py` | The oracle build's disc. |
| `mapreport.py` | The sizes of every bank and of main memory, from the last build. |
| `climb.py`, `climb_prof.py`, `cold.py`, `coldhandlers.py`, `retag.py` | The placement: which blocks go in the game bank and which in main memory (`; Area:` tags), chosen by measurement. |
| `deadstores.py`, `govern.py`, `subst.py`, `suckdist.py`, `imgcv.py`, `md5all.sh` | Analysis helpers used during the optimisation rounds. |
| `grind/`, `bytegrind/` | The byte-grinding tools of the optimisation rounds (development only; see their READMEs). |
| `tests/` | Tests of the tools. |
