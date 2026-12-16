import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "claim_gate.py"


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "ledger.db"
        self.file = self.db.with_suffix(".json")
        self.offer = dict(product="Compute", offer="trial", region="us",
                          source="https://example.org/start",
                          terms={"credits": "50", "days": "30"})
        self.save()
        self.call("init")

    def save(self):
        self.file.write_text(json.dumps(self.offer))

    def invoke(self, *args):
        return subprocess.run([sys.executable, SCRIPT, self.db, *args],
                              capture_output=True, text=True)

    def call(self, *args, code=0):
        result = self.invoke(*args)
        self.assertEqual(result.returncode, code, result)
        return json.loads(result.stderr if code == 2 else result.stdout)

    def reserve(self, *args, code=0):
        return self.call("reserve", self.file, *args, code=code)

    def claim(self):
        ticket = self.reserve()["ticket"]
        self.call("resolve", ticket, "claimed", "credit-event-42")
        return ticket

    def test_alias_url_and_normalization(self):
        self.claim()
        self.offer.update(product=" compute ", region="US", source="https://example.com/deal",
                          terms={"days": "30", "credits": "50 "})
        self.save()
        result = self.reserve(code=1)
        self.assertEqual(result["status"], "duplicate")
        self.assertEqual(result["receipt"], "credit-event-42")

    def test_changed_terms_and_historical_duplicate(self):
        self.claim()
        self.offer["terms"] = {"credits": "100"}
        self.save()
        report = self.reserve(code=1)
        self.assertEqual(report["changes"], {"days": ["30", None], "credits": ["50", "100"]})
        self.offer["terms"]["credits"] = "200"
        self.save()
        review = self.reserve("--review", report["review"], code=1)["review"]
        ticket = self.reserve("--review", review)["ticket"]
        self.call("resolve", ticket, "claimed", "event-2")
        self.offer["terms"] = {"days": "30", "credits": "50"}
        self.save()
        self.assertEqual(self.reserve(code=1)["status"], "duplicate")

    def test_separate_scopes(self):
        self.reserve()
        for field in ("product", "offer", "region"):
            old = self.offer[field]
            self.offer[field] = "other"
            self.save()
            self.reserve()
            self.offer[field] = old

    def test_crash_blocks_even_changed_terms(self):
        ticket = self.reserve()["ticket"]
        self.offer["terms"]["days"] = "10"
        self.save()
        self.assertEqual(self.reserve(code=1)["ticket"], ticket)
        self.call("resolve", ticket, "claimed", " ", code=2)
        self.assertEqual(self.reserve(code=1)["status"], "pending")

    def test_explicit_retry_and_no_replay(self):
        ticket = self.reserve()["ticket"]
        self.call("resolve", ticket, "unclaimed", "balance-check-1")
        self.call("resolve", ticket, "claimed", "late", code=2)
        self.assertEqual(self.reserve(code=1)["status"], "retry-required")
        second = self.reserve("--retry", ticket)["ticket"]
        self.call("resolve", second, "unclaimed", "balance-check-2")
        self.reserve("--retry", ticket, code=1)

    def test_concurrent_processes(self):
        with ThreadPoolExecutor(6) as pool:
            results = list(pool.map(lambda _: self.invoke("reserve", self.file), range(6)))
        self.assertEqual(sorted(r.returncode for r in results), [0, 1, 1, 1, 1, 1])
        self.assertEqual(len({json.loads(r.stdout)["ticket"] for r in results}), 1)

    def test_missing_ledger_does_not_create_one(self):
        self.db = self.db.with_name("typo.db")
        self.reserve(code=2)
        self.assertFalse(self.db.exists())

    def test_bad_input(self):
        for raw in ['{}', '{"a":1,"a":2}', json.dumps(dict(self.offer, terms={})),
                    json.dumps(dict(self.offer, region=" "))]:
            self.file.write_text(raw)
            self.reserve(code=2)
        self.save()
        self.reserve()
