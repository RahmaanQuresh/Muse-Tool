# md-link-check

Finds broken relative links and missing heading anchors in a tree of
Markdown files. Built for notes vaults and docs folders, where links rot
silently every time a file is renamed.

Offline and dependency-free: external URLs are skipped, only what is on
disk gets checked.

## Use

```bash
python3 md_link_check.py path/to/notes
```

Output lists each problem as `file:line: broken link -> target`, then a
summary. Exit code is `0` when everything resolves, `1` when problems were
found, so it drops straight into a pre-commit hook or CI step:

```bash
python3 tools/md-link-check/md_link_check.py . || echo "fix your links"
```

## What it checks

- Relative file targets (`[guide](docs/guide.md)`) exist on disk.
- Anchor fragments (`[setup](docs/guide.md#setup)`, `[top](#home)`) match a
  heading in the target file, using GitHub-style slugs, including the
  `-1`, `-2` suffixes GitHub adds for repeated headings.
- Links inside fenced code blocks and inline code are ignored.

## Tests

```bash
python3 -m unittest discover -s tools/md-link-check/tests
```
