"""Serialize offer claims across workers sharing a local SQLite ledger."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
import uuid
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

SCHEMA = """
CREATE TABLE attempts (
    seq INTEGER PRIMARY KEY,
    ticket TEXT UNIQUE NOT NULL,
    product TEXT NOT NULL,
    offer TEXT NOT NULL,
    region TEXT NOT NULL,
    terms TEXT NOT NULL,
    source TEXT NOT NULL,
    started TEXT DEFAULT CURRENT_TIMESTAMP,
    outcome TEXT CHECK(outcome IN ('claimed', 'unclaimed')),
    receipt TEXT,
    finished TEXT
);
CREATE UNIQUE INDEX one_active ON attempts(product, offer, region)
    WHERE outcome IS NULL;
CREATE INDEX history ON attempts(product, offer, region, seq);
"""


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def slug(value):
    if isinstance(value, str):
        value = value.strip().lower()
        if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
            return value
    raise ValueError("expected a nonempty ASCII slug")


def read_offer(path):
    data = json.loads(Path(path).read_text(encoding="utf8"),
                      object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or set(data) != {
            "product", "offer", "region", "terms", "source"}:
        raise ValueError("expected product, offer, region, terms and source")
    key = tuple(slug(data[field]) for field in ("product", "offer", "region"))
    terms = data["terms"]
    if not isinstance(terms, dict) or not terms:
        raise ValueError("terms must be a nonempty object")
    for name, value in terms.items():
        if slug(name) != name or not isinstance(value, str) or not value.strip():
            raise ValueError("use lowercase term slugs and nonempty string values")
        terms[name] = value.strip()
    source = data["source"]
    if not isinstance(source, str) or re.search(r"\s", source):
        raise ValueError("invalid source")
    url = urlsplit(source)
    if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
        raise ValueError("expected HTTP(S) source without credentials")
    return key, json.dumps(terms, sort_keys=True), source


def reserve(db, args):
    key, terms, source = read_offer(args.file)
    rows = db.execute("""
        SELECT ticket, terms, outcome, receipt, started, source FROM attempts
        WHERE product=? AND offer=? AND region=? ORDER BY seq DESC
    """, key).fetchall()
    latest = rows[0] if rows else None
    if latest and latest["outcome"] is None:
        return 1, dict(latest, status="pending")

    same = next((row for row in rows if row["terms"] == terms), None)
    if same and same["outcome"] == "claimed":
        return 1, dict(same, status="duplicate")
    if same:
        if args.retry != same["ticket"]:
            return 1, dict(same, status="retry-required")
    elif args.retry:
        raise ValueError("retry must reference an unclaimed matching offer")

    if latest and latest["terms"] != terms:
        before, after = json.loads(latest["terms"]), json.loads(terms)
        changes = {k: [before.get(k), after.get(k)] for k in sorted(before.keys() | after.keys())
                   if before.get(k) != after.get(k)}
        review = hashlib.sha256((latest["ticket"] + terms).encode()).hexdigest()
        if args.review != review:
            return 1, dict(latest, status="review-required", changes=changes, review=review)
    elif args.review:
        raise ValueError("stale or unnecessary review")

    ticket = uuid.uuid4().hex
    db.execute("""
        INSERT INTO attempts(ticket, product, offer, region, terms, source)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (ticket, *key, terms, source))
    return 0, {"status": "reserved", "ticket": ticket, "source": source}


def run(args):
    uri = Path(args.ledger).resolve().as_uri()
    mode = "rwc" if args.command == "init" else "rw"
    with closing(sqlite3.connect(uri + "?mode=" + mode, uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        if args.command == "init":
            db.executescript("BEGIN IMMEDIATE;" + SCHEMA)
            return 0, {"status": "initialized"}
        db.execute("BEGIN IMMEDIATE")
        if args.command == "reserve":
            return reserve(db, args)
        receipt = args.receipt.strip()
        if not receipt:
            raise ValueError("provide an outcome receipt")
        changed = db.execute("""
            UPDATE attempts SET outcome=?, receipt=?, finished=CURRENT_TIMESTAMP
            WHERE ticket=? AND outcome IS NULL
        """, (args.outcome, receipt, args.ticket))
        if not changed.rowcount:
            raise ValueError("unknown or already resolved ticket")
        return 0, {"status": args.outcome, "ticket": args.ticket}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    request = commands.add_parser("reserve")
    request.add_argument("file")
    request.add_argument("--review", metavar="REVIEW_HASH")
    request.add_argument("--retry", metavar="UNCLAIMED_TICKET")
    resolve = commands.add_parser("resolve")
    resolve.add_argument("ticket")
    resolve.add_argument("outcome", choices=["claimed", "unclaimed"])
    resolve.add_argument("receipt")
    try:
        code, report = run(parser.parse_args())
    except (OSError, ValueError, sqlite3.Error, RecursionError) as error:
        print(json.dumps({"status": "error", "reason": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(report))
    return code


if __name__ == "__main__":
    sys.exit(main())
