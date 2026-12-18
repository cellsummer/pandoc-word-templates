#!/usr/bin/env python3
"""Builds the pandoc reference documents for every approved style.

Each theme starts from pandoc's own default reference document, so the style
inventory always matches the installed pandoc version. The body of each file is a
specimen report; pandoc reads styles, numbering, page setup and the running head and
foot from the file and discards that body.
"""
import re, shutil, subprocess, sys, tempfile, zipfile
from dataclasses import dataclass, field, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
CM = 567                                  # twips per centimetre
EMU_PER_CM = 360000
PAGE_W, PAGE_H = 11906, 16838             # A4 portrait, twips

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
M = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'

def code_palette(t):
    """Syntax colours for a light code panel. The keyword colour follows the theme."""
    return {
        "keyword": (t.accent_dark, True), "type": ("0F6F6C", False),
        "number": ("8C2D18", False), "string": ("1D6F42", False),
        "comment": ("8A8F98", False), "function": ("6A3D9A", False),
        "plain": (t.code_fg, False), "alert": ("B3261E", True),
    } | t.code_colors


@dataclass
class Head:
    size: int                       # half-points
    color: str
    bold: bool = True
    italic: bool = False
    caps: bool = False
    shade: str = ""                 # paragraph fill, for reversed headings
    top: int = 0                    # top border weight, eighths of a point
    top_color: str = ""
    bottom: int = 0
    bottom_color: str = ""
    before: int = 280
    after: int = 80

@dataclass
class Theme:
    key: str
    label: str
    sans: str
    mono: str
    display: str
    accent: str
    accent_dark: str
    soft: str                       # accent tint, for callouts and title blocks
    ink: str
    muted: str
    rule: str
    hair: str
    band: str
    zebra: str
    warn: str                       # second accent, for the caution block
    warn_soft: str
    body_size: int
    body_line: int                  # 240 = single
    body_after: int
    justify: bool
    numbered: bool
    number_hang: bool               # hanging indent under the heading number
    title_kind: str                 # band | rule | open | reverse | plain | editorial
    table_kind: str                 # grid | hairline | open | dark | wiki | editorial
    code_bg: str
    code_fg: str
    margin_x: int
    margin_y: int
    title_size: int
    heads: list = field(default_factory=list)
    code_kind: str = "bar"          # bar: accent rule on the left | box: hairline frame
    code_colors: dict = field(default_factory=dict)     # overrides code_palette roles
    cols: int = 1
    col_space: int = 708
    col_sep: bool = False
    body_indent: int = 0            # first-line indent for consecutive body paragraphs
    header_kind: str = "report"     # report | editorial
    callout_kind: str = "bar"       # bar | frame
    number_kind: str = "decimal"    # decimal | editorial
    numbered_levels: int = 3
    font_fallbacks: dict = field(default_factory=dict)  # {font_name: alt_name} for fontTable.xml

    @property
    def text_w(self):
        return PAGE_W - 2 * self.margin_x

    @property
    def col_w(self):
        return (self.text_w - self.col_space) // self.cols if self.cols > 1 else self.text_w

# ---------------------------------------------------------------- xml helpers
# Word reads property elements in schema order, one per kind. Every helper below writes
# them in that order, because Word may drop or reject the rest.
EDGES = ("top", "left", "bottom", "right", "insideH", "insideV")

def font(name, size=None, color=None, bold=False, italic=False,
         caps=False, shade=None, vert=None, track=None, underline=False, literal=False,
         unbold=False, unitalic=False):
    p = [f'<w:rFonts w:ascii="{name}" w:hAnsi="{name}" w:cs="{name}"/>']
    if bold:      p.append("<w:b/>")
    elif unbold:  p.append('<w:b w:val="0"/><w:bCs w:val="0"/>')
    if italic:    p.append("<w:i/>")
    elif unitalic: p.append('<w:i w:val="0"/><w:iCs w:val="0"/>')
    if caps:      p.append("<w:smallCaps/>")
    if literal:   p.append("<w:noProof/>")
    if color:     p.append(f'<w:color w:val="{color}"/>')
    if track:     p.append(f'<w:spacing w:val="{track}"/>')   # letter spacing
    if size:      p.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    if underline: p.append('<w:u w:val="single"/>')
    if shade:     p.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>')
    if vert:      p.append(f'<w:vertAlign w:val="{vert}"/>')
    if literal:   p.append('<w:lang w:val="zxx"/>')   # no language: never hyphenated
    return "".join(p)

def border(edge, color, sz=4, space=0, style="single"):
    return f'<w:{edge} w:val="{style}" w:sz="{sz}" w:space="{space}" w:color="{color}"/>'

def edges(xml):
    """One border per edge, in schema order. A later border replaces an earlier one, so
    an accent bar written after pad() takes the place of its left edge."""
    by_edge = {m.group(1): m.group(0) for m in re.finditer(r"<w:(\w+) [^>]*/>", xml)}
    return "".join(by_edge[e] for e in EDGES if e in by_edge)

def inset(space, sz):
    """Indent, in twips, that puts a border drawn `space` points out, `sz` eighths of a
    point wide, on the edge of the text column. Fills then line up with text and tables."""
    return round((space + sz / 8) * 20)

BAR = inset(8, 18)                        # an accent bar on the left edge
PAD = inset(8, 2)                         # a padding border from pad()
HAIR = inset(8, 4)                        # a visible hairline
FRAME = inset(8, 6)                       # a 0.75 pt editorial rule box
EDITORIAL_HDR_SIZE = 17                   # 8.5 pt italic running title
EDITORIAL_PG_SIZE = 19                    # 9.5 pt upright pine-green page numeral

def pad(color, x=8, y=5):
    """Four same-colour borders: Word has no padding, so borders provide it."""
    return "".join(border(e, color, sz=2, space=y if e in ("top", "bottom") else x)
                   for e in EDGES[:4])

