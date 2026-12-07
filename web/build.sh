#!/bin/sh
# build.sh: the web version of the Electron port (README.md).  Makes site/ a static site:
#   1. the emulator: Clock Signal's Electron from elkgame's copy of the fork (~/elkgame/emu/clk, branch elk-headless with
#      its working-tree changes: the emulators the port is tested on), copied to tools/clk, src/clk-patch applied (a task
#      queue without threads; a 32-bit overflow in disc writing), compiled with Emscripten (tools/emsdk, installed on first use) to site/elkweb.mjs + .wasm;
#   2. the build: the installed images, the disc, the ROMs and build.json (symbols, md5s) into site/build (tools/mkbuild.mjs);
#   3. the key log: site/logs (tools/mklog.mjs): the Electron stimulus's first six segments (min/stim/run.keys.bin, 2,579
#      loops), with checkpoints.  (Not build/min/loopkeys.bin: docs/recording-check.md found it is no real game on the port.)
# env: BUILD (the port's installed build, default ../build/min/e), CLK_SRC (default ~/elkgame/emu/clk), ROMS (see mkbuild.mjs),
#      SKIP_WASM=1 (keep site/elkweb.*), SKIP_LOGS=1, CHECKS (the sample's checkpoint spacing, default 100)
set -e
cd "$(dirname "$0")"
WEB=$PWD; PORT=$(cd .. && pwd)
BUILD=${BUILD:-$PORT/build/min/e}
CLK_SRC=${CLK_SRC:-$HOME/elkgame/emu/clk}
WB=${TMPDIR:-/tmp}/exile-web-build.$$

if [ -z "$SKIP_WASM" ]; then
  if [ ! -f tools/emsdk/emsdk_env.sh ]; then
    mkdir -p tools && git clone -q --depth 1 https://github.com/emscripten-core/emsdk.git tools/emsdk
    (cd tools/emsdk && ./emsdk install latest && ./emsdk activate latest)
  fi
  . tools/emsdk/emsdk_env.sh >/dev/null 2>&1
  echo "build.sh: CLK from $CLK_SRC"
  rm -rf tools/clk && mkdir -p tools/clk && rsync -a --exclude .git "$CLK_SRC"/ tools/clk/
  (cd "$CLK_SRC" && git log --oneline -1 && git status --short) > tools/clk/SOURCE.txt 2>/dev/null || true
  python3 src/clk-patch/patch.py tools/clk
  emcmake cmake -S src -B "$WB" -DCLK_ROOT="$WEB/tools/clk" -DCMAKE_BUILD_TYPE=Release >/dev/null
  cmake --build "$WB" -j "$(sysctl -n hw.ncpu 2>/dev/null || echo 4)" 2>&1 | grep -E "error|warning: unexpected|Built target elkweb" || true
  cp "$WB/elkweb.mjs" "$WB/elkweb.wasm" site/
  rm -rf "$WB"
fi

rm -rf site/build && node tools/mkbuild.mjs site/build "$BUILD"

if [ -z "$SKIP_LOGS" ]; then
  mkdir -p site/logs
  node tools/mklog.mjs "$PORT/min/stim/run.keys.bin" site/logs/stim-s01-s06.exklog --first-hit 1 --start boot --loops 2579 --checks "${CHECKS:-100}" \
    --source "the Electron stimulus (port/min/stim/run.keys.bin), segments s01-s06, loops 0-2,578: the switch and the floor doors, the Pericles, the grenade, the teleport back, the bridge roof door blown, into the bridge" \
    --note "made on the Electron line by min/stim's segment scripts (loop 0 = the first process_keys); replays exactly on this build (every segment end, and elkrun.mjs's trace byte for byte)"
  cat > site/logs/index.json <<'EOF'
[
 {"name": "Sample: the Electron stimulus, s01-s06 (the start of the game, to the bridge)", "file": "stim-s01-s06.exklog"}
]
EOF
fi
echo "build.sh: site/ ready: python3 serve.py, then http://127.0.0.1:8642/"
