# Exile for the Acorn Electron: the build and the checks.
#
#   make              both discs from source: build/exile-electron.ssd and build/exile-electron-demo.ssd
#   make emu          the harness emulator, emu/build/elkx (emu/README.md)
#   make explainer    the memory map page, docs/explainer-memory/index.html, from the build
#   make web          the web page's site with both discs (web/site; serve it with python3 web/serve.py)
#   make check        the quick checks (minutes): see check/README.md
#   make check-full   every check (hours)
#   make clean        remove build/
#
# Needs: python3 (3.9 or later), node (18 or later), a C++ compiler and make (and for the emulator cmake and zlib); see README.md.

.PHONY: all discs game demo emu web explainer check check-full clean submodules

all: discs

discs: game demo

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

demo: game
	sh demo/mkdisc.sh build/exile-electron-demo.ssd

web: discs
	mkdir -p web/site/disc
	cp build/exile-electron.ssd web/site/disc/exile-electron.ssd
	cp build/exile-electron-demo.ssd web/site/disc/demo.ssd

explainer: game
	sh docs/explainer-memory/snap.sh
	python3 docs/explainer-memory/gen.py

check: discs emu
	python3 check/run.py quick

check-full: discs emu
	python3 check/run.py full

clean:
	rm -rf build emu/build