def para(before=None, after=None, line=240, ind=None, hanging=None, right=None,
         first_line=None, borders="", shade=None, keep_next=False, keep_lines=False,
         numid=None, ilvl=0, contextual=False, tabs="", jc=None, wrap=True,
         hyphenate=True):
    p = []
    if keep_next:  p.append("<w:keepNext/>")
    if keep_lines: p.append("<w:keepLines/>")
    if numid is not None:
        p.append(f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="{numid}"/></w:numPr>')
    if borders: p.append(f"<w:pBdr>{edges(borders)}</w:pBdr>")
    if shade:   p.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>')
    if tabs:    p.append(f"<w:tabs>{tabs}</w:tabs>")
    if not hyphenate: p.append("<w:suppressAutoHyphens/>")
    if not wrap: p.append('<w:wordWrap w:val="off"/>')
    sp = []
    if before is not None: sp.append(f'w:before="{before}"')
    if after is not None:  sp.append(f'w:after="{after}"')
    if line:               sp.append(f'w:line="{line}" w:lineRule="auto"')
    if sp: p.append(f'<w:spacing {" ".join(sp)}/>')
    if ind is not None or hanging is not None or right is not None or first_line is not None:
        a = []
        if ind is not None:        a.append(f'w:left="{ind}"')
        if right is not None:      a.append(f'w:right="{right}"')
        if hanging is not None:    a.append(f'w:hanging="{hanging}"')
        if first_line is not None: a.append(f'w:firstLine="{first_line}"')
        p.append(f'<w:ind {" ".join(a)}/>')
    if contextual: p.append("<w:contextualSpacing/>")
    if jc: p.append(f'<w:jc w:val="{jc}"/>')
    return "".join(p)

def style(sid, name, kind="paragraph", based="Normal", nxt=None, ppr="", rpr="",
          custom=False, quick=True, link=None):
    a = [f'w:type="{kind}"', f'w:styleId="{sid}"']
    if custom: a.insert(1, 'w:customStyle="1"')
    x = [f'<w:style {" ".join(a)}><w:name w:val="{name}"/>']
    if based:  x.append(f'<w:basedOn w:val="{based}"/>')
    if nxt:    x.append(f'<w:next w:val="{nxt}"/>')
    if link:   x.append(f'<w:link w:val="{link}"/>')
    if quick:  x.append("<w:qFormat/>")
    if ppr:    x.append(f"<w:pPr>{ppr}</w:pPr>")
    if rpr:    x.append(f"<w:rPr>{rpr}</w:rPr>")
    x.append("</w:style>")
    return "".join(x)

# ---------------------------------------------------------------- styles.xml
def title_block(t):
    """Title, Subtitle, Author and Date, as one visual unit per title treatment."""
    if t.title_kind == "band":
        skin = dict(shade=t.band, borders=border("top", t.band, space=6) +
                    border("left", t.accent, sz=24, space=8) +
                    border("bottom", t.band, space=6) + border("right", t.band, space=8),
                    ind=inset(8, 24), right=HAIR)
        title_c, sub_c, meta_c, name_c = t.accent, t.muted, t.muted, t.ink
    elif t.title_kind == "reverse":
        skin = dict(shade=t.accent, borders=pad(t.accent, x=10, y=8),
                    ind=inset(10, 2), right=inset(10, 2))
        title_c, sub_c, meta_c, name_c = "FFFFFF", "F2E4E7", "EBD6DA", "FFFFFF"
    elif t.title_kind == "rule":
        skin = dict(borders="")
        title_c, sub_c, meta_c, name_c = t.accent, t.muted, t.muted, t.ink
    elif t.title_kind == "editorial":
        skin = dict(borders="")
        title_c, sub_c, meta_c, name_c = t.ink, t.accent, t.muted, t.ink
    else:                                        # open, plain
        skin = dict(borders="")
        title_c, sub_c, meta_c, name_c = t.ink, t.muted, t.muted, t.ink
    shade, skin_edges = skin.get("shade"), skin["borders"]
    box = dict(shade=shade, ind=skin.get("ind"), right=skin.get("right"))

    title_rule = ""
    if t.title_kind == "rule":
        title_rule = border("top", t.accent, sz=24, space=10)
    elif t.title_kind == "plain":
        title_rule = border("bottom", t.rule, space=4)
    elif t.title_kind == "editorial":
        title_rule = border("bottom", t.rule, sz=12, space=8, style="thickThinSmallGap")
    title_line = 252 if t.title_kind == "editorial" else 240
    sub_size = 22 if t.title_kind == "editorial" else 24
    date_rule = border("bottom", t.hair, space=8) if t.title_kind == "editorial" else ""
    s = [style("Title", "Title", nxt="Subtitle", link="TitleChar",
               ppr=para(before=0, after=120 if t.title_kind == "editorial" else 60,
                        line=title_line, keep_next=True, **box, hyphenate=False,
                        borders=skin_edges + title_rule),
               rpr=font(t.display, t.title_size, title_c,
                        bold=t.title_kind not in ("open", "plain", "editorial"))),
         style("TitleChar", "Title Char", kind="character", based="DefaultParagraphFont",
               quick=False, rpr=font(t.display, t.title_size, title_c)),
         style("Subtitle", "Subtitle", nxt="Author", link="SubtitleChar",
               ppr=para(before=0, after=140 if t.title_kind == "editorial" else 160,
                        keep_next=True, **box, hyphenate=False, borders=skin_edges),
               rpr=font(t.sans, sub_size, sub_c,
                        italic=t.title_kind in ("rule", "editorial"))),
         style("SubtitleChar", "Subtitle Char", kind="character",
               based="DefaultParagraphFont", quick=False, rpr=font(t.sans, sub_size, sub_c)),
         style("Author", "Author", nxt="Date",
               ppr=para(before=0, after=0, keep_next=True, **box,
                        borders=skin_edges + (border("top", t.rule, space=6)
                                              if t.title_kind in ("rule", "open") else "")),
               rpr=font(t.sans, 18, name_c, bold=True)),
         style("Date", "Date", nxt="BodyText",
               ppr=para(before=0, after=180 if t.title_kind == "editorial" else 280,
                        **box, borders=skin_edges + date_rule),
               rpr=font(t.sans, 18, meta_c))]
    return "".join(s)

def heading_styles(t):
    s = []
    for i, h in enumerate(t.heads, start=1):
        bdr = pad(h.shade) if h.shade else ""
        if h.top:
            bdr += border("top", h.top_color or t.accent, sz=h.top, space=6)
        if h.bottom:
            bdr += border("bottom", h.bottom_color or t.accent, sz=h.bottom, space=3)
        numbered = t.numbered and i <= t.numbered_levels
        shift = PAD if h.shade else 0
        stop = number_stop(t, i)
        # A shaded bar moves the number in by its padding, never the text after it.
        hang = stop - shift if (numbered and t.number_hang) else None
        left = stop if hang else (shift or None)
        tabs = f'<w:tab w:val="left" w:pos="{stop + shift}"/>' if i <= 5 else ""
        s.append(style(f"Heading{i}", f"heading {i}", nxt="BodyText",
                       link=f"Heading{i}Char",
                       ppr=para(before=h.before, after=h.after, keep_next=True,
                                hyphenate=False,
                                keep_lines=True, shade=h.shade or None, borders=bdr,
                                numid=HEADING_NUM if numbered else None, ilvl=i - 1,
                                ind=left, hanging=hang, right=shift or None, tabs=tabs),
                       rpr=font(t.display if i == 1 else t.sans, h.size, h.color,
                                bold=h.bold, italic=h.italic, caps=h.caps)))
        s.append(style(f"Heading{i}Char", f"Heading {i} Char", kind="character",
                       based="DefaultParagraphFont", quick=False,
                       rpr=font(t.sans, h.size, h.color, bold=h.bold, italic=h.italic)))
    last = t.heads[-1]
    for n in (7, 8, 9):
        s.append(style(f"Heading{n}", f"heading {n}", based="Heading6", nxt="BodyText",
                       link=f"Heading{n}Char"))
        s.append(style(f"Heading{n}Char", f"Heading {n} Char", kind="character",
                       based="DefaultParagraphFont", quick=False,
                       rpr=font(t.sans, last.size, last.color, italic=True)))
    return "".join(s)

def table_style(t):
    if t.table_kind == "editorial" and t.cols > 1:
        cell = ('<w:tblCellMar><w:top w:w="50" w:type="dxa"/><w:left w:w="36" w:type="dxa"/>'
                '<w:bottom w:w="50" w:type="dxa"/><w:right w:w="36" w:type="dxa"/>'
                "</w:tblCellMar>")
        tbl_sz = t.body_size - 5
        head_sz = t.body_size - 6
    else:
        cell = ('<w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="108" w:type="dxa"/>'
                '<w:bottom w:w="60" w:type="dxa"/><w:right w:w="108" w:type="dxa"/>'
                "</w:tblCellMar>")
        tbl_sz = t.body_size - 2
        head_sz = t.body_size - 3 if t.table_kind == "editorial" else tbl_sz
    if t.table_kind == "grid":
        borders = (border("top", t.accent, sz=12) + border("bottom", t.accent, sz=12) +
                   border("left", t.hair) + border("right", t.hair) +
                   border("insideH", t.hair) + border("insideV", t.hair))
        head = (f'<w:rPr>{font(t.sans, t.body_size - 3, "FFFFFF", bold=True)}</w:rPr>'
                f'<w:tcPr><w:tcBorders>{border("bottom", t.accent, sz=12)}</w:tcBorders>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="{t.accent}"/></w:tcPr>')
        banding = t.zebra
    elif t.table_kind == "hairline":
        borders = (border("top", t.accent, sz=12) + border("bottom", t.accent, sz=12) +
                   border("insideH", t.hair))
        head = (f'<w:rPr>{font(t.sans, t.body_size - 3, t.accent, bold=True)}</w:rPr>'
                f'<w:tcPr><w:tcBorders>{border("bottom", t.accent, sz=8)}'
                "</w:tcBorders></w:tcPr>")
        banding = ""
    elif t.table_kind == "open":
        borders = border("insideH", t.hair)
        head = (f'<w:rPr>{font(t.sans, t.body_size - 2, t.ink, bold=True)}</w:rPr>'
                f'<w:tcPr><w:tcBorders>{border("bottom", t.accent, sz=16)}'
                "</w:tcBorders></w:tcPr>")
        banding = t.zebra
    elif t.table_kind == "wiki":
        # Every cell framed in one grey, the header a step darker than the body fill.
        borders = "".join(border(e, t.rule) for e in
                          ("top", "bottom", "left", "right", "insideH", "insideV"))
        head = (f'<w:rPr>{font(t.sans, t.body_size - 2, t.ink, bold=True)}</w:rPr>'
                f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{t.band}"/></w:tcPr>')
        banding = ""
    elif t.table_kind == "editorial":
        borders = (border("top", t.rule, sz=12) + border("bottom", t.rule, sz=12) +
                   border("insideH", t.hair))
        head = (f'<w:rPr>{font(t.sans, head_sz, t.accent_dark, bold=True)}</w:rPr>'
                f'<w:tcPr><w:tcBorders>{border("bottom", t.rule, sz=6)}</w:tcBorders>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="{t.soft}"/></w:tcPr>')
        banding = ""
    else:                                        # dark header band
        borders = border("insideH", t.hair) + border("bottom", t.accent, sz=12)
        head = (f'<w:rPr>{font(t.sans, t.body_size - 3, "FFFFFF", bold=True)}</w:rPr>'
                f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{t.accent_dark}"/>'
                "</w:tcPr>")
        banding = ""
    band_pr = ('<w:tblStylePr w:type="band1Horz"><w:tcPr>'
               f'<w:shd w:val="clear" w:color="auto" w:fill="{banding}"/>'
               "</w:tcPr></w:tblStylePr>") if banding else ""
    body_fill = (f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{t.zebra}"/></w:tcPr>'
                 if t.table_kind == "wiki" else "")
    total_rule = t.rule if t.table_kind == "wiki" else t.accent
    return ('<w:style w:type="table" w:styleId="Table"><w:name w:val="Table"/>'
            '<w:basedOn w:val="TableNormal"/><w:qFormat/>'
            f'<w:pPr>{para(after=0, line=240, hyphenate=t.table_kind != "editorial")}</w:pPr>'
            f'<w:rPr>{font(t.sans, tbl_sz, t.ink)}</w:rPr>'
            f"<w:tblPr><w:tblBorders>{edges(borders)}</w:tblBorders>{cell}</w:tblPr>{body_fill}"
            f'<w:tblStylePr w:type="firstRow"><w:pPr><w:keepNext/></w:pPr>{head}'
            "</w:tblStylePr>" + band_pr +
            f'<w:tblStylePr w:type="lastRow"><w:rPr>{font(t.sans, tbl_sz, t.ink, bold=True)}</w:rPr>'
            f'<w:tcPr><w:tcBorders>{border("top", total_rule, sz=12)}</w:tcBorders>'
            f'<w:shd w:val="clear" w:color="auto" w:fill="{t.soft}"/></w:tcPr>'
            "</w:tblStylePr></w:style>"
            '<w:style w:type="table" w:default="1" w:styleId="TableNormal">'
            f"<w:name w:val=\"Normal Table\"/><w:tblPr>{cell}</w:tblPr></w:style>")

def styles_xml(t):
    s = []
    add = s.append
    jc = "both" if t.justify else None

    add(f'<w:docDefaults><w:rPrDefault><w:rPr>{font(t.sans, t.body_size, t.ink)}'
        '<w:lang w:val="en-GB"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
        # Absent, widow control is off: one line of a paragraph could sit alone on a page.
        f'<w:widowControl/>{para(after=t.body_after, line=t.body_line)}'
        '</w:pPr></w:pPrDefault></w:docDefaults>')
    add('<w:latentStyles w:defLockedState="0" w:defUIPriority="0" w:defSemiHidden="0"'
        ' w:defUnhideWhenUsed="0" w:defQFormat="0" w:count="276"/>')
    add('<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
        '<w:name w:val="Normal"/><w:qFormat/></w:style>')
    add('<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont">'
        '<w:name w:val="Default Paragraph Font"/></w:style>')

    no_ind = 0 if t.body_indent else None
    add(style("BodyText", "Body Text", nxt="BodyText",
              ppr=para(after=t.body_after, line=t.body_line, jc=jc,
                       first_line=t.body_indent or None)))
    add(style("FirstParagraph", "First Paragraph", based="BodyText", nxt="BodyText",
              ppr=para(first_line=0) if t.body_indent else ""))
    add(style("Compact", "Compact", based="BodyText",
              ppr=para(after=40, line=t.body_line, jc=None, first_line=no_ind)))

    add(title_block(t))
    add(style("AbstractTitle", "Abstract Title", nxt="Abstract",
              ppr=para(before=240, after=60, keep_next=True),
              rpr=font(t.sans, t.body_size - 1, t.accent, bold=True, caps=True, track=20)))
    add(style("Abstract", "Abstract", based="BodyText", nxt="BodyText",
              ppr=para(after=160, ind=int(0.5 * CM), line=t.body_line, first_line=no_ind),
              rpr=font(t.sans, t.body_size - 1, t.muted)))

    add(heading_styles(t))

    if t.callout_kind == "frame":
        add(style("BlockText", "Block Text", based="BodyText", nxt="BodyText",
                  ppr=para(before=140, after=140, ind=int(0.35 * CM), line=t.body_line,
                           jc=None, first_line=no_ind,
                           borders=border("left", t.accent, sz=12, space=8)),
                  rpr=font(t.sans, t.body_size, t.accent_dark, italic=True)))
    else:
        quote_shade = t.band if t.table_kind in ("grid", "hairline") else None
        add(style("BlockText", "Block Text", based="BodyText", nxt="BodyText",
                  ppr=para(before=160, after=160, ind=int(0.4 * CM), shade=quote_shade,
                           line=t.body_line, jc=None, first_line=no_ind,
                           borders=border("left", t.accent, sz=18, space=8)),
                  rpr=font(t.sans, t.body_size + 1, t.accent_dark, italic=True)))
    add(style("FootnoteBlockText", "Footnote Block Text", based="BlockText"))
    add(style("DefinitionTerm", "Definition Term", nxt="Definition",
              ppr=para(before=140, after=0, keep_next=True),
              rpr=font(t.sans, t.body_size, t.accent, bold=True)))
    add(style("Definition", "Definition", based="BodyText", nxt="BodyText",
              ppr=para(after=100, ind=int(0.7 * CM), line=t.body_line, first_line=no_ind,
                       borders=border("bottom", t.hair, space=3))))

    # One caption face for tables and figures; only the spacing differs.
    add(style("Caption", "Caption", nxt="BodyText", ppr=para(before=60, after=200),
              rpr=font(t.sans, t.body_size - 2, t.accent, bold=True)))
    add(style("TableCaption", "Table Caption", based="Caption", nxt="BodyText",
              ppr=para(before=160, after=60, keep_next=True)))
    add(style("ImageCaption", "Image Caption", based="Caption", nxt="BodyText",
              ppr=para(before=60, after=200)))
    add(style("Figure", "Figure", based="BodyText", nxt="ImageCaption",
              ppr=para(before=140, after=60, keep_next=True, jc=None, first_line=no_ind)))
    add(style("CaptionedFigure", "Captioned Figure", based="BodyText", nxt="BodyText",
              ppr=para(before=140, after=200, keep_next=True, jc=None, first_line=no_ind)))

    if t.code_kind == "box":
        code_border = "".join(border(e, t.hair, space=6 if e in ("top", "bottom") else 8)
                              for e in EDGES[:4])
        code_ind = HAIR
    else:
        code_border = pad(t.code_bg, x=8, y=6) + border("left", t.accent, sz=18, space=8)
        code_ind = BAR
    # Space outside the panel only: contextual spacing drops it between its own lines.
    code_gap = 160
    code_sz = t.body_size - 5 if t.cols > 1 else t.body_size - 3
    add(style("SourceCode", "Source Code", nxt="BodyText", custom=True,
              ppr=para(before=code_gap, after=code_gap, line=240, shade=t.code_bg,
                       wrap=t.cols > 1, hyphenate=False, borders=code_border,
                       keep_lines=True, contextual=True,
                       ind=code_ind, right=HAIR if t.code_kind == "box" else PAD),
              rpr=font(t.mono, code_sz, t.code_fg, literal=True)))
    add(style("VerbatimChar", "Verbatim Char", kind="character",
              based="DefaultParagraphFont", custom=True,
              rpr=font(t.mono, t.body_size - 2, t.ink, shade=t.code_bg, literal=True)))
    palette = code_palette(t)
    groups = [
        ("keyword", ["KeywordTok", "ControlFlowTok", "ImportTok"]),
        ("type", ["DataTypeTok"]),
        ("number", ["DecValTok", "BaseNTok", "FloatTok", "ConstantTok", "SpecialCharTok",
                    "AttributeTok", "PreprocessorTok", "WarningTok"]),
        ("string", ["StringTok", "CharTok", "VerbatimStringTok", "SpecialStringTok"]),
        ("comment", ["CommentTok", "CommentVarTok", "DocumentationTok", "AnnotationTok",
                     "InformationTok", "RegionMarkerTok"]),
        ("function", ["FunctionTok", "BuiltInTok", "ExtensionTok"]),
        ("plain", ["NormalTok", "OperatorTok", "VariableTok", "OtherTok"]),
        ("alert", ["AlertTok", "ErrorTok"]),
    ]
    for role, ids in groups:
        color, bold = palette[role]
        italic = role == "comment"
        for sid in ids:
            add(style(sid, sid, kind="character", based="DefaultParagraphFont",
                      quick=False, custom=True,
                      rpr=font(t.mono, code_sz, color, bold=bold, italic=italic,
                               literal=True)))

    add(style("FootnoteText", "Footnote Text", nxt="FootnoteText",
              ppr=para(after=40, line=240), rpr=font(t.sans, t.body_size - 4, t.muted)))
    add(style("FootnoteReference", "Footnote Reference", kind="character",
              based="DefaultParagraphFont", quick=False,
              # No size: superscript already shrinks the mark, and an explicit small
              # size shrank it twice. It now follows the paragraph it sits in.
              rpr=font(t.sans, None, t.accent, bold=True, vert="superscript")))
    add(style("Hyperlink", "Hyperlink", kind="character", based="DefaultParagraphFont",
              quick=False, rpr=font(t.sans, None, t.accent, underline=True)))
    add(style("SectionNumber", "Section Number", kind="character",
              based="DefaultParagraphFont", quick=False))
    add(style("Bibliography", "Bibliography", based="BodyText",
              ppr=para(after=100, ind=int(0.7 * CM), hanging=int(0.7 * CM),
                       first_line=no_ind)))

    add(style("TOCHeading", "TOC Heading", nxt="BodyText",
              ppr=para(before=240, after=120, keep_next=True,
                       borders=border("bottom", t.accent, sz=8, space=3)),
              rpr=font(t.display, t.body_size + 4, t.accent, bold=True, caps=True, track=24)))
    dot = f'<w:tab w:val="right" w:leader="dot" w:pos="{t.col_w}"/>'
    # Level 1 stands out by colour and space, not weight: a bold entry drew a bold
    # dot leader across the page.
    for n, (ind, col, before) in enumerate([(0, t.ink, 80), (int(0.6 * CM), t.muted, 0),
                                            (int(1.2 * CM), t.muted, 0)], start=1):
        add(style(f"TOC{n}", f"toc {n}", nxt="BodyText", quick=False,
                  ppr=para(before=before, after=40, ind=ind, tabs=dot),
                  rpr=font(t.sans, t.body_size - 1, col)))

    tabs = f'<w:tab w:val="right" w:pos="{t.text_w}"/>'
    if t.header_kind == "editorial":
        # Bottom rule is drawn by the two-column header table so wrapped titles stay above it.
        add(style("Header", "header", nxt="BodyText", quick=False,
                  ppr=para(after=0, tabs=tabs),
                  rpr=font(t.sans, EDITORIAL_HDR_SIZE, t.ink, italic=True)))
        add(style("Footer", "footer", nxt="BodyText", quick=False,
                  ppr=para(after=0, tabs=tabs),
                  rpr=font(t.sans, EDITORIAL_HDR_SIZE, t.muted)))
    else:
        add(style("Header", "header", nxt="BodyText", quick=False,
                  ppr=para(after=0, tabs=tabs),
                  rpr=font(t.sans, t.body_size - 5, t.muted, track=14)))
        add(style("Footer", "footer", nxt="BodyText", quick=False,
                  ppr=para(after=0, tabs=tabs,
                           borders=border("top", t.accent, sz=12, space=4)),
                  rpr=font(t.sans, t.body_size - 5, t.muted, track=14)))

    if t.callout_kind == "frame":
        frame_note = "".join(border(e, t.rule, sz=6, space=8) for e in EDGES[:4])
        frame_lead = (border("top", t.accent, sz=12, space=8) +
                      "".join(border(e, t.accent, sz=6, space=8) for e in EDGES[1:4]))
        frame_warn = (border("top", t.warn, sz=12, space=8) +
                      "".join(border(e, t.warn, sz=6, space=8) for e in EDGES[1:4]))
        add(style("Lead", "Lead", based="BodyText", nxt="BodyText", custom=True,
                  ppr=para(before=180, after=180, shade=t.soft, jc=None, hyphenate=False,
                           ind=FRAME, right=FRAME, first_line=no_ind, borders=frame_lead),
                  rpr=font(t.sans, t.body_size, t.ink, bold=True)))
        add(style("Note", "Note", based="BodyText", nxt="BodyText", custom=True,
                  ppr=para(before=180, after=180, jc=None, hyphenate=False,
                           ind=FRAME, right=FRAME, first_line=no_ind, borders=frame_note),
                  rpr=font(t.sans, t.body_size - 1, t.ink)))
        add(style("Caution", "Caution", based="Note", nxt="BodyText", custom=True,
                  ppr=para(before=180, after=180, shade=t.warn_soft, jc=None,
                           hyphenate=False, ind=FRAME, right=FRAME, first_line=no_ind,
                           borders=frame_warn)))
    else:
        add(style("Lead", "Lead", based="BodyText", nxt="BodyText", custom=True,
                  ppr=para(before=200, after=200, shade=t.warn_soft, jc=None,
                           hyphenate=False, ind=BAR, right=PAD, first_line=no_ind,
                           borders=pad(t.warn_soft) +
                                   border("left", t.warn, sz=18, space=8)),
                  rpr=font(t.sans, t.body_size, t.ink, bold=True)))
        add(style("Note", "Note", based="BodyText", nxt="BodyText", custom=True,
                  ppr=para(before=200, after=200, shade=t.soft, jc=None, hyphenate=False,
                           ind=BAR, right=PAD, first_line=no_ind,
                           borders=pad(t.soft) + border("left", t.accent, sz=18, space=8)),
                  rpr=font(t.sans, t.body_size - 1, t.ink)))
        add(style("Caution", "Caution", based="Note", nxt="BodyText", custom=True,
                  ppr=para(before=200, after=200, shade=t.warn_soft, jc=None,
                           hyphenate=False, ind=BAR, right=PAD, first_line=no_ind,
                           borders=pad(t.warn_soft) +
                                   border("left", t.warn, sz=18, space=8))))
    add(style("SourceNote", "Source Note", based="BodyText", nxt="BodyText", custom=True,
              ppr=para(before=0, after=160, jc=None, first_line=no_ind),
              rpr=font(t.sans, t.body_size - 4, t.muted)))

    if t.numbered:
        add(numbering_style())
    add(table_style(t))
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:styles {W} {R}>'
            + "".join(s) + "</w:styles>")

# ---------------------------------------------------------------- numbering.xml
# Word keeps style-linked numbering only when it is written the way Word writes it:
# a numbering style, the list definition that declares it, and a second definition that
# points back at it. Heading styles then reference the second one. Without this pair
# Word drops the numbering from the heading styles the first time the file is saved.
LIST_STYLE_ID = "HeadingNumbers"
LIST_DEF_NUM = 42          # carries the levels, owned by the numbering style
HEADING_NUM = 45           # what the heading styles reference
NUMBERED_LEVELS = 3        # deeper numbers, such as 1.1.1.1.1, read as noise
NUMBER_HANG = int(1.5 * CM)
EDITORIAL_NUM_HANG = int(0.95 * CM)
EDITORIAL_NUM_SIZE = 34    # 17 pt pine-green regular lining numeral beside 11.5 pt bold H1

def number_stop(t, level):
    """Where heading text starts after its number. With a hanging indent, one position
    for every level keeps the text of all headings on one edge."""
    if t.number_kind == "editorial":
        return EDITORIAL_NUM_HANG
    return NUMBER_HANG if t.number_hang else int((0.7 + 0.35 * level) * CM)

def heading_numbering(t):
    """Multilevel list bound to the numbered heading levels, in Word's own linked-style
    form."""
    lv = []
    for i in range(t.numbered_levels):
        fmt = ".".join(f"%{n + 1}" for n in range(i + 1))
        num_fmt = "decimalZero" if t.number_kind == "editorial" else "decimal"
        hang = (EDITORIAL_NUM_HANG if t.number_kind == "editorial"
                else (NUMBER_HANG if t.number_hang else 0))
        shift = PAD if t.heads[i].shade else 0
        suff = "tab" if t.number_hang else "space"
        ind = (f'<w:pPr><w:ind w:left="{hang}" w:hanging="{hang - shift}"/></w:pPr>'
               if hang else "")
        lvl_rpr = (f'<w:rPr>{font(t.display, EDITORIAL_NUM_SIZE, t.accent, unbold=True)}'
                   "</w:rPr>" if t.number_kind == "editorial" else "")
        lv.append(f'<w:lvl w:ilvl="{i}" w:tentative="0"><w:start w:val="1"/>'
                  f'<w:numFmt w:val="{num_fmt}"/><w:pStyle w:val="Heading{i + 1}"/>'
                  f'<w:suff w:val="{suff}"/><w:lvlText w:val="{fmt}"/>'
                  f'<w:lvlJc w:val="left"/>{ind}{lvl_rpr}</w:lvl>')
    for i in range(t.numbered_levels, 9):
        lv.append(f'<w:lvl w:ilvl="{i}" w:tentative="0"><w:start w:val="1"/>'
                  '<w:numFmt w:val="none"/><w:lvlText w:val=""/>'
                  '<w:lvlJc w:val="left"/></w:lvl>')
    return (f'<w:abstractNum w:abstractNumId="{LIST_DEF_NUM}">'
            '<w:nsid w:val="2A4B6C10"/><w:multiLevelType w:val="multilevel"/>'
            f'<w:tmpl w:val="0409001D"/><w:styleLink w:val="{LIST_STYLE_ID}"/>'
            + "".join(lv) + "</w:abstractNum>"
            f'<w:abstractNum w:abstractNumId="{HEADING_NUM}">'
            '<w:nsid w:val="2A4B6C11"/><w:multiLevelType w:val="multilevel"/>'
            f'<w:tmpl w:val="0409001D"/><w:numStyleLink w:val="{LIST_STYLE_ID}"/>'
            "</w:abstractNum>"
            f'<w:num w:numId="{LIST_DEF_NUM}"><w:abstractNumId w:val="{LIST_DEF_NUM}"/></w:num>'
            f'<w:num w:numId="{HEADING_NUM}"><w:abstractNumId w:val="{HEADING_NUM}"/></w:num>')

def numbering_style():
    """The numbering style the list definition belongs to. Word requires it to exist."""
    return ('<w:style w:type="numbering" w:styleId="HeadingNumbers">'
            '<w:name w:val="Heading Numbers"/><w:uiPriority w:val="99"/>'
            f'<w:pPr><w:numPr><w:numId w:val="{LIST_DEF_NUM}"/></w:numPr></w:pPr></w:style>')

def list_numbering():
    """Numbering for the specimen lists only. Converted reports use pandoc's own."""
    lv = []
    for i in range(9):
        text = ".".join(f"%{n + 1}" for n in range(min(i + 1, 2))) + "."
        left = 480 + i * 480
        lv.append(f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
                  f'<w:lvlText w:val="{text}"/><w:lvlJc w:val="left"/>'
                  f'<w:pPr><w:ind w:left="{left}" w:hanging="480"/></w:pPr></w:lvl>')
    dec = ('<w:abstractNum w:abstractNumId="43"><w:multiLevelType w:val="multilevel"/>'
           + "".join(lv) + '</w:abstractNum><w:num w:numId="43">'
           '<w:abstractNumId w:val="43"/></w:num>')
    marks = [("", "Symbol"), ("o", "Courier New"), ("", "Wingdings")]
    lv = []
    for i in range(9):
        glyph, fnt = marks[i % 3]
        left = 480 + i * 480
        lv.append(f'<w:lvl w:ilvl="{i}"><w:numFmt w:val="bullet"/>'
                  f'<w:lvlText w:val="{glyph}"/><w:lvlJc w:val="left"/>'
                  f'<w:pPr><w:ind w:left="{left}" w:hanging="480"/></w:pPr>'
                  f'<w:rPr><w:rFonts w:ascii="{fnt}" w:hAnsi="{fnt}" w:hint="default"/>'
                  "</w:rPr></w:lvl>")
    bullet = ('<w:abstractNum w:abstractNumId="44"><w:multiLevelType w:val="multilevel"/>'
              + "".join(lv) + '</w:abstractNum><w:num w:numId="44">'
              '<w:abstractNumId w:val="44"/></w:num>')
    return dec + bullet

# ---------------------------------------------------------------- header, foot, page
HDR_RIGHT_REPORT = int(7.2 * CM)    # holds tracked classification label on one line
HDR_RIGHT_EDITORIAL = int(1.2 * CM) # holds page numeral flush right
HDR_GUTTER = 180                    # gap between wrapped left title and right header cell

def hdr_part_runs(part):
    """Build runs for one (text, field_code, result[, rpr]) header/footer entry."""
    text, field_code, result = part[:3]
    rpr = f"<w:rPr>{part[3]}</w:rPr>" if len(part) > 3 and part[3] else ""
    runs = []
    if text:
        runs.append(f'<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>')
    if field_code:
        # Put rPr on field control and instruction runs too so recalculated fields
        # keep their styling in both Word and LibreOffice.
        runs.append(f'<w:r>{rpr}<w:fldChar w:fldCharType="begin"/></w:r>'
                    f'<w:r>{rpr}<w:instrText xml:space="preserve">{esc(field_code)}</w:instrText></w:r>'
                    f'<w:r>{rpr}<w:fldChar w:fldCharType="separate"/></w:r>'
                    f'<w:r>{rpr}<w:t xml:space="preserve">{esc(result)}</w:t></w:r>'
                    f'<w:r>{rpr}<w:fldChar w:fldCharType="end"/></w:r>')
    return "".join(runs)

def hdr_table_xml(t, left_part, right_part, right_w, rule_color, rule_sz):
    """Fixed two-column header table so long titles wrap in column one and never push
    the right-hand classification or page numeral past the right margin."""
    left_w = t.text_w - right_w
    none_bdr = "".join(f'<w:{e} w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                       for e in EDGES if e != "bottom")
    bdr = edges(none_bdr + border("bottom", rule_color, sz=rule_sz))
    tbl_mar = ('<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
               '<w:bottom w:w="80" w:type="dxa"/><w:right w:w="0" w:type="dxa"/>'
               "</w:tblCellMar>")
    left_cell = (f'<w:tc><w:tcPr><w:tcW w:w="{left_w}" w:type="dxa"/>'
                 f'<w:tcMar><w:right w:w="{HDR_GUTTER}" w:type="dxa"/></w:tcMar>'
                 '<w:vAlign w:val="bottom"/></w:tcPr>'
                 f'<w:p><w:pPr><w:pStyle w:val="Header"/><w:suppressAutoHyphens/></w:pPr>'
                 f'{hdr_part_runs(left_part)}</w:p></w:tc>')
    right_cell = (f'<w:tc><w:tcPr><w:tcW w:w="{right_w}" w:type="dxa"/>'
                  '<w:vAlign w:val="bottom"/></w:tcPr>'
                  '<w:p><w:pPr><w:pStyle w:val="Header"/><w:suppressAutoHyphens/>'
                  '<w:jc w:val="right"/></w:pPr>'
                  f'{hdr_part_runs(right_part)}</w:p></w:tc>')
    # OOXML requires a header part to end with a paragraph; collapse it to 1 pt so no
    # extra gap appears below the rule.
    tail = ('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>'
            '<w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr></w:pPr></w:p>')
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:hdr {W} {R}>'
            f'<w:tbl><w:tblPr><w:tblW w:w="{t.text_w}" w:type="dxa"/>'
            f'<w:tblBorders>{bdr}</w:tblBorders><w:tblLayout w:type="fixed"/>{tbl_mar}</w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{left_w}"/><w:gridCol w:w="{right_w}"/></w:tblGrid>'
            f'<w:tr>{left_cell}{right_cell}</w:tr></w:tbl>{tail}</w:hdr>')

def ftr_xml(right_part):
    """Single-line right-aligned footer."""
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:ftr {W} {R}>'
            '<w:p><w:pPr><w:pStyle w:val="Footer"/><w:jc w:val="right"/></w:pPr>'
            f'{hdr_part_runs(right_part)}</w:p></w:ftr>')

