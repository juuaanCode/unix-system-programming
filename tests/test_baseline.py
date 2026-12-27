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
        build = tempfile.TemporaryDirectory()
        cls.addClassCleanup(build.cleanup)
        cls.bin = Path(build.name)
        for name in ("UVacat", "UVagrep", "UVazip", "UVaunzip", "UVash"):
            folder = ROOT / "Practica2" if name == "UVash" else ROOT / "Practica1" / name
            subprocess.run(
                [os.getenv("CC", "cc"), "-std=gnu17", folder / f"{name}.c",
                 "-o", cls.bin / name],
                check=True, timeout=30,
            )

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
            env={"PATH": os.defpath, "LC_ALL": "C"},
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
            self.assertEqual(out, stdout)

    def batch(self, commands, **expected):
        self.write("batch", commands)
        self.check("UVash", "batch", **expected)

    def test_no_arguments(self):
        self.check("UVacat")
        self.check("UVagrep", stdout=b"UVagrep: searchterm [file ...]\n", status=1)
        for name in ("UVazip", "UVaunzip"):
            self.check(name, stdout=name.encode() + b": file1 [file2 ...]\n", status=1)

    def test_missing_files(self):
        # Match the original diagnostics byte for byte, including missing newline.
        for args, message in [
            (("UVacat",), b"UVacat: no puedo abrir fichero\n"),
            (("UVagrep", "x"), b"UVagrep: cannot open file\n"),
            (("UVazip",), b"UVazip: cannot open file\n"),
            (("UVaunzip",), b"UVaunzip: cannot open file"),
        ]:
            with self.subTest(args=args):
                self.check(*args, "missing", stdout=message, status=1)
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

    def test_batch_errors(self):
        self.batch(b"echo bad >\necho bad > a b\necho bad > a > b\n"
                   b"&echo bad\necho done\n", stdout=b"done\n", stderr=ERROR * 4)
        self.assertEqual(set(self.cwd.iterdir()), {self.cwd / "batch"})


if __name__ == "__main__":
    unittest.main()
