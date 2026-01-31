#!/usr/bin/env python3
"""Build final report and appendices: concatenate MD sections and convert to DOCX."""

import re
import sys
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent.parent  # experiments/report -> experiments -> ed-schema
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.md2docx import convert

# Appendix sources: (letter, source_path relative to exp1 OR absolute from experiments/, short_title)
APPENDICES = [
    ("A", "DESIGN.md", "Experimental Protocol"),
    ("B", "outputs/TIER1_INTERPRETATION.md", "Tier 1 Analysis"),
    ("C", "outputs/TIER_2_3_INTERPRETATION.md", "Tier 2/3 Analysis"),
    ("D", "outputs/BATCH_EXPERIMENT_REPORT.md", "Batch Mode Analysis"),
    ("E", "outputs/SILVER_QUALITY_REPORT.md", "Silver Data Quality"),
    ("F", "outputs/TRANSFORM_REPORT.md", "Transform Detection"),
    ("G", "outputs/MULTI_RUN_PILOT_EXPERIMENT_REPORT.md", "Variance Analysis"),
    ("H", "outputs/T2S_EXPERIMENT_REPORT.md", "T2S Experiment"),
    ("I", "../exp2/outputs/EXPERIMENT_REPORT.md", "Transform Expression Generation"),
]


def build_report():
    """Concatenate cover + numbered MD files and convert to DOCX with TOC after cover."""
    import os
    final_dir = Path(__file__).parent

    # Check for cover page
    cover_file = final_dir / "cover.md"
    if not cover_file.exists():
        print("WARNING: cover.md not found")
        cover_content = ""
    else:
        cover_content = cover_file.read_text()
        print("Found cover.md")

    # Find all numbered markdown files, sorted
    md_files = sorted(final_dir.glob("[0-9][0-9]_*.md"))

    if not md_files:
        print("No section files found (expected 00_*.md, 01_*.md, etc.)")
        return

    print(f"Found {len(md_files)} sections:")
    for f in md_files:
        print(f"  - {f.name}")

    # Concatenate: cover + sections
    combined_content = []

    # Add cover page
    if cover_content:
        combined_content.append(cover_content)
        combined_content.append("\n\n")

    # Add numbered sections
    for md_file in md_files:
        content = md_file.read_text()
        combined_content.append(content)
        combined_content.append("\n\n")

    # Write combined markdown
    combined_md = final_dir / "FINAL_REPORT.md"
    combined_md.write_text("".join(combined_content))
    print(f"\nCombined markdown: {combined_md}")

    # Convert to DOCX (change to final_dir so relative image paths work)
    # TOC inserted after first table (cover page metadata)
    docx_path = final_dir / "FINAL_REPORT.docx"
    original_dir = os.getcwd()
    os.chdir(final_dir)
    try:
        convert("FINAL_REPORT.md", str(docx_path), toc=True, toc_depth=2)
    finally:
        os.chdir(original_dir)

    print(f"\n✓ Report built successfully!")
    print(f"  Markdown: {combined_md}")
    print(f"  Word:     {docx_path}")


def build_appendices():
    """Concatenate all appendix files with dynamic headers and convert to DOCX."""
    import os
    final_dir = Path(__file__).parent
    exp1_dir = final_dir.parent / "exp1"  # experiments/exp1/

    print(f"Building appendices from {len(APPENDICES)} sources:")

    combined_content = []
    for letter, rel_path, short_title in APPENDICES:
        source_path = exp1_dir / rel_path
        if not source_path.exists():
            print(f"  WARNING: {rel_path} not found, skipping")
            continue

        print(f"  - Appendix {letter}: {rel_path}")
        content = source_path.read_text()

        # Replace the first H1 header with "Appendix X: Short Title"
        # Pattern matches "# Title" at start of file (possibly with leading whitespace)
        header_pattern = r'^(\s*)#\s+(.+?)(\s*)$'
        match = re.search(header_pattern, content, re.MULTILINE)
        if match:
            original_title = match.group(2).strip()
            new_header = f"# Appendix {letter}: {short_title}"
            content = re.sub(header_pattern, new_header, content, count=1, flags=re.MULTILINE)
        else:
            # No H1 found, prepend one
            content = f"# Appendix {letter}: {short_title}\n\n{content}"

        combined_content.append(content)
        combined_content.append("\n\n---\n\n")  # Page break between appendices

    # Remove last separator
    if combined_content:
        combined_content = combined_content[:-1]

    # Write combined markdown
    appendices_md = final_dir / "APPENDICES.md"
    appendices_md.write_text("".join(combined_content))
    print(f"\nCombined appendices: {appendices_md}")

    # Convert to DOCX
    docx_path = final_dir / "APPENDICES.docx"
    original_dir = os.getcwd()
    os.chdir(final_dir)
    try:
        convert("APPENDICES.md", str(docx_path), toc=True, toc_depth=2, toc_after_cover=False)
    finally:
        os.chdir(original_dir)

    print(f"\n✓ Appendices built successfully!")
    print(f"  Markdown: {appendices_md}")
    print(f"  Word:     {docx_path}")


def main():
    """Build both report and appendices."""
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == "--appendices":
            build_appendices()
        elif sys.argv[1] == "--report":
            build_report()
        else:
            print(f"Unknown option: {sys.argv[1]}")
            print("Usage: build.py [--report | --appendices]")
            print("  No args: build both")
            print("  --report: build only FINAL_REPORT")
            print("  --appendices: build only APPENDICES")
    else:
        build_report()
        print("\n" + "="*50 + "\n")
        build_appendices()


if __name__ == "__main__":
    main()
