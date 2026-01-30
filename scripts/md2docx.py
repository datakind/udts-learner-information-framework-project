#!/usr/bin/env python3
"""Convert markdown to DOCX with proper table borders, TOC, and page breaks."""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn, nsmap
from docx.oxml import OxmlElement
from docx.shared import Pt

# Font configuration
FONT_BODY = "Calibri"
FONT_HEADING = "Calibri"
SIZE_BODY = Pt(11)  # Standard Calibri body text
SIZE_H1 = Pt(16)
SIZE_H2 = Pt(14)
SIZE_H3 = Pt(12)
SIZE_H4 = Pt(11)
SIZE_TABLE = Pt(10)  # Slightly smaller font for tables


def fix_markdown_lists(content: str) -> str:
    """Ensure blank lines before list items so pandoc parses them correctly."""
    # Add blank line before bullet lists that follow non-blank lines
    # Matches: non-blank line, then line starting with "- " (not already after blank)
    content = re.sub(r'([^\n])\n(- )', r'\1\n\n\2', content)
    # Same for numbered lists
    content = re.sub(r'([^\n])\n(\d+\. )', r'\1\n\n\2', content)
    return content


def remove_hr_markers(content: str) -> str:
    """Remove horizontal rule markers (---) since we use page breaks before H1 instead."""
    # Remove lines that are just --- (horizontal rules used as section separators)
    content = re.sub(r'\n---\n', '\n', content)
    return content


def add_page_breaks_before_h1(doc, skip_first=True, skip_toc=True):
    """Add page breaks before H1 headings.

    Args:
        doc: The Document object
        skip_first: If True, skip the first H1 (typically the title)
        skip_toc: If True, skip "Contents" heading
    """
    first_h1_found = False
    for paragraph in doc.paragraphs:
        if paragraph.style and paragraph.style.name == 'Heading 1':
            # Skip TOC heading
            if skip_toc and paragraph.text.strip().lower() == 'contents':
                continue
            if skip_first and not first_h1_found:
                first_h1_found = True
                continue  # Don't add page break before the very first H1 (title)
            # Add page break before this heading
            p_element = paragraph._element
            pPr = p_element.get_or_add_pPr()
            page_break = OxmlElement('w:pageBreakBefore')
            page_break.set(qn('w:val'), 'true')
            pPr.insert(0, page_break)


