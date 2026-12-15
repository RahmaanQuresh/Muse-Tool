# csv-summary

A first look at an unfamiliar CSV export without opening a spreadsheet.
For every column it reports present, missing, and distinct counts, plus
min, max, and mean when the column is numeric, or the most common value
when it is not.

Dependency-free: Python 3 standard library only.

## Use

```bash
python3 csv_summary.py data.csv
python3 csv_summary.py data.csv --json
python3 csv_summary.py export.tsv --delimiter $'\t'
cat data.csv | python3 csv_summary.py -
```

Example output:

```text
3 rows, 2 columns

city: 3 present, 0 missing, 2 distinct | most common: 'Pune' (2x)
score: 2 present, 1 missing, 2 distinct | min 10, max 20, mean 15
```

Notes:

- The first row is treated as the header.
- Numbers with thousands separators (`1,000`) count as numeric.
- A column with even one non-numeric value is reported as text.
- Exit code is `0` on success, `2` when the file has no header row or
  cannot be read.

## Tests

```bash
python3 -m unittest discover -s tools/csv-summary/tests
```
