"""Check the exact text of outgoing finds before sending."""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

FIELDS = ("Use", "Card", "Deadline", "Region", "Eligibility", "Risk")
GENERIC = set("tool freebie link here click offer deal resource broad".split())
LINK = re.compile(r"\[([^\[\]]*)\]\((https://[^\s()<>\\]+)\)")
RESERVED = ("example.com", "example.org", "example.net", "example",
            "invalid", "test", "localhost")


def real(value):
    words = re.findall(r"[^\W_]+", value.casefold())
    return bool(words) and words[0] not in {"todo", "tbd", "fixme", "placeholder"}


def valid_url(url):
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".")
        if parts.username is not None or parts.port == 0:
            return False
    except ValueError:
        return False
    labels = host.split(".")
    return (len(labels) >= 2 and labels[-1].isalpha()
            and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                    for label in labels)
            and not any(host == suffix or host.endswith("." + suffix)
                        for suffix in RESERVED))


def check(text):
    if not text.strip():
        yield "empty input: expected at least one drop"
        return
    seen = {}
    for number, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", text.strip()), 1):
        lines = block.strip().splitlines()
        errors = []
        link = LINK.fullmatch(lines[0].strip())
        if not link:
            errors.append("expected heading [Name](https://...)")
        else:
            name, url = link.groups()
            words = set(re.findall(r"[^\W_]+", name.casefold()))
            if not real(name) or words <= GENERIC:
                errors.append("missing product name (empty or generic link text)")
            if not valid_url(url):
                errors.append("invalid or placeholder link host")
            if url in seen:
                errors.append(f"duplicate URL from block {seen[url]}")
            seen.setdefault(url, number)

        fields = {}
        for line in lines[1:]:
            key, separator, value = line.strip().partition(":")
            if not separator or key not in FIELDS or key in fields or LINK.search(value):
                errors.append("unexpected line, repeated field or extra link")
            else:
                fields[key] = value
        for key in FIELDS:
            if not real(fields.get(key, "")):
                errors.append(f"missing or incomplete {key}:")
        if errors:
            yield f"block {number}: " + "; ".join(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 drops file or - for stdin")
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        text = text.decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeError) as exc:
        print(exc, file=sys.stderr)
        return 1
    errors = list(check(text))
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
