# gate: the port's gates

The tests every build of the port had to pass before it was installed. They run through `check/gate.sh NAME` (the
full tier, `make check-full`); [`check/README.md`](../check/README.md) has the table of every gate, what it proves,
its time here and its status.

| Path | What |
|---|---|
| `all.sh` | every gate on one build (the install's sequence) |
| `whole.sh`, `oracle/` | state identity against the oracle: the banked BBC Micro build of the same source, which replays the reference trace loop for loop |
| `dead-scratch.txt` | the zero-page bytes the state compare leaves out, each with its proof |
| `taint/`, `partreq.sh`, `posab.sh` | timing-neutral runs: no dead byte read before its write; the particles asked for; positions against an earlier build |
| `edge.sh`, `edgetest/` | the edge test: random play on many seeds, the border never lit, the display never mismatched ([README](edgetest/README.md)) |
| `flick.sh`, `late.sh`, `ledger.sh`, `leak.sh` | zero flicker, updates at most one loop late, the slot's ledger, the ULA band byte kept zero |
| `camera.sh`, `controls.sh`, `enter.sh`, `entered.py` | the view: scripted camera scenes, the controls against it, objects in every square that enters the view |
| `glitch/` | the display registers: where each write falls in the field, the start address taken safely on any ULA |
| `audit.sh`, `memaudit.py`, `paths.py`, `outs/` | what the state gates cannot see: memory touched, code paths run, the game's outputs channel by channel |
| `snd/`, `ui/` | the sound against a committed capture; the Supervisor and the filing system |
| `h/` | the harness scripts the gates drive the emulator with |
| `elkemu/` | the harness emulator's build, from `emu/` |

Scripts that run the original BBC Micro game need the patched beebjit, which is not in this repository; they read its
directory from `EXILE_BBC`, and their outputs are committed in `check/data/`.