def sect_pr(t):
    hdr_refs = '<w:headerReference r:id="rIdHeader" w:type="default"/>'
    if t.header_kind == "editorial":
        hdr_refs += '<w:headerReference r:id="rIdHeaderFirst" w:type="first"/>'
        ftr_refs = ""
        title_pg = "<w:titlePg/>"
    else:
        ftr_refs = '<w:footerReference r:id="rIdFooter" w:type="default"/>'
        title_pg = ""
    if t.cols > 1:
        sep = ' w:sep="1"' if t.col_sep else ""
        cols_xml = f'<w:cols w:num="{t.cols}" w:space="{t.col_space}"{sep}/>'
    else:
        cols_xml = '<w:cols w:space="708"/>'
    hdr_mar = int(0.75 * CM) if t.margin_y < int(1.8 * CM) else int(1.1 * CM)
    # Continuous section type is a no-op alone, and lets a Lua filter prepend a
    # one-column opening section so the two-column body starts on page one.
    sec_type = '<w:type w:val="continuous"/>' if t.cols > 1 else ""
    return ('<w:sectPr>'
            f'{hdr_refs}{ftr_refs}'
            '<w:footnotePr><w:numRestart w:val="continuous"/></w:footnotePr>'
            f'{sec_type}'
            f'<w:pgSz w:w="{PAGE_W}" w:h="{PAGE_H}"/>'
            f'<w:pgMar w:top="{t.margin_y}" w:right="{t.margin_x}" w:bottom="{t.margin_y}" '
            f'w:left="{t.margin_x}" w:header="{hdr_mar}" w:footer="{hdr_mar}" '
            f'w:gutter="0"/>{cols_xml}{title_pg}<w:docGrid w:linePitch="360"/></w:sectPr>')

