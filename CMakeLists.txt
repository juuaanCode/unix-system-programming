cmake_minimum_required(VERSION 3.21)
project(unix_system_programming LANGUAGES C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

function(add_tool name source)
    add_executable(${name} src/${source}.c)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(${name} PRIVATE -Wall -Wextra -Wpedantic)
    endif()
endfunction()

add_tool(UVacat cat)
add_tool(UVagrep grep)
add_tool(UVazip zip)
add_tool(UVaunzip unzip)
add_tool(UVash shell)

target_compile_definitions(UVagrep PRIVATE _POSIX_C_SOURCE=200809L)
# glibc exposes strsep through _DEFAULT_SOURCE.
target_compile_definitions(UVash PRIVATE _POSIX_C_SOURCE=200809L _DEFAULT_SOURCE)

include(CTest)
if(BUILD_TESTING)
    find_package(Python3 3.8 REQUIRED COMPONENTS Interpreter)
    add_test(NAME baseline
        COMMAND Python3::Interpreter -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_baseline.py -v)
    set_tests_properties(baseline PROPERTIES
        ENVIRONMENT "UVA_BIN_DIR=$<TARGET_FILE_DIR:UVash>"
        TIMEOUT 30)
endif()
