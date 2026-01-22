#!/usr/bin/env python3
"""Check if silver 'hallucinations' are actually valid LIF fields."""

import csv
import json

# Load LIF fields
with open("data/reference/lif_fields.json") as f:
    lif_fields = {field["key"] for field in json.load(f)["fields"]}

# Load gold invalid targets
with open("data/reference/cdtl_gold_eval.json") as f:
    invalid_targets = set(json.load(f)["invalid_targets"]["targets"])

print(f"Total LIF fields: {len(lif_fields)}")
print(f"Invalid targets (no CDTL source per gold): {len(invalid_targets)}")
print()

# Check hallucinations
hallucinations_valid = []
hallucinations_in_invalid = []

with open("data/silver/cdtl_silver_verified_by_gold.csv") as f:
    for row in csv.DictReader(f):
        is_hallucination = (
            row["gold_match"] == "FALSE"
            and row["gold_type"] == "NO_MATCH"
            and row["mapping_type"] != "NO_MATCH"
        )
        if is_hallucination:
            targets = row["target_fields"].split("|")
            t = targets[0]
            in_lif = t in lif_fields
            in_invalid = t in invalid_targets

            if in_lif and not in_invalid:
                hallucinations_valid.append((row["source_full_path"], t, row["confidence"]))
            else:
                hallucinations_in_invalid.append((row["source_full_path"], t))

print(f"=== 'Hallucinations' where target is VALID LIF field NOT in invalid_targets ===")
print(f"(These are likely CORRECT mappings that gold missed)")
print()
for source, target, conf in sorted(hallucinations_valid, key=lambda x: -int(x[2])):
    print(f"[conf={conf}] {source[:50]:<50} -> {target}")

print()
print(f"=== 'Hallucinations' where target IS in invalid_targets ===")
print(f"(These are actual errors - silver predicted a target gold says has no source)")
print()
for source, target in hallucinations_in_invalid:
    print(f"{source[:50]:<50} -> {target}")

print()
print(f"Summary of {len(hallucinations_valid) + len(hallucinations_in_invalid)} 'hallucinations':")
print(f"  - Likely CORRECT (gold missed): {len(hallucinations_valid)}")
print(f"  - Likely WRONG (in invalid_targets): {len(hallucinations_in_invalid)}")
