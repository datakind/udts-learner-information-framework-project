#!/usr/bin/env python3
"""
Convert schema CSV files to clean JSON format.
Handles embedded commas and quotes properly using Python's csv module.
"""

import csv
import json
from pathlib import Path

# Paths - relative to project root
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SCHEMAS_DIR = DATA_DIR / "schemas"
GOLD_DIR = DATA_DIR / "gold"
OUTPUT_DIR = DATA_DIR / "processed"  # Clean JSON outputs


def convert_pdp_schema():
    """Convert PDP schema CSV to JSON."""
    input_file = SCHEMAS_DIR / "pdp_schema_20260108.csv"
    output_file = OUTPUT_DIR / "pdp_schema.json"

    fields = []
    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            field_name = row["ColumnPDP"]
            fields.append({
                "field": field_name,
                "full_path": field_name,  # PDP is flat, so field = full_path
                "description": row["DescriptionPDP"],
                "field_normalized": row["ColumnWSpacesPDP"]
            })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({"schema": "PDP", "field_count": len(fields), "fields": fields}, f, indent=2)

    print(f"PDP schema: {len(fields)} fields -> {output_file}")
    return fields


def normalize_multiline(value: str) -> str:
    """Replace newlines with pipe delimiter for multi-schema fields.

    CDTL source data uses newlines to indicate fields that apply to multiple
    schema types (e.g., CredentialOrganization and QACredentialOrganization).
    We normalize these to use '|' as a delimiter for cleaner processing.
    """
    if value and '\n' in value:
        return value.replace('\n', '|')
    return value


def convert_cdtl_schema():
    """Convert CDTL schema CSV to JSON."""
    input_file = SCHEMAS_DIR / "cdtl_schema_20260108.csv"
    output_file = OUTPUT_DIR / "cdtl_schema.json"

    fields = []
    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            fields.append({
                "field": normalize_multiline(row["NameCDTL"]),
                "description": normalize_multiline(row["DescriptionCDTL"]),
                "field_normalized": normalize_multiline(row["NameWSpacesCDTL"]),
                "schema": normalize_multiline(row["SchemaCDTL"]),
                "full_path": normalize_multiline(row["FullPathCDTL"]),
                "type": row["DataTypeCDTL"] if row["DataTypeCDTL"] else None,
            })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({"schema": "CDTL", "field_count": len(fields), "fields": fields}, f, indent=2)

    print(f"CDTL schema: {len(fields)} fields -> {output_file}")
    return fields


def convert_lif_schema():
    """Convert LIF schema CSV to JSON."""
    input_file = SCHEMAS_DIR / "reduced_lif_schema_20260108.csv"
    output_file = OUTPUT_DIR / "lif_schema.json"

    fields = []
    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            fields.append({
                "schema": row["SchemaLIF"],
                "full_path": row["FullPathLIF"],
                "field": row["FieldLIF"],
                "type": row["TypeLIF"],
                "parent_type": row["ParentTypeLIF"],
                "description": row["DescriptionLIF"],
                "enum": row["EnumLIF"] if row["EnumLIF"] else None,
                "example": row["ExampleLIF"] if row["ExampleLIF"] else None,
                "required": row["RequiredLIF"] == "1" or row["RequiredLIF"] == "1.0",
                "nullable": row["NullableLIF"] == "1" or row["NullableLIF"] == "1.0",
                "format": row["FormatLIF"] if row["FormatLIF"] else None,
                "unique_name": row["UniqueNameLIF"],
                "field_normalized": row["FieldWSpacesLIF"],
                "sub_schema": row["SubSchemaLIF"]
            })

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({"schema": "LIF", "field_count": len(fields), "fields": fields}, f, indent=2)

    print(f"LIF schema: {len(fields)} fields -> {output_file}")
    return fields


