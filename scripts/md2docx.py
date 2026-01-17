#!/usr/bin/env python3
"""Convert markdown to DOCX with proper table borders and no bookmarks."""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn, nsmap
from docx.oxml import OxmlElement


def fix_markdown_lists(content: str) -> str:
    """Ensure blank lines before list items so pandoc parses them correctly."""
    # Add blank line before bullet lists that follow non-blank lines
    # Matches: non-blank line, then line starting with "- " (not already after blank)
    content = re.sub(r'([^\n])\n(- )', r'\1\n\n\2', content)
    # Same for numbered lists
    content = re.sub(r'([^\n])\n(\d+\. )', r'\1\n\n\2', content)
    return content


def fix_paragraph_spacing(doc):
    """Set line spacing to 1.15 and remove space after paragraphs."""
    from docx.shared import Pt, Twips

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


def convert(md_path: str, docx_path: str | None = None):
    """Convert markdown to DOCX with bordered tables."""
    md_path = Path(md_path)
    docx_path = Path(docx_path) if docx_path else md_path.with_suffix('.docx')

    # Step 1: Pre-process markdown to fix list formatting
    content = md_path.read_text()
    fixed_content = fix_markdown_lists(content)

    # Step 2: Pandoc conversion (use temp file if content was modified)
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

    # Fix paragraph spacing (1.15 line height, no space after)
    fix_paragraph_spacing(doc)

    # Remove bookmarks (header anchors)
    num_bookmarks = remove_bookmarks(doc)

    doc.save(str(docx_path))
    print(f"Created {docx_path} ({len(doc.tables)} tables, {num_bookmarks} bookmarks removed)")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: uv run python docs/md2docx.py <input.md> [output.docx]")
        sys.exit(1)

    convert(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
