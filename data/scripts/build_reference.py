#!/usr/bin/env python3
"""
Build evaluation reference data for schema mapping experiments.

Creates:
1. {source}_gold_eval.json - Positive mappings + invalid targets for evaluation
2. lif_fields.json - All LIF fields with combined has_source status

Usage:
    python data/scripts/build_reference.py
"""

import csv
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SCHEMAS_DIR = DATA_DIR / "schemas"
GOLD_DIR = DATA_DIR / "gold"
OUTPUT_DIR = DATA_DIR / "reference"

SCHEMAS = {
    "pdp": {
        "gold_file": "pdp_to_lif_mapping_20260109_w_manual_check.csv",
        "field_col": "ColumnPDP",
        "desc_col": "DescriptionPDP",
    },
    "cdtl": {
        "gold_file": "cdtl_to_lif_mapping_20260109_w_manual_check.csv",
        "field_col": "UniqueNameCDTL",
        "desc_col": "DescriptionCDTL",
    }
}

NO_MATCH_PATTERNS = ["no match found", "no match", "reviewed, no match", "no apparent"]


def is_no_match_note(notes: str) -> bool:
    if not notes:
        return False
    notes_lower = notes.lower()
    return any(p in notes_lower for p in NO_MATCH_PATTERNS)


def load_lif_schema():
    """Load LIF schema fields."""
    path = SCHEMAS_DIR / "reduced_lif_schema_20260108.csv"
    fields = {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = f"{row['SchemaLIF']}.{row['FullPathLIF'] or row['FieldLIF']}"
            fields[key] = {
                "key": key,
                "schema": row["SchemaLIF"],
                "field": row["FieldLIF"],
                "description": row["DescriptionLIF"],
            }
    return fields


def process_gold_file(config, lif_fields):
    """
    Process gold CSV and return:
    - source_mappings: verified source→target mappings
    - invalid_targets: LIF fields verified as having no source (for this schema)
    - lif_has_source: dict of lif_key → True/False for this schema
    """
    path = GOLD_DIR / config["gold_file"]
    field_col = config["field_col"]
    desc_col = config["desc_col"]

    source_mappings = {}
    invalid_targets = []
    lif_has_source = {}  # Track per-schema

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            schema = row.get('SchemaLIF', '').strip()
            full_path = row.get('FullPathLIF', '').strip()
            field = row.get('FieldLIF', '').strip()

            if not schema or not (full_path or field):
                continue  # Skip invalid rows

            lif_key = f"{schema}.{full_path or field}"
            source_field = row.get(field_col, "").strip()
            deemed_match = row.get("DeemedMatch", "").strip()
            notes = row.get("Notes", "").strip()

            # Track LIF field status for this schema
            if deemed_match == "Yes" and source_field:
                lif_has_source[lif_key] = True
            elif is_no_match_note(notes):
                lif_has_source[lif_key] = False
                invalid_targets.append(lif_key)

            # Build source mappings (only verified matches)
            if source_field and deemed_match == "Yes":
                if source_field not in source_mappings:
                    source_mappings[source_field] = {
                        "source": source_field,
                        "source_description": row.get(desc_col, "").strip(),
                        "targets": [],
                    }
                source_mappings[source_field]["targets"].append(lif_key)

    # Determine mapping type
    for mapping in source_mappings.values():
        mapping["mapping_type"] = "CLEAN_MATCH" if len(mapping["targets"]) == 1 else "SPLIT"

    return source_mappings, invalid_targets, lif_has_source


def main():
    print("Building evaluation reference data...\n")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load LIF schema
    lif_fields = load_lif_schema()
    print(f"LIF fields: {len(lif_fields)}")

    # Track combined has_source across all schemas
    combined_has_source = {k: None for k in lif_fields}

    # Process each source schema
    for schema_name, config in SCHEMAS.items():
        print(f"\n{'='*40}")
        print(f"{schema_name.upper()}")
        print('='*40)

        source_mappings, invalid_targets, lif_has_source = process_gold_file(config, lif_fields)

        # Update combined status (only for keys in LIF schema)
        for lif_key, has_source in lif_has_source.items():
            if lif_key not in combined_has_source:
                continue  # Skip keys not in LIF schema
            if has_source is True:
                combined_has_source[lif_key] = True
            elif has_source is False and combined_has_source[lif_key] is None:
                combined_has_source[lif_key] = False

        # Stats
        mappings_list = list(source_mappings.values())
        clean = sum(1 for m in mappings_list if m["mapping_type"] == "CLEAN_MATCH")
        split = sum(1 for m in mappings_list if m["mapping_type"] == "SPLIT")

        print(f"  Positive mappings: {len(mappings_list)} ({clean} CLEAN_MATCH, {split} SPLIT)")
        print(f"  Invalid targets: {len(invalid_targets)}")

        # Save gold_eval.json
        eval_output = {
            "description": f"Evaluation data for {schema_name.upper()}→LIF mapping",
            "source_schema": schema_name,
            "positive_mappings": {
                "description": "Verified source→target mappings (TP if predicted correctly)",
                "count": len(mappings_list),
                "mappings": mappings_list
            },
            "invalid_targets": {
                "description": "LIF fields with NO source from this schema (FP if predicted)",
                "count": len(invalid_targets),
                "targets": invalid_targets
            }
        }

        eval_path = OUTPUT_DIR / f"{schema_name}_gold_eval.json"
        with open(eval_path, "w", encoding="utf-8") as f:
            json.dump(eval_output, f, indent=2)
        print(f"  Saved: {eval_path}")

    # Compute combined LIF stats
    has_source = sum(1 for v in combined_has_source.values() if v is True)
    no_source = sum(1 for v in combined_has_source.values() if v is False)
    not_reviewed = sum(1 for v in combined_has_source.values() if v is None)

    print(f"\n{'='*40}")
    print("LIF FIELDS (combined)")
    print('='*40)
    print(f"  has_source=true:  {has_source}")
    print(f"  has_source=false: {no_source}")
    print(f"  has_source=null:  {not_reviewed}")

    # Save lif_fields.json with combined status
    lif_output = {
        "description": "LIF target fields with combined source mapping status",
        "count": len(lif_fields),
        "stats": {
            "has_source": has_source,
            "no_source": no_source,
            "not_reviewed": not_reviewed
        },
        "fields": [
            {**lif_fields[k], "has_source": combined_has_source[k]}
            for k in lif_fields
        ]
    }

    lif_path = OUTPUT_DIR / "lif_fields.json"
    with open(lif_path, "w", encoding="utf-8") as f:
        json.dump(lif_output, f, indent=2)
    print(f"\nSaved: {lif_path}")

    print("\nDone!")


if __name__ == "__main__":
    main()
