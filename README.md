# Projects for _Estructura de Sistemas Operativos_

[![es](https://img.shields.io/badge/lang-es-red.svg)](/README-ES.md)

This repository holds the solution to the projects laid out at [this repository](https://github.com/bsahelices/laboratorio-eso), consisting of several common tools (cat, grep, zip, unzip) and a custom shell. It was developed as homework for the course _Estructura de Sistemas Operativos_ (OS Structure) of Computer Science at University of Valladolid.

The C sources are in `src/`. On Linux, use CMake 3.21 or newer, a C17 compiler and Python 3.8 or newer for tests.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build --parallel
ctest --test-dir build --output-on-failure --timeout 30
```

Run `UVacat`, `UVagrep`, `UVazip`, `UVaunzip` and `UVash` from `build/`.

## File formats and matching

`UVagrep` searches each line for a case-sensitive literal substring, including
after embedded NUL bytes. It uses GNU `memmem` on Linux. With no file arguments
it reads standard input.

`UVazip` encodes the concatenated inputs using run-length encoding (RLE).
Each record contains a positive native C `int` (typically 4 bytes, in host
byte order) followed by one byte to repeat. Runs longer than `INT_MAX` span
multiple records. Empty input produces no records. `UVaunzip` expects complete
records in each file. The two hosts must agree on integer representation,
width and byte order. These streams are not standard ZIP archives.
