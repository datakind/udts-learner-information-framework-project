#!/usr/bin/env python3
"""
Generate synthetic transform labels for H3 hypothesis testing.

Uses Claude Opus to classify whether each verified mapping requires
a data transformation (beyond simple field renaming).

Usage:
    python synthetic/h3_transforms/generate.py [--dry-run] [--limit N]

Output:
    synthetic/h3_transforms/transform_labels.json
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add lib to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "lib"))

# Lazy import for ai module (may not be installed in all environments)
generate_text = None
GenerationResult = None

def _ensure_ai_module():
    global generate_text, GenerationResult
    if generate_text is None:
        from ai import generate_text as gt, GenerationResult as gr
        generate_text = gt
        GenerationResult = gr

PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = Path(__file__).parent


SYSTEM_PROMPT = """You are a data integration expert specializing in schema mapping and ETL transformations.

Your task is to determine whether a field mapping requires data transformation logic beyond simple renaming.

A transformation is required when:
- Date/time formats differ (e.g., YYYYMMDD → ISO 8601)
- Enumerated values need mapping (e.g., codes to full text, or different code sets)
- Data types differ (e.g., string representation of number vs actual number)
- Units need conversion
- Values need parsing/splitting/combining
- Character encoding or normalization differs
- Null/empty value handling differs between schemas

A transformation is NOT required when:
- Simple field renaming suffices
- Data can be copied directly without modification
- The semantic meaning and format are equivalent"""


PROMPT_TEMPLATE = """Analyze this field mapping and determine if data transformation is required.

SOURCE SCHEMA: Postsecondary Data Partnership (PDP)
TARGET SCHEMA: Learner Information Framework (LIF)

SOURCE FIELD:
- Name: {source_field}
- Description: {source_description}

TARGET FIELD:
- Path: {target_path}
- Name: {target_field}
- Description: {target_description}

TASK: Determine if this mapping requires data transformation beyond simple renaming.

