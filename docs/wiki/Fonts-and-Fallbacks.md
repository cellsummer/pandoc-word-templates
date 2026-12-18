# Fonts and Fallbacks

| Role                      | A, B, D       | C            | E            | F            | Ships with                                                                              |
| ------------------------- | ------------- | ------------ | ------------ | ------------ | --------------------------------------------------------------------------------------- |
| Text, headings, tables    | Aptos         | Calibri      | Arial        | Charter      | Aptos: Microsoft 365. Calibri: Office 2007+. Arial: all. Charter: Mac (fallback: Arial) |
| Title, top-level headings | Aptos Display | Calibri      | Georgia      | Charter      | with Aptos; Georgia: Windows/Mac; Charter: macOS (fallback: Arial on Windows)           |
| Code, inline code         | Consolas      | Consolas     | Consolas     | Consolas     | Office, Windows and Mac                                                                 |
| Equations                 | Cambria Math  | Cambria Math | Cambria Math | Cambria Math | Word itself                                                                             |

## Aptos on perpetual Office

Aptos became the Microsoft 365 default in 2024 and is absent from Office 2019 and 2021. For perpetual-licence estates, change `sans="Aptos"` and `display="Aptos Display"` to `"Calibri"` in `templates/build_reference.py` and rebuild.

## Serif variant for Style A (Chancery)

Style A was designed as a serif layout. `Aptos Serif` ships in the same family; set `sans="Aptos Serif"` in `templates/build_reference.py` and rebuild to restore the serif look.

## Charter fallback for Style F (Folio)

Charter ships on macOS, not Windows. Both `folio-reference.docx` and `folio-single-reference.docx` declare `Charter` in `word/fontTable.xml` with `w:altName="Arial"` (and Arial PANOSE / `swiss` metadata). Pandoc copies `word/fontTable.xml` into every converted `.docx`, so Word uses Charter on macOS and falls back to Arial on Windows when Charter is absent.
