# Heading Numbers and Table Width

## Heading numbers

- **Styles A and C:** Multilevel numbering bound to Heading 1–3 (`1`, `1.1`, `1.1.1`). Deeper levels are unnumbered. Style C hangs every number at `1.5 cm` so all heading text aligns on one edge.
- **Style F (`folio`, `folio-single`):** Numbers Heading 1 only as zero-padded forest-green `01`, `02`, `03` (`decimalZero`).
- **Styles B, D, E, and `foundry-plain`:** Unnumbered.

### How Word preserves style numbering

Word strips style-linked numbering on save unless three linked definitions exist together:

1. A numbering style (`Heading Numbers`) that owns the list.
2. An abstract list definition with `w:styleLink`, `w:pStyle` links, `w:nsid`, and `w:tmpl`.
3. A second abstract list definition pointing back via `w:numStyleLink`, referenced by the heading styles.

### Alternative: `--number-sections`

If a Word build still drops list numbering, let Pandoc write plain-text section numbers:

```bash
pandoc report.md --reference-doc=templates/foundry-plain-reference.docx --number-sections -o report.docx
```

Pandoc inserts each number in the `Section Number` character style followed by a tab. That style carries no formatting, so numbers inherit the heading style and align to its tab stop. `--number-sections` numbers every heading level.

Never combine style numbering with `--number-sections`, or headings duplicate numbers (for example, `1 1 Executive summary`). For any numbered template other than C, set `numbered=False` on its theme in `templates/build_reference.py` and rebuild.

## Table width

Pandoc writes direct width attributes onto every table, overriding table styles:

| Markdown table                                      | What Pandoc writes       | Word reports        |
| --------------------------------------------------- | ------------------------ | ------------------- |
| Columns carry relative widths, or the table is wide | `100%` width, fixed      | Fixed Column Width  |
| Short table with no widths                          | `auto` width             | AutoFit to Contents |

Run the post-processor to switch every table to **AutoFit Window** (`100%` width, automatic column layout) while keeping column proportions from Markdown:

```bash
pandoc report.md --reference-doc=templates/foundry-reference.docx -o report.docx
python3 scripts/autofit_tables.py report.docx
```

The script edits the `.docx` in place and prints the count of updated tables. This step is especially useful for two-column `folio-reference.docx`, where Pandoc's fixed widths are sized to full page width rather than one column.
