# Word report templates

Eight pandoc reference documents, built from one script. Style C keeps its original slate
blue and Calibri; styles A, B and D share a burgundy palette and the Aptos typeface, so
what separates them is structure, not colour. E has no colour at all. F sets an
editorial page in Charter and forest green, in both two-column and single-column
variants. C also ships in an unnumbered variant.

    pandoc report.md --reference-doc=templates/chancery-reference.docx --toc -o report.docx

Then in Word: select all (Ctrl+A / Cmd+A) and press F9 to build the table of contents.
Pandoc writes a real TOC field, which stays empty until Word fills it.

Rebuild every template after a change:

    python3 templates/build_reference.py

The script starts from `pandoc --print-default-data-file reference.docx`, so the style
inventory always matches the installed pandoc (built and tested against pandoc 3.11).

## The templates

| File                           | Style                           | Typeface       | Accent              | Headings                                | Tables                 | Density                          |
| ------------------------------ | ------------------------------- | -------------- | ------------------- | --------------------------------------- | ---------------------- | -------------------------------- |
| `chancery-reference.docx`      | A — classic executive           | Aptos          | Burgundy `8C1D34`   | numbered 1.1.1, rule under H1           | hairline, rules only   | medium, justified and hyphenated |
| `meridian-reference.docx`      | B — modern and open             | Aptos          | Burgundy `8C1D34`   | unnumbered, large and light             | open, banded rows      | low, much air                    |
| `atlas-reference.docx`         | D — bold editorial              | Aptos          | Burgundy `8C1D34`   | unnumbered, heavy, accent rule above H1 | charcoal header band   | medium                           |
| `foundry-reference.docx`       | C — dense technical             | Calibri        | Slate blue `21456E` | numbered 1.1.1, reversed H1 bar         | full grid              | high                             |
| `foundry-plain-reference.docx` | C — dense technical, unnumbered | Calibri        | Slate blue `21456E` | none; headings sit flush left           | full grid              | high                             |
| `almanac-reference.docx`       | E — formal encyclopedic         | Georgia, Arial | none, greys only    | unnumbered, serif H1 over a grey rule   | grey grid, grey header | medium                           |
| `folio-reference.docx`         | F — two-column editorial        | Charter        | Forest green `245E48` | zero-padded `01` H1 under black rule  | compact booktabs       | two-column, justified, hyphenated |
| `folio-single-reference.docx`  | F — single-column editorial     | Charter        | Forest green `245E48` | zero-padded `01` H1 under black rule  | editorial booktabs     | single-column, justified, hyphenated |

`foundry-plain` is the same template with heading numbering removed: identical styles,
spacing and colour, headings flush to the margin. Use it when Word keeps discarding
style numbering, or when you would rather number with `--number-sections`.
`folio-single` keeps every Folio style in one column for wide tables, figures and code.

Differences that carry the identity: A justifies and hyphenates its text, numbers its
headings and keeps every rule hairline. B triples the white space, drops numbering and sets a 32 pt
light title. D reverses the title block out of burgundy and runs a charcoal header band
across its tables. E follows an encyclopedia page: serif title and top-level headings
over a hairline rule, sans text, grey-framed tables, and colour only in code keywords,
strings and comments. F sets two justified columns separated by a vertical hairline,
with a thick-thin title rule, pine-green `01` section numerals under a black rule,
framed white callout boxes, and a running header omitted on page one.

## Preview

The specimen report each template carries, rendered to PDF. Click any page for the full
size image. `foundry-plain` and `folio-single` are not shown: `foundry-plain` is C without
heading numbers, and `folio-single` is F in one column.

|                                                           A — Chancery                                                           |                                                           B — Meridian                                                           |
| :------------------------------------------------------------------------------------------------------------------------------: | :------------------------------------------------------------------------------------------------------------------------------: |
| <a href="docs/preview/chancery-page-1.png"><img src="docs/preview/chancery-page-1.png" width="430" alt="Chancery, page one"></a> | <a href="docs/preview/meridian-page-1.png"><img src="docs/preview/meridian-page-1.png" width="430" alt="Meridian, page one"></a> |
|                               Classic executive: numbered headings, justified text, hairline rules                               |                                  Modern and open: no numbering, generous leading, a light title                                  |

|                                                          C — Foundry                                                          |                                                        D — Atlas                                                        |
| :---------------------------------------------------------------------------------------------------------------------------: | :---------------------------------------------------------------------------------------------------------------------: |
| <a href="docs/preview/foundry-page-1.png"><img src="docs/preview/foundry-page-1.png" width="430" alt="Foundry, page one"></a> | <a href="docs/preview/atlas-page-1.png"><img src="docs/preview/atlas-page-1.png" width="430" alt="Atlas, page one"></a> |
|                            Dense technical: reversed heading bar, tight spacing, full grid tables                             |                               Bold editorial: reversed title block, charcoal table header                               |

