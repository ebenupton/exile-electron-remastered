# check: the repository's checks

    make check         the quick tier (minutes)
    make check-full    every check (hours)
    python3 check/run.py quick|full [NAME...]

`check/run.py`'s table (CHECKS) is the list: each check is a command run from the repository's root, which passes
when it exits 0; its output goes to `build/check/NAME.log`. Needs python3 (3.9 or later, with numpy, py65 and
Pillow for the gates), node (18 or later), a C++ compiler, cmake and zlib.

## The port's gates

The port's gates are the tests every build had to pass before it was installed (the install's sequence:
`gates.sh`, then `after.sh`, `more31.sh` and `post36.sh`, of the build tree this repository comes from). They run
here through `check/gate.sh NAME`, which first runs `check/prep.sh`:

- the reference data unpacked from `check/data/` into `build/data/` (`check/data.py`; what each item is and
  where it came from: `check/data/MANIFEST.md`);
- `build/min/sprites.json` (`gate/h/sprdump.py`) and the oracle's build `build/min/o` (`ORACLE=1 main/build.sh`,
  without the original disc);
- the gates' emulators, from `emu/` (`emu/variants/build.sh`: each the source the gates ran);
- the snapshots the gates run on, `build/stage/bench/tree-cur` (the build as it stands) and `tree-curv` (its
  VWM=1 build, the oracle-equivalent one), as the install's `bench/snap.sh` and `bench/vbuild.sh` made them.

Each gate's verdict is the one the install read (its PASS line, or the condition stated). Their thresholds and
lists are the install's. Where a reference was an earlier build, it is either rebuilt from this repository's
history (`check/reftree.sh TAG`: the tags fin24 to fin40) or its outputs are committed (`check/data/`).
At most `EMU_JOBS` (default 3) emulators of this repository run at once, at `NICE` (default 10): `bench/limit.sh`.

The game here is fin40 byte for byte, and fin40 passed every one of these gates when it was installed; the times
are those of the runs that proved the port here (an Apple M-series machine, at most three emulators).

