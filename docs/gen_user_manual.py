# -*- coding: utf-8 -*-
"""Generate wlkatapython 1.0.0 user manual (Markdown + DOCX)."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

out_dir = Path(__file__).resolve().parent


def fn_block(name, desc, params="None", ret="None", note=None, examples=None):
    lines = [
        f"Function {name}",
        f"Description {desc}",
        f"Parameters {params}",
        f"Returns {ret}",
    ]
    if note:
        lines.append(f"Notes {note}")
    if examples:
        for label, code in examples:
            lines.append(f"Example ({label})")
            lines.append(code)
    return lines


MANUAL_MD = Path(__file__).resolve().parent / "WLKATA_Python_SDK_User_Manual_1.0.0.md"


def load_sections_from_markdown(md_path: Path) -> list:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    sections: list = []
    i = 0
    while i < len(lines) and not lines[i].startswith("# Must read"):
        i += 1

    h1_title = None
    h1_body: list | None = None
    h2_title = None
    h2_body: list | None = None
    in_code = False

    def flush_h2() -> None:
        nonlocal h2_title, h2_body
        if h2_title is not None:
            sections.append((2, h2_title, h2_body or []))
        h2_title, h2_body = None, None

    def flush_h1() -> None:
        nonlocal h1_title, h1_body
        if h1_title is not None:
            sections.append((1, h1_title, h1_body or []))
        h1_title, h1_body = None, None

    def strip_md_cell(text: str) -> str:
        t = text.strip()
        if t.startswith("**") and t.endswith("**"):
            t = t[2:-2]
        return t.strip()

    while i < len(lines):
        line = lines[i]

        if line.strip().startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if in_code:
            i += 1
            continue

        if line.startswith("# ") and not line.startswith("## "):
            flush_h2()
            flush_h1()
            h1_title = line[2:].strip()
            h1_body = []
            i += 1
            continue

        if line.startswith("## "):
            flush_h2()
            h2_title = line[3:].strip()
            h2_body = []
            i += 1
            continue

        if line.startswith("#### Example ("):
            label = line.replace("#### Example (", "").rstrip(")")
            (h2_body if h2_body is not None else h1_body).append(f"Example ({label})")
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and lines[i].strip().startswith("```"):
                i += 1
                code_lines = []
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    code_lines.append(lines[i])
                    i += 1
                (h2_body if h2_body is not None else h1_body).append("\n".join(code_lines))
                if i < len(lines):
                    i += 1
            continue

        if line.startswith("|") and "Item" in line and "Description" in line:
            i += 1
            while i < len(lines) and lines[i].startswith("|") and "---" in lines[i]:
                i += 1
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                parts = [p.strip() for p in lines[i].strip("|").split("|")]
                if len(parts) >= 2:
                    label = strip_md_cell(parts[0])
                    val = parts[1].strip()
                    if label == "Function":
                        rows.append(f"Function {val}")
                    else:
                        rows.append(f"{label} {val}")
                i += 1
            target = h2_body if h2_body is not None else h1_body
            target.extend(rows)
            continue

        if line.startswith("|") and "Legacy" in line:
            i += 1
            while i < len(lines) and lines[i].startswith("|") and "---" in lines[i]:
                i += 1
            table_rows = [("Legacy (0.1.1)", "New (1.0.0)")]
            while i < len(lines) and lines[i].startswith("|"):
                parts = [strip_md_cell(p) for p in lines[i].strip("|").split("|")]
                if len(parts) >= 2:
                    table_rows.append((parts[0].strip("`"), parts[1].strip("`")))
                i += 1
            h1_body.append(("API_TABLE", table_rows))
            continue

        if not line.strip():
            i += 1
            continue

        para_lines = [line]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].startswith("#")
            and not lines[i].startswith("|")
            and not lines[i].startswith("####")
        ):
            para_lines.append(lines[i])
            i += 1
        para = "\n".join(para_lines)
        target = h2_body if h2_body is not None else h1_body
        if target is not None:
            target.append(para)

    flush_h2()
    flush_h1()
    return sections

sections = load_sections_from_markdown(MANUAL_MD)


FIELD_PREFIXES = (
    ("Description", "Description"),
    ("Parameters", "Parameters"),
    ("Returns", "Returns"),
    ("Notes", "Notes"),
    ("Function /", "Function"),
    ("Function ", "Function"),
)


def _parse_field(line):
    for prefix, label in FIELD_PREFIXES:
        if line.startswith(prefix):
            return label, line[len(prefix) :].lstrip()
    return None, line


def _is_field_line(line):
    return _parse_field(line)[0] is not None


def _format_prose_md(text):
    out = []
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        lines = block.split("\n")
        if all(x.startswith("·") or x.startswith("- ") for x in lines if x.strip()):
            for x in lines:
                x = x.strip()
                if x.startswith("·"):
                    out.append(f"- {x[1:].lstrip()}")
                else:
                    out.append(x)
            out.append("")
        else:
            out.append(block.replace("\n", "  \n"))
            out.append("")
    return out


def write_markdown():
    md = [
        "# Python SDK User Manual",
        "",
        "> Technical development document  ·  Document version **V1.0.0**  ·  Release date **2026/11/26**  ·  Software **wlkatapython 1.0.0**",
        "",
        "---",
        "",
        "## Table of Contents",
        "",
    ]
    for lvl, title, _ in sections:
        if lvl == 1:
            md.append(f"- [{title}](#{title.replace(' ', '-').replace('.', '').lower()})" if False else f"- **{title}**")
        elif lvl == 2:
            md.append(f"  - {title}")
    md.append("")
    md.append("---")

    for lvl, title, body in sections:
        md.append("")
        md.append(f"{'#' * lvl} {title}")
        md.append("")
        if not body:
            continue
        i = 0
        while i < len(body):
            line = body[i]
            if isinstance(line, tuple) and line and line[0] == "API_TABLE":
                rows = line[1]
                header, data = rows[0], rows[1:]
                md.append(f"| {header[0]} | {header[1]} |")
                md.append("| :--- | :--- |")
                for old, new in data:
                    md.append(f"| `{old}` | `{new}` |")
                md.append("")
                i += 1
                continue
            if isinstance(line, str) and line.startswith("Example ("):
                md.append(f"#### {line}")
                md.append("")
                md.append("```python")
                md.append(body[i + 1])
                md.append("```")
                md.append("")
                i += 2
                continue
            if isinstance(line, str) and _is_field_line(line):
                rows = []
                while i < len(body) and isinstance(body[i], str) and _is_field_line(body[i]):
                    label, val = _parse_field(body[i])
                    if label == "Function":
                        val = f"`{val}`"
                    elif label == "Parameters":
                        parts = [p.strip() for p in val.replace(";", ";").split(";") if p.strip()]
                        if len(parts) > 1:
                            val = "<br>".join(f"- {p}" for p in parts)
                    rows.append((label, val))
                    i += 1
                md.append("| Item | Description |")
                md.append("| :--- | :--- |")
                for label, val in rows:
                    val = val.replace("|", "\\|").replace("\n", "<br>")
                    md.append(f"| **{label}** | {val} |")
                md.append("")
                continue
            if isinstance(line, str):
                md.extend(_format_prose_md(line))
            i += 1

    path = out_dir / "WLKATA_Python_SDK_User_Manual_1.0.0.md"
    path.write_text("\n".join(md), encoding="utf-8")
    return path


# Font sizes (pt): body=12, H1=16, H2=14, H3=12, table=10.5, cover title=22
FONT_SONG = "SimSun"
FONT_HEI = "SimHei"
FONT_EN = "Times New Roman"
FONT_CODE = "Consolas"
SIZE_BODY = 12
SIZE_H1 = 16
SIZE_H2 = 14
SIZE_H3 = 12
SIZE_TABLE = 10.5
SIZE_CODE = 9
SIZE_HEADER = 9
SIZE_COVER_TITLE = 22
SIZE_COVER_META = 12


def _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY, bold=False, color=None, ascii_font=FONT_EN):
    """Set eastAsia font; Latin uses Times New Roman (or Consolas for code)."""
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = ascii_font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)
    rFonts.set(qn("w:cs"), ascii_font)
    if color is not None:
        run.font.color.rgb = color


def _configure_style(style, east_asia, size, bold=False, ascii_font=FONT_EN, space_before=0, space_after=6):
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.name = ascii_font
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)
    pf = style.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.5


def _shade_cell(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def _set_cell_text(cell, text, bold=False, size=SIZE_TABLE, east_asia=FONT_SONG, ascii_font=FONT_EN):
    cell.text = ""
    lines = str(text).split("\n")
    for idx, line in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.25
        run = p.add_run(line)
        _set_run_font(run, east_asia=east_asia, size=size, bold=bold, ascii_font=ascii_font)


def _add_field_table(doc, rows):
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.autofit = True
    for i, (label, val) in enumerate(rows):
        left, right = table.rows[i].cells
        _set_cell_text(left, label, bold=True, size=SIZE_TABLE, east_asia=FONT_HEI)
        _shade_cell(left, "D9E2F3")
        _set_cell_text(right, val, bold=False, size=SIZE_TABLE, east_asia=FONT_SONG)
        left.width = Cm(2.8)
        right.width = Cm(13.5)
    doc.add_paragraph("")


def _add_code_block(doc, title, code):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(title)
    _set_run_font(run, east_asia=FONT_HEI, size=SIZE_H3, bold=True)

    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    _shade_cell(cell, "F2F2F2")
    cell.text = ""
    for idx, line in enumerate(code.splitlines() or [""]):
        para = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.15
        run = para.add_run(line)
        _set_run_font(run, east_asia=FONT_SONG, size=SIZE_CODE, ascii_font=FONT_CODE)
    doc.add_paragraph("")


def _add_prose(doc, text):
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        lines = [x for x in block.split("\n") if x.strip()]
        if lines and all(x.strip().startswith("·") for x in lines):
            for x in lines:
                p = doc.add_paragraph(x.strip()[1:].lstrip(), style="List Bullet")
                p.paragraph_format.line_spacing = 1.5
                for run in p.runs:
                    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)
        elif len(lines) > 1:
            # keep intentional line breaks (do not squeeze into one paragraph)
            for x in lines:
                p = doc.add_paragraph(x.strip())
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.5
                p.paragraph_format.space_after = Pt(3)
                for run in p.runs:
                    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)
        else:
            p = doc.add_paragraph(block)
            p.paragraph_format.first_line_indent = Cm(0.74)
            p.paragraph_format.line_spacing = 1.5
            for run in p.runs:
                _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)


def _add_api_table(doc, rows):
    header, data = rows[0], rows[1:]
    table = doc.add_table(rows=1 + len(data), cols=2)
    table.style = "Table Grid"
    table.autofit = True
    h0, h1 = table.rows[0].cells
    _set_cell_text(h0, header[0], bold=True, size=SIZE_TABLE, east_asia=FONT_HEI)
    _set_cell_text(h1, header[1], bold=True, size=SIZE_TABLE, east_asia=FONT_HEI)
    _shade_cell(h0, "D9E2F3")
    _shade_cell(h1, "D9E2F3")
    for i, (old, new) in enumerate(data, start=1):
        c0, c1 = table.rows[i].cells
        _set_cell_text(c0, old, size=SIZE_TABLE, ascii_font=FONT_CODE)
        _set_cell_text(c1, new, size=SIZE_TABLE, ascii_font=FONT_CODE)
        c0.width = Cm(8.0)
        c1.width = Cm(8.0)
    doc.add_paragraph("")


def _add_page_number(paragraph):
    """Footer page number field: - N -"""
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("- ")
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_HEADER, ascii_font=FONT_EN)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run2 = paragraph.add_run()
    run2._r.append(fld_begin)
    run2._r.append(instr)
    run2._r.append(fld_sep)
    run2._r.append(fld_end)
    _set_run_font(run2, east_asia=FONT_SONG, size=SIZE_HEADER, ascii_font=FONT_EN)

    run3 = paragraph.add_run(" -")
    _set_run_font(run3, east_asia=FONT_SONG, size=SIZE_HEADER, ascii_font=FONT_EN)


def _add_toc(paragraph):
    """TOC field (page numbers and leaders). Update fields when opening in Word."""
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    # \o "1-2" outline levels; \h hyperlinks; \z hide web page numbers; \u outline levels
    instr.text = r'TOC \o "1-2" \h \z \u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    # placeholder shown before Word updates fields
    text = OxmlElement("w:t")
    text.text = "(In Word, right-click the TOC → Update Field to refresh page numbers.)"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)


def _enable_update_fields_on_open(doc):
    """Prompt to update fields (TOC, page numbers) when the document opens."""
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def write_docx():
    doc = Document()
    _enable_update_fields_on_open(doc)

    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(2.54)
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)

    # Styles: body SimSun + Times New Roman; headings SimHei
    _configure_style(doc.styles["Normal"], FONT_SONG, SIZE_BODY, bold=False, space_after=6)
    _configure_style(doc.styles["Heading 1"], FONT_HEI, SIZE_H1, bold=True, space_before=18, space_after=10)
    _configure_style(doc.styles["Heading 2"], FONT_HEI, SIZE_H2, bold=True, space_before=12, space_after=8)
    _configure_style(doc.styles["Heading 3"], FONT_HEI, SIZE_H3, bold=True, space_before=8, space_after=6)
    if "List Bullet" in doc.styles:
        _configure_style(doc.styles["List Bullet"], FONT_SONG, SIZE_BODY, space_after=3)

    # Header
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("Python SDK User Manual | Technical development document V1.0.0")
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_HEADER, color=RGBColor(0x66, 0x66, 0x66))

    # Footer page numbers
    footer = section.footer.paragraphs[0]
    footer.text = ""
    _add_page_number(footer)

    # ----- Cover -----
    for _ in range(5):
        doc.add_paragraph("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Python SDK")
    _set_run_font(r, east_asia=FONT_HEI, size=SIZE_COVER_TITLE, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("User Manual")
    _set_run_font(r, east_asia=FONT_HEI, size=SIZE_COVER_TITLE, bold=True)

    for t in [
        "(Technical development document)",
        "",
        "Document version: V1.0.0",
        "Release date: 2026/11/26",
        "Software: wlkatapython 1.0.0",
    ]:
        p = doc.add_paragraph(t)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.5
        for run in p.runs:
            _set_run_font(run, east_asia=FONT_SONG, size=SIZE_COVER_META)

    # ----- Table of contents -----
    doc.add_page_break()
    h = doc.add_heading("Table of Contents", level=1)
    for run in h.runs:
        _set_run_font(run, east_asia=FONT_HEI, size=SIZE_H1, bold=True)
    toc_p = doc.add_paragraph()
    _add_toc(toc_p)
    tip = doc.add_paragraph()
    tip.paragraph_format.space_before = Pt(12)
    run = tip.add_run(
        "Tip: If the table of contents is empty, open in Microsoft Word, right-click the TOC, "
        "and choose Update Field → Update entire table."
    )
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_TABLE, color=RGBColor(0x66, 0x66, 0x66))

    # ----- Body -----
    for lvl, title, body in sections:
        level = 1 if lvl == 1 else 2
        h = doc.add_heading(title, level=level)
        for run in h.runs:
            _set_run_font(
                run,
                east_asia=FONT_HEI,
                size=SIZE_H1 if level == 1 else SIZE_H2,
                bold=True,
            )
        if not body:
            continue
        i = 0
        while i < len(body):
            line = body[i]
            if isinstance(line, tuple) and line and line[0] == "API_TABLE":
                _add_api_table(doc, line[1])
                i += 1
                continue
            if isinstance(line, str) and line.startswith("Example ("):
                _add_code_block(doc, line, body[i + 1])
                i += 2
                continue
            if isinstance(line, str) and _is_field_line(line):
                rows = []
                while i < len(body) and isinstance(body[i], str) and _is_field_line(body[i]):
                    label, val = _parse_field(body[i])
                    if label == "Parameters":
                        parts = [p.strip() for p in val.replace(";", ";").split(";") if p.strip()]
                        if len(parts) > 1:
                            val = "\n".join(f"· {p}" for p in parts)
                    rows.append((label, val))
                    i += 1
                _add_field_table(doc, rows)
                continue
            if isinstance(line, str):
                _add_prose(doc, line)
            i += 1

    path = out_dir / "WLKATA_Python_SDK_User_Manual_1.0.0.docx"
    try:
        doc.save(str(path))
    except PermissionError:
        path = out_dir / "WLKATA_Python_SDK_User_Manual_1.0.0_formatted.docx"
        doc.save(str(path))
    return path


def _try_update_toc_with_word(path: Path):
    """Use local Word to refresh TOC page numbers if available."""
    try:
        import win32com.client  # type: ignore
    except Exception as exc:
        return f"skip COM import: {exc}"
    word = None
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(path.resolve()))
        doc.Fields.Update()
        for toc in doc.TablesOfContents:
            toc.Update()
        doc.Save()
        doc.Close(False)
        return "TOC updated"
    except Exception as exc:
        return f"skip COM update: {type(exc).__name__}: {exc}"
    finally:
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass


if __name__ == "__main__":
    md_path = write_markdown()
    docx_path = write_docx()
    print("MD", md_path)
    print("DOCX", docx_path, docx_path.stat().st_size)
    print(_try_update_toc_with_word(docx_path))
