# Exile for the Acorn Electron: the build and the checks.
#
#   make              both discs from source: build/exile-electron.ssd and build/exile-electron-demo.ssd
#   make check        the quick checks (minutes): see check/README.md
#   make check-full   every check (hours)
#   make clean        remove build/
#
# Needs: python3 (3.9 or later), node (18 or later), a C++ compiler and make; see README.md.

.PHONY: all discs game demo check check-full clean

all: discs

discs: game demo

game:
	./build.sh
	cp build/min/e/exile-min.ssd build/exile-electron.ssd

demo: game
	sh demo/mkdisc.sh build/exile-electron-demo.ssd

check: discs
	python3 check/run.py quick

check-full: discs
	python3 check/run.py full

clean:
	rm -rf build
