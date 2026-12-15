#!/usr/bin/env python3
"""Check relative links and heading anchors in a tree of Markdown files.

Scans every ``*.md`` file under a root directory, extracts inline links
(``[text](target)``) and images (``![alt](target)``), and reports:

- relative targets that do not exist on disk, and
- ``#anchor`` fragments that do not match any heading in the target file
  (using GitHub-style anchor slugification).

External URLs (``http://``, ``https://``, ``mailto:`` and friends) are
skipped: this tool is offline and only checks what is on disk.

Usage:
    python3 md_link_check.py [ROOT] [--quiet]

Exit code 0 means every checked link resolved; 1 means problems were found.
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$", re.MULTILINE)
FENCE_RE = re.compile(r"^(```|~~~).*?^\1\s*$", re.MULTILINE | re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")


def slugify(heading: str) -> str:
    """GitHub-style anchor slug for a heading's text."""
    text = heading.strip().lower()
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their text
    text = re.sub(r"[`*_~]", "", text)
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors_in(text: str) -> set[str]:
    """All heading anchors in a Markdown document, with -1, -2 for repeats."""
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    for match in HEADING_RE.finditer(FENCE_RE.sub("", text)):
        slug = slugify(match.group(1))
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    return anchors


def links_in(text: str) -> list[tuple[int, str]]:
    """(line_number, target) for each inline link outside code spans."""
    results: list[tuple[int, str]] = []
    cleaned = FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    for lineno, line in enumerate(cleaned.splitlines(), start=1):
        for match in LINK_RE.finditer(INLINE_CODE_RE.sub("", line)):
            results.append((lineno, match.group(1).strip("<>")))
    return results


def is_external(target: str) -> bool:
    return bool(urlsplit(target).scheme) or target.startswith("//")


def check_tree(root: Path) -> list[str]:
    """Return a list of human-readable problems found under root."""
    problems: list[str] = []
    anchor_cache: dict[Path, set[str]] = {}

    def anchors_for(path: Path) -> set[str]:
        if path not in anchor_cache:
            anchor_cache[path] = anchors_in(path.read_text(encoding="utf-8", errors="replace"))
        return anchor_cache[path]

    for md_file in sorted(root.rglob("*.md")):
        text = md_file.read_text(encoding="utf-8", errors="replace")
        for lineno, target in links_in(text):
            if is_external(target):
                continue
            split = urlsplit(target)
            rel_path = unquote(split.path)
            fragment = unquote(split.fragment)
            dest = md_file if not rel_path else (md_file.parent / rel_path)
            where = f"{md_file.relative_to(root)}:{lineno}"
            if rel_path and not dest.exists():
                problems.append(f"{where}: broken link -> {target}")
                continue
            if fragment and dest.is_file() and dest.suffix.lower() == ".md":
                if fragment.lower() not in anchors_for(dest.resolve()):
                    problems.append(f"{where}: missing anchor -> {target}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", default=".", help="directory to scan (default: .)")
    parser.add_argument("--quiet", action="store_true", help="only print problems")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 2

    problems = check_tree(root)
    for problem in problems:
        print(problem)
    if not args.quiet:
        count = len(list(root.rglob("*.md")))
        status = f"{len(problems)} problem(s)" if problems else "all links OK"
        print(f"checked {count} markdown file(s) under {root}: {status}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
