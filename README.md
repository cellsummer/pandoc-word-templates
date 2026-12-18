# Word report templates

Eight Pandoc reference documents built from one script (`templates/build_reference.py`, tested with Pandoc 3.11).

```bash
pandoc report.md --reference-doc=templates/chancery-reference.docx --toc -o report.docx
python3 scripts/autofit_tables.py report.docx   # optional: AutoFit Window for tables
```

For Style F (`folio`) with a full-width title and abstract above two columns:

```bash
pandoc report.md \
  --reference-doc=templates/folio-reference.docx \
  --lua-filter=scripts/folio_hybrid.lua \
  -o report.docx
```

In Word, select all (`Ctrl+A` / `Cmd+A`) and press `F9` to populate the table of contents. Rebuild all templates after editing the script with `python3 templates/build_reference.py`.

## Templates

| File                           | Style                        | Typeface       | Accent                | Headings                                | Layout                           |
| ------------------------------ | ---------------------------- | -------------- | --------------------- | --------------------------------------- | -------------------------------- |
| `chancery-reference.docx`      | A — classic executive        | Aptos          | Burgundy `8C1D34`     | numbered 1.1.1, rule under H1           | medium, justified, hairline tbls |
| `meridian-reference.docx`      | B — modern and open          | Aptos          | Burgundy `8C1D34`     | unnumbered, large light H1              | airy, banded tables              |
| `foundry-reference.docx`       | C — dense technical          | Calibri        | Slate blue `21456E`   | numbered 1.1.1, reversed H1 bar         | dense, full grid tables          |
| `foundry-plain-reference.docx` | C — dense technical (plain)  | Calibri        | Slate blue `21456E`   | unnumbered (for `--number-sections`)    | dense, full grid tables          |
| `atlas-reference.docx`         | D — bold editorial           | Aptos          | Burgundy `8C1D34`     | unnumbered, accent rule above H1        | reversed title, dark table head  |
| `almanac-reference.docx`       | E — formal encyclopedic      | Georgia, Arial | Monochrome            | unnumbered, serif H1 over grey rule     | grey grid tables                 |
| `folio-reference.docx`         | F — two-column editorial     | Charter        | Forest green `245E48` | zero-padded `01` H1 under black rule    | 2-column, justified, rule boxes  |
| `folio-single-reference.docx`  | F — single-column editorial  | Charter        | Forest green `245E48` | zero-padded `01` H1 under black rule    | 1-column, justified, rule boxes  |

## Preview

Specimen page one for each style (`foundry-plain` is C unnumbered; `folio-single` is F in one column). Click any page for full size; see [Styles and Custom Blocks](https://github.com/cellsummer/pandoc-word-templates/wiki/Styles-and-Custom-Blocks) for table, figure, equation, and code previews.

| A — Chancery | B — Meridian |
| :----------: | :----------: |
| <a href="docs/preview/chancery-page-1.png"><img src="docs/preview/chancery-page-1.png" width="430" alt="Chancery, page one"></a> | <a href="docs/preview/meridian-page-1.png"><img src="docs/preview/meridian-page-1.png" width="430" alt="Meridian, page one"></a> |
| Classic executive: numbered headings, justified text, hairline rules | Modern and open: unnumbered, generous leading, light title |

| C — Foundry | D — Atlas |
| :---------: | :-------: |
| <a href="docs/preview/foundry-page-1.png"><img src="docs/preview/foundry-page-1.png" width="430" alt="Foundry, page one"></a> | <a href="docs/preview/atlas-page-1.png"><img src="docs/preview/atlas-page-1.png" width="430" alt="Atlas, page one"></a> |
| Dense technical: reversed heading bar, tight spacing, grid tables | Bold editorial: reversed title block, charcoal table header |

| E — Almanac | F — Folio |
| :---------: | :-------: |
| <a href="docs/preview/almanac-page-1.png"><img src="docs/preview/almanac-page-1.png" width="430" alt="Almanac, page one"></a> | <a href="docs/preview/folio-page-1.png"><img src="docs/preview/folio-page-1.png" width="430" alt="Folio, page one"></a> |
| Formal encyclopedic: monochrome, serif headings over grey rules | Hybrid editorial: full-width title/abstract, two-column Charter body, green `01` headings |

## Documentation

Detailed guides live in the [Wiki](https://github.com/cellsummer/pandoc-word-templates/wiki):

- [Fonts and Fallbacks](https://github.com/cellsummer/pandoc-word-templates/wiki/Fonts-and-Fallbacks) — typefaces, Office compatibility, and Windows fallbacks
- [Styles and Custom Blocks](https://github.com/cellsummer/pandoc-word-templates/wiki/Styles-and-Custom-Blocks) — Pandoc style mapping, headers, `Lead`/`Note`/`Caution`/`Source Note`, and detail previews
- [Heading Numbers and Table Width](https://github.com/cellsummer/pandoc-word-templates/wiki/Heading-Numbers-and-Table-Width) — Word linked-style numbering, `--number-sections`, and `scripts/autofit_tables.py`
- [Manual Steps and Verification](https://github.com/cellsummer/pandoc-word-templates/wiki/Manual-Steps-and-Verification) — Word-only adjustments, repository layout, and verification limits
