# UNIX tools and UVash

These four file utilities and a small shell implement the
[course assignments](https://github.com/bsahelices/laboratorio-eso) for
*Estructura de Sistemas Operativos* (Operating System Structure) in the
Computer Science program at the University of Valladolid.

## Build and test

On Linux with glibc, use CMake 3.21 or newer, a C17 compiler (GCC or Clang)
and Python 3.8 or newer for the tests. Run these commands from the repository root.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build --parallel
ctest --test-dir build --output-on-failure --timeout 30
```

## Usage

Run the programs from `build/`. Brackets mark optional arguments.
The file utilities write data to standard output and diagnostics to standard error.

| Command | Behavior |
| --- | --- |
| `UVacat [file ...]` | Copy files in order, byte for byte. With no files, write nothing. |
| `UVagrep term [file ...]` | Print lines containing a case-sensitive literal substring. Read standard input when no files are given. |
| `UVazip file [file ...]` | Encode the combined input as a single run-length encoded stream. |
| `UVaunzip file [file ...]` | Decode each stream in order. Each file must contain complete records. |
| `UVash [batch-file]` | Read commands from a file, or display the `UVash>` prompt and read standard input. |

`UVagrep` uses GNU `memmem` to search even after embedded NUL bytes.
It treats regular expression characters literally and returns success even
when no lines match.

## Round trip

Run these examples in Bash from the repository root. The two runs of
`A` join across the file boundary. A successful `cmp` prints nothing and
returns zero.

```bash
printf 'item.1\nAAA' > build/first
printf 'AA\000\377\n' > build/second
./build/UVagrep 'item.' build/first
./build/UVacat build/first build/second > build/original
./build/UVazip build/first build/second > build/data.rle
./build/UVaunzip build/data.rle > build/restored
cmp build/original build/restored
```

The stream uses run-length encoding (RLE), with no filenames, file boundaries
or ZIP archive headers. Each record stores a positive native C `int` count
(typically four bytes in host byte order) followed by the single byte to
repeat. Encoder and decoder must agree on integer width, representation and
byte order. Empty input emits no records. Runs longer than `INT_MAX` span
multiple records. The decoder rejects incomplete records and nonpositive counts.

## UVash

Try a batch file that runs two commands in parallel, then reads their output.

```bash
printf '%s\n' 'cd build' 'echo one > left & echo two > right' './UVacat left right' 'exit' > build/demo.batch
./build/UVash build/demo.batch
```

The output is `one` followed by `two` on separate lines. Each nonblank line
has this grammar (braces mean repetition).

```text
line    = command { "&" command }
command = word { word } [ ">" word ]
```

- Spaces and tabs separate words. The operators `&` and `>` work without
  surrounding spaces. A command accepts up to 255 arguments after its name.
- External commands run by path or through `PATH`. The shell waits for all
  children on a line before reading the next line. A trailing `&` is invalid.
- The built-ins run in the shell in line order. `cd directory` changes the
  working directory for subsequent commands. `exit` takes no arguments,
  skips the rest of the line and waits for children already launched.
- `>` creates or truncates one file and directs both standard output and
  standard error of an external command there. Built-ins create or truncate
  the file but report errors on the shell's standard error.
- The shell checks the whole line before opening output files. Invalid
  syntax produces `An error has occurred` and skips the line.

UVash has no quoting, escaping, variable expansion, wildcard expansion,
pipelines, input redirection, append redirection or background jobs.
