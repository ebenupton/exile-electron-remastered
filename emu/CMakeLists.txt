# The harness emulator: elkx (and elkx-tn, the timing-neutral one) on Clock Signal's core, from the
# submodule third_party/CLK.  See emu/README.md.
#
#   git submodule update --init --depth 1 third_party/CLK
#   cmake -S emu -B emu/build -DCMAKE_BUILD_TYPE=Release && cmake --build emu/build -j
#
# -> emu/build/elkx, emu/build/elkx-tn, emu/build/libclkcore.a, and emu/build/roms (the ROM directory elkx
# takes: copies, under the names Clock Signal looks for, of web/site/roms).
cmake_minimum_required(VERSION 3.19 FATAL_ERROR)
project(elkx LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
	set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR})
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR})

get_filename_component(REPO ${CMAKE_CURRENT_SOURCE_DIR}/.. ABSOLUTE)
set(CLK_ROOT ${REPO}/third_party/CLK CACHE PATH "Clock Signal's source (the submodule)")
if(NOT EXISTS ${CLK_ROOT}/cmake/CLK_SOURCES.cmake)
	message(FATAL_ERROR "${CLK_ROOT} is empty: git submodule update --init --depth 1 third_party/CLK")
endif()
include(${CLK_ROOT}/cmake/CLK_SOURCES.cmake)

# libclkcore: CLK's core without its front ends, its OpenGL output, the other machines, and the Electron
# itself (machine.hpp compiles that into each executable, to reach its state).  The source list and flags
# are those of elkgame's emu/CMakeLists.txt, which built the library every proof's emulator linked.
set(CORE_SOURCES)
foreach(src ${CLK_SOURCES})
	if(src MATCHES "^OSBindings/" OR src MATCHES "^Outputs/OpenGL/")
		continue()
	endif()
	if(src MATCHES "^Machines/" AND NOT (src MATCHES "^Machines/Acorn/Electron/" OR src MATCHES "^Machines/Acorn/Floppy/"
			OR src MATCHES "^Machines/Utility/" OR src MATCHES "^Machines/[A-Za-z]*\\.cpp$"))
		continue()
	endif()
	if(src STREQUAL "Machines/Acorn/Electron/Electron.cpp" OR src STREQUAL "Machines/Utility/MachineForTarget.cpp")
		continue()
	endif()
	list(APPEND CORE_SOURCES ${CLK_ROOT}/${src})
endforeach()

add_library(clkcore STATIC ${CORE_SOURCES})
target_include_directories(clkcore PUBLIC ${CLK_ROOT})
target_compile_definitions(clkcore PUBLIC CLK_HEADLESS)
target_compile_options(clkcore PRIVATE -w)		# (CLK's own warnings are not ours)
find_package(ZLIB REQUIRED)
target_link_libraries(clkcore PUBLIC ZLIB::ZLIB)
if(APPLE)
	# (SignalProcessing/FIRFilter.hpp uses Accelerate's vDSP on Apple platforms only)
	set(BLA_VENDOR Apple)
	find_package(BLAS REQUIRED)
	target_link_libraries(clkcore PUBLIC BLAS::BLAS)
endif()

# elkx: the one source, emu/elkx.cpp.
add_executable(elkx elkx.cpp)
target_include_directories(elkx PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(elkx PRIVATE clkcore)
target_compile_options(elkx PRIVATE -w)			# (Electron.cpp is compiled in)

# elkx-tn: the same with the timing-neutral patches (emu/tn.py), on a patched copy of the Electron.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(TN ${CMAKE_BINARY_DIR}/tn)
add_custom_command(
	OUTPUT ${TN}/Electron-tn.cpp ${TN}/machine.hpp ${TN}/elkx-tn.cpp
	COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tn.py ${CLK_ROOT} ${CMAKE_CURRENT_SOURCE_DIR}/elkx.cpp
		${CMAKE_CURRENT_SOURCE_DIR}/machine.hpp ${TN}
	DEPENDS tn.py elkx.cpp machine.hpp ${CLK_ROOT}/Machines/Acorn/Electron/Electron.cpp
	COMMENT "elkx-tn's sources (emu/tn.py)")
add_executable(elkx-tn ${TN}/elkx-tn.cpp)
target_include_directories(elkx-tn PRIVATE ${TN} ${CLK_ROOT}/Machines/Acorn/Electron ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(elkx-tn PRIVATE clkcore)
target_compile_options(elkx-tn PRIVATE -w)

# The ROM directory: MOS 1.00, BASIC II and the ACP 1770 DFS, as the page carries them.
foreach(pair "os.rom;os.rom" "basic.rom;basic.rom" "dfs.rom;DFS-1770-2.20.rom")
	list(GET pair 0 from)
	list(GET pair 1 to)
	configure_file(${REPO}/web/site/roms/${from} ${CMAKE_BINARY_DIR}/roms/${to} COPYONLY)
endforeach()