# ---------------------------------------------------------------- specimen body
def esc(x):
    return x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def run(text, rstyle=None, bold=False):
    rpr = ""
    if rstyle or bold:
        rpr = "<w:rPr>" + (f'<w:rStyle w:val="{rstyle}"/>' if rstyle else "") \
              + ("<w:b/>" if bold else "") + "</w:rPr>"
    return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>'

def p(sid, runs, ppr=""):
    body = runs if isinstance(runs, str) else "".join(runs)
    return f'<w:p><w:pPr><w:pStyle w:val="{sid}"/>{ppr}</w:pPr>{body}</w:p>'

def li(text, numid, ilvl=0):
    return p("Compact", run(text),
             f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="{numid}"/></w:numPr>')

def toc_line(level, text, page):
    return p(f"TOC{level}", run(text) + "<w:r><w:tab/></w:r>" + run(page))

def specimen_table(t):
    weights = [16, 16, 17, 16, 16, 19] if t.cols > 1 else [17, 15, 15, 17, 14, 18]
    widths = [round(t.col_w * w / sum(weights)) for w in weights]
    widths[-1] += t.col_w - sum(widths)
    rows = [(("Region", "Volume (m)", "Revenue", "Cost per txn", "Change", "Status"), True),
            (("Northern", "412.8", "1,204.5", "0.284", "−8.1%", "Complete"), False),
            (("Eastern", "318.2", "987.1", "0.311", "−5.2%", "In progress"), False),
            (("Southern", "204.6", "612.4", "0.377", "+1.9%", "Under review"), False),
            (("Western", "289.9", "845.0", "0.298", "−6.8%", "Complete"), False),
            (("Group", "1,225.5", "3,649.0", "0.312", "−6.4%", "—"), False)]
    out = []
    for values, head in rows:
        cells = []
        for i, (v, w_) in enumerate(zip(values, widths)):
            jc = '<w:jc w:val="right"/>' if 1 <= i <= 4 else ""
            cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{w_}" w:type="dxa"/></w:tcPr>'
                         f'{p("Compact", run(v), jc)}</w:tc>')
        trpr = '<w:trPr><w:tblHeader w:val="on"/></w:trPr>' if head else ""
        out.append(f"<w:tr>{trpr}{''.join(cells)}</w:tr>")
    grid = "".join(f'<w:gridCol w:w="{w_}"/>' for w_ in widths)
    return ('<w:tbl><w:tblPr><w:tblStyle w:val="Table"/>'
            f'<w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            '<w:tblLook w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0"'
            ' w:noHBand="0" w:noVBand="1" w:val="0020"/></w:tblPr>'
            f"<w:tblGrid>{grid}</w:tblGrid>" + "".join(out) + "</w:tbl>")

