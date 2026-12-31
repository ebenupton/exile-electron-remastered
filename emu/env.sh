# env.sh: sourced by scripts that compile their own instrumented copy of elkx against Clock Signal's core:
#   . "$REPO/emu/env.sh"     (REPO: the repository's root, set by the caller)
# Builds emu/ if it has not been built, then sets:
#   EMU_DIR      emu/ (machine.hpp, elkx.cpp)
#   EMU_CLK      third_party/CLK
#   EMU_LIB      emu/build/libclkcore.a
#   EMU_ROMS     emu/build/roms
#   EMU_ARCH     -arch arm64 on macOS arm64, else empty
#   EMU_SYSLIBS  -lz, and -framework Accelerate on macOS
EMU_DIR="$REPO/emu"; EMU_CLK="$REPO/third_party/CLK"; EMU_LIB="$EMU_DIR/build/libclkcore.a"; EMU_ROMS="$EMU_DIR/build/roms"
[ -f "$EMU_LIB" ] || sh "$EMU_DIR/build.sh" > /dev/null
EMU_ARCH=; EMU_SYSLIBS=-lz
if [ "$(uname -s)" = Darwin ]; then EMU_SYSLIBS="-lz -framework Accelerate"; [ "$(uname -m)" = arm64 ] && EMU_ARCH="-arch arm64"; fi
export EMU_DIR EMU_CLK EMU_LIB EMU_ROMS EMU_ARCH EMU_SYSLIBS
