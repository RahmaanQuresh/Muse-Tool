# claim-gate

Two agents find a compute trial. One follows a newsletter link, the other a
partner page. Both see 50 credits for 30 days.

**Before** each worker searches for its URL, finds nothing and submits.
A later promotion for 100 credits at the original URL gets skipped.

**After** workers reserve the trial before opening the claim flow. One gets
permission. The other sees the pending ticket or the completed receipt.
The 100-credit promotion stops for review with a field-by-field diff.

## Try it from the repository root

Python 3.7+ with standard SQLite support. Use a disposable directory for this demo.

```sh
gate=tools/claim-gate/claim_gate.py
demo=$(mktemp -d)
db="$demo/claims.db"
python3 "$gate" "$db" init
cat > "$demo/trial.json" <<'JSON'
{"product":"compute","offer":"starter-trial","region":"us",
 "source":"https://example.org/newsletter",
 "terms":{"credits":"50","days":"30","eligibility":"new-account"}}
JSON

# Simulate one successful submission and a provider receipt.
reservation=$(python3 "$gate" "$db" reserve "$demo/trial.json") &&
ticket=$(printf '%s' "$reservation" | python3 -c 'import json,sys; print(json.load(sys.stdin)["ticket"])') &&
python3 "$gate" "$db" resolve "$ticket" claimed event-42

sed 's/newsletter/partner/' "$demo/trial.json" > "$demo/partner.json"
python3 "$gate" "$db" reserve "$demo/partner.json"  # duplicate, exit 1

sed 's/"50"/"100"/' "$demo/trial.json" > "$demo/new.json"
python3 "$gate" "$db" reserve "$demo/new.json"      # review-required, exit 1
```

The duplicate points to `event-42`. The review includes
`"changes": {"credits": ["50", "100"]}` and a `review` hash.
If the provider allows a fresh claim, run
`python3 "$gate" "$db" reserve "$demo/new.json" --review HASH`
with that hash. It covers the last ticket and proposed terms. Editing the terms
invalidates it. A previously claimed version stays blocked even after newer offers.

## Wire it into a worker

Initialize one persistent local database per entitlement scope (such as a team
account) outside the checkout. Give every worker the same absolute path.
A missing ledger fails closed. SQLite serializes the lookup and insert with
`BEGIN IMMEDIATE` and commits before the worker receives permission.

**Only submit when reserve exits 0 and returns valid JSON with status
`reserved` and a ticket.** Exit 1 means stop and inspect stdout. Exit 2
reports an input or database error on stderr. Never use the presence of a
ticket alone as permission. Blocked responses also identify the prior attempt.

- After confirmed success, run `resolve TICKET claimed RECEIPT` after the ledger path.
  Store a stable, non-sensitive provider event reference.
- On timeout or crash, leave the ticket pending. Another reserve returns the
  ticket, original source and UTC start time. Check the provider before resolving.
  Pending tickets never expire and block even changed terms.
- After verifying no claim occurred, use `resolve TICKET unclaimed CHECK_REFERENCE`.
  Repeating the same terms requires `reserve FILE --retry TICKET`. Returning to
  older unclaimed terms can require both retry and review. Resolve each ticket once.

The gate controls cooperating workers. It cannot authenticate receipts, enforce
who approves a change, or prevent direct submissions outside the workflow.

## Agree on identity upfront

Use stable product, offer and region slugs (ASCII letters and digits separated
by hyphens, case ignored). Keep the amount out of the offer slug. Use the same
region convention everywhere. Aliases and overlapping regions aren't inferred.
Source is a public HTTP(S) URL for audit only. Keep secrets and tracking tokens out.

Put every material condition in `terms`, a nonempty map of lowercase slug keys
to nonempty strings. Standardize units and spelling across workers. Order and
outer whitespace are ignored. Other differences trigger review, including
added or removed fields. The gate cannot detect conditions omitted by the finder.

## Tests

```sh
python3 -m unittest discover -s tools/claim-gate/tests -v
```
