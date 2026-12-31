# Exile for the Acorn Electron: the build and the checks.
#
#   make              the game's disc from source: build/exile-electron.ssd
#   make emu          the harness emulator, emu/build/elkx (emu/README.md)
#   make explainer    the memory map page, docs/explainer-memory/index.html, from the build
#   make web          the browser player's site, web/site, with the game's disc and its playback image (python3 web/serve.py)
#   make check        the quick checks (minutes): see check/README.md
#   make check-full   every check (hours)
#   make clean        remove build/
#
# Needs: python3 (3.9 or later), node (18 or later), a C++ compiler and make (and for the emulator cmake and zlib); see README.md.

.PHONY: all game web-disc emu web explainer check check-full clean submodules

all: game

# the pinned third-party sources (third_party/README.md), fetched shallow the first time
submodules:
	@test -f third_party/beebasm/src/Makefile || git submodule update --init --depth 1 third_party/beebasm
	@test -f third_party/cc65/src/Makefile || git submodule update --init --depth 1 third_party/cc65
	@test -f third_party/CLK/cmake/CLK_SOURCES.cmake || git submodule update --init --depth 1 third_party/CLK

# the harness emulator (emu/README.md): emu/build/elkx, elkx-tn and roms
emu: submodules
	sh emu/build.sh

game: submodules
	./build.sh
	cp build/min/e/exile-min.ssd build/exile-electron.ssd

# the browser player's playback image: the game's disc with the playthrough's reader (web/playback/README.md)
web-disc: game
	sh web/playback/mkimage.sh build/web/playback.ssd

web: game web-disc
	mkdir -p web/site/disc
	cp build/exile-electron.ssd web/site/disc/exile-electron.ssd
	cp build/web/playback.ssd web/site/disc/playback.ssd

explainer: game
	sh docs/explainer-memory/snap.sh
	python3 docs/explainer-memory/gen.py

check: game web-disc emu
	python3 check/run.py quick

check-full: game web-disc emu
	python3 check/run.py full

clean:
	rm -rf build emu/build
