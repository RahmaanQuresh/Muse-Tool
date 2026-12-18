# drop-gate

A finder used to send “Tool” as the heading. Readers who couldn't see the
attachment card got no link, and a missing deadline left them guessing.
Written reminders still let those messages through.

Now the finder writes the final message once. The gate checks that text,
and the shell runs the sender only if every find passes. Readers get the
product link in the message and can see which facts are unknown.

## Demo

Run from the repo root with Python 3. Only the standard library is needed.
The first check prints errors and skips the send. The second prints the
fixed message, with `cat` standing in for a sender that reads stdin.

```sh
drop=$(mktemp)
cat > "$drop" <<'EOF'
Tool
Use: Run scripts
Risk: TODO
EOF
python3 tools/drop-gate/drop_gate.py "$drop" && cat < "$drop"

cat > "$drop" <<'EOF'
[Python](https://www.python.org/)
Use: Run scripts
Card: none
Deadline: none
Region: worldwide
Eligibility: anyone
Risk: unknown
EOF
python3 tools/drop-gate/drop_gate.py "$drop" && cat < "$drop"
rm "$drop"
```

Keep the file unchanged between validation and sending. For a check alone,
`python3 tools/drop-gate/drop_gate.py -` reads stdin and consumes it.
Success is silent with exit 0. Empty input or a broken drop exits 1 with
diagnostics on stderr. Block numbers start at 1.

## Format

Write one or more UTF-8 blocks separated by blank lines. Each has seven
nonblank lines.

- Start with exactly `[Product name](https://host/path)`. Use a dotted DNS
  host, no credentials, spaces or literal parentheses in the URL. Reserved
  hosts such as example.com and its subdomains fail. A bare URL fails.
  Names made only of tool, freebie, link, here, click, offer, deal, resource
  or broad fail regardless of case or punctuation.
- Include `Use:`, `Card:`, `Deadline:`, `Region:`, `Eligibility:` and `Risk:`
  once each in any order, spelled as shown. Card indicates whether a payment
  card is required. Use one line per value and no additional Markdown links.
  Names and values need a letter or digit and cannot start with the word
  TODO, TBD, FIXME or placeholder. Explicit none and unknown are valid values.
- Each heading URL must be unique within the input. Comparison uses the
  exact URL string, including query and fragment.

## Trust boundary

The gate makes no network requests. It cannot tell whether a link works,
whether two URLs lead to the same page, whether a name identifies a real
product, or whether the stated facts are true.

## Tests

```sh
python3 -m unittest discover -s tools/drop-gate/tests
```
