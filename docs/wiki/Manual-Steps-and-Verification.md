# Manual Steps and Verification

## Things to do in Word

- **Table of contents:** Select all (`Ctrl+A` / `Cmd+A`) and press `F9`. Pandoc writes an empty live TOC field.
- **Classification header (A–E):** Edit the placeholder in the reference document's header, not per report.
- **Title metadata:** Give every report a `title:` field. The running head reads it via `STYLEREF "Title"`; omitting it causes a header field error.
- **Table totals row:** Enable _Table Design → Total Row_. Accent rule and bold text are already defined in each table style.
- **List bullets and numbers:** Glyphs come from Pandoc's built-in numbering and cannot be restyled from a reference document.
- **Equation numbers:** Add a right-aligned tab stop on the equation paragraph in Word (Markdown has no syntax for equation numbers).
- **Drop caps:** Style D had a drop cap in HTML previews; Pandoc cannot apply drop caps per paragraph, so it is omitted.
- **Two-column Folio layout:** `folio-reference.docx` sets two columns for the whole document. To span the title block, abstract, and any opening paragraphs across the full width before the two-column body, pass `--lua-filter=scripts/folio_hybrid.lua` to Pandoc (it inserts a one-column opening section before the first `#` heading). For wide figures in two columns, pass an explicit width in Markdown (such as `{width=8.4cm}`).

## Repository layout

```text
templates/build_reference.py       builds all eight templates from one script
scripts/autofit_tables.py          sets converted tables to AutoFit Window
scripts/folio_hybrid.lua           full-width title/abstract above two columns for Folio
templates/*-reference.docx         built Pandoc reference documents
docs/preview/                      rendered preview PNGs
docs/wiki/                         source pages synced to the GitHub Wiki
.github/workflows/sync-wiki.yml    pushes docs/wiki/ to the Wiki on main pushes
test/sample.md                     specimen Markdown covering all supported elements
preview/                           initial HTML style proposals
```

Rebuild and test locally:

```bash
python3 templates/build_reference.py
cd test && pandoc sample.md --reference-doc=../templates/atlas-reference.docx --toc -o out.docx
```

## Verification and limits

- Every template converts `test/sample.md` with zero undefined styles and without leaking specimen content.
- Templates and converted outputs were rendered to PDF with LibreOffice and inspected page by page.
- Linked-style heading numbering survives an open-and-save round trip in LibreOffice.
- **Limits:** Previews for A–D were rendered on a machine without Aptos, Calibri, or Consolas installed, so letterforms in those PNGs are metric substitutes (layout, spacing, and colour are accurate). Confirm headers, footers, heading numbering, and TOC field updates directly in Microsoft Word.
