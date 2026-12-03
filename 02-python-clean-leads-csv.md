# Flag duplicate and broken emails in a leads CSV with a short Python script

*Portfolio sample: a practical Python / automation tutorial. The script in this article was run against the sample file included with the portfolio. This is not a client write-up.*

Sales and research lists rot in small, boring ways. The same person shows up twice with a different spelling. A phone number is written as `(555) 201-0182` in one row and `1-555-201-0182` in another. An email has two `@` signs and nobody notices until a campaign bounces.

You can clean a list like that in a spreadsheet, but it is easy to miss rows and hard to repeat next week. A short Python script is more reliable: you run it, it adds a `flags` column, and you decide what to keep.

This one uses only the Python standard library. No pandas, no plugins. If you have Python 3.10 or later, you can run it.

## What it checks

For each row, the script can flag:

- `missing_email` or `invalid_email`
- `duplicate_email` (same address, ignoring case and stray spaces)
- `duplicate_phone` (same digits, so `555-201-1234` and `1 (555) 201-1234` count as one number)
- `duplicate_name_company` (same name and company, ignoring case)

A row can have more than one flag. A clean row is marked `ok`.

Company names are only normalized for case and extra spaces. `Acme` and `ACME Inc` will not be treated as the same company, on purpose. Merging those automatically is how you accidentally collapse two different businesses into one.

## The sample file

Here is a small messy list. Save it as `leads_messy.csv` (a copy also lives in this portfolio folder):

```csv
name,email,phone,company
Jane Doe,jane@acme.com,555-201-0182,Acme
jane doe,Jane@Acme.com,1 (555) 201-0182,ACME Inc
John Smith,john@@beta.io,5552011234,Beta
Mary Johnson,,+1-555-201-0199,Gamma LLC
JOHN SMITH,john@beta.io,555-201-1234,Beta
Alex Chen,alex@orbit.dev,555.201.0170,Orbit
,not-an-email,555-201-0100,Delta
```

## The script

Save this as `clean_leads.py`.

```python
#!/usr/bin/env python3
"""Flag duplicate and broken emails in a leads CSV.

Usage:
    python3 clean_leads.py leads_messy.csv leads_clean.csv
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"\d+")


def normalize_email(value: str) -> str:
    return value.strip().lower()


def normalize_phone(value: str) -> str:
    digits = "".join(PHONE_RE.findall(value))
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits


def normalize_name(value: str) -> str:
    return " ".join(value.strip().lower().split())


def is_valid_email(value: str) -> bool:
    return bool(value) and EMAIL_RE.match(value) is not None


def load_rows(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "email" not in [h.lower() for h in reader.fieldnames]:
            raise SystemExit("The CSV needs an 'email' column.")
        fieldnames = list(reader.fieldnames)
        rows = []
        for raw in reader:
            rows.append({key: (value or "").strip() for key, value in raw.items()})
        return fieldnames, rows


def annotate(rows: list[dict]) -> list[dict]:
    email_groups: dict[str, list[int]] = defaultdict(list)
    phone_groups: dict[str, list[int]] = defaultdict(list)
    name_company_groups: dict[str, list[int]] = defaultdict(list)

    normalized = []
    for index, row in enumerate(rows):
        email = normalize_email(row.get("email", ""))
        phone = normalize_phone(row.get("phone", ""))
        name = normalize_name(row.get("name", ""))
        company = normalize_name(row.get("company", ""))
        normalized.append((email, phone, name, company))
        if email:
            email_groups[email].append(index)
        if phone:
            phone_groups[phone].append(index)
        if name and company:
            name_company_groups[f"{name}|{company}"].append(index)

    annotated = []
    for index, row in enumerate(rows):
        email, phone, name, company = normalized[index]
        flags = []
        if not email:
            flags.append("missing_email")
        elif not is_valid_email(email):
            flags.append("invalid_email")
        if email and len(email_groups[email]) > 1:
            flags.append("duplicate_email")
        if phone and len(phone_groups[phone]) > 1:
            flags.append("duplicate_phone")
        if name and company and len(name_company_groups[f"{name}|{company}"]) > 1:
            flags.append("duplicate_name_company")
        if not flags:
            flags.append("ok")
        new_row = dict(row)
        new_row["flags"] = ";".join(flags)
        annotated.append(new_row)
    return annotated


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 clean_leads.py input.csv output.csv")
    source = Path(sys.argv[1])
    dest = Path(sys.argv[2])
    if not source.exists():
        raise SystemExit(f"Can't find {source}")

    fieldnames, rows = load_rows(source)
    annotated = annotate(rows)
    out_fields = fieldnames + (["flags"] if "flags" not in fieldnames else [])
    with dest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=out_fields)
        writer.writeheader()
        writer.writerows(annotated)

    counts: dict[str, int] = defaultdict(int)
    for row in annotated:
        for flag in row["flags"].split(";"):
            counts[flag] += 1
    print(f"Wrote {len(annotated)} rows to {dest}")
    for flag, count in sorted(counts.items()):
        print(f"  {flag}: {count}")


if __name__ == "__main__":
    main()
```

## Run it

In the same folder as the files:

```bash
python3 clean_leads.py leads_messy.csv leads_clean.csv
```

Against the sample above, the script prints:

```text
Wrote 7 rows to leads_clean.csv
  duplicate_email: 2
  duplicate_name_company: 2
  duplicate_phone: 4
  invalid_email: 2
  missing_email: 1
  ok: 1
```

Jane appears twice with the same email and the same phone, even though the second row adds a `1` and some punctuation. John appears twice with the same company and phone; the first of those rows also has a broken email (`john@@beta.io`). Mary has no email. Alex is the only clean row. The last row has an address that is not an email at all.

The counts can add up to more than 7 because one row may carry several flags.

## What I would do with the output

Do not delete rows automatically on the first pass. Open `leads_clean.csv`, filter on `flags`, and decide by hand:

- Two rows with `duplicate_email` are usually the same person. Keep the more complete one.
- `duplicate_phone` with different emails can be a household, a shared office line, or a typo. Check before merging.
- `invalid_email` and `missing_email` can often be fixed from a second source. If not, leave them out of any campaign list.

If you run this every time a new export lands, keep the script and a dated output file. The point is not a perfect database. It is a list you can trust enough to use.
