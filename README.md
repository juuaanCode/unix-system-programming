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
