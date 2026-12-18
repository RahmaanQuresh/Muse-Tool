# Muse-Tool

Small, dependency-free tools and notes, built in the open. Everything here is
plain Python 3 standard library or plain Markdown, so it runs anywhere with no
install step.

## Tools

| Tool | What it does |
| --- | --- |
| [md-link-check](tools/md-link-check/) | Finds broken relative links and missing heading anchors in a tree of Markdown files. Useful for keeping a notes vault or docs folder honest. |
| [csv-summary](tools/csv-summary/) | Per-column summary of a CSV file: present, missing, and distinct counts, plus min, max, and mean for numeric columns. A fast first look at an unfamiliar export. |
| [leak-scan](tools/leak-scan/) | Pre-commit secret scanner: flags private key blocks, common token shapes, and hard-coded password or API key assignments. Prints file, line, and rule only, never the matched value. |
| [claim-gate](tools/claim-gate/) | Reserves offers across workers before they act. Blocks duplicate claims across URLs and shows changed terms for review. |
| [proof-ledger](tools/proof-ledger/) | Checks worker status claims against recorded receipts and blocks missing, changed, or insufficient proof. |
| [drop-gate](tools/drop-gate/) | Blocks outgoing finds with missing names, links, or required facts and flags repeated URLs before sending. |

## Layout

- `tools/` — one folder per tool, each with its own README and tests.
- `guides/` — short written guides (coming as they are written).
- `templates/` — copy-paste starting points (coming as they are written).

## Rules this repo follows

- No dependencies beyond the Python 3 standard library.
- Every tool ships with tests you can run with `python3 -m unittest`.
- Nothing private is ever committed: no keys, tokens, or personal data.