def specimen_code():
    lines = [[("SELECT", "KeywordTok"), (" region,", None)],
             [("       SUM", "FunctionTok"), ("(weighted_cost) / ", None),
              ("NULLIF", "FunctionTok"), ("(", None), ("SUM", "FunctionTok"),
              ("(settled_volume), ", None), ("0", "DecValTok"), (")", None)],
             [("         AS", "KeywordTok"), (" cost_per_txn", None)],
             [("  FROM", "KeywordTok"), (" ledger.settlement_fact", None)],
             [(" WHERE", "KeywordTok"), (" period ", None), ("BETWEEN", "KeywordTok"),
              (" ", None), ("'2025-09-01'", "StringTok"), (" ", None),
              ("AND", "KeywordTok"), (" ", None), ("'2026-08-31'", "StringTok")],
             [("   AND", "KeywordTok"), (" amount >= ", None), ("25000", "DecValTok"),
              ("   ", None), ("-- materiality threshold", "CommentTok")],
             [(" GROUP BY", "KeywordTok"), (" region", None)],
             [(" ORDER BY", "KeywordTok"), (" cost_per_txn ", None),
              ("DESC", "KeywordTok"), (";", None)]]
    return "".join(p("SourceCode", [run(txt, st) for txt, st in line]) for line in lines)

