#!/usr/bin/env python3
"""
Regenerate silver CSV files from JSON with additional metadata columns.

This script reads existing silver JSON files and regenerates the CSVs with:
- target_description: Description from LIF schema for target field(s)
- target_schema: Schema name from LIF schema for target field(s)
- source_unique_name: For CDTL only, same as source_field

Usage:
    uv run python scripts/regenerate_silver_csvs.py
"""

import csv
import json
from pathlib import Path


def load_lif_fields(lif_path: Path) -> dict[str, dict]:
    """Load LIF fields and build lookup by key."""
    with open(lif_path) as f:
        data = json.load(f)

    return {
        field["key"]: {
            "schema": field.get("schema", ""),
            "description": field.get("description", ""),
        }
        for field in data["fields"]
        if "key" in field
    }


def format_target_metadata(
    target_fields: list[str] | str,
    lif_lookup: dict[str, dict],
    metadata_key: str,
) -> str:
    """Format target field metadata (description or schema) for output.

    For single target: returns just the value
    For multiple targets: returns 'fieldname: value' for each, newline-separated
    """
    if target_fields == "NO_MATCH" or not target_fields:
        return ""

    if isinstance(target_fields, str):
        target_fields = [target_fields]

    if len(target_fields) == 1:
        field = target_fields[0]
        return lif_lookup.get(field, {}).get(metadata_key, "")

    # Multiple targets: format as "fieldname: value\n"
    lines = []
    for field in target_fields:
        meta = lif_lookup.get(field, {})
        value = meta.get(metadata_key, "")
        lines.append(f"{field}: {value}")
    return "\n".join(lines)


def regenerate_csv(
    json_path: Path,
    csv_path: Path,
    lif_lookup: dict[str, dict],
    source: str,
):
    """Regenerate CSV from JSON with new metadata columns."""
    print(f"Loading {json_path.name}...")
    with open(json_path) as f:
        data = json.load(f)

    mappings = data.get("mappings", [])
    if not mappings:
        print(f"  No mappings found, skipping")
        return

    csv_rows = []
    for r in mappings:
        if "error" in r:
            continue

        target_fields = r["target_fields"]

        row = {
            "source_field": r["source_field"],
            "source_description": r.get("source_description", ""),
            "mapping_type": r["mapping_type"],
            "target_fields": "|".join(target_fields) if isinstance(target_fields, list) else target_fields,
            "target_description": format_target_metadata(target_fields, lif_lookup, "description"),
            "target_schema": format_target_metadata(target_fields, lif_lookup, "schema"),
            "requires_transform": r.get("requires_transform", False),
            "transform_description": r.get("transform_description", "") or "",
            "confidence": r.get("confidence", 0),
            "reasoning": r.get("reasoning") or "",
            "verified": r.get("verified", False),
        }

        # Add source_unique_name for CDTL (same as source_field)
        if source == "cdtl":
            row["source_unique_name"] = r["source_field"]

        csv_rows.append(row)

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_rows[0].keys())
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"  Written {len(csv_rows)} rows to {csv_path.name}")


def main():
    base = Path(__file__).parent.parent
    silver_dir = base / "data/silver"
    lif_path = base / "data/reference/lif_fields.json"

    print("Loading LIF field metadata...")
    lif_lookup = load_lif_fields(lif_path)
    print(f"  Loaded {len(lif_lookup)} LIF fields")

    # Define all silver files to regenerate
    silver_files = [
        ("pdp", silver_dir / "pdp_silver.json", silver_dir / "pdp_silver.csv"),
        ("pdp", silver_dir / "pdp_silver_batch.json", silver_dir / "pdp_silver_batch.csv"),
        ("cdtl", silver_dir / "cdtl_silver.json", silver_dir / "cdtl_silver.csv"),
        ("cdtl", silver_dir / "cdtl_silver_batch.json", silver_dir / "cdtl_silver_batch.csv"),
    ]

    for source, json_path, csv_path in silver_files:
        if not json_path.exists():
            print(f"Skipping {json_path.name}: not found")
            continue
        regenerate_csv(json_path, csv_path, lif_lookup, source)

    print("\nDone! Now run verify_silver_against_gold.py to regenerate verified files.")


if __name__ == "__main__":
    main()