|                                                          E — Almanac                                                          |                                                           F — Folio                                                           |
| :---------------------------------------------------------------------------------------------------------------------------: | :---------------------------------------------------------------------------------------------------------------------------: |
| <a href="docs/preview/almanac-page-1.png"><img src="docs/preview/almanac-page-1.png" width="430" alt="Almanac, page one"></a> |  <a href="docs/preview/folio-page-1.png"><img src="docs/preview/folio-page-1.png" width="430" alt="Folio, page one"></a>   |
|                                Formal encyclopedic: monochrome, serif headings over grey rules                                |                 Two-column editorial: Charter, vertical column rule, green `01` headings, framed rule boxes                 |

Tables, figures, equations and the light code panel:

|                                                              A — Chancery                                                               |                                                              B — Meridian                                                               |
| :-------------------------------------------------------------------------------------------------------------------------------------: | :-------------------------------------------------------------------------------------------------------------------------------------: |
| <a href="docs/preview/chancery-detail.png"><img src="docs/preview/chancery-detail.png" width="430" alt="Chancery, tables and code"></a> | <a href="docs/preview/meridian-detail.png"><img src="docs/preview/meridian-detail.png" width="430" alt="Meridian, tables and code"></a> |

|                                                             C — Foundry                                                              |                                                           D — Atlas                                                            |
| :----------------------------------------------------------------------------------------------------------------------------------: | :----------------------------------------------------------------------------------------------------------------------------: |
| <a href="docs/preview/foundry-detail.png"><img src="docs/preview/foundry-detail.png" width="430" alt="Foundry, tables and code"></a> | <a href="docs/preview/atlas-detail.png"><img src="docs/preview/atlas-detail.png" width="430" alt="Atlas, tables and code"></a> |

|                                                             E — Almanac                                                              |                                                             F — Folio                                                              |
| :----------------------------------------------------------------------------------------------------------------------------------: | :----------------------------------------------------------------------------------------------------------------------------------: |
| <a href="docs/preview/almanac-detail.png"><img src="docs/preview/almanac-detail.png" width="430" alt="Almanac, tables and code"></a> | <a href="docs/preview/folio-detail.png"><img src="docs/preview/folio-detail.png" width="430" alt="Folio, tables and code"></a> |

These pages were rendered with LibreOffice on a machine without Aptos, Calibri or
Consolas installed, so the letterforms are substitutes. Layout, spacing and colour are
accurate; the type is not.

## Fonts

| Role                      | A, B, D       | C            | E            | F            | Ships with                                                                |
| ------------------------- | ------------- | ------------ | ------------ | ------------ | ------------------------------------------------------------------------- |
| Text, headings, tables    | Aptos         | Calibri      | Arial        | Charter      | Aptos: Microsoft 365. Calibri: Office 2007+. Arial: all. Charter: Mac (fallback: Arial) |
| Title, top-level headings | Aptos Display | Calibri      | Georgia      | Charter      | with Aptos; Georgia: Windows/Mac; Charter: macOS (fallback: Arial on Windows)           |
| Code, inline code         | Consolas      | Consolas     | Consolas     | Consolas     | Office, Windows and Mac                                                   |
| Equations                 | Cambria Math  | Cambria Math | Cambria Math | Cambria Math | Word itself                                                               |

One caveat on Aptos, since it is newer than the rest: it arrived as the Microsoft 365
default in 2024 and is not present in the perpetual Office 2019 or 2021 releases, where
Word substitutes another face. If part of the estate still runs a perpetual licence,
change `sans="Aptos"` and `display="Aptos Display"` to `"Calibri"` in
`templates/build_reference.py` and rebuild.

Style A was originally a serif design. Under Aptos it reads as a sans document that
keeps its classical structure. `Aptos Serif` ships with the same family and restores the
serif character with a one-word change, if that matters more than the single typeface.

## Look before you choose

Open any of them in Word. The body is a short specimen report using every
style: title block, headings to level six, lists, definitions, quote, note and caution
blocks, a table with caption and source note, a figure placeholder, an equation, a code
block, a footnote, and static table of contents entries.

Pandoc reads only styles, numbering, page setup and the running head and foot from these
files. The specimen text is discarded on every conversion.

The running head in A to E shows the report title on the left, through a `STYLEREF` field
on the Title style, and the classification on the right, with the page number in the foot.
F omits the running head on page one, sets the italic title on the left and a forest-green
page number on the right from page two onward, and leaves the foot blank. The
classification is a placeholder — edit it once in the reference document.

## What the templates style

Every style below is one pandoc writes by itself. Nothing needs markup in the markdown.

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

Code blocks use a light panel in every template. A to D add an accent rule down the left
edge and take the keyword colour from the theme accent; E and F frame the panel in a
hairline, with F wrapping long lines to stay inside its narrower column. Inline code
shares the panel colour.

