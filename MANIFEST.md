# Manifest: every binary file in the repository

What each binary is, where it comes from, and how to regenerate or verify it. `python3 check/manifest.py` (part of
`make check`) fails if a binary file is missing from this table or if a hash below is wrong; `--write` refreshes the
hashes. Files marked *original* are Exile's own material (see [`NOTICE.md`](NOTICE.md)).

| Path | What it is | Origin | Regenerate or verify |
|---|---|---|---|
| `exile-electron.ssd` | The game's disc (DFS, 200K) | the build (`make`) | `make` rebuilds it byte for byte; `check/discs.sh` compares (md5 7b4a5334986f439746ac105831c03f24) |
| `docs/img/flooded.png` | The README's still: a flooded cavern at loop 106,220 | the playthrough video's frame, reduced 2x2 exactly | `node video/cut.mjs still 106220 OUT.png`, then halve |
| `docs/img/play.gif` | The README's animation: four seconds from loop 2,400 | `video/cut.mjs gif` | `node video/cut.mjs gif 2400 4 OUT.gif` |
| `main/init.bin` | *original*: the game's first state (zero page and the state block) | the original's state after its loader, from the oracle (`gate/h/initstate.mjs`) | hash below |
| `main/ui/title.bin` | *original*: the loading screen (MODE 5 &5800-&7FFF) | a RAM dump of the original at its title (`main/ui/README`) | hash below |
| `main/ui/bar.rle` | *original*: the Supervisor's title bar, run-length coded | a RAM dump of the original's options screen (`main/ui/README`) | hash below |
| `main/ui/font.bin` | *original*: the Supervisor's font | the original's sprite sheet (`main/ui/README`) | hash below |
| `main/ui/font-c1.bin` | *original*: the font's colour-1 table | the original (`main/ui/README`) | hash below |
| `tile/data/*.bin` | *original*: the map's squares, the tiles and the palette tables, baked from the original | the playfield's tools (`tile/README.md`) | hash below; `tile/sqcheck.py` checks the squares against the tiles |
| `tile/mapsrc/exilemc_data.dat` | *original*: the map data the map code reads | the original's disc | hash below |
| `tile/ek/docs/*.png` | elkgame's README pictures | screenshots of elkgame's own demo | hash below |
| `web/site/elkweb.wasm` | The browser player's emulator (Clock Signal, WebAssembly) | `web/build-wasm.sh` from `third_party/CLK` (Emscripten 7.0.3) | rebuilds byte for byte with that compiler; `check/wasm.sh` proves its behaviour |
| `web/site/roms/os.rom` | Acorn's MOS 1.00 for the Electron | Acorn | hash below |
| `web/site/roms/basic.rom` | Acorn's BASIC II | Acorn | hash below |
| `web/site/roms/dfs.rom` | ACP's 1770 DFS 2.20 | ACP | hash below |
| `playthrough/run.keys.bin` | The playthrough's key log, 39 bytes a loop | recorded (`playthrough/README.md`) | the record below is its replay: `check/harness.sh` |
| `playthrough/run.loops.bin` | The playthrough's record, 10 bytes a loop | `emu/js/record5.mjs` on the key log | `node emu/js/record5.mjs playthrough/run.keys.bin OUT` gives it byte for byte |
| `playthrough/provenance.tar.gz` | How the log was made: each route's manifest and step provenance | the playthrough tools | hash below |
| `bench/p20-full.keys.bin` | An earlier playthrough's key log, the benches' recording (B1) | recorded on an earlier build | hash below |
| `bench/count/*.bin` | Images assembled by the line counter's tests | `bench/count/count.py` | hash below |
| `bench/pos-*/*.pos` | The benches' and gates' starting positions (B2, B4, windows, exceptions) | saved from the recording (`bench/`) | hash below |
| `bench/worst10/pos/*.pos` | The worst-ten study's positions | saved from the recording | hash below |
| `gate/h/eqstick/*` | The earthquake test's key log and its starting position | recorded (`gate/h/eqstick.sh`) | hash below |
| `check/data/*.xz` | The gates' reference data, xz-compressed: the oracle's trace, the recording's keys a loop, the map's picture, the port's TN reference trace and the oracle variant's (a delta), and earlier builds' outputs the gates compare with (check/data/MANIFEST.md, item by item) | runs of the original on beebjit (needs the original disc) and of earlier builds not in this history | not regenerable here: `python3 check/data.py` unpacks each and checks its raw sha256 (check/data.py's ITEMS); hashes below |

## Hashes

