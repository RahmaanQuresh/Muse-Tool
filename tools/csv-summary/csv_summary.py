#!/usr/bin/env python3
"""Summarize a CSV file column by column, standard library only.

For each column reports how many values are present, how many are missing,
how many are distinct, and - when every present value parses as a number -
the minimum, maximum, and mean. Handy for a first look at an unfamiliar
export before opening a spreadsheet or writing analysis code.

Usage:
    python3 csv_summary.py data.csv [--delimiter ';'] [--json]

Exit code is 0 on success, 2 when the file cannot be read as CSV with a
header row.
"""

import argparse
import csv
import json
import sys


def summarize(rows, fieldnames):
    """Return a list of per-column summary dicts for parsed CSV rows."""
    summary = []
    for name in fieldnames:
        values = [(row.get(name) or "").strip() for row in rows]
        present = [v for v in values if v != ""]
        entry = {
            "column": name,
            "present": len(present),
            "missing": len(values) - len(present),
            "distinct": len(set(present)),
        }
        numbers = []
        for value in present:
            try:
                numbers.append(float(value.replace(",", "")))
            except ValueError:
                numbers = None
                break
        if numbers:
            entry["numeric"] = True
            entry["min"] = min(numbers)
            entry["max"] = max(numbers)
            entry["mean"] = round(sum(numbers) / len(numbers), 6)
        else:
            entry["numeric"] = False
            if present:
                counts = {}
                for value in present:
                    counts[value] = counts.get(value, 0) + 1
                top = max(counts.items(), key=lambda item: item[1])
                entry["most_common"] = top[0]
                entry["most_common_count"] = top[1]
        summary.append(entry)
    return summary


def format_text(summary, row_count):
    lines = [f"{row_count} rows, {len(summary)} columns", ""]
    for entry in summary:
        head = (
            f"{entry['column']}: {entry['present']} present, "
            f"{entry['missing']} missing, {entry['distinct']} distinct"
        )
        if entry["numeric"]:
            head += (
                f" | min {entry['min']:g}, max {entry['max']:g}, "
                f"mean {entry['mean']:g}"
            )
        elif "most_common" in entry:
            head += (
                f" | most common: {entry['most_common']!r} "
                f"({entry['most_common_count']}x)"
            )
        lines.append(head)
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="CSV file to summarize ('-' for stdin)")
    parser.add_argument("--delimiter", default=",", help="field delimiter")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args(argv)

    try:
        if args.path == "-":
            handle, close = sys.stdin, False
        else:
            handle, close = open(args.path, newline="", encoding="utf-8-sig"), True
        try:
            reader = csv.DictReader(handle, delimiter=args.delimiter)
            if not reader.fieldnames:
                print("error: no header row found", file=sys.stderr)
                return 2
            rows = list(reader)
            fieldnames = [name for name in reader.fieldnames if name]
        finally:
            if close:
                handle.close()
    except OSError as exc:
        print(f"error: cannot read {args.path}: {exc.strerror or exc}",
              file=sys.stderr)
        return 2

    summary = summarize(rows, fieldnames)
    if args.json:
        print(json.dumps({"rows": len(rows), "columns": summary}, indent=2))
    else:
        print(format_text(summary, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
