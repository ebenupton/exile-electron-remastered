# check/data: the reference data the gates compare against

Each item is committed xz-compressed here; `python3 check/data.py` unpacks it into `build/data/` and checks
its sha256 (an item already there and right is left alone). The gates call it for what they need.
`python3 check/data.py --pack NAME FILE` makes an item's committed form from a file (for maintainers).

None of these can be remade from this repository alone: each comes from a run of the original game on beebjit
(which needs the original disc), or of an earlier build whose tree is not in this repository's history. Each is
therefore checked by its sha256, which is that of the file the installed gates read.

| item (build/data/) | committed (bytes) | raw bytes | what, and where it came from |
| --- | --- | ---: | --- |
| `otrace.bin` | `otrace.bin.xz` (8,153,676) | 128,629,410 | The oracle's trace: zero page &00-&DF and the state block &0800-&0B78 (&459 bytes) at every `process_keys` of the 115,570 loops of the recording, from the oracle build (`ORACLE=1 main/build.sh`: gate/oracle, whose binaries are gate/oracle/oracle.md5) run on beebjit by gate/h/oracle.mjs. Its first 300 records have md5 `8933636da00d3bebad8efc6400885b22`, gate/oracle/gate.sh's step 3. The default TRACE of the harness (gate/h/elkrun.mjs); its first record is the start state some tools read. Regenerate: `node gate/h/oracle.mjs` with the original disc and beebjit. |
| `loopkeys.bin` | `loopkeys.bin.xz` (53,804) | 4,507,230 | The recording's keys a loop: `keys_pressed` (39 bytes) at every `process_keys`, of the original enhanced Exile on beebjit (gate/h/keysrec.mjs). md5 `dd21205ba826c0208d1a1ec2c4dfcde0`. |
| `world.bin` | `world.bin.xz` (228,992) | 33,554,432 | The whole map as pixels (4,096 x 8,192, a byte each), rendered from the original game: the picture checks' expected background (gate/h/elkrun.mjs, gate/h/pftb.mjs, gate/edgetest, tile/sim.py). |
| `tn-c12.trace` | `tn-c12.trace.xz` (8,073,796) | 128,629,410 | The reference of the state gates: the port's own timing-neutral trace of the whole recording (build c12, plan section 53; the stage's clip/tn-c12/tn.trace), which the install's tracecmp proved identical to the oracle variant (`otrace-eq.bin`) under section 53's exemptions. gate/whole.sh's step 4 and bench/tn.sh's first comparison, as at fin40's install. |
| `tn-c12.symbols.txt` | `tn-c12.symbols.txt.xz` (13,520) | 46,895 | That build's symbols (clip/tree-c12/build/min/e/symbols.txt): the pointers' pages the comparisons allow for. |
| `otrace-eq.bin` | `otrace-eq.xor.xz` (999,340), a delta | 128,629,410 | The oracle variant's trace (the stage's eq/otrace-eq.bin: the oracle with sections 53's and 63's rulings, the RNG's divergence and the earthquake flag, on its side of `IF MIN` too; md5 `9c36d8952261935156cffb5341d2bc00`), committed as its exclusive-or with `tn-c12.trace`. bench/tn.sh's third comparison, with `EXTRA=0f,10,a4,a5,93,94,b0-b3,71,72 BITS=31:80`. |
| `otrace-eq.symbols.txt` | `otrace-eq.symbols.txt.xz` (12,004) | 42,148 | The variant oracle's symbols (eq/tree-oq/build/min/o/symbols.txt). |
| `tn-f5.gt.bin` | `tn-f5.gt.bin.xz` (60,392) | 462,280 | game_time at every loop of an earlier TN run (the stage's pm/tn-f5/gt.bin): bench/tn.sh's second comparison, shown and not judged (it differed at every loop at fin40's install). |
| `sp-before/SP.bin`, `sp-before/symbols.txt` | `sp-before.SP.bin.xz` (8,712), `sp-before.symbols.txt.xz` (1,952) | 16,384 | The sprite bank before the particles' keys (the stage's s22/sp-before): hot/kftest.py's comparison (gate/tools.sh). |

The sha256s, raw (the file in build/data, as check/data.py checks it) and committed:

    45faea120865d24c1db27ad998007bbb62f208df959e5d88f8a28b00a212c66d  otrace.bin
    687a1960a474faab78a7a50cae0c791a1b9298e9934559ccbc01ffb7b946cf90  otrace.bin.xz
    b22dae27393b81469a0458ad1ac214861b4b0664f1dd2aa599a93df4d4ffd2e2  loopkeys.bin
    4f254dd32b8d7e4dcfb96f2a0e0357b6b359408630796fc68e9050faf4abc28f  loopkeys.bin.xz
    2ce572e10bc4adebf3bd03b2750dc196975a764ac17d66bcd419ce613f8632de  world.bin
    1b290a7a624132c83a84a4f2967f89e3cba743acd28a41c498b721e3dd289157  world.bin.xz
    b0e516690883e09deaccbc480e86ddcaf730f7c8d3f800261db40ac1177fe396  tn-c12.trace
    fe8c6369fe52fc5662e2daec6e1a7a1f5d98ef4b5d5d6fc34e5af376d5b18caf  tn-c12.trace.xz
    772c129bce638395e9aa733592bf3b0df61158c4f6701417bed98b76d35c537e  tn-c12.symbols.txt
    c40c2d88e4fe1deeab356e0ed651ea7aa928c480786431ba5128160cbc54bf25  tn-c12.symbols.txt.xz
    8fa3300864cad865247ad061ee9fbe590bb20e52673fbf8f59105c6505788842  otrace-eq.bin
    7a3f61dbdc5218226aa4e3eb992e1cae097ad67b4d138ee85c54a5d905fabbe0  otrace-eq.xor.xz
    2fda5eccf87d89d27281511e312377913d1333871c1c95931258e593f72a0459  tn-f5.gt.bin
    81a5ee0c392517c45238ab73404a30a159f106af11aed80710308e40feaf4b17  tn-f5.gt.bin.xz
    5a7149ef2767ed2adcf9ab395de09daae8ab91d87472e9dc272b680cca9cd66a  sp-before/SP.bin
    bc6b75493f85a8b9df14d846d8fc9c0e08d880417af7826a7382a3c55428c2c6  sp-before.SP.bin.xz
    d7833302bc84c23e60cb3c87fb3c3743823d72440ea4e363f03f60f998212c6e  sp-before/symbols.txt
    ecc6cb8a6f27d781ae373de1bc6adff91cfaa145d31012c2b33a5e6a026d8d72  sp-before.symbols.txt.xz
    9ea2c53851d35c4c4f9bfe283109c170d1cf5c59dd4351d53954eb293b85747a  otrace-eq.symbols.txt
    161d124e913fbcc099d5756c88d2abe229845df9085c1299259d318538e094d8  otrace-eq.symbols.txt.xz

## Why the reference is tn-c12 and not the oracle's own trace

`otrace.bin` is the trace of this repository's gate/oracle build: the original logic. The port has differed from it
at every loop since the user's rulings of plan sections 53 and 63 (the RNG may diverge; the earthquake's flag), in
bytes no exemption covers (tracecmp against it: 115,570 loops differ, the first at loop 0, &6C and &02 first). The
state gates therefore compare with the port's own timing-neutral trace (`tn-c12`) and with the oracle variant that
carries the same rulings (`otrace-eq.bin`), as the install did. `otrace.bin` is committed for what reads it: the
harness's start state and default trace, and gate/oracle/gate.sh's step 3 when the original disc is not there (its
first 300 loops' md5 checked in place of a beebjit run).