- `bench/count/lines.bin`: 352 bytes, sha256 4706959e133f1f1a51d4a9c0517c3d90ce7553fbaf3c302c9c4b6621dcb01a19
- `bench/count/union.bin`: 84 bytes, sha256 ca1941129aae670f4c93782b7308c1c7d1404f443d347e70bd2ba5ef8a8df0f3
- `bench/p20-full.keys.bin`: 3883269 bytes, sha256 fe487856424ceacab865c6b5bbe98df09bcacc2fa6fcc5984c6679661df27f29
- `bench/pos-b2/1000.pos`: 1129 bytes, sha256 5193f62710c89709757f31d378a3bc387025e162801b94619fd31564f246b593
- `bench/pos-b2/10207.pos`: 1129 bytes, sha256 aa61e00366a48b192b965d2841a7bff44eec4e9b2996e2f56c38b8fe0c384137
- `bench/pos-b2/10426.pos`: 1129 bytes, sha256 4ffa13c7bc4d80630c2ae2362ef7aa0f0a9ed65859bb49b44f9a6aace9171258
- `bench/pos-b2/11000.pos`: 1129 bytes, sha256 0f67ab8a9d7fd2931c4f85be26a1c9027e31f3bf9cc05597dfbac6465d6d5cc8
- `bench/pos-b2/13000.pos`: 1129 bytes, sha256 9f5ac2c0a320422f727dcc38ef470293cb27ce36e0af33b93a35d09ba60972d5
- `bench/pos-b2/14511.pos`: 1129 bytes, sha256 e68f77bc8850b8b53e6cf5d982d0353e88b62c6c1474aa8180f02494a79be926
- `bench/pos-b2/14703.pos`: 1129 bytes, sha256 ca962f22fb714c6d7ed22500eeced70341249eacd071801fa78eea7cb3494f6b
- `bench/pos-b2/15000.pos`: 1129 bytes, sha256 dcc9de8d2a7ae996fdd87826ed3dc240b3febe0806a15cc877bade28710f740f
- `bench/pos-b2/15186.pos`: 1129 bytes, sha256 07ec60ce23d9e0f64049d003474f0ff72b1847ff930fd9ece7f6d0e72a2e09ff
- `bench/pos-b2/17000.pos`: 1129 bytes, sha256 9fa7bf57799d5d5ce7eddd84937fe95269b5ddf8cd7a39e93d9ef30882831996
- `bench/pos-b2/17007.pos`: 1129 bytes, sha256 c81580bbde6efddaab589837a9ba2e2e4ffda7a392690f0e109a97bf3079b1b1
- `bench/pos-b2/18108.pos`: 1129 bytes, sha256 dfb53333e534a663d024ddc6ff30a72514a7fb18dc21e232bb0cc0d80821cedb
- `bench/pos-b2/18720.pos`: 1129 bytes, sha256 0e361634a1af69410cea2b687abcdd2f8ecdd9bd7b52f92b139b5fcd2397e61c
- `bench/pos-b2/19000.pos`: 1129 bytes, sha256 09d9b800a65c8364e4c130543b165256fe42e81dcb53535ca7c67ef08448862d
- `bench/pos-b2/19324.pos`: 1129 bytes, sha256 b4c181508f032be4b1890a4bb914508e3526111637dbb136cb673c7858c027ce
- `bench/pos-b2/20231.pos`: 1129 bytes, sha256 d1f4514948106e0d486e66e162882780bffa44dd983084fcd6bc750ae46cfec2
- `bench/pos-b2/21000.pos`: 1129 bytes, sha256 a35144a1bb50dc8f4bd8a374467fbfc22ec32c4ff0c70258487a045be9b21f89
- `bench/pos-b2/21477.pos`: 1129 bytes, sha256 673e2867a8b06dab05427b1e53e9abb64326e82a3a3d51277a7ccb824bedf7cb
- `bench/pos-b2/22489.pos`: 1129 bytes, sha256 f89ead72e995f7e8689ab452cb05b7733d8687150b588b6b29d25c769f0def7e
- `bench/pos-b2/2262.pos`: 1129 bytes, sha256 bbf0c19d8466ad64bc4e63597581405d3830438dd732f03a637f54f4b214b458
- `bench/pos-b2/23000.pos`: 1129 bytes, sha256 7b28062a3d1cc1988d3f8858b41c009e0f621ce48fff8aaa38772ef47cb7d768
- `bench/pos-b2/24992.pos`: 1129 bytes, sha256 4a6eb16d15a6c0490a353fbd6a55bd4a64ad4d4eee46a3a8f752f9e07f7cb152
- `bench/pos-b2/25000.pos`: 1129 bytes, sha256 801fdc00549bbf9a1ecc0ff2a035c6f5e616a26681c957641f9fafd47216eb54
- `bench/pos-b2/25339.pos`: 1129 bytes, sha256 680e5793ceb24568340fb7101fe99a50351bdf8e6b038a9966d0e52522f1058c
- `bench/pos-b2/25947.pos`: 1129 bytes, sha256 c612a13cd241ccbd0ac7778cdb806734b8359335dc8cdf434cf5452918f5dbe5
- `bench/pos-b2/2596.pos`: 1129 bytes, sha256 810d761985d1a33bc6eca3b97ce90e2394123f7107c98663a304a40c879dd241
- `bench/pos-b2/27000.pos`: 1129 bytes, sha256 c2194a141033739afe666b5ab0bc7e8291dc283f0e5080b5451c54a95cc7a715
- `bench/pos-b2/29000.pos`: 1129 bytes, sha256 174e861f3a4c61a86db47d752546d878fd94b7c433c120737070d2ff55b8a53a
- `bench/pos-b2/3000.pos`: 1129 bytes, sha256 dd642f4458a6b4571a59e15464d11409483d4832d8b161e0f811c4c0e40f1880
- `bench/pos-b2/31000.pos`: 1129 bytes, sha256 186c1d7ee32ba6584faae1c67195a396b1b2d92ce32171af7c21f1f8047750b0
- `bench/pos-b2/33000.pos`: 1129 bytes, sha256 033622424d2d3d7507ec64858bd7df9124afae2896d628265868551be088b304
- `bench/pos-b2/34546.pos`: 1129 bytes, sha256 dacd068e0ba95f77c268219d321baabe913f128d822b0eec988398e0cc413ec8
- `bench/pos-b2/35000.pos`: 1129 bytes, sha256 b34d86c8fe229a06554649e9aaceccdacbb6010fd452b894dbc54acf525e1b24
- `bench/pos-b2/37000.pos`: 1129 bytes, sha256 496f5923fe54f48e0774406caf4ff184f5e85bf484484b95dd376c28550c184c
- `bench/pos-b2/39000.pos`: 1129 bytes, sha256 835fa578c0babfaa5fa071aa7ab2c1570d25c8b214357d1cb18780be509ea69a
- `bench/pos-b2/40099.pos`: 1129 bytes, sha256 6cb78de67e25ccbb828e0e2d643cdd86c6262eefe9d87eefa5db4b45221ad9f0
- `bench/pos-b2/40303.pos`: 1129 bytes, sha256 8a2b9a5d7a94a4bab21c8452861c5362d0a4dacf0e9bb8a4307d3b262ea20b3e
- `bench/pos-b2/4031.pos`: 1129 bytes, sha256 dbf7743c4862389258adc65146df460dbe024c6934eaa88b703ef5e96d64faef
- `bench/pos-b2/40864.pos`: 1129 bytes, sha256 41b76eebb9ee00a3dfe52839676f6ff356db15f814197d4d2c89a9e0d5aa4411
- `bench/pos-b2/41000.pos`: 1129 bytes, sha256 3daa2c4183a23ce1f9417dae4e77295b68070e9c3627683da0a75e4d7b7a00cd
- `bench/pos-b2/42233.pos`: 1129 bytes, sha256 0c3e1fdb533b009a256df4d515bb6737af3762978f93d1a4309466586a48b62f
- `bench/pos-b2/43000.pos`: 1129 bytes, sha256 92071946be32ad7fd736e9c9f2e13fda59b81f0e5127ea7656058f2dc2326d8b
- `bench/pos-b2/45000.pos`: 1129 bytes, sha256 166b2fe868c4cd86de2fd6466303d1acd8e07e24d9ae077ac0e37404987ebbd2
- `bench/pos-b2/45974.pos`: 1129 bytes, sha256 290ac1f8fbaae991833c615819229410324f35d1f0dac922af44d6396a55d7fb
- `bench/pos-b2/4627.pos`: 1129 bytes, sha256 fa84cc4be4cc3708ecbbf10f2e624796b93fb92cacb90cc80958ae5c5d9c0f7e
- `bench/pos-b2/46749.pos`: 1129 bytes, sha256 c3d72675a0c3d05bb20d32161b0711e573a2072ec71bfeda4b0c38b9e5abd2a2
- `bench/pos-b2/47000.pos`: 1129 bytes, sha256 b88ac2b400e62d8790620e250af57fecaeb8cefa770e48fa04cdd6f4d1723901
- `bench/pos-b2/47112.pos`: 1129 bytes, sha256 948227e7d30ef6cdc3adf36e865ba63333961049e98d0e0ecead576d44da1229
- `bench/pos-b2/47437.pos`: 1129 bytes, sha256 c688d11dfc14dc66b5e21c55b6c0ed5f9cd0bcc3682a8c50620090f20ede5454
- `bench/pos-b2/4861.pos`: 1129 bytes, sha256 3b85285f77e462b1338c06fac0183ffa558fa64e680e1c56f804c6619c175b75
- `bench/pos-b2/49000.pos`: 1129 bytes, sha256 b0be41954b27f5735bcf76c1b4939373402d5450d3397d20499fcb9343e75c98
- `bench/pos-b2/5000.pos`: 1129 bytes, sha256 7cd4071e833f80359801dafd5eae48a612af8736e08c873ac2b4d6a5bdd21858
- `bench/pos-b2/51000.pos`: 1129 bytes, sha256 a0919c9fc627a032c1ac2836ed60d2bf3b15ce02681dac7a49968d9869254e0e
- `bench/pos-b2/52718.pos`: 1129 bytes, sha256 0cbfc17770a36c5ba767f6890b4d67f708a872445713aa78c1d547ea00a60290
- `bench/pos-b2/53000.pos`: 1129 bytes, sha256 8061bd61aa92f5938e061ddbad4df25871389fe23974a1e5e0b52156ede76f8c
- `bench/pos-b2/53205.pos`: 1129 bytes, sha256 4e08418019388c378dc781173459e2fa40856e288ba6288060c0752739ad749c
- `bench/pos-b2/53906.pos`: 1129 bytes, sha256 97cc6eaeaf728187ba86e8ec83bb9e7af5b9ee0b8c00728547f5cc0cd7f6b35a
- `bench/pos-b2/54346.pos`: 1129 bytes, sha256 a574d833b145ea7b4cb5608c2bb814a68f29f7b2ecaded0a9817d5664dcc7561
- `bench/pos-b2/54960.pos`: 1129 bytes, sha256 a0beeb981027d2fb9ee6d2c5508c58b4b87ff2ec21f9d8b8b9068aa023285032
- `bench/pos-b2/55000.pos`: 1129 bytes, sha256 b59088191feaa7af04992b6f8545b44e12a61e90a80726ac8d0e44595dd68a7a
- `bench/pos-b2/55611.pos`: 1129 bytes, sha256 2985564d3a761171bc3d1e2b099e3fd68ac8b66b33307ff87388665629eca969
- `bench/pos-b2/55950.pos`: 1129 bytes, sha256 f6f7fc70492ad27e7fc63e1a5c214501ffd62a4855415271c259309e4a6d952a
- `bench/pos-b2/57000.pos`: 1129 bytes, sha256 414b0eda93532a1b7bcaa096334ed6af421f2904cf47233c5e198f89a28a789e
- `bench/pos-b2/57802.pos`: 1129 bytes, sha256 501653fc2b1830f480c30945b42573fe40317dcd9bf9838e658dd2258e642465
- `bench/pos-b2/58304.pos`: 1129 bytes, sha256 e85f991efb9a50d670f1ac4690f2758045383901475f1ea57f4d51b4ded97dd5
- `bench/pos-b2/58812.pos`: 1129 bytes, sha256 271f628cb609bf1d0b59ce52f7bca13c9b213c303f156ac32438b88168af7dac
- `bench/pos-b2/59000.pos`: 1129 bytes, sha256 319b4e7d6f1c9ef6515f6c0c55c9d302b4fd4db895d335bdf5dab98b062d4936
- `bench/pos-b2/59056.pos`: 1129 bytes, sha256 8783b76456a90054421f9601f4f22c735b522864b114a81773509e57e8ba7462
- `bench/pos-b2/61000.pos`: 1129 bytes, sha256 4d0467aac9fb135e9d2f4b23981a23efeef2fd2ffb4a247aee7c30327a03706a
- `bench/pos-b2/61919.pos`: 1129 bytes, sha256 fb7f2d5b4bcd1076ff2c13aa673666c0b50fb3eea31e936053a4e65a83cabd89
- `bench/pos-b2/63000.pos`: 1129 bytes, sha256 843a835c76391a399a9d16d2580c90ff91e5177cec7b5e29a94c06bb5d5cf8e1
- `bench/pos-b2/65000.pos`: 1129 bytes, sha256 cd1e9d8c96e9fe86d96d79276d45e6f99498a2c416deeecbffb09ce1d2daed6d
- `bench/pos-b2/66139.pos`: 1129 bytes, sha256 3e1edadf4aae0309df4978c3f8a633e341c126c4b321b352a54adc9c8b84589c
- `bench/pos-b2/67000.pos`: 1129 bytes, sha256 c64d97f7e02aea4665813b5df5d80d3b94a9b25a3c5534b8714be94ba67b09de
- `bench/pos-b2/67896.pos`: 1129 bytes, sha256 fefd6be3a2d839c38cb172eb5e5ce7f28f2071255c323f893e90a9dc3d9f2040
- `bench/pos-b2/68087.pos`: 1129 bytes, sha256 ad49a2e1a6ddde54cbd0f728cc0bd2fd86a8b75a73c3bf077dfe0e6d8b441c1e
- `bench/pos-b2/68541.pos`: 1129 bytes, sha256 2936d04734fbba752e2f2665faf5f065cbef39ae5d9be1a13b238fbd1aea8e5f
- `bench/pos-b2/69000.pos`: 1129 bytes, sha256 6bd6ecb5093bb5933d1396a99c161234f2c36e648a65028eea1560bd15b617de
- `bench/pos-b2/69114.pos`: 1129 bytes, sha256 3bf6568fdc06285d3219d9db9fd4e4861e8686553c8ff759dd86f02ea23c71ae
- `bench/pos-b2/69594.pos`: 1129 bytes, sha256 fba4cf53b0f5b9af314a098c5b48cfbbe8674341c936d4ddc781e89e4f73b362
- `bench/pos-b2/69953.pos`: 1129 bytes, sha256 8bf2c0280df0de05508e7b888fe329b374ccfaf99db839c897cd3cdba3916db4
- `bench/pos-b2/7000.pos`: 1129 bytes, sha256 33d63797b2c577a57575a17e13202d6488ad5faecacf6bfd407c2f6a412359c1
- `bench/pos-b2/71000.pos`: 1129 bytes, sha256 fcdc982869bebdad1bbf3edf8a7058549b41a95cfa807436b50b09308754e3cf
- `bench/pos-b2/71192.pos`: 1129 bytes, sha256 4cd48e0076eb90d5b1a52f3101ecfffe2e7e5ae7f7694f1a62f2d678f3805c92
- `bench/pos-b2/72209.pos`: 1129 bytes, sha256 d93fb5d288059212b9aa10a34a19bbb4795f5f033c6c21aa3c8d7046c54f9685
- `bench/pos-b2/72643.pos`: 1129 bytes, sha256 e4749ebf40e2514d655f87caad35ce85b455aaaadc93e3aaad178e92f3fc8d51
- `bench/pos-b2/73000.pos`: 1129 bytes, sha256 a65b22acafe05ee8a9510ab992f45c977fc2177341c3d9f895d17e61be2f0686
- `bench/pos-b2/73331.pos`: 1129 bytes, sha256 fbf5028e0b724a451525f9704a56631cbc5b8ed65152f434952fa67ada297836
- `bench/pos-b2/73694.pos`: 1129 bytes, sha256 ef7095c269daeb5bb48df91656b737454ec78be1336223385fc7d5fa47a3c4a9
- `bench/pos-b2/74664.pos`: 1129 bytes, sha256 37ed3209292bb67f93ae83f9767090695ca1925aaa7f6dcf7330372e723c3406
- `bench/pos-b2/74905.pos`: 1129 bytes, sha256 cd0a7b401d310229117687ba974cc7770518dd1ac2f8b4b2cfd833b7c6eedc19
- `bench/pos-b2/75000.pos`: 1129 bytes, sha256 9684dc1a2aaebce103f302f7346ed577e435e4ce8d6f87a0cf3aa548b4c0fbc1
- `bench/pos-b2/75317.pos`: 1129 bytes, sha256 1dbb05da7bd5b39e66dfd69a68c886172f4aa101ed2aa181938ad96c06c41ca6
- `bench/pos-b2/77000.pos`: 1129 bytes, sha256 274ffd604cb33e8ee13baf4a5f1c01a18a4f2a750f3aa5e44a2e64c0874d31b0
- `bench/pos-b2/77831.pos`: 1129 bytes, sha256 042b84196c9e4c356561c7a212cd46af0d3cf47855b4f8c355c8b84c5bf03409
- `bench/pos-b2/78181.pos`: 1129 bytes, sha256 070fc980a25b5a25dedeb661166347b9bf9265a96e36be072e2647f6b18ecca0
- `bench/pos-b2/79000.pos`: 1129 bytes, sha256 f6cf0dfa3220b039acc1d1801498ff9cdd57391511215e24e75618b93aa4e822
- `bench/pos-b2/80666.pos`: 1129 bytes, sha256 2656527c8c6d6cab71adb77f5794d9d95459c73bc9066c429414c11e57bd40e4
- `bench/pos-b2/81000.pos`: 1129 bytes, sha256 eb424872582a10859fd29e131dd11272d1697b881ec3070f12f6d1b1fa2300de
- `bench/pos-b2/81566.pos`: 1129 bytes, sha256 0bcf38e9b164e1435755ba54e4c3ed7317c1a270b74114e84d646adf3ed08373
- `bench/pos-b2/82206.pos`: 1129 bytes, sha256 213d259663e4637ea8909e9a1ee779a225bd46885e1aa0f0a5e006a0195c170d
- `bench/pos-b2/83000.pos`: 1129 bytes, sha256 19874aeb2cb116ce7816dffce29c359dec50a868d0f432a9249a5f1cfacded43
- `bench/pos-b2/83192.pos`: 1129 bytes, sha256 8d6393539acce7f88bc6c0585c089629ca0fddf82af8fcbc94ee47d6d0dce894
- `bench/pos-b2/85000.pos`: 1129 bytes, sha256 6e8d7549b8fc837603391668dd6c43cd8b5f0333f74611c831cdab731b71dc4f
- `bench/pos-b2/85404.pos`: 1129 bytes, sha256 fb7a39e7e53d0a1a111006daff4adc9eb1f8bdc51fde24ce83076c7001e445c2
- `bench/pos-b2/86211.pos`: 1129 bytes, sha256 d428f4db138dff12a3d2668bdfd46251cc4f4b0c1711d2920bb10ed953407799
- `bench/pos-b2/87000.pos`: 1129 bytes, sha256 fcf480fdf25668083692769639667c1f13e9aa1bd031a47be945e27b85655741
- `bench/pos-b2/87138.pos`: 1129 bytes, sha256 69fa9ad88b4c8133e041cb7ff76a56a88ab7f1a63e038716cecb59d5ee91c7e9
- `bench/pos-b2/8720.pos`: 1129 bytes, sha256 ccc83badb4b65d56081383940623c9c142693f7610185eacbd4f8460f5208016
- `bench/pos-b2/9000.pos`: 1129 bytes, sha256 200040f2e54b608beabc3c5bcd3fdd82a917dcf7eb0064a2bf1ff22846cacfcc
- `bench/pos-b2/934.pos`: 1129 bytes, sha256 77354cc538c14c15f1a048b2e5d0046224685f4d05f1971a4f5c5baa6dbbb161
- `bench/pos-b2/9632.pos`: 1129 bytes, sha256 fb3e1fe0cd5c571e9330c0c00f409d9c6df6da76524a5ce3d11d911bd4cae163
- `bench/pos-b4/95071.pos`: 1129 bytes, sha256 f6b401b8419378e8082c5c0b800b155525f541e66237150bf98143e3534bd1c2
- `bench/pos-b4/95221.pos`: 1129 bytes, sha256 7c37b3fe98a6370d17539bddafb7042f0d8c0577e4433a471f1b4d946aa25726
- `bench/pos-b4/95371.pos`: 1129 bytes, sha256 c4bad31f510826788a4a35ee4a8e44f768ecb67e10fbcc2d9aa63aa755a56027
- `bench/pos-b4/95521.pos`: 1129 bytes, sha256 1050b9a1ee1ddadba2d08861636a3847ed40940ad124c21ff7bf865a82464e28
- `bench/pos-b4/95671.pos`: 1129 bytes, sha256 c710a29a5c2e0d3b068b2caeca50f09bea1b03437962b188a966a83f78390fdb
- `bench/pos-b4/95821.pos`: 1129 bytes, sha256 411248a4cbaf661be7a158626c50538b6b0988de2a27016ef8f0549877a1d5a5
- `bench/pos-b4/95971.pos`: 1129 bytes, sha256 f56e1bc5e18414388fd2d1ab91647444cbf029bccd40781a31738998939bb803
- `bench/pos-b4/96121.pos`: 1129 bytes, sha256 c724d2e1cf16dbd9ebc08188104dcb570a1228b633af25b52403af87747b85f0
- `bench/pos-b4/96271.pos`: 1129 bytes, sha256 eb94be6a621bf767a35bfb3478843468fb4f052ba0363b47622f368ef21bf089
- `bench/pos-b4/96421.pos`: 1129 bytes, sha256 2dc17c3b5368f6ae180f19071fe14bf9cc890de988812b7a5c0eb5c28864887a
- `bench/pos-b4/96571.pos`: 1129 bytes, sha256 0f016964aa15ae2f397be89012c43a17edc2fa436f1bec1aca8a8f2e0b400421
- `bench/pos-b4/96721.pos`: 1129 bytes, sha256 abcb507c6e0a319ea6ef7842fa8edfcd717b53a33e65f336173a63a22881ae08
- `bench/pos-b4/96871.pos`: 1129 bytes, sha256 76b98647ce68fa41daa06d3f09586418d3675cebc1bb59cec680e8967b68cdbc
- `bench/pos-b4/97021.pos`: 1129 bytes, sha256 e00dd14eb09a7b19c733ecb127ee7088bacfe491660c537e4b12c0f6e7c976c2
- `bench/pos-b4/97171.pos`: 1129 bytes, sha256 7db06b4b950a99b9be6182f072963f949873a700b2593bc6b3572b37f1f1535e
- `bench/pos-b4/97321.pos`: 1129 bytes, sha256 13873111d871f685a82704fd58cbff9363e479edf11e8f28bea32af92ddea959
- `bench/pos-b4/97471.pos`: 1129 bytes, sha256 6a8b7c3c2d9fac762497a376ea36604f3efce0b1ff62eb932e3ad32fcbe1fec9
- `bench/pos-b4/97621.pos`: 1129 bytes, sha256 2a638d9fcdb1fe948bb0fac81ec6ff5e348b0599278326dad63ea6afa04a80a0
- `bench/pos-b4/97771.pos`: 1129 bytes, sha256 46d202899b58ac5ade76dc020d5f7ee4badb008f59ed96011c8b3670d26b44be
- `bench/pos-b4/97921.pos`: 1129 bytes, sha256 b2234f6c8cd71893e68b70f414b01e516a3780afdd7f7746b4f8204628f06ac6
- `bench/pos-b4/98071.pos`: 1129 bytes, sha256 1eeefa9240b5d66e64dfbaf88ad95e622a0ca2645dd567ea461b4e5010fd9543
- `bench/pos-b4/98221.pos`: 1129 bytes, sha256 c7d335177d8802cf75c4d6135fc766ba00112bc581b7d00f1667d55a634d8012
- `bench/pos-b4/98371.pos`: 1129 bytes, sha256 1ec9917b1857fb7cfb52e8f4080933644fac40e9186fb32c2e7e737545435dc1
- `bench/pos-b4/98521.pos`: 1129 bytes, sha256 d3fa989ae2b6e6ced587461e8defa28251f7ca25321ea7bd70f926ac827c8d4d
- `bench/pos-b4/98671.pos`: 1129 bytes, sha256 9fffee81109b97ec43be37e1b59ce866051ee53050d3487d5f7eff3f1a30c2f4
- `bench/pos-b4/98821.pos`: 1129 bytes, sha256 c4704f6c110e828a1617ced2241d9814f83eb97b5bd855c1cf5f0b7942d32cf0
- `bench/pos-b4/98971.pos`: 1129 bytes, sha256 d1a0468f11345c336605ecc64b5f33176ad63bbe79a476ecf485c02441917d69
- `bench/pos-b4/99121.pos`: 1129 bytes, sha256 2db7e8e96810e5c0cdeb3d7c393a9927ff369b9ab4f15f5a039f52163f01526b
- `bench/pos-b4/99271.pos`: 1129 bytes, sha256 a5bd9e5578a1f1687d4c16a81422108b9d9536e883089bac944e8589549665af
- `bench/pos-b4/99421.pos`: 1129 bytes, sha256 82315d07cd2c3da9940f530db7780db2b193f88abef63f913360701432d2b850
- `bench/pos-exc/72454.pos`: 1129 bytes, sha256 c3e0fc0f32379435a26490002eabf18c6fdd352480f640076bc0e279e1300e8e
- `bench/pos-exc/72560.pos`: 1129 bytes, sha256 c9d749193326fa050bbe2f2e2e2665b9dbc632a16c3302f40737d94bbf2db999
- `bench/pos-win/10207.pos`: 1129 bytes, sha256 aa61e00366a48b192b965d2841a7bff44eec4e9b2996e2f56c38b8fe0c384137
- `bench/pos-win/10281.pos`: 1129 bytes, sha256 02eabb2dbc990a32e84d1815457818a764c4a0ebf30fd089599301f6f42c2bbf
- `bench/pos-win/10426.pos`: 1129 bytes, sha256 4ffa13c7bc4d80630c2ae2362ef7aa0f0a9ed65859bb49b44f9a6aace9171258
- `bench/pos-win/11614.pos`: 1129 bytes, sha256 5f3f56d882ce22dfc749fcb14f31113f6f736f8560907b77cc9332b413615ec9
- `bench/pos-win/13161.pos`: 1129 bytes, sha256 71926d40874545674b2ba3b51a4d1ff3388cf0fb70fa9fa6666db5348695197e
- `bench/pos-win/14511.pos`: 1129 bytes, sha256 e68f77bc8850b8b53e6cf5d982d0353e88b62c6c1474aa8180f02494a79be926
- `bench/pos-win/14703.pos`: 1129 bytes, sha256 ca962f22fb714c6d7ed22500eeced70341249eacd071801fa78eea7cb3494f6b
- `bench/pos-win/15186.pos`: 1129 bytes, sha256 07ec60ce23d9e0f64049d003474f0ff72b1847ff930fd9ece7f6d0e72a2e09ff
- `bench/pos-win/15681.pos`: 1129 bytes, sha256 8aedc025ecf5b49b92737627fbd89e034602bc2b4fd521a2d73001d98432fc39
- `bench/pos-win/16834.pos`: 1129 bytes, sha256 0ed4c3ac8b1142711d2fb4732af8280e58d4960df77db1065208f35a54b95a8a
- `bench/pos-win/17007.pos`: 1129 bytes, sha256 c81580bbde6efddaab589837a9ba2e2e4ffda7a392690f0e109a97bf3079b1b1
- `bench/pos-win/18108.pos`: 1129 bytes, sha256 dfb53333e534a663d024ddc6ff30a72514a7fb18dc21e232bb0cc0d80821cedb
- `bench/pos-win/18720.pos`: 1129 bytes, sha256 0e361634a1af69410cea2b687abcdd2f8ecdd9bd7b52f92b139b5fcd2397e61c
- `bench/pos-win/19324.pos`: 1129 bytes, sha256 b4c181508f032be4b1890a4bb914508e3526111637dbb136cb673c7858c027ce
- `bench/pos-win/20231.pos`: 1129 bytes, sha256 d1f4514948106e0d486e66e162882780bffa44dd983084fcd6bc750ae46cfec2
- `bench/pos-win/20626.pos`: 1129 bytes, sha256 2669bca306bf67abe98611b3aa414ec89a41732c3768336c55f25b91a91be49f
- `bench/pos-win/21477.pos`: 1129 bytes, sha256 673e2867a8b06dab05427b1e53e9abb64326e82a3a3d51277a7ccb824bedf7cb
- `bench/pos-win/2172.pos`: 1129 bytes, sha256 25cd0a5856977e132897573599c99c6c8f34f125597853e07261f2ff9086f6d7
- `bench/pos-win/22489.pos`: 1129 bytes, sha256 f89ead72e995f7e8689ab452cb05b7733d8687150b588b6b29d25c769f0def7e
- `bench/pos-win/2262.pos`: 1129 bytes, sha256 bbf0c19d8466ad64bc4e63597581405d3830438dd732f03a637f54f4b214b458
- `bench/pos-win/23129.pos`: 1129 bytes, sha256 a1aef7571c21a667393d9836de594db8ef24279c04ad81b4f5961d0dd771578e
- `bench/pos-win/24404.pos`: 1129 bytes, sha256 273eea0a38d6128465d03286743ba7f838a71a1af56f1ad6d49da7da1e0dd720
- `bench/pos-win/24784.pos`: 1129 bytes, sha256 79ad23b038986c199f19e283123b8ae08f0e5c6e67510788edd23733e41f7f22
- `bench/pos-win/24992.pos`: 1129 bytes, sha256 4a6eb16d15a6c0490a353fbd6a55bd4a64ad4d4eee46a3a8f752f9e07f7cb152
- `bench/pos-win/25089.pos`: 1129 bytes, sha256 de8370662ecda95747a6cb331c8e52205f1ff01ddfe9aecbff71ac1b4947eba9
- `bench/pos-win/25339.pos`: 1129 bytes, sha256 680e5793ceb24568340fb7101fe99a50351bdf8e6b038a9966d0e52522f1058c
- `bench/pos-win/25947.pos`: 1129 bytes, sha256 c612a13cd241ccbd0ac7778cdb806734b8359335dc8cdf434cf5452918f5dbe5
- `bench/pos-win/2596.pos`: 1129 bytes, sha256 810d761985d1a33bc6eca3b97ce90e2394123f7107c98663a304a40c879dd241
- `bench/pos-win/288.pos`: 1129 bytes, sha256 c940f3c241cb7b7a6d834fcab90f0cd9357871d1ee07d482a0fa41e46b5ac1da
- `bench/pos-win/33588.pos`: 1129 bytes, sha256 e29da8ed0b65ae6d52222f5ba52095629b004ce8ef3080a4a9b45350c7b1962b
- `bench/pos-win/34383.pos`: 1129 bytes, sha256 5c2be9756ccbf03f0e3af1182500ae08f3f1350ad24b0e23e71e7653e8e60efe
- `bench/pos-win/34546.pos`: 1129 bytes, sha256 dacd068e0ba95f77c268219d321baabe913f128d822b0eec988398e0cc413ec8
- `bench/pos-win/35775.pos`: 1129 bytes, sha256 b3baf856814d38ff1c4b5b4b81445fbfe73bdd9bab636359aa0363e978d45e60
- `bench/pos-win/38086.pos`: 1129 bytes, sha256 768cb0a6652f545ff409e8ea0917628cb89e0a6ba48763826830feeff94e51d4
- `bench/pos-win/40099.pos`: 1129 bytes, sha256 6cb78de67e25ccbb828e0e2d643cdd86c6262eefe9d87eefa5db4b45221ad9f0
- `bench/pos-win/40303.pos`: 1129 bytes, sha256 8a2b9a5d7a94a4bab21c8452861c5362d0a4dacf0e9bb8a4307d3b262ea20b3e
- `bench/pos-win/4031.pos`: 1129 bytes, sha256 dbf7743c4862389258adc65146df460dbe024c6934eaa88b703ef5e96d64faef
- `bench/pos-win/40864.pos`: 1129 bytes, sha256 41b76eebb9ee00a3dfe52839676f6ff356db15f814197d4d2c89a9e0d5aa4411
- `bench/pos-win/41029.pos`: 1129 bytes, sha256 9d32434f1f854daf0e28eef87a616cf8e1aec0563c7825a81ecaea7583c95ce8
- `bench/pos-win/4143.pos`: 1129 bytes, sha256 b8fc83bab37f5096af84e750a0c491b4747a5ae63ae380a6960f17e366b7763d
- `bench/pos-win/42233.pos`: 1129 bytes, sha256 0c3e1fdb533b009a256df4d515bb6737af3762978f93d1a4309466586a48b62f
- `bench/pos-win/43150.pos`: 1129 bytes, sha256 eaf990bec1028a609e4f617c08275a0646f5a788cc115dfc357d390c55d9a1a3
- `bench/pos-win/4446.pos`: 1129 bytes, sha256 4f0a8726ae75ddb1bba7f39c210d7fddc3e1a6330d777ea9423fbb8f9497d3d7
- `bench/pos-win/45077.pos`: 1129 bytes, sha256 34ce3bceec5ec41720505bb72734b707b9648fbfa8412274be4223bfd1d1674b
- `bench/pos-win/45974.pos`: 1129 bytes, sha256 290ac1f8fbaae991833c615819229410324f35d1f0dac922af44d6396a55d7fb
- `bench/pos-win/4627.pos`: 1129 bytes, sha256 fa84cc4be4cc3708ecbbf10f2e624796b93fb92cacb90cc80958ae5c5d9c0f7e
- `bench/pos-win/46749.pos`: 1129 bytes, sha256 c3d72675a0c3d05bb20d32161b0711e573a2072ec71bfeda4b0c38b9e5abd2a2
- `bench/pos-win/47112.pos`: 1129 bytes, sha256 948227e7d30ef6cdc3adf36e865ba63333961049e98d0e0ecead576d44da1229
- `bench/pos-win/47437.pos`: 1129 bytes, sha256 c688d11dfc14dc66b5e21c55b6c0ed5f9cd0bcc3682a8c50620090f20ede5454
- `bench/pos-win/4861.pos`: 1129 bytes, sha256 3b85285f77e462b1338c06fac0183ffa558fa64e680e1c56f804c6619c175b75
- `bench/pos-win/4896.pos`: 1129 bytes, sha256 d87cc25e959968a67a70d4f88fe934840c99de7fd82ac69c797e1d580fa028d2
- `bench/pos-win/49946.pos`: 1129 bytes, sha256 3648966abd13213cf42548e5189bbdc7c4f8373e9ff1ca5555431b79f18560dd
- `bench/pos-win/52718.pos`: 1129 bytes, sha256 0cbfc17770a36c5ba767f6890b4d67f708a872445713aa78c1d547ea00a60290
- `bench/pos-win/53205.pos`: 1129 bytes, sha256 4e08418019388c378dc781173459e2fa40856e288ba6288060c0752739ad749c
- `bench/pos-win/53906.pos`: 1129 bytes, sha256 97cc6eaeaf728187ba86e8ec83bb9e7af5b9ee0b8c00728547f5cc0cd7f6b35a
- `bench/pos-win/54346.pos`: 1129 bytes, sha256 a574d833b145ea7b4cb5608c2bb814a68f29f7b2ecaded0a9817d5664dcc7561
- `bench/pos-win/54910.pos`: 1129 bytes, sha256 9f4406ca2056fe2ee068b31edd56e1fb38b77a09d9f2b29d7eadccd192c9c493
- `bench/pos-win/54960.pos`: 1129 bytes, sha256 a0beeb981027d2fb9ee6d2c5508c58b4b87ff2ec21f9d8b8b9068aa023285032
- `bench/pos-win/5497.pos`: 1129 bytes, sha256 df7c5031934b569d0170675f740dadfa833e8f399298dba57c8b4582366d3822
- `bench/pos-win/55085.pos`: 1129 bytes, sha256 5c1f3b48b18c2f852c958b074ace01cd40618a5a08be1bc11d237ba6e7915cab
- `bench/pos-win/55611.pos`: 1129 bytes, sha256 2985564d3a761171bc3d1e2b099e3fd68ac8b66b33307ff87388665629eca969
- `bench/pos-win/55950.pos`: 1129 bytes, sha256 f6f7fc70492ad27e7fc63e1a5c214501ffd62a4855415271c259309e4a6d952a
- `bench/pos-win/57022.pos`: 1129 bytes, sha256 27d38181788ec6fffec0e2783ad08a67ffcc7f08bdf3521d3ad533caf0119052
- `bench/pos-win/57802.pos`: 1129 bytes, sha256 501653fc2b1830f480c30945b42573fe40317dcd9bf9838e658dd2258e642465
- `bench/pos-win/57953.pos`: 1129 bytes, sha256 23ccb9b14d72eb43575bb2a39138641705fa8c45e1a9e91f2ee0802ed034b4c7
- `bench/pos-win/58208.pos`: 1129 bytes, sha256 3c0155c287d3d8f1cc30ea0cf96abf7b7927b8aba7a312ccb83eefb08762b1b9
- `bench/pos-win/58304.pos`: 1129 bytes, sha256 e85f991efb9a50d670f1ac4690f2758045383901475f1ea57f4d51b4ded97dd5
- `bench/pos-win/58613.pos`: 1129 bytes, sha256 d0ca2e295421d9d01b83d53f95daebce0536abe4485eb14665735c1eab3d8829
- `bench/pos-win/58812.pos`: 1129 bytes, sha256 271f628cb609bf1d0b59ce52f7bca13c9b213c303f156ac32438b88168af7dac
- `bench/pos-win/59056.pos`: 1129 bytes, sha256 8783b76456a90054421f9601f4f22c735b522864b114a81773509e57e8ba7462
- `bench/pos-win/59151.pos`: 1129 bytes, sha256 ceada50319a04818fc8166f17787ee89d73690477cefdf8085d7a90fc6da22d9
- `bench/pos-win/61919.pos`: 1129 bytes, sha256 fb7f2d5b4bcd1076ff2c13aa673666c0b50fb3eea31e936053a4e65a83cabd89
- `bench/pos-win/65549.pos`: 1129 bytes, sha256 167e715187873b6faecb3e0c2a84506449d4548c283fe0894c60531fefd13225
- `bench/pos-win/66139.pos`: 1129 bytes, sha256 3e1edadf4aae0309df4978c3f8a633e341c126c4b321b352a54adc9c8b84589c
- `bench/pos-win/67896.pos`: 1129 bytes, sha256 fefd6be3a2d839c38cb172eb5e5ce7f28f2071255c323f893e90a9dc3d9f2040
- `bench/pos-win/68087.pos`: 1129 bytes, sha256 ad49a2e1a6ddde54cbd0f728cc0bd2fd86a8b75a73c3bf077dfe0e6d8b441c1e
- `bench/pos-win/68541.pos`: 1129 bytes, sha256 2936d04734fbba752e2f2665faf5f065cbef39ae5d9be1a13b238fbd1aea8e5f
- `bench/pos-win/69114.pos`: 1129 bytes, sha256 3bf6568fdc06285d3219d9db9fd4e4861e8686553c8ff759dd86f02ea23c71ae
- `bench/pos-win/69594.pos`: 1129 bytes, sha256 fba4cf53b0f5b9af314a098c5b48cfbbe8674341c936d4ddc781e89e4f73b362
- `bench/pos-win/69687.pos`: 1129 bytes, sha256 04d2368a84d61accdb11db886020ceda98161bad4581664dc40f98b5434284a9
- `bench/pos-win/69953.pos`: 1129 bytes, sha256 8bf2c0280df0de05508e7b888fe329b374ccfaf99db839c897cd3cdba3916db4
- `bench/pos-win/70301.pos`: 1129 bytes, sha256 56e1e7cf766ea7b79c78544a06f4e70dde8afc50e2109f1721f4e23cd792f382
- `bench/pos-win/70558.pos`: 1129 bytes, sha256 b27739065ce29869dd8ab9cfc99c16550577604982cb07809f98a2d40bcbd052
- `bench/pos-win/71192.pos`: 1129 bytes, sha256 4cd48e0076eb90d5b1a52f3101ecfffe2e7e5ae7f7694f1a62f2d678f3805c92
- `bench/pos-win/72209.pos`: 1129 bytes, sha256 d93fb5d288059212b9aa10a34a19bbb4795f5f033c6c21aa3c8d7046c54f9685
- `bench/pos-win/72643.pos`: 1129 bytes, sha256 e4749ebf40e2514d655f87caad35ce85b455aaaadc93e3aaad178e92f3fc8d51
- `bench/pos-win/73331.pos`: 1129 bytes, sha256 fbf5028e0b724a451525f9704a56631cbc5b8ed65152f434952fa67ada297836
- `bench/pos-win/73694.pos`: 1129 bytes, sha256 ef7095c269daeb5bb48df91656b737454ec78be1336223385fc7d5fa47a3c4a9
- `bench/pos-win/73742.pos`: 1129 bytes, sha256 600460a31132289eeacc393665ddbb77929702fcca62dfb0aaaa0fa700d681cb
- `bench/pos-win/74664.pos`: 1129 bytes, sha256 37ed3209292bb67f93ae83f9767090695ca1925aaa7f6dcf7330372e723c3406
- `bench/pos-win/74905.pos`: 1129 bytes, sha256 cd0a7b401d310229117687ba974cc7770518dd1ac2f8b4b2cfd833b7c6eedc19
- `bench/pos-win/75317.pos`: 1129 bytes, sha256 1dbb05da7bd5b39e66dfd69a68c886172f4aa101ed2aa181938ad96c06c41ca6
- `bench/pos-win/77831.pos`: 1129 bytes, sha256 042b84196c9e4c356561c7a212cd46af0d3cf47855b4f8c355c8b84c5bf03409
- `bench/pos-win/78181.pos`: 1129 bytes, sha256 070fc980a25b5a25dedeb661166347b9bf9265a96e36be072e2647f6b18ecca0
- `bench/pos-win/78396.pos`: 1129 bytes, sha256 5a5c84a66e18b58ba9ac1c3bee07096da539a2c18e2156529fc7cb74349b27d9
- `bench/pos-win/80666.pos`: 1129 bytes, sha256 2656527c8c6d6cab71adb77f5794d9d95459c73bc9066c429414c11e57bd40e4
- `bench/pos-win/81566.pos`: 1129 bytes, sha256 0bcf38e9b164e1435755ba54e4c3ed7317c1a270b74114e84d646adf3ed08373
- `bench/pos-win/82206.pos`: 1129 bytes, sha256 213d259663e4637ea8909e9a1ee779a225bd46885e1aa0f0a5e006a0195c170d
- `bench/pos-win/83192.pos`: 1129 bytes, sha256 8d6393539acce7f88bc6c0585c089629ca0fddf82af8fcbc94ee47d6d0dce894
- `bench/pos-win/85059.pos`: 1129 bytes, sha256 c6a80a20fa6832bf5e53c4678036445e4327fb40fd52077f35082344d5a77805
- `bench/pos-win/85404.pos`: 1129 bytes, sha256 fb7a39e7e53d0a1a111006daff4adc9eb1f8bdc51fde24ce83076c7001e445c2
- `bench/pos-win/85505.pos`: 1129 bytes, sha256 ec9cf2bc0ffc58ab446ab37a945edb40d1664dd0f2ba60977712c89321817bb2
- `bench/pos-win/86211.pos`: 1129 bytes, sha256 d428f4db138dff12a3d2668bdfd46251cc4f4b0c1711d2920bb10ed953407799
- `bench/pos-win/87138.pos`: 1129 bytes, sha256 69fa9ad88b4c8133e041cb7ff76a56a88ab7f1a63e038716cecb59d5ee91c7e9
- `bench/pos-win/8720.pos`: 1129 bytes, sha256 ccc83badb4b65d56081383940623c9c142693f7610185eacbd4f8460f5208016
- `bench/pos-win/87228.pos`: 1129 bytes, sha256 6e467c52941b589664034cb8463e3a0d21c8d4f80fdaa47ebebecb11f24e1f98
- `bench/pos-win/934.pos`: 1129 bytes, sha256 77354cc538c14c15f1a048b2e5d0046224685f4d05f1971a4f5c5baa6dbbb161
- `bench/pos-win/9632.pos`: 1129 bytes, sha256 fb3e1fe0cd5c571e9330c0c00f409d9c6df6da76524a5ce3d11d911bd4cae163
- `bench/worst10/pos/01.pos`: 1129 bytes, sha256 64d2f5f795bd3fe1b031bd3e972ee30ee4909d986dcaaff339756cc4bb426edb
- `bench/worst10/pos/02.pos`: 1129 bytes, sha256 cbb33bb5d41167982711f1c2a77a422515ae7d418c93e7e9a5c7a24e802e154f
- `bench/worst10/pos/03.pos`: 1129 bytes, sha256 0228ff342fdca25f2669e793443d67d3aca22b24254f1a84e3c6da18219615bd
- `bench/worst10/pos/04.pos`: 1129 bytes, sha256 8ee1b0020de9cb0bb40753aada82c9a5028d16be93c1cb58fc826dbd7331e873
- `bench/worst10/pos/05.pos`: 1129 bytes, sha256 d392de3131945fe2a20b0aecd6f571520ed58857d7fc67db3326b454b5cf755a
- `bench/worst10/pos/06.pos`: 1129 bytes, sha256 c0b61b55eab9bc67a0932439da089f1c14429c64dc53cb62314989ba4c0a450e
- `bench/worst10/pos/07.pos`: 1129 bytes, sha256 0abdd71af992d99b571031542c197b19b6823d360db365c8e3f9f2dc2639c523
- `bench/worst10/pos/08.pos`: 1129 bytes, sha256 4cb633ce784370cc5ec7660b7791812ae989cbe825191b883f0ec896453872e4
- `bench/worst10/pos/09.pos`: 1129 bytes, sha256 665d1936e1a8a33be20a706cfd25abae32f60c19c2e4ffcd6d1662610c91e4d8
- `bench/worst10/pos/10.pos`: 1129 bytes, sha256 617de763459477a6d9d1cd6e83579174db6a53c05d7054a1e0daf6a7fc2ea1c8
- `check/data/loopkeys.bin.xz`: 53804 bytes, sha256 4f254dd32b8d7e4dcfb96f2a0e0357b6b359408630796fc68e9050faf4abc28f
- `check/data/menu-bar.bin.xz`: 148 bytes, sha256 6748eaaa16f8b9d69894a98055adc4bf63a52d38dd3aff7750d756861939ef67
- `check/data/otrace-eq.symbols.txt.xz`: 12004 bytes, sha256 161d124e913fbcc099d5756c88d2abe229845df9085c1299259d318538e094d8
- `check/data/otrace-eq.xor.xz`: 999340 bytes, sha256 7a3f61dbdc5218226aa4e3eb992e1cae097ad67b4d138ee85c54a5d905fabbe0
- `check/data/otrace.bin.xz`: 8153676 bytes, sha256 687a1960a474faab78a7a50cae0c791a1b9298e9934559ccbc01ffb7b946cf90
- `check/data/outs-fin13-115570.txt.xz`: 5216 bytes, sha256 e3f508bb6d2b276af1246933efd0e5c451eaa9d4ff55e57e296dee10747434fb
- `check/data/outs-fin40-115570.txt.xz`: 5184 bytes, sha256 08256fc843f261e7d6e2beb3741cd96f8664c33b20c0e0aa3849bcbbf1fb0bc3
- `check/data/reqs-rq-fin25.full.txt.xz`: 32 bytes, sha256 0040f94d11d0039505328a90b2ff48968db873e9e7967307631bf40ef5679275
- `check/data/reqs-rq-fin25.log.xz`: 1508 bytes, sha256 507baf4cea713c13edd7e5091bb0ce172f01440e346434f16881c9aaf053d7d0
- `check/data/reqs-rq-fin25.took.txt.xz`: 406648 bytes, sha256 0b2450f2362264c91b1c4c6c4db8e1ed06d12a06871cf72c4750785d93a8b092
- `check/data/reqs-rq-fin27.full.txt.xz`: 80 bytes, sha256 1116b1dd7a0785099c2cdec5ffcf9b5868383e1e414a2dc0b4c0bb6e495f2356
- `check/data/reqs-rq-fin27.log.xz`: 1512 bytes, sha256 2b7ae73dbb1e992d543ba97b77edc9f72a342a08a3bb61fb1be0f400cae5e774
- `check/data/reqs-rq-fin27.took.txt.xz`: 406924 bytes, sha256 47b506e01f809028e5ce5eb7580a857aa22263bbdc6de224bd23186d04579279
- `check/data/reqs-tree-fin25v.LOWIMG.xz`: 8380 bytes, sha256 e63092f6113edb344fc30aa4552f1491817f4981a04830dc9731b870d08285ed
- `check/data/reqs-tree-fin25v.symbols.txt.xz`: 14328 bytes, sha256 d36604c951931f81406ada9d4c1c18e526133dd10a71eea8f0ca373f4531ad0d
- `check/data/reqs-tree-fin27v.LOWIMG.xz`: 8552 bytes, sha256 5636ed221f29f47e6d9975112be3685cf4917e03af9c710e9220d7e930b10463
- `check/data/reqs-tree-fin27v.symbols.txt.xz`: 14400 bytes, sha256 457e820ed4bd6a470c49c9d8f347715720e2d2c69b970041b21de73b738a3d27
- `check/data/snd-fin2-snd.log.xz`: 3020 bytes, sha256 704e030a7482a8fb208032a5cc751582a52eb493040caa818c1d160473bb10af
- `check/data/sp-before.SP.bin.xz`: 8712 bytes, sha256 bc6b75493f85a8b9df14d846d8fc9c0e08d880417af7826a7382a3c55428c2c6
- `check/data/sp-before.symbols.txt.xz`: 1952 bytes, sha256 ecc6cb8a6f27d781ae373de1bc6adff91cfaa145d31012c2b33a5e6a026d8d72
- `check/data/tn-c12.symbols.txt.xz`: 13520 bytes, sha256 c40c2d88e4fe1deeab356e0ed651ea7aa928c480786431ba5128160cbc54bf25
- `check/data/tn-c12.trace.xz`: 8073796 bytes, sha256 fe8c6369fe52fc5662e2daec6e1a7a1f5d98ef4b5d5d6fc34e5af376d5b18caf
- `check/data/tn-f5.gt.bin.xz`: 60392 bytes, sha256 81a5ee0c392517c45238ab73404a30a159f106af11aed80710308e40feaf4b17
- `check/data/world.bin.xz`: 228992 bytes, sha256 1b290a7a624132c83a84a4f2967f89e3cba743acd28a41c498b721e3dd289157
- `docs/img/flooded.png`: 2448 bytes, sha256 7cbe6fe3c415f37a9517a944e9c148244f3b492b4fe92a442b3003ab1ff70585
- `docs/img/play.gif`: 398179 bytes, sha256 29fdd80e23f4a3947399ac20befa68e4d0b99f4e7b7a61d4559d028ed5c45dc2
- `exile-electron.ssd`: 204800 bytes, sha256 f0f47812ef10711e8500810298a4502b73e1646fa372b98aaa96e330c3bfc5ac
- `gate/h/eqstick/97528.pos`: 1129 bytes, sha256 9a23d46a18204bfc28f9e47cad95a7aba41849f32c18a8caaca30827a35f7027
- `gate/h/eqstick/keys.bin`: 23751 bytes, sha256 490d911098700a938bc2e2e6e7577186a71c03e9bdb5186db746f02e7cd07de8
- `main/init.bin`: 1123 bytes, sha256 a61832fa7b3eee72db4d68eccbd03e31c35e43a75090291c402f284639322bc6
- `main/ui/bar.rle`: 727 bytes, sha256 1ae80431adc490d1c81937096fc4d8888d17f1d19e67a551ae825f37ccdb496a
- `main/ui/font-c1.bin`: 16 bytes, sha256 d9b993a08bc238458c79a8152b256442231bad78ee50d9310d2d490f94f5e1bb
- `main/ui/font.bin`: 774 bytes, sha256 04fd8c6eab40c188034db120b55e29656c05c58971de226f647b3cd26c1896e2
- `main/ui/title.bin`: 10240 bytes, sha256 ed14d635e79b39b260a294ad7660c2c7672475512659e555e5589dcd6a030a18
- `playthrough/provenance.tar.gz`: 1429231 bytes, sha256 4e7a7b7f3d0fae5a1d34c6d299ec3e577881bb2e921aeb2e887a1d5418e1e595
- `playthrough/run.keys.bin`: 4415502 bytes, sha256 f68fd812347ab101094f855d532310157b81d277b4d6662018dcd190b0427ddd
- `playthrough/run.loops.bin`: 1132180 bytes, sha256 f297915c30539978fc749f2271ef8ec9bdbfbeb49ea114f1532babc9440e03f9
- `tile/data/ptv.bin`: 16 bytes, sha256 34fd5609f00bf32a4f685ca37bf6d61dd394885698c9437a7f8fa5e73bda101f
- `tile/data/pvv.bin`: 16 bytes, sha256 593f0390e1b62e95b20ee239987068908d419526be8b1d9cb13b53e47ae486bf
- `tile/data/squares.bin`: 327680 bytes, sha256 8f181ab0a22e2f74965396c6378283793b2a30d6968cb3efb11343b8e8f0d625
- `tile/data/tiles.bin`: 3264 bytes, sha256 1d7839ec6b97051b316af9b58a3080c7cd15295e5d5e2681419851199f073582
- `tile/ek/docs/demo-mode1.png`: 12249 bytes, sha256 eec46d80496a12a9ac0ca76de5b9cd17453b347ad9a702b765c90aecd62d56c5
- `tile/ek/docs/demo-mode2.png`: 11416 bytes, sha256 edc44751d0846b8f4e336f86303d0c5af0309ed7addca8ed5ca6b8b908691c9e
- `tile/mapsrc/exilemc_data.dat`: 858 bytes, sha256 5814c21035016a1b3303355dbae3761899cad0df8366a7a1769f6285b8213299
- `web/site/elkweb.wasm`: 232934 bytes, sha256 2033ee68aaa3d1d9b56ebad5faa2cd190349aa862982c5e5cc020f4bbeb8fc6f
- `web/site/roms/basic.rom`: 16384 bytes, sha256 45bd55dc0f6f0f8f1fe9e2481de7def206565eec8f600ba3068b849ca4132079
- `web/site/roms/dfs.rom`: 16384 bytes, sha256 4fe78d76c3a0a75141eabb3f2d676ebd2bd958f2c075d9356da4777776088b3a
- `web/site/roms/os.rom`: 16384 bytes, sha256 b63f851d79498f598999d923b7c9f62e2525c34f0b9cd2d4b328b89d622dcda4