| gate | check (tier) | status | what it proves; notes |
| --- | --- | --- | --- |
| oracle state identity (`gate/whole.sh`, via gate/oracle/gate.sh) | whole (full); whole-3000 (quick) | ported, PASS, 16 min (whole-3000: 1 min) | The oracle's binaries (gate/oracle/oracle.md5); its trace's first 300 loops (without the original disc: the committed trace's md5, not a beebjit run); the keyboard test; the VWM=1 build's state identical to the reference trace at all 115,570 loops with every picture right; the build's own pictures; pfid. Its output is fin40's, line for line. |
| timing-neutral whole recording and its taint (`bench/tn.sh NAME v`) | tn (full) | ported, PASS, 15 min | Identical to tn-c12 and to the oracle variant (EXTRA=0f,10,a4,a5,93,94,b0-b3,71,72 BITS=31:80) at all 115,570 loops; no byte of gate/dead-scratch.txt read before its write. Output identical to fin40's, free_cycles included. The references: check/data/MANIFEST.md (why not otrace.bin). |
| particles asked for (`gate/partreq.sh`) | partreq (full) | ported, PASS, seconds (after tn) | 68,123 requests, 1 dropped off the screen. |
| B2 positions against a base (`gate/posab.sh`) | posab (full) | ported, PASS, 13 min (with fin24's own runs) | **Reference changed**: base (the history's first build, in no tag) to fin24, rebuilt from its tag (`check/reftree.sh`); fin24 and fin40 each matched base at all 112. |
| taint over the positions (`gate/taint/taint.sh NAME pos`) | taint (full) | ported, PASS, 8 min alone (61 min here beside the proofs) | 112 B2 and 30 B4 positions, 0 faults. |
| unit tools (`gate/unit.sh`) | unit (full) | ported, PASS, 1.3 min | No verdict line of its own: judged by gate/tools.sh's rule (no "N wrong", "not of their length", Traceback, FAIL), all 13 tools run. |
| bank tools (`gate/tools.sh`) | tools (full) | ported, PASS, 13 min | The old harness emulator (port/elkemu/elkx) is o4, its driver with commands added; kftest's old sprite bank is committed (sp-before). |
| particle fidelity (`gate/pfid.sh`) | pfid (full) | ported, PASS, 0.5 min | Against gate/h/pfid-ref.json (BBC: 197 and 147 followed; here 161 and 30, as at fin40). |
| lost fields (`gate/lose.sh`) | lose (full) | ported, PASS, 1.2 min | 24 of 24; the table identical to fin40's. |
| entering squares (`gate/enter.sh`) | enter (full) | ported, PASS, 2 min | 62 runs; columns 0 missed of 825, rows 0 of 852 (fin40's figures). |
| view keys (`gate/viewkeys.sh`) | viewkeys (full) | ported, PASS, 0.7 min | |
| view flow from the disc (`gate/viewflow.py`) | viewflow (full) | ported, PASS, 0.4 min | The stage's UI test driver is gate/ui/elk.py. |
| quick (`gate/quick.sh`) | quick (full) | ported, PASS, 3 min | eqstick rt and tn, fxt A B C, uiflow on four machines (the ElkSD128's on elkx-sd): the summary lines identical to fin40's. |
| save-and-restore proofs (`gate/proofs.sh`) | proofs (full) | ported, PASS, 48 min | At 3,000, 20,000, 49,100 (more31.sh's), 60,000, 100,000, each to the end of the recording. |
| sound effects (`gate/snd.sh`) | snd (full) | ported, data committed, PASS, 0.6 min | Against fin2's capture (committed); 939 writes, sequences identical (fin40's output). |
| edge test (`gate/edge.sh`) | edge (full); edge-2 (quick) | ported, not yet proved here (about 90 min) | `EDGE_SEEDS="A B"` picks the seeds; the full tier runs the install's 301-480. |
| late updates (`gate/late.sh`) | late (full) | ported, PASS, 11 min (output identical to fin40's) | |
| zero flicker (`gate/flick.sh`) | flick (full) | ported, PASS, 14 min | |
| the slot's ledger (`gate/ledger.sh`) | ledger (full) | ported, PASS, 30 min (221 runs, 79,883 slots: fin40's figures) | |
| camera (`gate/camera.sh`) | camera (full) | ported, PASS, 1.5 min | fin24, its reference, rebuilt from its tag (`check/reftree.sh`). |
| &7E07 and page 3 (`gate/leak.sh`) | leak (full) | ported, PASS, seconds (297 runs) | Over the sets this tier makes (whole, late's, flick's); the install also had its benches' lag and like sets, which are not ported (below). |
| outputs (`gate/outs/run.sh`, outs.py cmp) | outs (full) | ported, data committed, PASS, 11 min | The install compared with fin13's and reported two channels apart (plot, target: OUTS FAIL 2, by design since fin13); here that report is shown and the verdict is fin40's outputs exactly. |
| particle requests (`gate/reqs.sh`, reqs.py) | reqs (full) | ported, data committed, PASS, 11 min | fin25's run (the reference) and fin27's (the control, which has to fail) committed. |
| the display's start (`gate/glitch/start.sh`) | start (full) | ported, PASS, 4 min | |
| memory and paths audit (`gate/audit.sh`) | audit (full) | ported, PASS, 20 min | |
| the oracle run on beebjit (gate/oracle/gate.sh step 3, gate/h/oracle.mjs) | (in whole) | not portable | Needs the original disc (copyrighted) and beebjit. The committed trace's md5 is checked instead; the binaries' md5s still are. |
| BBC particle reference (gate/h/pfid-bbc.mjs), loopkeys and otrace regeneration (keysrec.mjs, oracle.mjs), the first state (initstate.mjs) | none | not portable (they need the patched beebjit and its harness, named by the environment variable EXILE_BBC); their outputs committed | They run the original game on beebjit. pfid-ref.json, loopkeys.bin, otrace.bin and main/init.bin are their outputs. |
| the sound against the original (gate/snd/fxcap.py elk) | none | not portable | Needs the original's tape (ELKORIG). |
| the benches against earlier builds (more31.sh, post36.sh: lag, part, like, long, same, allpairs, excset, audio, pdrops, jank, b1, worst10, table) | none | not portable | Each compares with builds whose trees are not in this history (m4, e28, jk11, fin12, fin13, the lag and like sets of fin24 among them) and has no pass line of its own (a report read by people), except the pdrops gate, against REF's runs. Their outputs at fin40's install are not committed. |

Not yet proved here (ported): edge, the 180 seeds (`python3 check/run.py full edge`); edge-2, the quick tier's, is the
same on two seeds.

The full tier, as proved here, took about 5 hours of gates at three emulators (whole 16 min, tn 15, proofs 48, ledger 30, audit 20,
taint, tools, late, flick, outs and reqs about 10 each, the rest a few minutes), plus the edge test (about
1.5 hours).
