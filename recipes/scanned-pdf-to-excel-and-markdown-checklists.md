# Scanned PDF → Clean Excel / CSV & Markdown Checklists (2026)

> Practical zero-upload browser + CLI checklists for high-volume contracts, multi-column invoices, and handwritten notes.
> Last verified: **2026-11-29**

## Checklist A: 100–500 Page Scanned Contract (Privacy-First / Zero Upload)
1. **Confirm whether pages are scans vs selectable text** — select a single word in browser preview; if nothing highlights, run OCR.
2. **Use local client-side OCR first for NDA/PII documents** so sensitive files never touch third-party servers: [UnlimitedOCR Tools Workbench](https://unlimitedocr.com/tools/) · [Privacy-First Contract OCR Guide](https://unlimitedocr.com/blog/privacy-first-browser-ocr-sensitive-contracts-2026/).
3. **Run automated line-break & ligature cleanup** with the included script:
   ```bash
   python3 recipes/ocr-post-processing-cleanup.py raw_contract.txt --redact-pii --markdown > contract_clean.md
   ```
4. **Spot-check numbers & dates** (`0` vs `O`, `1` vs `l`, `$` decimals) on signature and payment-terms pages.

## Checklist B: Multi-Column Scanned Invoices → Clean Excel / CSV
1. **Deskew & crop margins** before extraction (tilted scans merge adjacent table columns).
2. **Extract structured table rows**: [PDF Invoice to Excel OCR](https://unlimitedocr.com/tools/pdf-invoice-to-excel-ocr/) · [Multi-Column Table Guide](https://unlimitedocr.com/blog/scanned-pdf-tables-to-excel-csv-guide-2026/).
3. **Validate row sums in Excel/Sheets** (`=SUM(D2:D50)-D51`) — any non-zero diff immediately pinpoints the single misread digit without reading all 50 rows.

## Checklist C: Handwritten Whiteboard & Notebook Photos → Obsidian / Notion
1. Shoot perpendicular to the page under even light (avoid harsh phone shadows).
2. Extract text via [UnlimitedOCR Image to Text](https://unlimitedocr.com/image-to-text/) or [Handwritten-to-Markdown Workflow](https://unlimitedocr.com/blog/handwritten-notes-whiteboard-to-markdown-2026/).
3. Wrap with YAML frontmatter via `ocr-post-processing-cleanup.py --markdown --title "Meeting Notes"`.
