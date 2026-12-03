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
        # keep original header spelling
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
