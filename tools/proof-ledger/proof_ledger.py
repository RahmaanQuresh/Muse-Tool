"""Gate worker status reports on independently stored event receipts."""
import argparse
import hashlib
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

STATES = ("captured", "routed", "claimed", "done")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
PLACEHOLDERS = set("""
    none null nil na unknown missing pending todo tbd tba placeholder dummy
    fake example sample test xxx fixme later empty proof evidence receipt
    captured routed claimed done
""".split())


def claim(fields):
    if (len(fields) != 2 or not IDENTIFIER.fullmatch(fields[0])
            or fields[1] not in STATES):
        raise ValueError("expected ITEM and one of " + ", ".join(STATES))
    return tuple(fields)


def receipt(path):
    data = path.read_bytes()
    fields = data.decode("utf-8").strip().split()
    if len(fields) != 3 or len(data.strip().splitlines()) != 1:
        raise ValueError("expected receipt with ITEM STATE EVENT-ID")
    item, state = claim(fields[:2])
    event = fields[2]
    letters = re.sub("[^a-z]", "", event.lower())
    if (not IDENTIFIER.fullmatch(event) or not re.search("[0-9]", event)
            or not letters or letters in PLACEHOLDERS or event == item):
        raise ValueError("missing or placeholder event ID")
    return item, state, hashlib.sha256(data).hexdigest()


def record(ledger, path):
    path = path.resolve()
    item, state, digest = receipt(path)
    with closing(sqlite3.connect(str(ledger))) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS proofs (
            item TEXT NOT NULL, state TEXT NOT NULL, path TEXT NOT NULL,
            digest TEXT NOT NULL, PRIMARY KEY(item, state))""")
        db.execute("INSERT OR REPLACE INTO proofs VALUES (?, ?, ?, ?)",
                   (item, state, str(path), digest))
    print("recorded", item, state)


def problem(proofs, item, state):
    if not proofs:
        return "no ledger entry"
    best = -1
    errors = []
    for recorded, path, digest in proofs:
        try:
            if not isinstance(path, str) or not path:
                raise ValueError("empty receipt path")
            if receipt(Path(path)) != (item, recorded, digest):
                raise ValueError("receipt or ledger changed")
            best = max(best, STATES.index(recorded))
        except (ValueError, OSError) as exc:
            errors.append(f"{recorded}: {exc}")
    if best >= STATES.index(state):
        return None
    if best >= 0:
        errors.insert(0, "only proves " + STATES[best])
    return "; ".join(errors)


def check(ledger, report):
    lines = report.read_text(encoding="utf-8").splitlines()
    if not any(line.strip() for line in lines):
        raise ValueError("empty claims file")
    entries = {}
    if ledger.exists():
        with closing(sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro",
                                     uri=True)) as db:
            for item, state, path, digest in db.execute(
                    "SELECT item, state, path, digest FROM proofs"):
                entries.setdefault(item, []).append((state, path, digest))
    failed = False
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            item, state = claim(line.split())
            reason = problem(entries.get(item), item, state)
        except ValueError as exc:
            reason = str(exc)
        if reason:
            print(f"{report}:{number}: {line.strip()} — {reason}", file=sys.stderr)
            failed = True
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("action", choices=("record", "check"))
    parser.add_argument("file", type=Path, help="receipt for record, claims for check")
    args = parser.parse_args()
    try:
        if args.action == "check":
            return check(args.ledger, args.file)
        record(args.ledger, args.file)
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"proof-ledger: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