See _Heading numbers_ below for how A, C and F number their headings. B, D and E do not
number.

## Heading numbers

A and C number headings from a multilevel list bound to Heading 1–3; F numbers only
Heading 1 as zero-padded `01`, `02`, `03` in forest green. Deeper levels are not
numbered. In C every number hangs at 1.5 cm, so all heading text starts on one
edge. Word keeps
style-linked numbering only when the file is written the way Word itself writes it, so
the definition is a matched set:

- a numbering style, `Heading Numbers`, that owns the list;
- the list definition that declares it (`w:styleLink`), carrying the levels and their
  `w:pStyle` links, with `w:nsid` and `w:tmpl` present;
- a second definition that points back at the style (`w:numStyleLink`), which is what
  the heading styles reference.

Written any looser — the levels alone, with numbering set directly on the heading styles
— Word discards the numbering the first time the template is opened and saved, and every
report made afterwards comes out unnumbered.

If your Word build still strips it, there is a route that cannot be stripped, because
the numbers become ordinary text rather than a list:

    pandoc report.md --reference-doc=templates/chancery-reference.docx --number-sections -o report.docx

Pandoc then writes each number as a run in the `Section Number` character style,
followed by a tab. That style carries no formatting of its own, so numbers inherit the
heading they sit in, and every numbered heading style has a tab stop at the matching
indent.

`--number-sections` numbers every level, not only the first three.

Use one route or the other, never both: with style numbering still active,
`--number-sections` produces headings that read `1 1 Executive summary`. For C, the
`foundry-plain` template is the pandoc route already built. For any other, set
`numbered=False` on its theme in `templates/build_reference.py` and rebuild — the
one-line change at the foot of that file is what produces `foundry-plain`.

## Table width

Pandoc writes each table's width onto the table itself, so no reference document can
control it: direct formatting beats the table style. Two shapes come out of pandoc, and
neither is what Word's menu calls AutoFit Window:

| Markdown table                                      | What pandoc writes       | How Word reports it |
| --------------------------------------------------- | ------------------------ | ------------------- |
| columns carry relative widths, or the table is wide | width 100%, fixed layout | Fixed Column Width  |
| a short table with no widths                        | width auto               | AutoFit to Contents |

To set every table to AutoFit Window, run the post-processor over the converted file:

    pandoc report.md --reference-doc=templates/foundry-reference.docx -o report.docx
    python3 scripts/autofit_tables.py report.docx

It rewrites each table to 100% width with an automatic layout. Column proportions from
the markdown stay as the starting point, and Word adjusts them to the content and to the
text column. The script edits the file in place and reports how many tables it changed.

## Four extra styles, applied from markdown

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

## Things to do by hand in Word

- Update the TOC field (F9). Pandoc cannot fill it.
- Edit the classification in the reference document's head, not in reports.
- Give every report a `title:`. The running head reads it from the Title paragraph; a
  report without one shows a field error there.
- Switch on _Table Design → Total Row_ for a totals row; the accent rule and bold text
  are already defined in each table style.
- List bullet and number glyphs come from pandoc's own numbering, not from the reference
  document. They cannot be restyled through these templates.
- Equation numbers need a right-aligned tab stop on the equation paragraph. Markdown has
  no syntax for them.
- Style D had a drop cap in the HTML preview. Pandoc cannot apply one per paragraph, so
  it is not in the template.
- Style F sets two columns throughout via its section properties. To span a title block
  across the full page width before two-column body text, insert a continuous section
  break after the title block in Word and set section one to one column. For wide figures
  in F, set an explicit markdown width (such as `{width=8.4cm}`) so pandoc fits images
  within one column.

## Repository

    templates/build_reference.py       all eight templates, as one parameterised script
    scripts/autofit_tables.py          sets converted tables to AutoFit Window
    templates/*-reference.docx         the built reference documents
    docs/preview/                      the screenshots used above
    test/sample.md                     exercises every supported element
    preview/                           the eight HTML style proposals from the review round

Rendered proofs and converted output are not tracked. To produce them:

    python3 templates/build_reference.py
    cd test && pandoc sample.md --reference-doc=../templates/atlas-reference.docx --toc -o out.docx

## Verification

Each template converts `test/sample.md` without a single undefined style, and none leaks
its specimen body, footnote or figure into the output. All were rendered to PDF
with LibreOffice and read page by page.

The numbering fix was checked as far as this machine allows: the XML now matches Word's
linked-style form, and an open-and-save round trip through LibreOffice keeps numbering on
the heading styles. LibreOffice is not Word, so the real test is opening a template in
Word, saving, and converting again.

Two limits on that check. The files have not been opened in Word itself — confirm the
header, foot, heading numbers and TOC field there. And Aptos, Calibri and Consolas are not installed on
the machine that produced the proofs, so LibreOffice substituted metric-compatible
faces: the layout and colour in the PDFs are right, the letterforms are not.
