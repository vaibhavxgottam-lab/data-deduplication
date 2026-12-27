# Data Duplication Removal

Finds and merges duplicate customer records that differ in spacing, case, phone format or one typo.

## Highlights

- Normalizes emails (lowercase, removes Gmail dots), phone numbers (last 10 digits) and names (token order, titles, punctuation).
- Groups duplicates with union-find using matching email, matching phone and name similarity (`difflib`).
- Keeps the most complete record in each group and drops the rest.
- Works on the built-in synthetic demo or your own CSV (`name,email,phone,city`).

## Run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
python main.py --input people.csv --output data/cleaned.csv
```

## How it works

`find_duplicate_groups()` unions records that share a normalized email or phone, then compares names in the same initial block with `SequenceMatcher` (threshold 0.86). `deduplicate()` picks the record with the most filled fields in each group and returns the cleaned list. The demo prints a before/after count and three example duplicate groups.

Tune the 0.86 threshold for your data: lower catches more typos but risks false merges. For very large tables, add blocking on sort keys before pairwise comparison.

## Structure

```
main.py     normalization, grouping, dedupe, CSV I/O
requirements.txt
```

## License

MIT