Respond with valid JSON only:
{{
  "requires_transform": <true|false>,
  "confidence": <1-5>,
  "transform_type": "<format|enumeration|type|parsing|encoding|null_handling|none>",
  "reasoning": "<brief explanation of why transformation is or is not needed>",
  "transform_example": "<if applicable, example of what transformation would look like, otherwise null>"
}}"""


def load_gold_mappings() -> dict:
    """Load the gold mappings with full details."""
    gold_path = DATA_DIR / "processed" / "gold_mappings.json"
    with open(gold_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_lif_schema() -> dict:
    """Load LIF schema for target descriptions."""
    lif_path = DATA_DIR / "processed" / "lif_schema.json"
    with open(lif_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Index by Schema.FullPath for quick lookup
    indexed = {}
    for field in data["fields"]:
        key = f"{field['schema']}.{field['full_path']}" if field['full_path'] else f"{field['schema']}.{field['field']}"
        indexed[key] = field
    return indexed


def generate_transform_label(
    mapping: dict,
    target_info: dict,
    lif_schema: dict,
    dry_run: bool = False
) -> dict:
    """Generate transform label for a single mapping using Opus."""

    source_field = mapping["pdp_field"]
    source_desc = mapping["pdp_description"]

    # Get target details
    target_path = target_info["lif_key"]
    target_field = target_info["lif_field"]

    # Look up target description from LIF schema
    lif_field_info = lif_schema.get(target_path, {})
    target_desc = lif_field_info.get("description", "No description available")

    prompt = PROMPT_TEMPLATE.format(
        source_field=source_field,
        source_description=source_desc,
        target_path=target_path,
        target_field=target_field,
        target_description=target_desc
    )

    if dry_run:
        print(f"  [DRY RUN] Would call Opus for: {source_field} → {target_path}")
        return {
            "source_field": source_field,
            "target_path": target_path,
            "target_field": target_field,
            "source_description": source_desc,
            "target_description": target_desc,
            "dry_run": True
        }

    # Only import AI module when actually making API calls
    _ensure_ai_module()

    print(f"  Generating label for: {source_field} → {target_path}")

    result = generate_text(
        prompt=prompt,
        model="claude-opus",
        system=SYSTEM_PROMPT,
        temperature=0.0,
        max_tokens=500
    )

    # Parse JSON response
    try:
        response_data = json.loads(result.text)
    except json.JSONDecodeError:
        # Try to extract JSON from response
        import re
        json_match = re.search(r'\{[^{}]*\}', result.text, re.DOTALL)
        if json_match:
            response_data = json.loads(json_match.group())
        else:
            response_data = {
                "requires_transform": None,
                "confidence": 0,
                "transform_type": "parse_error",
                "reasoning": f"Failed to parse response: {result.text[:200]}",
                "transform_example": None
            }

    return {
        "source_field": source_field,
        "target_path": target_path,
        "target_field": target_field,
        "source_description": source_desc,
        "target_description": target_desc,
        **response_data,
        "model": result.model,
        "cost_usd": result.cost_usd,
        "tokens": {
            "input": result.usage.input_tokens,
            "output": result.usage.output_tokens,
            "cached": result.usage.cached_tokens
        }
    }


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic transform labels using Opus")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be done without calling API")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of mappings to process")
    args = parser.parse_args()

    print("Loading data...")
    gold = load_gold_mappings()
    lif_schema = load_lif_schema()

    # Flatten mappings (handle SPLIT cases with multiple targets)
    all_mappings = []
    for mapping in gold["mappings"]:
        for target in mapping["targets"]:
            all_mappings.append({
                "mapping": mapping,
                "target": target
            })

    print(f"Found {len(all_mappings)} source→target pairs to label")

    if args.limit:
        all_mappings = all_mappings[:args.limit]
        print(f"Limited to {args.limit} mappings")

    if args.dry_run:
        print("\n[DRY RUN MODE - No API calls will be made]\n")

    # Generate labels
    results = []
    total_cost = 0.0

    print("\nGenerating transform labels...")
    for i, item in enumerate(all_mappings, 1):
        print(f"\n[{i}/{len(all_mappings)}]")

        label = generate_transform_label(
            mapping=item["mapping"],
            target_info=item["target"],
            lif_schema=lif_schema,
            dry_run=args.dry_run
        )
        results.append(label)

        if not args.dry_run:
            total_cost += label.get("cost_usd", 0)
            print(f"    requires_transform: {label.get('requires_transform')}")
            print(f"    transform_type: {label.get('transform_type')}")
            print(f"    cost: ${label.get('cost_usd', 0):.4f}")

    # Summary
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)

    if not args.dry_run:
        transforms_required = sum(1 for r in results if r.get("requires_transform") is True)
        transforms_not_required = sum(1 for r in results if r.get("requires_transform") is False)
        parse_errors = sum(1 for r in results if r.get("requires_transform") is None)

        print(f"Total mappings processed: {len(results)}")
        print(f"Requires transform: {transforms_required}")
        print(f"No transform needed: {transforms_not_required}")
        print(f"Parse errors: {parse_errors}")
        print(f"Total cost: ${total_cost:.4f}")

        # Save results
        output = {
            "description": "Synthetic transform labels for H3 hypothesis testing",
            "generated_by": "claude-opus-4-5-20251101",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_mappings": len(results),
            "summary": {
                "requires_transform": transforms_required,
                "no_transform": transforms_not_required,
                "parse_errors": parse_errors,
                "total_cost_usd": total_cost
            },
            "labels": results
        }

        output_path = OUTPUT_DIR / "transform_labels.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2)
        print(f"\nSaved to: {output_path}")
    else:
        print(f"Would process {len(results)} mappings")
        print("Run without --dry-run to generate actual labels")


if __name__ == "__main__":
    main()
