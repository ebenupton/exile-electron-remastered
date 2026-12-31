#!/bin/sh
# build-wasm.sh: the emulator for the page, site/elkweb.mjs + site/elkweb.wasm: Clock Signal's Electron (src/elkweb.cpp) compiled
# with Emscripten.  port/web/build.sh's recipe, with everything written inside web/.build:
#   - the core: CLK_SRC (default ../third_party/CLK, the submodule, fetched if it is empty: the core emu/build/elkx, the
#     harness emulator and the recording's, is built from), copied to .build/clk, src/clk-patch applied (a task queue
#     without threads; a 32-bit overflow in disc writing);
#   - the compiler: EMSDK, the root of an Emscripten SDK (the committed wasm was built with Emscripten 7.0.3), used read only: its cache is copied to .build/emcache once and
#     EM_CACHE points there; no Python bytecode is written into it.
set -e
cd "$(dirname "$0")"
WEB=$PWD
CLK_SRC=${CLK_SRC:-$WEB/../third_party/CLK}
[ -f "$CLK_SRC/cmake/CLK_SOURCES.cmake" ] || (cd .. && git submodule update --init --depth 1 third_party/CLK)
[ -n "${EMSDK:-}" ] && [ -d "$EMSDK/upstream/emscripten" ] || { echo "build-wasm.sh: set EMSDK to an Emscripten SDK (7.0.3 made the committed wasm)"; exit 1; }
mkdir -p .build
[ -d .build/emcache/sysroot ] || rsync -a "$EMSDK/upstream/emscripten/cache/" .build/emcache/
export EM_CACHE="$WEB/.build/emcache" EM_CONFIG="$EMSDK/.emscripten" PYTHONDONTWRITEBYTECODE=1
export PATH="$EMSDK/upstream/emscripten:$EMSDK/node/24.19.0_64bit/bin:$PATH"
echo "build-wasm.sh: core from $CLK_SRC"
rm -rf .build/clk && mkdir -p .build/clk && rsync -a --exclude .git "$CLK_SRC"/ .build/clk/
(cd "$CLK_SRC" && git log --oneline --abbrev=9 -1 && git status --short) > .build/clk/SOURCE.txt 2>/dev/null || true
python3 -B src/clk-patch/patch.py .build/clk
rm -rf .build/cmake
emcmake cmake -S src -B .build/cmake -DCLK_ROOT="$WEB/.build/clk" -DCMAKE_BUILD_TYPE=Release >/dev/null
nice -n 10 cmake --build .build/cmake -j 4 2>&1 | grep -E "error|Built target elkweb" || true
cp .build/cmake/elkweb.mjs .build/cmake/elkweb.wasm site/
cp .build/clk/SOURCE.txt site/elkweb-source.txt
echo "build-wasm.sh: site/elkweb.mjs, site/elkweb.wasm from $(head -1 .build/clk/SOURCE.txt)"
