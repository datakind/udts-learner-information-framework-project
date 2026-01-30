#!/usr/bin/env python3
"""
Verify silver datasets against gold ground truth.

Adds a 'gold_match' column to silver CSVs indicating whether the AI-generated
mapping agrees with the human-verified gold mapping.

Uses the consolidated gold_eval.json files which contain:
- positive_mappings: verified source→target mappings
- invalid_targets: LIF fields that have no source mapping

Logic:
- If source IS in positive_mappings: compare silver target/type with gold
- If source is NOT in positive_mappings: correct answer is NO_MATCH
  - Silver says NO_MATCH → TRUE
  - Silver predicts a target → FALSE

Usage:
    uv run python scripts/verify_silver_against_gold.py
"""

import csv
import json
from pathlib import Path


def load_gold_eval(gold_path: Path) -> tuple[dict, set]:
    """Load gold evaluation data from JSON.

    Returns:
        - mappings: {source_field: (targets_set, mapping_type)}
        - invalid_targets: set of LIF fields with no source mapping
    """
    with open(gold_path, "r") as f:
        data = json.load(f)

    mappings = {}
    for m in data["positive_mappings"]["mappings"]:
        source = m["source"]
        targets = set(m["targets"])
        mapping_type = m["mapping_type"]
        mappings[source] = (targets, mapping_type)

    invalid_targets = set(data["invalid_targets"]["targets"])

    return mappings, invalid_targets


def normalize_target(target: str) -> set[str]:
    """Normalize target field(s) to a set for comparison.

    Handles pipe-separated values (SPLIT mappings).
    """
    if not target or target == "NO_MATCH":
        return set()
    # Split on pipe for SPLIT mappings
    return {t.strip() for t in target.split("|") if t.strip()}


def verify_silver(
    silver_path: Path,
    gold_mappings: dict[str, tuple[set, str]],
    invalid_targets: set[str],
    source_key: str,
    output_path: Path,
) -> dict:
    """Verify silver CSV against gold and write output with gold_match column.

    Args:
        silver_path: Path to silver CSV
        gold_mappings: {source: (targets_set, mapping_type)}
        invalid_targets: Set of LIF fields with no source mapping
        source_key: Column name for source field in silver CSV
        output_path: Where to write verified CSV

    Returns:
        Stats dict with match counts
    """
    stats = {
        "total": 0,
        "matched": 0,
        "mismatched": 0,
        "target_match": 0,
        "type_match": 0,
        # Breakdown by category
        "positive_in_gold": 0,  # Source has a positive mapping in gold
        "negative_in_gold": 0,  # Source should be NO_MATCH
    }

    rows = []
    with open(silver_path, "r") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames) + ["gold_match", "gold_target", "gold_type"]

        for row in reader:
            stats["total"] += 1
            source = row.get(source_key, "").strip()
            silver_target = row.get("target_fields", "").strip()
            silver_type = row.get("mapping_type", "").strip()

            silver_targets = normalize_target(silver_target)

            if source in gold_mappings:
                # Source has a known positive mapping in gold
                stats["positive_in_gold"] += 1
                gold_targets, gold_type = gold_mappings[source]

                targets_match = silver_targets == gold_targets
                types_match = silver_type == gold_type

                if targets_match:
                    stats["target_match"] += 1
                if types_match:
                    stats["type_match"] += 1

                if targets_match and types_match:
                    row["gold_match"] = "TRUE"
                    stats["matched"] += 1
                else:
                    row["gold_match"] = "FALSE"
                    stats["mismatched"] += 1

                row["gold_target"] = "|".join(sorted(gold_targets))
                row["gold_type"] = gold_type

            else:
                # Source is NOT in positive_mappings → correct answer is NO_MATCH
                stats["negative_in_gold"] += 1

                if silver_type == "NO_MATCH":
                    # Silver correctly predicted NO_MATCH
                    row["gold_match"] = "TRUE"
                    stats["matched"] += 1
                    stats["target_match"] += 1
                    stats["type_match"] += 1
                else:
                    # Silver predicted a target when it should have said NO_MATCH
                    row["gold_match"] = "FALSE"
                    stats["mismatched"] += 1

                row["gold_target"] = "NO_MATCH"
                row["gold_type"] = "NO_MATCH"

            rows.append(row)

    # Write output
    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return stats


def verify_schema(
    name: str,
    silver_path: Path,
    gold_path: Path,
    output_path: Path,
) -> dict | None:
    """Verify a single silver file against gold.

    Returns stats dict or None if silver file doesn't exist.
    """
    if not silver_path.exists():
        print(f"  Skipping {name}: {silver_path.name} not found")
        return None

    print(f"Loading {name} gold mappings...")
    gold_mappings, invalid_targets = load_gold_eval(gold_path)
    print(f"  Found {len(gold_mappings)} positive mappings, {len(invalid_targets)} invalid targets")

    print(f"Verifying {name} silver against gold...")
    stats = verify_silver(silver_path, gold_mappings, invalid_targets, "source_field", output_path)

    print(f"  Total: {stats['total']}")
    print(f"    - Has positive mapping in gold: {stats['positive_in_gold']}")
    print(f"    - Should be NO_MATCH: {stats['negative_in_gold']}")
    print(f"  Matched: {stats['matched']} ({100*stats['matched']/stats['total']:.1f}%)")
    print(f"  Mismatched: {stats['mismatched']}")
    print(f"  Written to: {output_path}")

    return stats


def main():
    base = Path(__file__).parent.parent
    output_dir = base / "data/silver"

    # Gold reference files
    pdp_gold = base / "data/reference/pdp_gold_eval.json"
    cdtl_gold = base / "data/reference/cdtl_gold_eval.json"

    # Define all silver files to verify (original + batch)
    silver_files = [
        # (name, silver_path, gold_path, output_path)
        ("PDP", output_dir / "pdp_silver.csv", pdp_gold, output_dir / "pdp_silver_verified_by_gold.csv"),
        ("PDP batch", output_dir / "pdp_silver_batch.csv", pdp_gold, output_dir / "pdp_silver_batch_verified_by_gold.csv"),
        ("CDTL", output_dir / "cdtl_silver.csv", cdtl_gold, output_dir / "cdtl_silver_verified_by_gold.csv"),
        ("CDTL batch", output_dir / "cdtl_silver_batch.csv", cdtl_gold, output_dir / "cdtl_silver_batch_verified_by_gold.csv"),
    ]

    for name, silver_path, gold_path, output_path in silver_files:
        print(f"\n{'='*50}")
        verify_schema(name, silver_path, gold_path, output_path)
        print()


if __name__ == "__main__":
    main()
