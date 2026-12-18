import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "drop_gate.py"
DROP = """[Python](https://www.python.org/)
Use: Run scripts
Card: none
Deadline: none
Region: worldwide
Eligibility: anyone
Risk: unknown"""


class DropGateTests(unittest.TestCase):
    def run_gate(self, text, path="-"):
        return subprocess.run([sys.executable, str(SCRIPT), path], input=text,
                              capture_output=True, text=True)

    def blocked(self, text, *messages):
        result = self.run_gate(text)
        self.assertEqual(result.returncode, 1, result.stderr)
        for message in messages:
            self.assertIn(message, result.stderr)

    def test_multi_block_file_and_stdin(self):
        second = DROP.replace("Python", "SQLite").replace("python.org", "sqlite.org")
        text = DROP + "\n \n\n" + second
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "drops.txt"
            path.write_text(text, encoding="utf-8")
            for result in (self.run_gate(text), self.run_gate("", path)):
                self.assertEqual(result.returncode, 0, result.stderr)
            path.write_bytes(b"")
            self.assertEqual(self.run_gate("", path).returncode, 1)

    def test_empty(self):
        self.blocked("  \n", "empty input")

    def test_heading(self):
        for heading in ("Tool", "https://www.python.org/", "[Python](http://python.org)"):
            self.blocked(heading + "\n" + DROP.split("\n", 1)[1], "[Name]")
        for host in ("example.com", "sub.example.org", "site.invalid", "bad..org"):
            self.blocked(DROP.replace("www.python.org", host), "host")

    def test_generic_names(self):
        for name in "tool freebie link here click offer deal resource broad".split():
            self.blocked(DROP.replace("Python", name.upper() + "!"), "product name")
        self.blocked(DROP.replace("Python", ""), "product name")

    def test_required_fields(self):
        lines = DROP.splitlines()
        for line in lines[1:]:
            key = line.split(":")[0] + ":"
            with self.subTest(key=key):
                self.blocked(DROP.replace("\n" + line, ""), key)
                self.blocked(DROP.replace(line, key), key)
                self.blocked(DROP.replace(line, key + " ToDo"), key)

    def test_all_errors_and_duplicate(self):
        first = DROP.replace("Card: none", "Card: TODO")
        second = DROP.replace("Python", "Another").replace("Risk: unknown", "Risk:")
        self.blocked(first + "\n\n" + second, "block 1:", "Card:", "block 2:",
                     "duplicate URL from block 1", "Risk:")
