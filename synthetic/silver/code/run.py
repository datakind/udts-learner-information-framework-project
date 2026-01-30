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
        help="Limit number of fields to process (field-by-field mode only)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Start fresh, ignoring any existing progress (field-by-field mode only)",
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help="Use batch mode: all fields in one API call (cheaper, faster)",
    )

    args = parser.parse_args()

    try:
        if args.batch:
            # Batch mode: all fields in one API call
            if args.limit or args.force:
                print("Note: --limit and --force flags are ignored in batch mode", flush=True)

            result = generator.run_generation_batch(
                source=args.source,
                dry_run=args.dry_run,
            )

            if args.dry_run:
                print(f"\n=== DRY RUN BATCH ({args.source.upper()}) ===")
                print(f"Source fields: {result['source_field_count']}")
                print(f"LIF fields: {result['lif_field_count']}")
                print(f"Valid targets: {result['valid_targets_count']}")
                print(f"System prompt: {result['system_prompt_length']} chars")
                print(f"User prompt: {result['user_prompt_length']} chars")
                print(f"Output JSON: {result['output_json']}")
                print(f"Output CSV: {result['output_csv']}")
                print(f"\nUser prompt start:\n{result['sample_user_prompt_start']}")
                print("\n=== SETUP VALIDATED ===")
            else:
                print(f"\n=== BATCH GENERATION COMPLETE ({args.source.upper()}) ===", flush=True)
                print(f"Run ID: {result['run_id']}", flush=True)
                print(f"Successful: {result['successful']}", flush=True)
                print(f"Failed: {result['failed']}", flush=True)
                print(f"Total cost: ${result['total_cost_usd']:.4f}", flush=True)
                print(f"Input tokens: {result['total_input_tokens']}", flush=True)
                print(f"Output tokens: {result['total_output_tokens']}", flush=True)
        else:
            # Field-by-field mode (original)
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
        print("\nInterrupted.", flush=True)
        sys.exit(130)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