def specimen_equation(t):
    def mr(x):
        return f"<m:r><m:t>{esc(x)}</m:t></m:r>"
    if t.cols > 1:
        frac = ("<m:f><m:fPr><m:ctrlPr/></m:fPr>"
                f"<m:num>{mr('allocated cost')}</m:num>"
                f"<m:den>{mr('volume × (1 − γ)')}</m:den></m:f>")
        lhs = "c = "
    else:
        frac = ("<m:f><m:fPr><m:ctrlPr/></m:fPr>"
                f"<m:num>{mr('allocated cost')}</m:num>"
                f"<m:den>{mr('settled volume × (1 − seasonal factor)')}</m:den></m:f>")
        lhs = "cost per transaction = "
    return ('<w:p><w:pPr><w:pStyle w:val="BodyText"/></w:pPr><m:oMathPara><m:oMath>'
            f"{mr(lhs)}{frac}</m:oMath></m:oMathPara></w:p>")

def specimen_figure(t):
    """Direct formatting, not a style: an image in a real report must stay unboxed."""
    box = (f'<w:pBdr>{border("top", t.hair, space=28)}{border("left", t.hair, space=8)}'
           f'{border("bottom", t.hair, space=28)}{border("right", t.hair, space=8)}</w:pBdr>'
           f'<w:shd w:val="clear" w:color="auto" w:fill="{t.band}"/>'
           f'<w:ind w:left="{HAIR}" w:right="{HAIR}"/><w:jc w:val="center"/>')
    txt = ('<w:r><w:rPr>' + font(t.mono, t.body_size - 4, t.muted) + "</w:rPr>"
           '<w:t xml:space="preserve">CHART OR PHOTOGRAPH — an image sits here, '
           'unframed, at the width of the text</w:t></w:r>')
    return f'<w:p><w:pPr><w:pStyle w:val="CaptionedFigure"/>{box}</w:pPr>{txt}</w:p>'

def specimen_document(t):
    b = []
    add = b.append
    add(p("Title", run("Operational Resilience and Capital Efficiency")))
    add(p("Subtitle", run("Consolidated findings for fiscal year 2026 across the four "
                          "operating regions")))
    add(p("Author", run("Strategy & Analytics")))
    add(p("Date", run("21 September 2026")))

    add(p("AbstractTitle", run("Abstract")))
    add(p("Abstract", run("The group completed the year with a stable cost base and an "
                          "improved capital position. Throughput increased in three of the "
                          "four regions, and the cost per transaction decreased by 6.4 per "
                          "cent.")))
    add(p("TOCHeading", run("Table of Contents")))
    add(toc_line(1, "Executive summary", "3"))
    add(toc_line(2, "Method and scope", "5"))
    add(toc_line(3, "Data sources", "6"))
    add(p("SourceNote", run("The entries above are specimen text. A converted report "
                            "carries a live field here; update it in Word with F9.")))

    add(p("Heading1", run("Executive summary")))
    add(p("FirstParagraph", run("The group completed the year with a stable cost base and "
                                "an improved capital position. Throughput increased in three "
                                "of the four regions, while the cost per transaction "
                                "decreased by 6.4 per cent.")))
    add(p("BodyText", run("Two conditions limit the conclusions. First, the reconciliation "
                          "of the Southern region ledger was not complete at the reporting "
                          "date. Second, the new settlement platform was live for only seven "
                          "months, so the annualised figures are estimates.")))
    add(p("Lead", run("Recommendation: approve the second phase of the platform migration "
                      "and release the contingency reserve of 12.4 million.")))

    add(p("Heading2", run("Method and scope")))
    add(p("FirstParagraph", run("The analysis covers all entities consolidated at 31 August "
                                "2026. Transactions below the materiality threshold of "
                                "25,000 were excluded, except where they formed part of a "
                                "recurring series.")))
    add(p("Heading3", run("Data sources")))
    add(p("FirstParagraph", [run("Three systems supplied the primary records. Where the "
                                 "systems disagreed, the general ledger was used as the "
                                 "reference. Manual adjustments are identified with the "
                                 "marker "),
                             run("ADJ-", "VerbatimChar"),
                             run(" followed by the sequence number."),
                             '<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr>'
                             '<w:footnoteReference w:id="31"/></w:r>']))
    add(p("Heading4", run("Reconciliation procedure")))
    add(p("FirstParagraph", run("Each regional controller confirmed the closing balance in "
                                "writing. The confirmation was matched against the automated "
                                "extract before the figures entered this report.")))
    add(p("Heading5", run("Exception handling")))
    add(p("FirstParagraph", run("An exception was raised when the difference was more than "
                                "0.5 per cent of the regional total. Fourteen exceptions "
                                "were raised, and twelve were closed before the reporting "
                                "date.")))
    add(p("Heading6", run("Residual items")))
    add(p("FirstParagraph", run("The two open items relate to a currency translation in the "
                                "Southern region and to an unposted supplier credit.")))

    add(p("Heading2", run("Findings")))
    add(p("FirstParagraph", run("The review produced four findings. They are given in order "
                                "of financial effect.")))
    add(li("Settlement cycles decreased from four days to one day in the regions that use "
           "the new platform.", 44, 0))
    add(li("Northern region: full migration completed in March.", 44, 1))
    add(li("Eastern region: partial migration, two legacy queues remain.", 44, 1))
    add(li("Manual intervention rates stay above target in high-value corridors.", 44, 0))
    add(li("Vendor concentration increased. One supplier now provides 38 per cent of "
           "processing capacity.", 44, 0))
    add(p("BodyText", run("The proposed actions follow the same order.")))
    add(li("Complete the Eastern region migration before the end of the first quarter.", 43, 0))
    add(li("Decommission the legacy queues.", 43, 1))
    add(li("Transfer the reconciliation rules to the new engine.", 43, 1))
    add(li("Introduce a second processing supplier for corridors above 50 million per "
           "month.", 43, 0))
    add(li("Rehearse the ledger recovery procedure each quarter.", 43, 0))

    add(p("DefinitionTerm", run("Cost per transaction")))
    add(p("Definition", run("Total processing cost divided by the number of settled "
                            "transactions in the period.")))
    add(p("DefinitionTerm", run("Recovery time objective")))
    add(p("Definition", run("The maximum time permitted between the loss of a service and "
                            "its return to operation.")))
    add(p("BlockText", run("The control environment is adequate for the current volume. It "
                           "will not be adequate at twice the current volume without further "
                           "automation.")))
    add(p("Note", [run("Note. ", bold=True),
                   run("The figures in this section are unaudited. The audited figures will "
                       "be released with the statutory accounts in November.")]))
    add(p("Caution", [run("Caution. ", bold=True),
                      run("Vendor concentration above 35 per cent breaches the group risk "
                          "appetite statement and needs board acknowledgement.")]))

    add(p("Heading2", run("Regional performance")))
    add(p("FirstParagraph", run("Table 1 gives the principal measures for each region. "
                                "Amounts are in millions of euro unless stated otherwise.")))
    add(p("TableCaption", run("Table 1 — Principal measures by region, fiscal year 2026")))
    add(specimen_table(t))
    add(p("SourceNote", run("Source: consolidated ledger extract, 31 August 2026. Southern "
                            "region figures are provisional.")))
    add(specimen_figure(t))
    add(p("ImageCaption", run("Figure 1 — Cost per transaction by region, euro per "
                              "settled transaction")))

    add(p("Heading2", run("Model definition")))
    add(p("FirstParagraph", run("The cost per transaction is the ratio of allocated cost to "
                                "settled volume, adjusted for the seasonal factor.")))
    add(specimen_equation(t))

    add(p("Heading2", run("Reproduction of the calculation")))
    add(p("FirstParagraph", [run("The extract is produced with the query below. Run it with "
                                 "the "), run("--reconcile", "VerbatimChar"),
                             run(" flag to include the manual adjustments.")]))
    add(specimen_code())
    add(p("BodyText", [run("The procedure is described in "),
                       run("Method and scope", "Hyperlink"),
                       run(". A verbatim path is written as "),
                       run("/srv/reports/gor-2026/extract.csv", "VerbatimChar"),
                       run(".")]))
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<w:document {W} {R} {M}><w:body>{"".join(b)}{sect_pr(t)}</w:body></w:document>')

