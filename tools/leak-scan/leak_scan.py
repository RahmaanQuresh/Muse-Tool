#!/usr/bin/env python3
"""Scan files for likely secrets before committing.

Stdlib only. Exit code 0 means clean, 1 means findings, 2 means bad usage.
Findings print file, line, and rule name only. Matched values are never printed.
"""
import argparse
import re
import sys
from pathlib import Path

RULES = [
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("bearer-token", re.compile(r"(?i)\bAuthorization:\s*Bearer\s+[A-Za-z0-9._-]{16,}")),
    ("assigned-secret", re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|secret)"
        r"\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']")),
]

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}
MAX_BYTES = 2_000_000


def iter_files(paths):
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            yield path
        elif path.is_dir():
            for child in sorted(path.rglob("*")):
                if any(part in SKIP_DIRS for part in child.parts):
                    continue
                if child.is_file():
                    yield child
        else:
            print(f"warning: not found: {raw}", file=sys.stderr)


def scan_file(path):
    try:
        if path.stat().st_size > MAX_BYTES:
            return []
        text = path.read_text(encoding="utf-8", errors="strict")
    except (OSError, UnicodeDecodeError):
        return []  # binary or unreadable: nothing safe to scan as text
    findings = []
    for number, line in enumerate(text.splitlines(), start=1):
        if "leak-scan: allow" in line:
            continue
        for name, pattern in RULES:
            if pattern.search(line):
                findings.append((str(path), number, name))
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="files or folders to scan")
    args = parser.parse_args(argv)
    findings = []
    for path in iter_files(args.paths):
        findings.extend(scan_file(path))
    for file, line, rule in findings:
        print(f"{file}:{line}: {rule}")
    if findings:
        print(f"{len(findings)} possible secret(s) found. Values hidden on purpose.")
        return 1
    print("Clean. No likely secrets found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
