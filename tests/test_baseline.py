"""Run on Linux with python3 -m unittest discover -s tests -v."""

import os
from pathlib import Path
import signal
import struct
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ERROR = b"An error has occurred\n"


def record(count, byte):
    # The assignment stores a native C int followed by one byte.
    return struct.pack("@ic", count, byte)


class Baseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if "UVA_BIN_DIR" in os.environ:
            cls.bin = Path(os.environ["UVA_BIN_DIR"]).resolve()
            return

        build = tempfile.TemporaryDirectory()
        cls.addClassCleanup(build.cleanup)
        cls.bin = Path(build.name)
        subprocess.run(
            ["cmake", "-S", ROOT, "-B", cls.bin, "-DBUILD_TESTING=OFF"],
            check=True, timeout=30,
        )
        subprocess.run(["cmake", "--build", cls.bin], check=True, timeout=30)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.cwd = Path(work.name)

    def write(self, name, data):
        (self.cwd / name).write_bytes(data)

    def check(self, name, *args, stdin=b"", stdout=b"", stderr=b"", status=0):
        with subprocess.Popen(
            [self.bin / name, *args], cwd=self.cwd, start_new_session=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={"PATH": os.defpath, "LC_ALL": "C",
                 "ASAN_OPTIONS": "detect_leaks=1", "UBSAN_OPTIONS": "halt_on_error=1"},
        ) as process:
            try:
                out, err = process.communicate(stdin, timeout=5)
            except subprocess.TimeoutExpired:
                # A blocked batch command can outlive the shell.
                os.killpg(process.pid, signal.SIGKILL)
                process.communicate()
                raise
            self.assertEqual(process.returncode, status, err)
            self.assertEqual(err, stderr)
            if stdout is not None:
                self.assertEqual(out, stdout)
            return out

    def batch(self, commands, **expected):
        self.write("batch", commands)
        self.check("UVash", "batch", **expected)

    def test_no_arguments(self):
        self.check("UVacat")
        self.check("UVagrep", stderr=b"UVagrep: searchterm [file ...]\n", status=1)
        for name in ("UVazip", "UVaunzip"):
            self.check(name, stderr=name.encode() + b": file1 [file2 ...]\n", status=1)

    def test_missing_files(self):
        for args in [("UVacat",), ("UVagrep", "x"), ("UVazip",), ("UVaunzip",)]:
            with self.subTest(args=args):
                message = args[0].encode() + b": cannot open file\n"
                self.check(*args, "missing", stderr=message, status=1)
        self.check("UVash", "missing", stderr=ERROR, status=1)

    def test_cat_files(self):
        data = b"x" * 8192 + b"\n"
        self.write("first", data)
        self.write("empty", b"")
        self.write("last", b"end\xff")
        self.check("UVacat", "first", "empty", "last", stdout=data + b"end\xff")

    def test_grep_literal(self):
        line = b"x" * 8192 + b"a.b\n"
        data = b"axb\n" + line + b"A.B\n"
        self.check("UVagrep", "a.b", stdin=data, stdout=line)
        self.check("UVagrep", "absent", stdin=data)
        self.write("first", data)
        self.write("empty", b"")
        self.write("last", b"a.b")
        self.check("UVagrep", "a.b", "first", "empty", "last", stdout=line + b"a.b")

    def test_zip_across_files(self):
        self.write("one", b"aa")
        self.write("empty", b"")
        self.write("two", b"a\0\0b")
        encoded = record(3, b"a") + record(2, b"\0") + record(1, b"b")
        self.check("UVazip", "one", "empty", "two", stdout=encoded)

    def test_unzip_binary_files(self):
        self.write("one", record(2, b"\xff"))
        self.write("empty", b"")
        self.write("two", record(1, b"\0") + record(3, b"x"))
        self.check("UVaunzip", "one", "empty", "two", stdout=b"\xff\xff\0xxx")

    def test_binary_round_trips(self):
        for parts in [(b"",), (bytes(range(256)),), (b"x" * 20000,),
                      (b"a\xff", b"", b"\xff\0b")]:
            with self.subTest(lengths=list(map(len, parts))):
                names = [str(i) for i in range(len(parts))]
                for name, part in zip(names, parts):
                    self.write(name, part)
                data = b"".join(parts)
                self.check("UVacat", *names, stdout=data)
                encoded = self.check("UVazip", *names, stdout=None)
                if not data:
                    self.assertEqual(encoded, b"")
                self.write("encoded", encoded)
                self.check("UVaunzip", "encoded", stdout=data)

    def test_grep_binary_and_many_inputs(self):
        line = b"\0a.b\xff\n"
        self.write("data", line)
        self.check("UVagrep", "a.b", *(["data"] * 1100), stdout=line * 1100)

    def test_invalid_records(self):
        valid = record(1, b"x")
        for tail in [valid[:i] for i in range(1, len(valid))] + [
                record(0, b"a"), record(-1, b"a")]:
            with self.subTest(tail=tail):
                self.write("bad", valid + tail)
                self.check("UVaunzip", "bad", stdout=b"x", status=1,
                           stderr=b"UVaunzip: invalid RLE record\n")

    def test_stream_errors(self):
        self.write("input", record(1, b"x"))
        for args in [("UVacat",), ("UVagrep", "x"), ("UVazip",), ("UVaunzip",)]:
            with self.subTest(args=args):
                name = args[0].encode()
                self.check(*args, ".", status=1, stderr=name + b": read error\n")
                with open("/dev/full", "wb") as full:
                    result = subprocess.run(
                        [self.bin / args[0], *args[1:], "input"], cwd=self.cwd,
                        stdout=full, stderr=subprocess.PIPE, timeout=5)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, name + b": write error\n")

    def test_batch_cd_and_exit(self):
        (self.cwd / "sub").mkdir()
        self.write("sub/file", b"inside\n")
        self.batch(b"\n \t \n cd\tsub  \n cat   file\nexit\necho skipped\n",
                   stdout=b"inside\n")

    def test_parallel_batch(self):
        # Neither command can finish until the other opens the FIFO.
        os.mkfifo(self.cwd / "pipe")
        self.write("payload", b"parallel\n")
        self.batch(b"cat pipe & cp payload pipe\necho done\n",
                   stdout=b"parallel\ndone\n")

    def test_redirection(self):
        self.write("out", b"old contents")
        self.batch(b"echo new>out\necho done\n./missing > err\n", stdout=b"done\n")
        self.assertEqual((self.cwd / "out").read_bytes(), b"new\n")
        self.assertEqual((self.cwd / "err").read_bytes(), ERROR)

    def test_missing_command(self):
        self.batch(b"./missing\n", stderr=ERROR)

    def test_argument_limit(self):
        full = b"echo" + b" x" * 255
        self.batch(full + b"\n" + full + b" extra\necho done\n",
                   stdout=b"x " * 254 + b"x\ndone\n", stderr=ERROR)

    def test_validate_before_redirection(self):
        self.write("keep", b"original")
        self.batch(b"echo bad > keep & exit extra\necho bad > new &  \n"
                   b"echo bad > keep & echo > a > b\n > new\necho done\n",
                   stdout=b"done\n", stderr=ERROR * 4)
        self.assertEqual((self.cwd / "keep").read_bytes(), b"original")
        self.assertFalse((self.cwd / "new").exists())

    def test_builtin_recovery(self):
        (self.cwd / "sub").mkdir()
        self.batch(b"cd sub extra\ncd\ncd missing\nexit extra\npwd\n",
                   stdout=os.fsencode(self.cwd.resolve()) + b"\n", stderr=ERROR * 4)

    def test_repeated_commands_and_failures(self):
        self.batch(b"echo bad > .\n./missing\necho ok\n" * 32,
                   stdout=b"ok\n" * 32, stderr=ERROR * 64)

    def test_parallel_redirect(self):
        os.mkfifo(self.cwd / "pipe")
        self.batch(b"echo data > pipe & cat pipe\necho done\n",
                   stdout=b"data\ndone\n")

    def test_batch_errors(self):
        self.batch(b"echo bad >\necho bad > a b\necho bad > a > b\n"
                   b"&echo bad\necho done\n", stdout=b"done\n", stderr=ERROR * 4)
        self.assertEqual(set(self.cwd.iterdir()), {self.cwd / "batch"})


if __name__ == "__main__":
    unittest.main()