SPECIMEN_FOOTNOTES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:footnotes {W} {R}>'
    '<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>'
    '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r>'
    '<w:continuationSeparator/></w:r></w:p></w:footnote>'
    '<w:footnote w:id="31"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr>'
    '<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r>'
    '<w:r><w:t xml:space="preserve"> The Southern region ledger reconciliation was 94 per '
    'cent complete at the reporting date. The residual difference is 1.2 million.</w:t>'
    "</w:r></w:p></w:footnote></w:footnotes>")

# PANOSE and family hints for fallback fonts declared in word/fontTable.xml.
FONT_HINTS = {
    "Arial": ("020B0604020202020204", "swiss"),
    "Cambria": ("02040503050406030204", "roman"),
    "Georgia": ("02040502050405020303", "roman"),
}

def font_table_entries(fallbacks):
    """Font declarations with altName so Word picks a defined fallback when a font is missing."""
    out = []
    for name, alt in fallbacks.items():
        panose, family = FONT_HINTS.get(alt, ("00000000000000000000", "auto"))
        out.append(f'<w:font w:name="{esc(name)}">'
                   f'<w:altName w:val="{esc(alt)}"/>'
                   f'<w:panose1 w:val="{panose}"/>'
                   '<w:charset w:val="00"/>'
                   f'<w:family w:val="{family}"/>'
                   '<w:pitch w:val="variable"/></w:font>')
    return "".join(out)

# ---------------------------------------------------------------- build
def build(t, base_docx):
    work = Path(tempfile.mkdtemp())
    src = work / "ref"
    with zipfile.ZipFile(base_docx) as z:
        z.extractall(src)

    (src / "word/styles.xml").write_text(styles_xml(t), encoding="utf-8")

    if t.font_fallbacks:
        ft = src / "word/fontTable.xml"
        ft.write_text(ft.read_text(encoding="utf-8").replace(
            "</w:fonts>", font_table_entries(t.font_fallbacks) + "</w:fonts>"),
            encoding="utf-8")

    num = (src / "word/numbering.xml").read_text(encoding="utf-8")
    extra = (heading_numbering(t) if t.numbered else "") + list_numbering()
    (src / "word/numbering.xml").write_text(
        num.replace("</w:numbering>", extra + "</w:numbering>"), encoding="utf-8")

    rels_path = src / "word/_rels/document.xml.rels"
    ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ct_path = src / "[Content_Types].xml"
    wml = "application/vnd.openxmlformats-officedocument.wordprocessingml"

    if t.header_kind == "editorial":
        # Running head carries the italic title on the left and a pine-green page numeral
        # on the right; page one stays blank via a separate first-page header.
        pg_rpr = font(t.sans, EDITORIAL_PG_SIZE, t.accent, unitalic=True)
        (src / "word/header1.xml").write_text(
            hdr_table_xml(t, ("", ' STYLEREF "Title" ', "Report title"),
                          ("", " PAGE ", "2", pg_rpr),
                          HDR_RIGHT_EDITORIAL, t.rule, 4),
            encoding="utf-8")
        (src / "word/header2.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:hdr {W} {R}><w:p/></w:hdr>',
            encoding="utf-8")
        extra_rels = (f'<Relationship Id="rIdHeader" Type="{ns}/header" Target="header1.xml"/>'
                      f'<Relationship Id="rIdHeaderFirst" Type="{ns}/header" Target="header2.xml"/>')
        extra_ct = (f'<Override PartName="/word/header1.xml" ContentType="{wml}.header+xml"/>'
                    f'<Override PartName="/word/header2.xml" ContentType="{wml}.header+xml"/>')
    else:
        # The head names the report, from its Title paragraph, and carries the
        # classification once. The foot carries only the page number.
        (src / "word/header1.xml").write_text(
            hdr_table_xml(t, ("", ' STYLEREF "Title" ', "Report title"),
                          ("CONFIDENTIAL — INTERNAL USE ONLY", None, None),
                          HDR_RIGHT_REPORT, t.accent, 12),
            encoding="utf-8")
        (src / "word/footer1.xml").write_text(
            ftr_xml(("PAGE ", " PAGE ", "1")),
            encoding="utf-8")
        extra_rels = (f'<Relationship Id="rIdHeader" Type="{ns}/header" Target="header1.xml"/>'
                      f'<Relationship Id="rIdFooter" Type="{ns}/footer" Target="footer1.xml"/>')
        extra_ct = (f'<Override PartName="/word/header1.xml" ContentType="{wml}.header+xml"/>'
                    f'<Override PartName="/word/footer1.xml" ContentType="{wml}.footer+xml"/>')

    if t.justify:
        # Justified lines without hyphenation open wide gaps between words. Pandoc
        # copies this setting from the reference document into each report.
        settings = src / "word/settings.xml"
        tab_stop = re.search(r"<w:defaultTabStop [^>]*/>", settings.read_text(encoding="utf-8"))
        settings.write_text(settings.read_text(encoding="utf-8").replace(
            tab_stop.group(0), tab_stop.group(0) + "<w:autoHyphenation/>"), encoding="utf-8")

    rels_path.write_text(rels_path.read_text(encoding="utf-8").replace(
        "</Relationships>", extra_rels + "</Relationships>"), encoding="utf-8")

    ct_path.write_text(ct_path.read_text(encoding="utf-8").replace(
        "</Types>", extra_ct + "</Types>"), encoding="utf-8")

    # The body is a specimen of every style. Pandoc reads styles, numbering, page setup
    # and the running head and foot from here, and discards this content.
    (src / "word/document.xml").write_text(specimen_document(t), encoding="utf-8")
    (src / "word/footnotes.xml").write_text(SPECIMEN_FOOTNOTES, encoding="utf-8")

    out = HERE / f"{t.key}-reference.docx"
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(src).as_posix())
    shutil.rmtree(work)
    return out

def main():
    work = Path(tempfile.mkdtemp())
    base = work / "base.docx"
    with base.open("wb") as fh:
        subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"],
                       check=True, stdout=fh)
    for t in THEMES:
        out = build(t, base)
        print(f"built {out.name:28} {t.label}")
    shutil.rmtree(work)

