# leak-scan

A tiny pre-commit secret scanner. Python standard library only, no installs.

It looks for private key blocks, common cloud and GitHub token shapes,
bearer tokens, and hard-coded password or API key assignments. It prints
only the file, line, and rule name. The matched value is never printed,
so the scan output is safe to paste into an issue or a log.

## Use

```bash
python3 leak_scan.py .
python3 leak_scan.py src/ config.example.py
```

Exit code `0` means clean, `1` means findings, so it drops straight into
a pre-commit hook or CI step.

A line that is a deliberate example can opt out with a trailing comment:

```python
api_key = "example-value-here"  # leak-scan: allow
```

## Limits

This is a fast safety net, not a full secret scanner. It skips binary
files and files over 2 MB, and it cannot judge whether a matched string
is a real credential. Treat every finding as real until you have checked
it yourself, and rotate anything that ever reached a public commit.
