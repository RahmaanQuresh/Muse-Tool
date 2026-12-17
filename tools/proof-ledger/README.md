# proof-ledger

**Before** a worker reports `parcel-7 done`. A reviewer has to ask for the
completion event and discovers only a routing receipt.

**After** the worker checks the report before sending it. The gate names
`parcel-7 done` and says `only proves routed`. Once the completion receipt
arrives, the same report passes.

## Try it from the repository root

Use Python 3.7+ with standard SQLite support. The `printf` commands simulate
receipts from an event producer.

```sh
tool=tools/proof-ledger/proof_ledger.py
demo=$(mktemp -d)
db="$demo/events.db"
printf 'parcel-7 routed evt-41\n' > "$demo/route"
python3 "$tool" "$db" record "$demo/route"
printf 'parcel-7 done\nparcel-8 captured\n' > "$demo/status"
python3 "$tool" "$db" check "$demo/status"  # exit 1, both claims named

printf 'parcel-7 done evt-52\n' > "$demo/finish"
printf 'parcel-8 captured evt-53\n' > "$demo/intake"
python3 "$tool" "$db" record "$demo/finish"
python3 "$tool" "$db" record "$demo/intake"
python3 "$tool" "$db" check "$demo/status" && cat "$demo/status"
```

## Gate a report

- Have the event producer save one UTF-8 receipt per file, with one line
  containing `ITEM STATE EVENT-ID`. Run `record` on that file. The first
  record creates the ledger. Recording the same item and state replaces
  its receipt reference. Keep the files in place on the same machine.
- Give the reporting worker read access. Write the entire outgoing report
  as UTF-8 with one `ITEM STATE` per line. Blank lines are ignored. Empty
  reports, prose, extra columns and unknown states fail.
- Run `check` against the exact report you will publish. Chain publication
  with `&&` as in the demo and keep the report unchanged between steps.
  Check exits silently with 0 for success, 1 for rejected lines (all listed
  on stderr), or 2 for input or database errors. A missing ledger leaves
  every claim unproven.

States are cumulative in this order: `captured`, `routed`, `claimed`, `done`.
Any valid receipt at or above the requested state suffices. Fields are
case-sensitive and separated by whitespace. IDs start with an ASCII letter
or digit and may also contain dots, underscores and hyphens. Event IDs must
include both letters and digits, differ from the item and pass a placeholder
filter that rejects values such as `TODO-1` and `N/A`.

## Trust boundary

SQLite stores the absolute receipt path and SHA-256 digest for each item
and state. Check reopens the receipt, validates its contents and compares
the item, state and digest. Changing a state in SQLite alone or editing a
receipt in place breaks that match.

The tool cannot authenticate an invented event ID or detect omitted items.
Restrict receipt creation and ledger writes to trusted producers. Anyone
who can supply arbitrary receipts and record them can fabricate proof.

## Tests

From the repository root run
`python3 -m unittest discover -s tools/proof-ledger/tests`.
