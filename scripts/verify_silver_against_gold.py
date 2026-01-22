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


def main():
    base = Path(__file__).parent.parent

    # Paths
    pdp_silver = base / "data/silver/pdp_silver.csv"
    cdtl_silver = base / "data/silver/cdtl_silver.csv"
    pdp_gold = base / "data/reference/pdp_gold_eval.json"
    cdtl_gold = base / "data/reference/cdtl_gold_eval.json"

    output_dir = base / "data/silver"

    # Verify PDP
    print("Loading PDP gold mappings...")
    gold_pdp, invalid_pdp = load_gold_eval(pdp_gold)
    print(f"  Found {len(gold_pdp)} positive mappings, {len(invalid_pdp)} invalid targets")

    print("Verifying PDP silver against gold...")
    pdp_output = output_dir / "pdp_silver_verified_by_gold.csv"
    pdp_stats = verify_silver(pdp_silver, gold_pdp, invalid_pdp, "source_field", pdp_output)

    print(f"  Total: {pdp_stats['total']}")
    print(f"    - Has positive mapping in gold: {pdp_stats['positive_in_gold']}")
    print(f"    - Should be NO_MATCH: {pdp_stats['negative_in_gold']}")
    print(f"  Matched: {pdp_stats['matched']} ({100*pdp_stats['matched']/pdp_stats['total']:.1f}%)")
    print(f"  Mismatched: {pdp_stats['mismatched']}")
    print(f"  Written to: {pdp_output}")

    # Verify CDTL
    print("\nLoading CDTL gold mappings...")
    gold_cdtl, invalid_cdtl = load_gold_eval(cdtl_gold)
    print(f"  Found {len(gold_cdtl)} positive mappings, {len(invalid_cdtl)} invalid targets")

    print("Verifying CDTL silver against gold...")
    cdtl_output = output_dir / "cdtl_silver_verified_by_gold.csv"
    cdtl_stats = verify_silver(cdtl_silver, gold_cdtl, invalid_cdtl, "source_full_path", cdtl_output)

    print(f"  Total: {cdtl_stats['total']}")
    print(f"    - Has positive mapping in gold: {cdtl_stats['positive_in_gold']}")
    print(f"    - Should be NO_MATCH: {cdtl_stats['negative_in_gold']}")
    print(f"  Matched: {cdtl_stats['matched']} ({100*cdtl_stats['matched']/cdtl_stats['total']:.1f}%)")
    print(f"  Mismatched: {cdtl_stats['mismatched']}")
    print(f"  Written to: {cdtl_output}")


if __name__ == "__main__":
    main()
