import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "proof_ledger.py"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.db = self.root / "ledger.db"

    def run_file(self, action, content, code, name="receipt"):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        result = subprocess.run([sys.executable, str(TOOL), str(self.db),
                                 action, str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result)
        return result.stderr

    def check(self, content, code=1):
        return self.run_file("check", content, code, "claims")

    def test_every_failure_reported(self):
        self.run_file("record", "box-1 routed evt-42", 0)
        self.run_file("record", "box-2 done evt-43", 0, "second")
        (self.root / "second").write_text("box-2 done TBD")
        lines = ["box-1 claimed", "box-2 done", "box-3 captured", "box-4 typo"]
        errors = self.check("\n".join(lines))
        for line in lines:
            self.assertIn(line, errors)
        for reason in ("only proves routed", "placeholder", "no ledger entry"):
            self.assertIn(reason, errors)

    def test_no_ledger(self):
        self.assertIn("box-1 done", self.check("box-1 done"))
        self.assertFalse(self.db.exists())

    def test_reject_bad_receipts(self):
        for event in ("", "  ", "-", "...", "N/A", "None", "tBd", "TODO-1",
                      "placeholder", "done", "box-1", "evt-42 extra"):
            with self.subTest(event=event):
                self.run_file("record", "box-1 done " + event, 2)
        self.assertFalse(self.db.exists())

    def test_pass_and_no_downgrade(self):
        self.run_file("record", "box-1 done evt-42", 0)
        self.run_file("record", "box-1 captured evt-31", 0, "older")
        self.assertEqual(self.check("box-1 done\nbox-1 routed\n", 0), "")

    def test_changed_empty_and_deleted_receipt(self):
        self.run_file("record", "box-1 done evt-42", 0)
        path = self.root / "receipt"
        for value in ("box-1 done evt-99", ""):
            path.write_text(value)
            self.assertIn("box-1 done", self.check("box-1 done"))
        path.unlink()
        self.assertIn("box-1 done", self.check("box-1 done"))

    def test_ledger_only_upgrade(self):
        self.run_file("record", "box-1 captured evt-42", 0)
        with sqlite3.connect(str(self.db)) as db:
            db.execute("UPDATE proofs SET state='done'")
        self.assertIn("changed", self.check("box-1 done"))

    def test_empty_and_malformed_reports(self):
        self.check("  \n", 2)
        self.check("box-1 done evt-42")
