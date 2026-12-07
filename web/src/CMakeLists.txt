# The Electron as WebAssembly (port/web/build.sh runs this with emcmake).  Clock Signal's core from CLK_ROOT (a copy of
# the elk-headless fork with src/clk-patch applied), without its front ends, its OpenGL output and the other machines;
# the Electron itself is compiled into elkweb.cpp (CLK_HEADLESS, to reach its state), as elkgame's emu/ does.
cmake_minimum_required(VERSION 3.19 FATAL_ERROR)
project(elkweb LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
	set(CMAKE_BUILD_TYPE Release)
endif()
if(NOT CLK_ROOT)
	message(FATAL_ERROR "CLK_ROOT not set")
endif()
include(${CLK_ROOT}/cmake/CLK_SOURCES.cmake)
set(CORE_SOURCES)
foreach(src ${CLK_SOURCES})
	if(src MATCHES "^OSBindings/" OR src MATCHES "^Outputs/OpenGL/")
		continue()
	endif()
	if(src MATCHES "^Machines/" AND NOT (src MATCHES "^Machines/Acorn/Electron/" OR src MATCHES "^Machines/Acorn/Floppy/"
			OR src MATCHES "^Machines/Utility/" OR src MATCHES "^Machines/[A-Za-z]*\\.cpp$"))
		continue()
	endif()
	if(src STREQUAL "Machines/Acorn/Electron/Electron.cpp" OR src STREQUAL "Machines/Utility/MachineForTarget.cpp"
			OR src MATCHES "^Analyser/")
		continue()
	endif()
	list(APPEND CORE_SOURCES ${CLK_ROOT}/${src})
endforeach()
add_library(clkcore STATIC ${CORE_SOURCES})
target_include_directories(clkcore PUBLIC ${CLK_ROOT})
target_compile_definitions(clkcore PUBLIC CLK_HEADLESS NDEBUG)
target_compile_options(clkcore PRIVATE -w -O3 -sUSE_ZLIB=1 -include iterator)
add_executable(elkweb elkweb.cpp)
target_link_libraries(elkweb PRIVATE clkcore)
target_compile_options(elkweb PRIVATE -Wno-everything -O3 -sUSE_ZLIB=1)
target_link_options(elkweb PRIVATE -O3 -sUSE_ZLIB=1 -sMODULARIZE=1 -sEXPORT_ES6=1 -sEXPORT_NAME=ElkModule
	-sENVIRONMENT=web,node -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=33554432 -sFILESYSTEM=1
	-sEXPORTED_RUNTIME_METHODS=FS,HEAPU8,HEAP16,HEAP32,HEAPU32,stringToNewUTF8 -sEXPORTED_FUNCTIONS=_malloc,_free
	-sDISABLE_EXCEPTION_CATCHING=0 -sSTACK_SIZE=1048576)
set_target_properties(elkweb PROPERTIES SUFFIX ".mjs")
