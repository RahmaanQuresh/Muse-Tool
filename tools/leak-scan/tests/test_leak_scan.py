import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from leak_scan import main, scan_file  # noqa: E402

# Fixture values are assembled at runtime so this test file itself
# stays clean when the scanner runs over the whole repo.
FAKE = "abcd1234" + "efgh5678"


class ScanFileTests(unittest.TestCase):
    def write(self, name, text):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / name
        path.write_text(text, encoding="utf-8")
        return path

    def rules(self, path):
        return [rule for _, _, rule in scan_file(path)]

    def test_clean_file(self):
        path = self.write("ok.py", "x = 1\nprint(x)\n")
        self.assertEqual(scan_file(path), [])

    def test_finds_assigned_secret(self):
        path = self.write("bad.py", 'api_key = "' + FAKE + '"\n')
        self.assertEqual(self.rules(path), ["assigned-secret"])

    def test_allow_comment_opts_out(self):
        path = self.write(
            "ex.py", 'api_key = "' + FAKE + '"  # leak-scan: allow\n'
        )
        self.assertEqual(scan_file(path), [])

    def test_finds_github_token(self):
        path = self.write("t.txt", "token ghp_" + FAKE + FAKE + "\n")
        self.assertIn("github-token", self.rules(path))

    def test_finds_private_key_block(self):
        header = "-----BEGIN " + "PRIVATE KEY-----"
        path = self.write("k.pem", header + "\nnot-a-real-key\n")
        self.assertEqual(self.rules(path), ["private-key-block"])

    def test_binary_file_skipped(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "blob.bin"
        path.write_bytes(b"\x00\xff\xfe" * 100)
        self.assertEqual(scan_file(path), [])

    def test_main_exit_codes(self):
        clean = self.write("ok.py", "x = 1\n")
        dirty = self.write("bad.py", 'password = "' + FAKE + '"\n')
        self.assertEqual(main([str(clean)]), 0)
        self.assertEqual(main([str(dirty)]), 1)


if __name__ == "__main__":
    unittest.main()
