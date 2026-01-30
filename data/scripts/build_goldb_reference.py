#!/usr/bin/env python3
"""
Build Gold-B evaluation reference data from Tara-verified silver datasets.

Gold-B = Silver (Opus-generated) + Gold (original) + Tara's verification/corrections

Creates:
- {source}_goldb_eval.json - Positive mappings + invalid targets + transform data

This differs from gold_eval.json by:
1. Including Tara's additions/corrections from verification
2. Including transform ground truth (requires_transform, transform_description)

Usage:
    uv run python data/scripts/build_goldb_reference.py
"""

import csv
import json
from pathlib import Path
from dataclasses import dataclass, asdict


PROJECT_ROOT = Path(__file__).parent.parent.parent
SILVER_DIR = PROJECT_ROOT / "data" / "silver"
OUTPUT_DIR = PROJECT_ROOT / "data" / "reference"

# Tara-verified files (silver verified against gold + Tara's manual corrections)
VERIFIED_FILES = {
    "pdp": SILVER_DIR / "pdp_silver_batch_verified_by_gold_tara_additions_20260126.csv",
    "cdtl": SILVER_DIR / "cdtl_silver_batch_verified_by_gold_tara_additions_20260126.csv",
}


@dataclass
class Mapping:
    """A verified source→target mapping with transform info."""
    source: str
    source_description: str
    targets: list[str]
    mapping_type: str
    requires_transform: bool
    transform_description: str | None


def parse_bool(value: str) -> bool:
    """Parse boolean from CSV string."""
    return value.strip().upper() == "TRUE"


def parse_targets(value: str) -> list[str]:
    """Parse target field(s) from CSV - handles pipe-separated SPLITs."""
    if not value or value.strip().upper() == "NO_MATCH":
        return []
    return [t.strip() for t in value.split("|") if t.strip()]


def load_verified_csv(path: Path) -> tuple[list[Mapping], list[str], dict]:
    """Load verified CSV and extract mappings + invalid targets.

    Returns:
        - mappings: List of positive mappings (with transform info)
        - invalid_targets: List of LIF fields with no source
        - stats: Summary statistics
    """
    mappings = []
    invalid_targets = set()

    stats = {
        "total_rows": 0,
        "positive_mappings": 0,
        "no_match": 0,
        "transforms_required": 0,
        "verified_correct": 0,
        "verified_incorrect": 0,
    }

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            stats["total_rows"] += 1

            source = row.get("source_field", "").strip()
            source_desc = row.get("source_description", "").strip()
            mapping_type = row.get("mapping_type", "").strip()
            targets_str = row.get("target_fields", "").strip()
            requires_transform = parse_bool(row.get("requires_transform", ""))
            transform_desc = row.get("transform_description", "").strip() or None

            # Check verification status
            verified = parse_bool(row.get("verified", ""))
            mapping_type_verif = row.get("mapping_type_verification", "").strip()

            if verified and mapping_type_verif == "INCORRECT":
                stats["verified_incorrect"] += 1
                # Skip incorrect mappings - use gold_target/gold_type instead
                gold_target = row.get("gold_target", "").strip()
                gold_type = row.get("gold_type", "").strip()
                if gold_type and gold_type != "NO_MATCH":
                    targets = parse_targets(gold_target)
                    if targets:
                        mappings.append(Mapping(
                            source=source,
                            source_description=source_desc,
                            targets=targets,
                            mapping_type=gold_type,
                            requires_transform=requires_transform,
                            transform_description=transform_desc,
                        ))
                        stats["positive_mappings"] += 1
                continue
            elif verified:
                stats["verified_correct"] += 1

            # Handle based on mapping type
            if mapping_type == "NO_MATCH":
                stats["no_match"] += 1
                # NO_MATCH means this source has no valid target
                # We track invalid_targets at the LIF field level separately
            else:
                targets = parse_targets(targets_str)
                if targets:
                    mappings.append(Mapping(
                        source=source,
                        source_description=source_desc,
                        targets=targets,
                        mapping_type=mapping_type,
                        requires_transform=requires_transform,
                        transform_description=transform_desc,
                    ))
                    stats["positive_mappings"] += 1
                    if requires_transform:
                        stats["transforms_required"] += 1

    # Build invalid_targets from gold data
    # Re-read to get gold NO_MATCH entries
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            gold_type = row.get("gold_type", "").strip()
            gold_target = row.get("gold_target", "").strip()
            if gold_type == "NO_MATCH" and not gold_target:
                # This source maps to NO_MATCH in gold
                pass  # We handle this at source level, not target level

    return mappings, list(invalid_targets), stats


