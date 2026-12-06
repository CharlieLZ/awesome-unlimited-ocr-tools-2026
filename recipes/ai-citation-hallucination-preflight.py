#!/usr/bin/env python3
"""Zero-dependency CLI to flag AI-fabricated academic citations before grading or submission.

Checks numbered references, APA/IEEE bibliographies, or BibTeX files for:
  - Placeholder/fake DOIs (10.1234/, 10.0000/, 10.9999/, malformed suffixes)
  - Missing verifiable identifiers (no DOI, arXiv, PMID, or URL)
  - Impossible years (>2026 or <1850) & duplicate references
  - Direct CrossRef / doi.org lookup URLs for 1-click verification

Browser zero-upload version: https://unlimitedocr.com/tools/ai-citation-verifier/
Conference poster preflight: https://unlimitedocr.com/tools/scientific-poster-preflight/
"""
from __future__ import annotations

import re
import sys
import urllib.parse
from pathlib import Path


def audit_citations(raw_text: str) -> list[dict[str, str]]:
    if "@article" in raw_text or "@inproceedings" in raw_text:
        entries = [b.strip() for b in re.split(r"(?=@[A-Za-z]+\s*\{)", raw_text) if b.strip()]
    else:
        entries = [
            l.strip()
            for l in re.split(r"\n(?=\s*(?:\[\d+\]|\d+[.)]\s+))|\n{2,}|\n", raw_text.replace("\r\n", "\n"))
            if len(l.strip()) >= 12
        ]

    seen: set[str] = set()
    rows: list[dict[str, str]] = []
    for idx, raw in enumerate(entries, 1):
        entry = re.sub(r"\s+", " ", raw).strip()
        flags: list[str] = []

        ym = re.search(r"\b(1[89]\d{2}|20\d{2}|21\d{2})\b", entry)
        year = int(ym.group(1)) if ym else None
        if year is None:
            flags.append("MISSING_YEAR")
        elif year > 2026 or year < 1850:
            flags.append(f"IMPOSSIBLE_YEAR({year})")

        doi = re.search(r"\b(10\.\d{4,9}/[^\s,;)}\]"]+)", entry, re.I)
        arxiv = re.search(r"\barXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)\b", entry, re.I)
        pmid = re.search(r"\bPMID[:\s]*(\d{6,9})\b", entry, re.I)
        url = re.search(r"\bhttps?://[^\s,;)}\]"]+", entry, re.I)

        verify_url = ""
        if doi:
            clean = doi.group(1).rstrip(".)")
            verify_url = f"https://doi.org/{clean}"
            if re.match(r"^10\.(?:0000|1234|9999)/", clean, re.I) or len(clean.split("/", 1)[1]) < 3:
                flags.append("FAKE_OR_PLACEHOLDER_DOI")
        elif arxiv:
            verify_url = f"https://arxiv.org/abs/{arxiv.group(1)}"
        elif pmid:
            verify_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid.group(1)}/"
        elif url:
            verify_url = url.group(0).rstrip(".)")
        else:
            flags.append("NO_VERIFIABLE_ID")
            verify_url = "https://search.crossref.org/?q=" + urllib.parse.quote(entry[:110])

        key = re.sub(r"[^a-z0-9]+", "", entry.lower())[:72]
        if key in seen:
            flags.append("DUPLICATE_CITATION")
        else:
            seen.add(key)

        risk = "HIGH RISK" if (len(flags) >= 2 or any("FAKE" in f or "IMPOSSIBLE" in f for f in flags)) else ("VERIFY" if flags else "FORMAT OK")
        rows.append({"ref": f"#{idx}", "risk": risk, "flags": "; ".join(flags) or "OK", "verify": verify_url})
    return rows


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else sys.stdin.read()
    for r in audit_citations(text):
        print(f"{r['ref']} [{r['risk']}] {r['flags']} -> {r['verify']}")
