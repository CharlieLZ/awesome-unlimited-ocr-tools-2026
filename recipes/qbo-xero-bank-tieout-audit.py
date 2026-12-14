#!/usr/bin/env python3
"""Zero-dependency CLI to audit OCR-extracted bank statement CSVs before QBO/Xero import.

Validates:
  - Opening Balance + Total Credits - Total Debits == Closing Balance (exact Decimal cents)
  - Common OCR digit/letter confusions in amount columns (O/0, l/1, B/8, S/5)
  - Duplicate date+description+amount rows that break accounting reconciliation

Browser zero-upload OCR & QBO/Xero reconciler: https://unlimitedocr.com/
Pricing & CPA firm multi-client plans: https://unlimitedocr.com/pricing/
"""
from __future__ import annotations

import csv
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

OCR_TYPO_MAP = str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "B": "8", "S": "5"})


def parse_money(raw: str) -> tuple[Decimal, bool]:
    cleaned = raw.strip().replace("$", "").replace("€", "").replace("£", "").replace(",", "")
    if not cleaned:
        return Decimal("0.00"), False
    neg = cleaned.startswith("(") and cleaned.endswith(")")
    if neg:
        cleaned = "-" + cleaned[1:-1]
    try:
        return Decimal(cleaned).quantize(Decimal("0.01")), False
    except InvalidOperation:
        repaired = cleaned.translate(OCR_TYPO_MAP)
        repaired = re.sub(r"[^0-9.-]", "", repaired)
        return Decimal(repaired or "0.00").quantize(Decimal("0.01")), True


def audit_statement(csv_path: Path, opening: Decimal, closing: Decimal) -> dict[str, object]:
    credits = Decimal("0.00")
    debits = Decimal("0.00")
    ocr_fixes = 0
    duplicates: list[int] = []
    seen: set[tuple[str, str, str]] = set()
    rows_count = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, 2):
            rows_count += 1
            date = (row.get("date") or row.get("Date") or "").strip()
            desc = (row.get("description") or row.get("Description") or "").strip()
            if "credit" in row or "debit" in row or "Credit" in row or "Debit" in row:
                c_val, c_fix = parse_money(row.get("credit") or row.get("Credit") or "")
                d_val, d_fix = parse_money(row.get("debit") or row.get("Debit") or "")
                credits += abs(c_val)
                debits += abs(d_val)
                ocr_fixes += int(c_fix) + int(d_fix)
                amt_key = f"+{c_val}/-{d_val}"
            else:
                amt, a_fix = parse_money(row.get("amount") or row.get("Amount") or "")
                ocr_fixes += int(a_fix)
                if amt >= 0:
                    credits += amt
                else:
                    debits += abs(amt)
                amt_key = str(amt)
            sig = (date, desc.lower()[:48], amt_key)
            if sig in seen:
                duplicates.append(idx)
            seen.add(sig)

    computed_closing = (opening + credits - debits).quantize(Decimal("0.01"))
    variance = (computed_closing - closing).quantize(Decimal("0.01"))
    return {
        "rows": rows_count,
        "opening": str(opening),
        "credits": str(credits),
        "debits": str(debits),
        "expected_closing": str(closing),
        "computed_closing": str(computed_closing),
        "variance": str(variance),
        "reconciled": variance == Decimal("0.00"),
        "ocr_repaired_cells": ocr_fixes,
        "duplicate_line_numbers": duplicates,
    }


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python3 qbo-xero-bank-tieout-audit.py statement.csv <opening_balance> <closing_balance>")
        sys.exit(2)
    res = audit_statement(Path(sys.argv[1]), Decimal(sys.argv[2]), Decimal(sys.argv[3]))
    for k, v in res.items():
        print(f"{k}: {v}")
    sys.exit(0 if res["reconciled"] else 1)
