#!/usr/bin/env python3
"""
Build clean reference mappings for experiment evaluation.

Supports both PDP and CDTL source schemas mapping to LIF.

Creates for each source schema:
1. {source}_to_lif_reference.json - Full reference with status tracking
2. {source}_gold_eval.json - Verified mappings only for evaluation

Also creates:
- lif_fields.json - All valid LIF target fields (for hallucination detection)

Usage:
    python data/scripts/build_reference.py
"""

import csv
import json
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SCHEMAS_DIR = DATA_DIR / "schemas"
GOLD_DIR = DATA_DIR / "gold"
OUTPUT_DIR = DATA_DIR / "reference"


# Schema configurations
SCHEMAS = {
    "pdp": {
        "schema_file": "pdp_schema_20260108.csv",
        "gold_file": "pdp_to_lif_mapping_20260109_w_manual_check.csv",
        "field_col": "ColumnPDP",
        "desc_col": "DescriptionPDP",
        "norm_col": "ColumnWSpacesPDP",
        "similarity_col": "PDPCosineSimilarity",
    },
    "cdtl": {
        "schema_file": "cdtl_schema_20260108.csv",
        "gold_file": "cdtl_to_lif_mapping_20260109_w_manual_check.csv",
        "field_col": "UniqueNameCDTL",  # Use unique name as identifier
        "desc_col": "DescriptionCDTL",
        "norm_col": "NameWSpacesCDTL",
        "similarity_col": "CDTLCosineSimilarity",
        # Additional CDTL-specific columns
        "extra_cols": ["SchemaCDTL", "SchemaTypeCDTL", "PropertyCDTL", "FullPathCDTL", "DataTypeCDTL"]
    }
}


def load_source_schema(config):
    """Load source schema fields."""
    path = SCHEMAS_DIR / config["schema_file"]
    fields = {}
    extra_cols = config.get("extra_cols", [])

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            field_name = row[config["field_col"]]
            if not field_name:
                continue

            field_data = {
                "field": field_name,
                "description": row.get(config["desc_col"], ""),
                "normalized": row.get(config["norm_col"], "")
            }
            # Add extra columns if specified
            for col in extra_cols:
                if col in row:
                    field_data[col] = row[col]

            fields[field_name] = field_data

    return fields


