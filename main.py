"""Find and remove duplicate customer records across messy spreadsheets.

Run:  python main.py                       # synthetic demo, writes data/cleaned.csv
      python main.py --input people.csv    # CSV with name,email,phone,city columns
"""

import argparse
import csv
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import pandas as pd

FIELDS = ["name", "email", "phone", "city"]
FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Sana", "Vikram", "Neha", "Ishaan", "Tara"]
LAST = ["Sharma", "Verma", "Iyer", "Khan", "Patel", "Reddy", "Nair", "Gupta", "Rao", "Mehta"]
CITIES = ["Jaipur", "Mumbai", "Delhi", "Pune", "Bengaluru", "Hyderabad"]


def norm_name(name):
    s = re.sub(r"[^a-z\s]", " ", str(name).lower())
    parts = [p for p in s.split() if p not in {"mr", "mrs", "ms", "dr"}]
    return " ".join(sorted(parts))


def norm_email(email):
    e = str(email).strip().lower()
    if "@" not in e:
        return ""
    local, domain = e.split("@", 1)
    if domain in {"gmail.com", "googlemail.com"}:
        local = local.replace(".", "")
    return f"{local}@{domain}"


def norm_phone(phone):
    digits = re.sub(r"\D", "", str(phone))
    return digits[-10:] if len(digits) >= 10 else digits


def similarity(a, b):
    return SequenceMatcher(None, a, b).ratio()


def make_records(n=45, seed=9):
    rng = np.random.default_rng(seed)
    records = []
    for i in range(n):
        first, last = str(rng.choice(FIRST)), str(rng.choice(LAST))
        records.append({
            "name": f"{first} {last}",
            "email": f"{first.lower()}.{last.lower()}{i}@gmail.com",
            "phone": f"+91 {rng.integers(70000, 99999)}{rng.integers(10000, 99999)}",
            "city": str(rng.choice(CITIES)),
        })
    dups = []
    for _ in range(18):
        r = dict(records[int(rng.integers(0, n))])
        variant = int(rng.integers(0, 4))
        if variant == 0:
            r["name"] = " ".join(reversed(r["name"].split()))
        elif variant == 1:
            r["email"] = r["email"].replace(".", "").upper()
            r["phone"] = re.sub(r"\D", "", r["phone"])
        elif variant == 2:
            name = r["name"]
            mid = max(1, len(name) // 2)
            r["name"] = name[:mid] + name[mid + 1:]  # one dropped character
        else:
            r["city"] = ""
        dups.append(r)
    return records + dups


def find_duplicate_groups(records):
    n = len(records)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_email, by_phone = defaultdict(list), defaultdict(list)
    for i, r in enumerate(records):
        email, phone = norm_email(r.get("email", "")), norm_phone(r.get("phone", ""))
        if email:
            by_email[email].append(i)
        if phone:
            by_phone[phone].append(i)
    for groups in (by_email, by_phone):
        for idxs in groups.values():
            for j in idxs[1:]:
                union(idxs[0], j)

    names = [norm_name(r.get("name", "")) for r in records]
    for i in range(n):
        if not names[i]:
            continue
        for j in range(i + 1, n):
            if names[i][:1] == names[j][:1] and similarity(names[i], names[j]) >= 0.86:
                union(i, j)

    clusters = defaultdict(list)
    for i in range(n):
        clusters[find(i)].append(i)
    return [idxs for idxs in clusters.values() if len(idxs) > 1]


def completeness(record):
    return sum(1 for v in record.values() if str(v).strip())


def deduplicate(records):
    groups = find_duplicate_groups(records)
    drop = set()
    for idxs in groups:
        keep = max(idxs, key=lambda i: (completeness(records[i]), -i))
        drop.update(i for i in idxs if i != keep)
    cleaned = [r for i, r in enumerate(records) if i not in drop]
    return cleaned, groups, len(drop)


def main():
    parser = argparse.ArgumentParser(description="Fuzzy duplicate record removal")
    parser.add_argument("--input", help="CSV file with name,email,phone,city columns")
    parser.add_argument("--output", default="data/cleaned.csv", help="where to write the cleaned CSV")
    args = parser.parse_args()

    if args.input:
        records = pd.read_csv(args.input, dtype=str).fillna("").to_dict("records")
        source = args.input
    else:
        records = make_records()
        source = "synthetic demo"

    cleaned, groups, removed = deduplicate(records)
    print(f"Source: {source}")
    print(f"Rows in: {len(records)}   duplicate groups: {len(groups)}   rows removed: {removed}   rows out: {len(cleaned)}")
    for idxs in groups[:3]:
        print("  group:", " | ".join(f"{records[i]['name']} <{records[i]['email']}>" for i in idxs))

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(cleaned)
    print(f"Cleaned file written to {out}")


if __name__ == "__main__":
    main()
