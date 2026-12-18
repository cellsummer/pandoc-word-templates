# Styles and Custom Blocks

## Specimen body

Open any `templates/*-reference.docx` in Word to inspect a short specimen report that uses every style: title block, headings to level six, lists, definitions, quote, note and caution blocks, table with caption and source note, figure placeholder, equation, code block, footnote, and static TOC entries.

Pandoc reads only styles, numbering, page setup, and headers/footers from the reference document. The specimen body is discarded on conversion.

## Running headers and footers

- **Styles A to E:** Left header shows the report title via `STYLEREF "Title"`; right header shows a placeholder classification (edit it once in the reference document). The footer carries the page number.
- **Style F (`folio`, `folio-single`):** Page 1 omits the header (`w:titlePg`). From page 2 onward, the header sets the italic title on the left and a forest-green page numeral on the right over a thin rule, with no footer.

## Automatic Pandoc style mapping

Pandoc applies these styles with no extra Markdown syntax:

| Markdown                                  | Word style                         |
| ----------------------------------------- | ---------------------------------- |
| `title:`, `subtitle:`, `author:`, `date:` | Title, Subtitle, Author, Date      |
| `abstract:`                               | Abstract Title, Abstract           |
| `#` … `######`                            | heading 1 … heading 6              |
| paragraph                                 | Body Text, First Paragraph         |
| list item, table cell                     | Compact                            |
| `>` quote                                 | Block Text                         |
| definition list                           | Definition Term, Definition        |
| table                                     | Table (table style), Table Caption |
| image                                     | Captioned Figure, Image Caption    |
| `` `code` ``                              | Verbatim Char                      |
| fenced code block                         | Source Code + 31 token styles      |
| footnote                                  | Footnote Text, Footnote Reference  |
| link                                      | Hyperlink                          |
| `--toc`                                   | TOC Heading, toc 1–3               |
| running head and foot                     | header, footer                     |
| `$math$`, `$$math$$`                      | native OMML, Cambria Math          |

Code blocks use a light panel in every template. Styles A to D draw a left accent bar and tint keywords with the theme accent. Styles E and F frame the panel in a hairline rule; two-column F wraps long code lines to stay inside the column. Inline code shares the panel background.

## Four custom styles

Apply these blocks with Pandoc fenced divs:

```markdown
::: {custom-style="Lead"}
Recommendation: approve the second phase of the platform migration.
:::

::: {custom-style="Note"}
**Note.** The figures in this section are unaudited.
:::

::: {custom-style="Caution"}
**Caution.** Vendor concentration breaches the group risk appetite statement.
:::

::: {custom-style="Source Note"}
Source: consolidated ledger extract, 31 August 2026.
:::
```

## Detail previews

Tables, figures, equations, and code panels rendered from each specimen:

| A — Chancery | B — Meridian |
| :----------: | :----------: |
| <img src="https://raw.githubusercontent.com/cellsummer/pandoc-word-templates/main/docs/preview/chancery-detail.png" width="430" alt="Chancery detail"> | <img src="https://raw.githubusercontent.com/cellsummer/pandoc-word-templates/main/docs/preview/meridian-detail.png" width="430" alt="Meridian detail"> |

| C — Foundry | D — Atlas |
| :---------: | :-------: |
| <img src="https://raw.githubusercontent.com/cellsummer/pandoc-word-templates/main/docs/preview/foundry-detail.png" width="430" alt="Foundry detail"> | <img src="https://raw.githubusercontent.com/cellsummer/pandoc-word-templates/main/docs/preview/atlas-detail.png" width="430" alt="Atlas detail"> |

| E — Almanac | F — Folio |
| :---------: | :-------: |
| <img src="https://raw.githubusercontent.com/cellsummer/pandoc-word-templates/main/docs/preview/almanac-detail.png" width="430" alt="Almanac detail"> | <img src="https://raw.githubusercontent.com/cellsummer/pandoc-word-templates/main/docs/preview/folio-detail.png" width="430" alt="Folio detail"> |