def convert_gold_mappings():
    """Convert gold mapping CSV to clean JSON format.

    Restructures from LIF-centric to mapping-centric format.
    Only includes verified matches (MappingType=CLEAN_MATCH).
    """
    input_file = GOLD_DIR / "pdp_to_lif_mapping_20260115_w_manual_check_w_manual_check_mapping_type.csv"
    output_file = OUTPUT_DIR / "gold_mappings.json"

    verified_mappings = []
    all_lif_fields = []
    skipped = {"no_match": 0, "empty_pdp": 0}

    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Track all LIF fields
            lif_info = {
                "schema": row["SchemaLIF"],
                "full_path": row["FullPathLIF"],
                "field": row["FieldLIF"],
                "description": row["DescriptionLIF"]
            }
            all_lif_fields.append(lif_info)

            # Use MappingType column to determine match status
            mapping_type = row.get("MappingType", "").strip()
            if mapping_type != "CLEAN_MATCH":
                if mapping_type == "NO_MATCH":
                    skipped["no_match"] += 1
                else:
                    skipped["empty_pdp"] += 1
                continue

            pdp_field = row.get("ColumnPDP", "").strip()
            if not pdp_field:
                skipped["empty_pdp"] += 1
                continue

            # Clean mapping record
            mapping = {
                "pdp_field": pdp_field,
                "pdp_description": row.get("DescriptionPDP", "").strip(),
                "lif_schema": row["SchemaLIF"],
                "lif_full_path": row["FullPathLIF"],
                "lif_field": row["FieldLIF"],
                "lif_description": row["DescriptionLIF"],
                "cosine_similarity": float(row["PDPCosineSimilarity"]) if row.get("PDPCosineSimilarity") else None,
                "match_type": row.get("MatchType", "").strip(),
                "notes": row.get("Notes", "").strip() if row.get("Notes") else None
            }
            verified_mappings.append(mapping)

    # Group by PDP field to identify splits
    pdp_to_lif = {}
    for m in verified_mappings:
        pdp = m["pdp_field"]
        if pdp not in pdp_to_lif:
            pdp_to_lif[pdp] = []
        pdp_to_lif[pdp].append(m)

    # Identify mapping types
    mapping_summary = []
    for pdp_field, mappings in pdp_to_lif.items():
        if len(mappings) == 1:
            mapping_type = "CLEAN_MATCH"
        else:
            mapping_type = "SPLIT"  # One PDP -> multiple LIF

        mapping_summary.append({
            "pdp_field": pdp_field,
            "pdp_description": mappings[0]["pdp_description"],
            "mapping_type": mapping_type,
            "target_count": len(mappings),
            "targets": [
                {
                    # Use Schema.Path.Field format for consistency with lif_fields.json
                    "lif_key": f"{m['lif_schema']}.{m['lif_full_path']}" if m['lif_full_path'] else f"{m['lif_schema']}.{m['lif_field']}",
                    "lif_schema": m["lif_schema"],
                    "lif_full_path": m["lif_full_path"],
                    "lif_field": m["lif_field"],
                    "match_type": m["match_type"],
                    "cosine_similarity": m["cosine_similarity"]
                }
                for m in mappings
            ]
        })

    output = {
        "source": "pdp_to_lif_mapping_20260115_w_manual_check_w_manual_check_mapping_type.csv",
        "total_lif_fields": len(all_lif_fields),
        "verified_mappings": len(verified_mappings),
        "unique_pdp_fields_mapped": len(pdp_to_lif),
        "skipped": skipped,
        "mappings_by_type": {
            "CLEAN_MATCH": sum(1 for m in mapping_summary if m["mapping_type"] == "CLEAN_MATCH"),
            "SPLIT": sum(1 for m in mapping_summary if m["mapping_type"] == "SPLIT"),
        },
        "mappings": mapping_summary,
        "raw_verified": verified_mappings
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Gold mappings: {len(verified_mappings)} verified -> {output_file}")
    print(f"  - Unique PDP fields: {len(pdp_to_lif)}")
    print(f"  - CLEAN_MATCH: {output['mappings_by_type']['CLEAN_MATCH']}")
    print(f"  - SPLIT: {output['mappings_by_type']['SPLIT']}")
    print(f"  - Skipped: {skipped}")

    return output


def main():
    """Run all conversions."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Converting schemas to JSON...\n")

    pdp = convert_pdp_schema()
    print()

    cdtl = convert_cdtl_schema()
    print()

    lif = convert_lif_schema()
    print()

    gold = convert_gold_mappings()
    print()

    print("Done!")


if __name__ == "__main__":
    main()