def insert_toc(doc, toc_depth=2, after_cover=True):
    """Insert a Table of Contents.

    Args:
        doc: The Document object
        toc_depth: Number of heading levels to include (default: 2)
        after_cover: If True, insert after first table (cover page metadata).
                     If False, insert at beginning of document.
    """
    body = doc.element.body

    if after_cover and doc.tables:
        # Insert after the first table (cover page metadata table)
        insert_pos = doc.tables[0]._element
        insert_before = False
    else:
        # Insert at beginning (before first element)
        insert_pos = body[0] if len(body) > 0 else None
        insert_before = True
        if not insert_pos:
            return

    # Create TOC heading paragraph (NOT a Heading style, so it won't appear in TOC)
    toc_heading = OxmlElement('w:p')
    toc_heading_pPr = OxmlElement('w:pPr')
    # Use TOCHeading style if available, otherwise just bold/large text
    toc_heading_style = OxmlElement('w:pStyle')
    toc_heading_style.set(qn('w:val'), 'TOCHeading')
    toc_heading_pPr.append(toc_heading_style)
    # Add page break before TOC heading
    page_break_before = OxmlElement('w:pageBreakBefore')
    page_break_before.set(qn('w:val'), 'true')
    toc_heading_pPr.append(page_break_before)
    toc_heading.append(toc_heading_pPr)
    toc_heading_run = OxmlElement('w:r')
    # Make it bold and larger
    toc_heading_rPr = OxmlElement('w:rPr')
    toc_heading_bold = OxmlElement('w:b')
    toc_heading_rPr.append(toc_heading_bold)
    toc_heading_sz = OxmlElement('w:sz')
    toc_heading_sz.set(qn('w:val'), '32')  # 16pt
    toc_heading_rPr.append(toc_heading_sz)
    toc_heading_run.append(toc_heading_rPr)
    toc_heading_text = OxmlElement('w:t')
    toc_heading_text.text = 'Contents'
    toc_heading_run.append(toc_heading_text)
    toc_heading.append(toc_heading_run)

    # Create TOC field paragraph
    toc_para = OxmlElement('w:p')

    # Add TOC field
    run = OxmlElement('w:r')

    fld_char_begin = OxmlElement('w:fldChar')
    fld_char_begin.set(qn('w:fldCharType'), 'begin')

    instr_text = OxmlElement('w:instrText')
    instr_text.set(qn('xml:space'), 'preserve')
    instr_text.text = f' TOC \\o "1-{toc_depth}" \\h \\z \\u '

    fld_char_separate = OxmlElement('w:fldChar')
    fld_char_separate.set(qn('w:fldCharType'), 'separate')

    placeholder_run = OxmlElement('w:r')
    placeholder_text = OxmlElement('w:t')
    placeholder_text.text = 'Right-click and select "Update Field" to generate table of contents'
    placeholder_run.append(placeholder_text)

    fld_char_end = OxmlElement('w:fldChar')
    fld_char_end.set(qn('w:fldCharType'), 'end')

    run.append(fld_char_begin)
    run.append(instr_text)
    run.append(fld_char_separate)
    toc_para.append(run)
    toc_para.append(placeholder_run)

    end_run = OxmlElement('w:r')
    end_run.append(fld_char_end)
    toc_para.append(end_run)

    # Insert TOC elements
    if insert_before:
        # Insert at beginning: heading first, then TOC field
        insert_pos.addprevious(toc_heading)
        insert_pos.addprevious(toc_para)
    else:
        # Insert after cover: addnext inserts in reverse order
        insert_pos.addnext(toc_para)
        insert_pos.addnext(toc_heading)


def style_cover_page(doc):
    """Style the cover page title and subtitle (first two paragraphs with bold/italic text)."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Find title (first paragraph with bold text) and subtitle (first with italic)
    title_styled = False
    subtitle_styled = False

    for i, para in enumerate(doc.paragraphs[:10]):  # Only check first 10 paragraphs
        if not para.text.strip():
            continue

        has_bold = any(run.bold for run in para.runs if run.text.strip())
        has_italic = any(run.italic for run in para.runs if run.text.strip())

        if has_bold and not has_italic and not title_styled:
            # This is the title - make it large and centered
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                run.font.size = Pt(28)
                run.font.bold = True
            para.paragraph_format.space_after = Pt(12)
            title_styled = True
        elif has_italic and not subtitle_styled:
            # This is the subtitle - make it medium and centered
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                run.font.size = Pt(14)
            para.paragraph_format.space_after = Pt(24)
            subtitle_styled = True

        if title_styled and subtitle_styled:
            break


def fix_paragraph_spacing(doc):
    """Set line spacing to 1.15 and remove space after paragraphs."""
    for paragraph in doc.paragraphs:
        paragraph.paragraph_format.line_spacing = 1.15
        paragraph.paragraph_format.space_after = Pt(0)

    # Also fix paragraphs inside table cells
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.line_spacing = 1.15
                    paragraph.paragraph_format.space_after = Pt(0)


def apply_fonts(doc):
    """Apply font family and sizes to document."""
    # Heading style name mapping
    heading_sizes = {
        'Heading 1': SIZE_H1,
        'Heading 2': SIZE_H2,
        'Heading 3': SIZE_H3,
        'Heading 4': SIZE_H4,
    }

    for paragraph in doc.paragraphs:
        style_name = paragraph.style.name if paragraph.style else None

        # Determine font size based on style
        if style_name in heading_sizes:
            font_size = heading_sizes[style_name]
            font_name = FONT_HEADING
        else:
            font_size = SIZE_BODY
            font_name = FONT_BODY

        # Apply to all runs in paragraph
        for run in paragraph.runs:
            run.font.name = font_name
            run.font.size = font_size
            # Set font for East Asian and complex scripts too
            run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)

    # Apply smaller font to table cells
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = FONT_BODY
                        run.font.size = SIZE_TABLE
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT_BODY)


def remove_bookmarks(doc):
    """Remove all bookmarks from the document."""
    # Find and remove all bookmark elements
    body = doc.element.body
    bookmarks = body.findall('.//' + qn('w:bookmarkStart'))
    bookmarks += body.findall('.//' + qn('w:bookmarkEnd'))
    for bookmark in bookmarks:
        bookmark.getparent().remove(bookmark)
    return len(bookmarks) // 2  # Each bookmark has start and end


def set_cell_shading(cell, color="D9D9D9"):
    """Set background color for a cell."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    shading.set(qn('w:val'), 'clear')
    tcPr.append(shading)


