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
| `menu-bar.bin` | `menu-bar.bin.xz` (148) | 512 | The original's title bar on the options screen (the stage's ui/bbc/menu.bin, &2800-&29FF, from the BBC original): gate/ui/uiflow.py's check of the options screen. |
| `outs/fin13-115570.txt`, `outs/fin40-115570.txt` | `outs-fin13-115570.txt.xz`, `outs-fin40-115570.txt.xz` | 12,982, 12,977 | What fin13's and fin40's builds sent out over the whole recording, timing-neutral (gate/outs/run.sh: each channel's events and checksums). The install compared each build with fin13; the outs check here requires fin40's. |
| `snd/fin2/snd.log` | `snd-fin2-snd.log.xz` | 17,254 | fin2's capture of the forty sound effects (gate/snd/fxcap.py ours: every write to &FE06 and change of &FE07's sound bits): gate/snd.sh's reference, as at fin40's install. |
| `reqs/rq-fin25/{log,took.txt,full.txt}`, `reqs/tree-fin25v/build/min/e/{symbols.txt,LOWIMG}`, the same for fin27 | `reqs-*.xz` (about 0.85 MB together) | 2,648,373 (took.txt) | gate/reqs.sh's runs of fin25 (the reference) and fin27 (the control, which has to fail) over the whole recording, timing-neutral: every particle request taken, in order, and those dropped; with the two VWM=1 builds' symbols and low images, which gate/reqs.py reads. fin25 and fin27 are not tags of this repository's history. |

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
    d94bb4238bbbe16103496d3d4a6ddeb373b5118a1e73139c071318bcd921a997  menu-bar.bin
    6748eaaa16f8b9d69894a98055adc4bf63a52d38dd3aff7750d756861939ef67  menu-bar.bin.xz
    83f8eae243f739747a12a7e2741bdfe6179e04b3c117e8daf67bdc645eb6acfd  reqs/rq-fin25/log
    507baf4cea713c13edd7e5091bb0ce172f01440e346434f16881c9aaf053d7d0  reqs-rq-fin25.log.xz
    66ed7fccbdd54098cf20d7f894b2f41f11bdf377b6731ad8f4de3341c515e86e  reqs/rq-fin25/took.txt
    0b2450f2362264c91b1c4c6c4db8e1ed06d12a06871cf72c4750785d93a8b092  reqs-rq-fin25.took.txt.xz
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  reqs/rq-fin25/full.txt
    0040f94d11d0039505328a90b2ff48968db873e9e7967307631bf40ef5679275  reqs-rq-fin25.full.txt.xz
    8cc68b7e1e625f72849299b0bbf440006e28da1cc1aad2bb4cc56d493478c73d  reqs/tree-fin25v/build/min/e/symbols.txt
    d36604c951931f81406ada9d4c1c18e526133dd10a71eea8f0ca373f4531ad0d  reqs-tree-fin25v.symbols.txt.xz
    b3bc545f8c19a5dc51a1b53ec328a0d8b500f52b4d312edcba7899509899553c  reqs/tree-fin25v/build/min/e/LOWIMG
    e63092f6113edb344fc30aa4552f1491817f4981a04830dc9731b870d08285ed  reqs-tree-fin25v.LOWIMG.xz
    2a02b2c27472040d133e7611d19250e5c8fbc862a622630e3c42dcece038c87b  reqs/rq-fin27/log
    2b7ae73dbb1e992d543ba97b77edc9f72a342a08a3bb61fb1be0f400cae5e774  reqs-rq-fin27.log.xz
    94339cc94b01172502071819a39b846de25c6fc583429a7a2cda0b913f0ff14d  reqs/rq-fin27/took.txt
    47b506e01f809028e5ce5eb7580a857aa22263bbdc6de224bd23186d04579279  reqs-rq-fin27.took.txt.xz
    4ddebbf57e1de3be03e154a1c9243ffa5e7e0d022ad3395f86a999d7661c113d  reqs/rq-fin27/full.txt
    1116b1dd7a0785099c2cdec5ffcf9b5868383e1e414a2dc0b4c0bb6e495f2356  reqs-rq-fin27.full.txt.xz
    518c9b8cc1a016fde7c615da6eee5ce8bf700d7c9a1700accaf53ace0a09ca2e  reqs/tree-fin27v/build/min/e/symbols.txt
    457e820ed4bd6a470c49c9d8f347715720e2d2c69b970041b21de73b738a3d27  reqs-tree-fin27v.symbols.txt.xz
    d389a093e96ed645d0b08cff047b74b503d5353ada8a6780e6c5502ea926986c  reqs/tree-fin27v/build/min/e/LOWIMG
    5636ed221f29f47e6d9975112be3685cf4917e03af9c710e9220d7e930b10463  reqs-tree-fin27v.LOWIMG.xz
    58c130cfed98b22cd2fad5fe6fcf4cd19ecbd5d80e887146ff0e588ed2daf601  outs/fin13-115570.txt
    e3f508bb6d2b276af1246933efd0e5c451eaa9d4ff55e57e296dee10747434fb  outs-fin13-115570.txt.xz
    5880a7b3ce5ebccae89243d7ba7be8a35653994d14fc6b430e05cd755cc790d1  outs/fin40-115570.txt
    08256fc843f261e7d6e2beb3741cd96f8664c33b20c0e0aa3849bcbbf1fb0bc3  outs-fin40-115570.txt.xz
    43e65e021da3e88c9295a5871abc1c4b362342051c52f22e76da0b005123a4dd  snd/fin2/snd.log
    704e030a7482a8fb208032a5cc751582a52eb493040caa818c1d160473bb10af  snd-fin2-snd.log.xz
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