# ---------------------------------------------------------------- the themes
BURGUNDY = dict(accent="8C1D34", accent_dark="5E1323", soft="F7EDEF",
                warn="8A5A00", warn_soft="FDF6EA")

THEMES = [
    Theme(key="foundry", label="C — dense technical, slate blue and amber",
          sans="Calibri", mono="Consolas", display="Calibri",
          accent="21456E", accent_dark="16304F", soft="EEF1F4",
          warn="A35A00", warn_soft="FDF6EE",
          ink="16191D", muted="565C63", rule="B4BAC1", hair="D9DDE1",
          band="EEF1F4", zebra="F7F9FA",
          body_size=21, body_line=240, body_after=100, justify=False,
          numbered=True, number_hang=True, title_kind="band", table_kind="grid",
          code_bg="F4F6F8", code_fg="24292F",
          margin_x=int(2.5 * CM), margin_y=int(2.0 * CM), title_size=40,
          heads=[Head(28, "FFFFFF", shade="21456E", before=360, after=140),
                 Head(24, "21456E", bottom=4, bottom_color="D9DDE1"),
                 Head(21, "16191D", before=240, after=60),
                 Head(20, "565C63", before=200, after=50),
                 Head(19, "565C63", italic=True, before=180, after=40),
                 Head(19, "565C63", bold=False, italic=True, before=160, after=40)]),

    Theme(key="chancery", label="A — classic executive, burgundy and Aptos",
          sans="Aptos", mono="Consolas", display="Aptos Display",
          ink="1A1A1A", muted="5A5F66", rule="C8CDD6", hair="DDD9D6",
          band="F7EDEF", zebra="FAF6F7",
          body_size=22, body_line=276, body_after=120, justify=True,
          numbered=True, number_hang=False, title_kind="rule", table_kind="hairline",
          code_bg="F8F5F5", code_fg="24292F",
          margin_x=int(2.8 * CM), margin_y=int(2.3 * CM), title_size=52,
          heads=[Head(36, "8C1D34", bold=False, bottom=12, before=480, after=180),
                 Head(28, "8C1D34", before=380, after=110),
                 Head(24, "1A1A1A", before=300, after=90),
                 Head(22, "1A1A1A", italic=True, before=260, after=70),
                 Head(20, "5A5F66", caps=True, before=240, after=60),
                 Head(21, "5A5F66", bold=False, italic=True, before=220, after=60)],
          **BURGUNDY),

    Theme(key="meridian", label="B — modern and open, burgundy and Aptos",
          sans="Aptos", mono="Consolas", display="Aptos Display",
          ink="202226", muted="6B7280", rule="E2E5E9", hair="E6E2E2",
          band="F7EDEF", zebra="FBFAFA",
          body_size=22, body_line=312, body_after=200, justify=False,
          numbered=False, number_hang=False, title_kind="open", table_kind="open",
          code_bg="F8F5F5", code_fg="24292F",
          margin_x=int(2.8 * CM), margin_y=int(2.5 * CM), title_size=64,
          heads=[Head(44, "202226", bold=False, bottom=24, before=620, after=200),
                 Head(30, "202226", before=440, after=130),
                 Head(24, "202226", before=340, after=100),
                 Head(22, "202226", before=280, after=80),
                 Head(19, "6B7280", caps=True, before=260, after=70),
                 Head(21, "6B7280", bold=False, italic=True, before=220, after=60)],
          **BURGUNDY),

    Theme(key="atlas", label="D — bold editorial, burgundy and Aptos",
          sans="Aptos", mono="Consolas", display="Aptos Display",
          ink="1B1B1D", muted="6A6A70", rule="D8D5D2", hair="DFDBD8",
          band="F7EDEF", zebra="FAF6F7",
          body_size=22, body_line=292, body_after=140, justify=False,
          numbered=False, number_hang=False, title_kind="reverse", table_kind="dark",
          code_bg="F8F5F5", code_fg="24292F",
          margin_x=int(2.4 * CM), margin_y=int(2.2 * CM), title_size=60,
          # Colour falls with rank: burgundy for H1-H2, ink for H3-H4, grey below.
          heads=[Head(42, "8C1D34", top=24, before=560, after=180),
                 Head(29, "8C1D34", before=420, after=120),
                 Head(23, "2C2C30", before=320, after=90),
                 Head(20, "2C2C30", caps=True, before=280, after=80),
                 Head(20, "6A6A70", before=250, after=70),
                 Head(22, "6A6A70", bold=False, italic=True, before=220, after=60)],
          **BURGUNDY),
]

# Encyclopedic: no colour outside the code panel. Grey carries every rule and fill, and
# the serif face marks the title and top-level headings only.
INK, GREY, RULE = "202122", "54595D", "A2A9B1"
THEMES.append(
    Theme(key="almanac", label="E — formal encyclopedic, monochrome, Georgia and Arial",
          sans="Arial", mono="Consolas", display="Georgia",
          accent=GREY, accent_dark=INK, soft="F8F9FA",
          warn=INK, warn_soft="EAECF0",
          ink=INK, muted=GREY, rule=RULE, hair="C8CCD1",
          band="EAECF0", zebra="F8F9FA",
          body_size=21, body_line=288, body_after=140, justify=False,
          numbered=False, number_hang=False, title_kind="plain", table_kind="wiki",
          code_bg="F8F9FA", code_fg=INK,
          margin_x=int(2.5 * CM), margin_y=int(2.4 * CM), title_size=48,
          heads=[Head(34, INK, bold=False, bottom=4, bottom_color=RULE, before=400, after=120),
                 Head(25, INK, before=300, after=80),
                 Head(22, INK, before=240, after=60),
                 Head(21, INK, before=200, after=40),
                 Head(21, GREY, italic=True, before=180, after=40),
                 Head(21, GREY, bold=False, italic=True, before=160, after=40)],
          code_kind="box",
          code_colors={"keyword": ("1F3F73", True), "string": ("2F6B3A", False),
                       "comment": ("72777D", False), "type": (INK, False),
                       "number": (INK, False), "function": (INK, False),
                       "alert": (INK, True)}))

# Two-column editorial essay: Charter throughout, forest green and crisp black ink,
# vertical column divider, thick-thin title rule, zero-padded green section numbers and
# framed rule boxes.
FOLIO_INK, FOLIO_GREEN, FOLIO_DARK = "141414", "245E48", "173E2F"
THEMES.append(
    Theme(key="folio", label="F — two-column editorial, forest green and Charter",
          sans="Charter", mono="Consolas", display="Charter",
          accent=FOLIO_GREEN, accent_dark=FOLIO_DARK, soft="EFF4F1",
          warn="8A4F16", warn_soft="FAF4EC",
          ink=FOLIO_INK, muted="4D5451", rule="181818", hair="C5CDC9",
          band="E6EFEA", zebra="F6F9F7",
          body_size=20, body_line=288, body_after=80, justify=True,
          numbered=True, number_hang=True, title_kind="editorial", table_kind="editorial",
          code_bg="F6F8F7", code_fg="1C211E",
          margin_x=int(1.4 * CM), margin_y=int(1.5 * CM), title_size=48,
          heads=[Head(23, FOLIO_INK, top=12, top_color=FOLIO_INK, before=340, after=120),
                 Head(21, FOLIO_GREEN, before=280, after=80),
                 Head(20, FOLIO_INK, before=220, after=60),
                 Head(20, FOLIO_INK, italic=True, before=180, after=50),
                 Head(18, "4D5451", caps=True, before=160, after=40),
                 Head(19, "4D5451", bold=False, italic=True, before=140, after=40)],
          code_kind="box",
          code_colors={"keyword": (FOLIO_GREEN, True), "string": ("7A4B1E", False),
                       "comment": ("6D7773", False), "type": ("1D6A62", False),
                       "number": ("8A4F16", False), "function": (FOLIO_DARK, False)},
          cols=2, col_space=int(0.9 * CM), col_sep=True,
          body_indent=int(0.45 * CM),
          header_kind="editorial", callout_kind="frame",
          number_kind="editorial", numbered_levels=1,
          font_fallbacks={"Charter": "Arial"}))

# Single-column Folio for reports with wide tables, diagrams or code blocks.
THEMES.append(replace(THEMES[-1], key="folio-single",
                      label="F — single-column editorial, forest green and Charter",
                      cols=1, col_sep=False, body_size=21, title_size=48,
                      margin_x=int(2.2 * CM), margin_y=int(1.9 * CM)))

# Foundry without heading numbers, for anyone whose Word keeps discarding style
# numbering, or who prefers pandoc's --number-sections.
THEMES.append(replace(THEMES[0], key="foundry-plain",
                      label="C — dense technical, unnumbered", numbered=False))

if __name__ == "__main__":
    sys.exit(main())