def style_table(table, border_color="A0A0A0", header_bg="D9D9D9"):
    """Add borders and style header row with background color."""
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')

    # Add borders
    tblBorders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '6')
        border.set(qn('w:color'), border_color)
        border.set(qn('w:space'), '0')
        tblBorders.append(border)

    tblPr.append(tblBorders)
    if tbl.tblPr is None:
        tbl.insert(0, tblPr)

    # Style header row (first row) with background color
    if table.rows:
        for cell in table.rows[0].cells:
            set_cell_shading(cell, header_bg)


def convert(md_path: str, docx_path: str | None = None, toc: bool = False, toc_depth: int = 2, toc_after_cover: bool = True):
    """Convert markdown to DOCX with bordered tables.

    Args:
        md_path: Path to the markdown file
        docx_path: Output path (defaults to same name with .docx extension)
        toc: If True, include a table of contents
        toc_depth: Number of heading levels to include in TOC (default: 2)
        toc_after_cover: If True, insert TOC after first table (cover page).
                         If False, insert TOC at document beginning.
    """
    md_path = Path(md_path)
    docx_path = Path(docx_path) if docx_path else md_path.with_suffix('.docx')

    # Step 1: Pre-process markdown
    content = md_path.read_text()
    fixed_content = fix_markdown_lists(content)
    fixed_content = remove_hr_markers(fixed_content)

    # Step 2: Pandoc conversion (use temp file if content was modified)
    # Note: TOC is inserted via python-docx, not pandoc, so it goes after cover page
    if fixed_content != content:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(fixed_content)
            temp_path = f.name
        subprocess.run(['pandoc', temp_path, '-o', str(docx_path)], check=True)
        Path(temp_path).unlink()
    else:
        subprocess.run(['pandoc', str(md_path), '-o', str(docx_path)], check=True)

    # Step 2: Post-process with python-docx
    doc = Document(str(docx_path))

    # Style tables (borders + header background)
    for table in doc.tables:
        style_table(table)

    # Style cover page (title/subtitle)
    if toc and toc_after_cover:
        style_cover_page(doc)

    # Apply fonts (Calibri, smaller body text)
    apply_fonts(doc)

    # Fix paragraph spacing (1.15 line height, no space after)
    fix_paragraph_spacing(doc)

    # Remove bookmarks (header anchors)
    num_bookmarks = remove_bookmarks(doc)

    # Insert TOC if requested
    if toc:
        insert_toc(doc, toc_depth, after_cover=toc_after_cover)

    # Add page breaks before H1 headings (main sections)
    add_page_breaks_before_h1(doc)

    doc.save(str(docx_path))
    print(f"Created {docx_path} ({len(doc.tables)} tables, {num_bookmarks} bookmarks removed)")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Convert markdown to DOCX with proper formatting')
    parser.add_argument('input', help='Input markdown file')
    parser.add_argument('output', nargs='?', help='Output DOCX file (default: same name with .docx)')
    parser.add_argument('--toc', action='store_true', help='Include table of contents')
    parser.add_argument('--toc-depth', type=int, default=2, help='TOC depth (default: 2)')
    parser.add_argument('--toc-at-start', action='store_true', help='Put TOC at start instead of after cover page')
    args = parser.parse_args()

    convert(args.input, args.output, toc=args.toc, toc_depth=args.toc_depth, toc_after_cover=not args.toc_at_start)