def load_invalid_targets_from_gold(schema: str) -> list[str]:
    """Load invalid targets from original gold_eval.json."""
    gold_path = OUTPUT_DIR / f"{schema}_gold_eval.json"
    with open(gold_path, "r") as f:
        data = json.load(f)
    return data.get("invalid_targets", {}).get("targets", [])


def build_goldb_eval(schema: str) -> dict:
    """Build Gold-B evaluation data for a schema."""
    verified_path = VERIFIED_FILES[schema]

    print(f"\nLoading {schema.upper()} verified data from:")
    print(f"  {verified_path.name}")

    mappings, _, stats = load_verified_csv(verified_path)

    # Get invalid targets from original gold (preserved from original evaluation)
    invalid_targets = load_invalid_targets_from_gold(schema)

    # Count transform types
    transform_count = sum(1 for m in mappings if m.requires_transform)
    clean_match = sum(1 for m in mappings if m.mapping_type == "CLEAN_MATCH")
    split_match = sum(1 for m in mappings if m.mapping_type == "SPLIT")

    print(f"\nStats:")
    print(f"  Total rows processed: {stats['total_rows']}")
    print(f"  Positive mappings: {len(mappings)} ({clean_match} CLEAN, {split_match} SPLIT)")
    print(f"  Transforms required: {transform_count}")
    print(f"  Invalid targets (from gold): {len(invalid_targets)}")
    print(f"  Verified correct: {stats['verified_correct']}")
    print(f"  Verified incorrect (using gold): {stats['verified_incorrect']}")

    # Build output structure
    output = {
        "description": f"Gold-B evaluation data for {schema.upper()}→LIF mapping (enhanced with Tara verification)",
        "source_schema": schema,
        "positive_mappings": {
            "description": "Verified source→target mappings including Tara's additions and corrections",
            "count": len(mappings),
            "original_gold_count": len(mappings) - stats.get("additions", 0),
            "additions": 0,  # TODO: track additions from Tara
            "corrections": stats["verified_incorrect"],
            "mappings": [asdict(m) for m in mappings]
        },
        "invalid_targets": {
            "description": "LIF fields with NO source from this schema (FP if predicted)",
            "count": len(invalid_targets),
            "targets": invalid_targets
        },
        "transform_ground_truth": {
            "description": "Fields requiring data transformation (for Tier 2 evaluation)",
            "count": transform_count,
            "fields": [
                {
                    "source": m.source,
                    "target": m.targets[0] if len(m.targets) == 1 else m.targets,
                    "transform_description": m.transform_description
                }
                for m in mappings if m.requires_transform
            ]
        }
    }

    return output


def main():
    print("Building Gold-B evaluation reference data...")
    print("=" * 60)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for schema in ["pdp", "cdtl"]:
        print(f"\n{'='*60}")
        print(f"{schema.upper()}")
        print("=" * 60)

        output = build_goldb_eval(schema)

        # Save to JSON
        output_path = OUTPUT_DIR / f"{schema}_goldb_eval.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2)

        print(f"\nSaved: {output_path}")

    print("\n" + "=" * 60)
    print("Done!")
    print("\nGold-B files now include transform ground truth for Tier 2 evaluation.")


if __name__ == "__main__":
    main()