def load_lif_schema():
    """Load LIF schema fields."""
    path = SCHEMAS_DIR / "reduced_lif_schema_20260108.csv"
    fields = {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = row["FullPathLIF"] or row["FieldLIF"]
            unique_key = f"{row['SchemaLIF']}.{key}" if row["SchemaLIF"] else key
            fields[unique_key] = {
                "schema": row["SchemaLIF"],
                "full_path": row["FullPathLIF"],
                "field": row["FieldLIF"],
                "description": row["DescriptionLIF"],
                "type": row["TypeLIF"],
                "required": row["RequiredLIF"] in ("1", "1.0"),
                "sub_schema": row["SubSchemaLIF"]
            }
    return fields


def load_gold_mappings(config):
    """Load gold mapping file and extract verified matches."""
    path = GOLD_DIR / config["gold_file"]
    field_col = config["field_col"]
    desc_col = config["desc_col"]
    sim_col = config["similarity_col"]

    verified = []
    no_match_lif = []

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lif_key = f"{row['SchemaLIF']}.{row['FullPathLIF'] or row['FieldLIF']}"
            source_field = row.get(field_col, "").strip()
            deemed_match = row.get("DeemedMatch", "").strip()
            notes = row.get("Notes", "").strip()

            if "no match" in notes.lower():
                no_match_lif.append(lif_key)

            if not source_field:
                continue

            if deemed_match == "Yes":
                sim_value = row.get(sim_col, "")
                verified.append({
                    "source_field": source_field,
                    "source_description": row.get(desc_col, "").strip(),
                    "lif_schema": row["SchemaLIF"],
                    "lif_full_path": row["FullPathLIF"],
                    "lif_field": row["FieldLIF"],
                    "lif_key": lif_key,
                    "cosine_similarity": float(sim_value) if sim_value else None,
                    "match_type": row.get("MatchType", "").strip(),
                    "notes": notes
                })

    return verified, no_match_lif


def build_reference_for_schema(schema_name, config, lif_fields):
    """Build reference mapping for a single source schema."""
    print(f"\n{'='*50}")
    print(f"Processing {schema_name.upper()} schema")
    print('='*50)

    source_fields = load_source_schema(config)
    print(f"  Source fields: {len(source_fields)}")

    verified, no_match_lif = load_gold_mappings(config)
    print(f"  Verified mappings: {len(verified)}")
    print(f"  LIF fields marked no-match: {len(no_match_lif)}")

    # Build source-centric reference
    source_reference = {}

    for m in verified:
        src = m["source_field"]
        if src not in source_reference:
            source_reference[src] = {
                "source_field": src,
                "source_description": m["source_description"],
                "status": "VERIFIED",
                "targets": []
            }
        source_reference[src]["targets"].append({
            "lif_key": m["lif_key"],
            "lif_schema": m["lif_schema"],
            "lif_full_path": m["lif_full_path"],
            "lif_field": m["lif_field"],
            "match_type": m["match_type"],
            "cosine_similarity": m["cosine_similarity"]
        })

    # Determine mapping type
    for src, ref in source_reference.items():
        ref["mapping_type"] = "CLEAN_MATCH" if len(ref["targets"]) == 1 else "SPLIT"

    # Add fields with no mapping data
    for src, info in source_fields.items():
        if src not in source_reference:
            source_reference[src] = {
                "source_field": src,
                "source_description": info["description"],
                "status": "NO_DATA",
                "mapping_type": "UNKNOWN",
                "targets": []
            }

    # Stats
    stats = {
        "source_schema": schema_name,
        "total_source_fields": len(source_fields),
        "total_lif_fields": len(lif_fields),
        "verified": len([r for r in source_reference.values() if r["status"] == "VERIFIED"]),
        "no_data": len([r for r in source_reference.values() if r["status"] == "NO_DATA"]),
        "clean_match": len([r for r in source_reference.values() if r.get("mapping_type") == "CLEAN_MATCH"]),
        "split": len([r for r in source_reference.values() if r.get("mapping_type") == "SPLIT"]),
    }

    print(f"\n  VERIFIED:    {stats['verified']}")
    print(f"  NO_DATA:     {stats['no_data']}")
    print(f"  CLEAN_MATCH: {stats['clean_match']}")
    print(f"  SPLIT:       {stats['split']}")

    return source_reference, stats


def save_reference(schema_name, source_reference, stats):
    """Save reference files for a schema."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Full reference
    ref_output = {
        "description": f"{schema_name.upper()} to LIF mapping reference",
        "stats": stats,
        "mappings": list(source_reference.values())
    }
    ref_path = OUTPUT_DIR / f"{schema_name}_to_lif_reference.json"
    with open(ref_path, "w", encoding="utf-8") as f:
        json.dump(ref_output, f, indent=2)
    print(f"  Saved: {ref_path}")

    # Evaluation format (verified only)
    eval_mappings = []
    for ref in source_reference.values():
        if ref["status"] == "VERIFIED":
            eval_mappings.append({
                "source": ref["source_field"],
                "source_description": ref["source_description"],
                "mapping_type": ref["mapping_type"],
                "targets": [t["lif_key"] for t in ref["targets"]]
            })

    eval_output = {
        "description": f"Verified {schema_name.upper()} to LIF mappings for evaluation",
        "source_schema": schema_name,
        "count": len(eval_mappings),
        "mappings": eval_mappings
    }
    eval_path = OUTPUT_DIR / f"{schema_name}_gold_eval.json"
    with open(eval_path, "w", encoding="utf-8") as f:
        json.dump(eval_output, f, indent=2)
    print(f"  Saved: {eval_path}")


def save_lif_fields(lif_fields):
    """Save LIF fields reference."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    lif_output = {
        "description": "All valid LIF target fields for hallucination detection",
        "count": len(lif_fields),
        "fields": list(lif_fields.keys()),
        "details": lif_fields
    }
    lif_path = OUTPUT_DIR / "lif_fields.json"
    with open(lif_path, "w", encoding="utf-8") as f:
        json.dump(lif_output, f, indent=2)
    print(f"\nSaved: {lif_path}")


def main():
    print("Building reference mappings for experiment...\n")

    # Load LIF schema once (shared target)
    print("Loading LIF schema...")
    lif_fields = load_lif_schema()
    print(f"  LIF fields: {len(lif_fields)}")

    # Process each source schema
    all_stats = {}
    for schema_name, config in SCHEMAS.items():
        source_ref, stats = build_reference_for_schema(schema_name, config, lif_fields)
        save_reference(schema_name, source_ref, stats)
        all_stats[schema_name] = stats

    # Save LIF fields
    save_lif_fields(lif_fields)

    # Summary
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)
    for name, stats in all_stats.items():
        coverage = stats['verified'] / stats['total_source_fields'] * 100
        print(f"{name.upper()}: {stats['verified']}/{stats['total_source_fields']} verified ({coverage:.1f}%)")

    print("\nDone!")


if __name__ == "__main__":
    main()
