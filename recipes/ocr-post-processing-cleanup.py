#!/usr/bin/env python3
"""Zero-dependency OCR post-processing CLI.

Fixes the most common defects from scanned PDF / image OCR outputs:
  1. Re-joins hyphenated line-break splits (e.g., "agree-\nment" -> "agreement")
  2. Merges broken hard-wrapped lines inside paragraphs while preserving blank-line breaks
  3. Normalizes repeated whitespace and ligatures (fi/fl/ff/ffi/ffl)
  4. Optional PII redaction (--redact-pii) for emails, US SSNs, and phone numbers
  5. Optional Obsidian/Notion Markdown frontmatter wrapper (--markdown)

Usage:
  python3 recipes/ocr-post-processing-cleanup.py input.txt --redact-pii --markdown > clean.md
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

LIGATURES = {
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb00": "ff",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\u00a0": " ",
}


def clean_ocr_text(raw: str, *, redact_pii: bool = False) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    # 1. Re-join hyphenated word breaks across lines
    text = re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", text)
    # 2. Collapse trailing spaces per line
    lines = [line.rstrip() for line in text.split("\n")]
    # 3. Merge accidental hard wraps within paragraphs (skip headings/bullets/tables)
    merged: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            merged.append(re.sub(r" {2,}", " ", " ".join(buf)))
            buf.clear()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush()
            merged.append("")
            continue
        if re.match(r"^(?:#+|[-*+]|\d+[.)]|\|)", stripped):
            flush()
            merged.append(stripped)
            continue
        buf.append(stripped)
    flush()
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(merged)).strip()

    if redact_pii:
        out = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED-SSN]", out)
        out = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[REDACTED-EMAIL]", out)
        out = re.sub(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b", "[REDACTED-PHONE]", out)

    return out + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean raw OCR output into readable text or Markdown")
    parser.add_argument("input", nargs="?", help="Input text file (defaults to stdin)")
    parser.add_argument("--redact-pii", action="store_true", help="Mask SSNs, emails, and US phone numbers")
    parser.add_argument("--markdown", action="store_true", help="Add Obsidian/Notion YAML frontmatter")
    parser.add_argument("--title", default="OCR Transcript", help="Title for Markdown frontmatter")
    args = parser.parse_args()

    raw = Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
    cleaned = clean_ocr_text(raw, redact_pii=args.redact_pii)
    if args.markdown:
        frontmatter = f'---\ntitle: "{args.title}"\nprocessed_at: {date.today().isoformat()}\n---\n\n'
        cleaned = frontmatter + cleaned
    sys.stdout.write(cleaned)


if __name__ == "__main__":
    main()
