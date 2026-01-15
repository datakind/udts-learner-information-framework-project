#!/usr/bin/env python3
"""CLI entry point for silver dataset generation."""

import argparse
import sys

from . import generator


def main():
    parser = argparse.ArgumentParser(
        description="Generate silver dataset for schema mapping evaluation"
    )
    parser.add_argument(
        "--source",
        type=str,
        choices=["pdp", "cdtl"],
        default="pdp",
        help="Source schema to map (pdp or cdtl)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate setup without making API calls",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of fields to process",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Start fresh, ignoring any existing progress",
    )

    args = parser.parse_args()

    try:
        result = generator.run_generation(
            source=args.source,
            limit=args.limit,
            dry_run=args.dry_run,
            force=args.force,
        )

        if args.dry_run:
            print(f"\n=== DRY RUN ({args.source.upper()}) ===")
            print(f"Source fields: {result['source_field_count']}")
            print(f"LIF fields: {result['lif_field_count']}")
            print(f"Valid targets: {result['valid_targets_count']}")
            print(f"System prompt: {result['system_prompt_length']} chars")
            print(f"Output JSON: {result['output_json']}")
            print(f"Output CSV: {result['output_csv']}")
            print(f"\nSample user prompt:\n{result['sample_user_prompt']}")
            print("\n=== SETUP VALIDATED ===")
        else:
            print(f"\n=== GENERATION COMPLETE ({args.source.upper()}) ===", flush=True)
            print(f"Run ID: {result['run_id']}", flush=True)
            print(f"Successful: {result['successful']}", flush=True)
            print(f"Failed: {result['failed']}", flush=True)
            print(f"Total cost: ${result['total_cost_usd']:.4f}", flush=True)
            print(f"Cached tokens: {result['total_cached_tokens']}", flush=True)

    except FileNotFoundError as e:
        print(f"ERROR: Required file not found: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted. Progress has been saved.", flush=True)
        sys.exit(130)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
