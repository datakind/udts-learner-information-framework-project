#!/usr/bin/env python3
"""
CLI for Experiment 1: Schema Mapping Baseline.

Usage:
    # Run source-to-target experiments (default, field-by-field)
    uv run python -m experiments.exp1.code.run_experiment --embedding E-01
    uv run python -m experiments.exp1.code.run_experiment --llm L-01
    uv run python -m experiments.exp1.code.run_experiment --tier 1
    uv run python -m experiments.exp1.code.run_experiment --all

    # Run batch experiments (all fields in one API call)
    uv run python -m experiments.exp1.code.run_experiment --llm L-03 --batch
    uv run python -m experiments.exp1.code.run_experiment --llm L-06 --batch --schema cdtl

    # Run target-to-source experiments (inverted direction)
    uv run python -m experiments.exp1.code.run_experiment --llm L-03 --target-to-source
    uv run python -m experiments.exp1.code.run_experiment --llm L-03 --target-to-source --schema pdp

    # Evaluate/re-evaluate runs
    uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver
    uv run python -m experiments.exp1.code.run_experiment --evaluate --reference gold --run-id L-06_pdp_...
    uv run python -m experiments.exp1.code.run_experiment --compare-refs

    # View results (filter by variant: standard, batch, t2s)
    uv run python -m experiments.exp1.code.run_experiment --list
    uv run python -m experiments.exp1.code.run_experiment --list --variant batch
    uv run python -m experiments.exp1.code.run_experiment --compare
    uv run python -m experiments.exp1.code.run_experiment --compare --variant batch
    uv run python -m experiments.exp1.code.run_experiment --costs

    # Manage runs
    uv run python -m experiments.exp1.code.run_experiment --delete
    uv run python -m experiments.exp1.code.run_experiment --clear --force
"""

import argparse
import os
import sys

from .config import OUTPUT_DIR, EMBEDDING_MODELS, LLM_MODELS
from .tracker import ExperimentTracker
from .runners import run_embedding_experiment, run_llm_experiment, run_tier, run_t2s_llm_experiment, run_batch_llm_experiment
from .evaluate import evaluate_runs, compare_references, evaluate_embedding_runs


# ============================================================================
# Display Commands
# ============================================================================

def cmd_list(limit: int = 20, variant: str | None = None):
    """List recent runs."""
    tracker = ExperimentTracker()
    runs = tracker.list_runs(limit=limit, variant=variant)

    if not runs:
        print("No runs found.")
        return

    filter_info = f" (variant={variant})" if variant else ""
    print(f"\n{'='*100}")
    print(f"Recent Runs (last {limit}){filter_info}")
    print(f"{'='*100}")
    print(f"{'Run ID':<45} {'Model':<20} {'Tier':<6} {'Variant':<10} {'Status':<10}")
    print("-" * 100)

    for run in runs:
        var = run.get('variant', 'standard') or 'standard'
        print(f"{run['run_id']:<45} {run['model_name']:<20} {run['tier'] or '-':<6} {var:<10} {run['status']:<10}")


def cmd_compare(tier: int | None = None, source_schema: str | None = None, variant: str | None = None):
    """Compare completed runs."""
    tracker = ExperimentTracker()
    runs = tracker.compare_runs(tier=tier, source_schema=source_schema, variant=variant)

    if not runs:
        print("No completed runs found.")
        return

    filters = []
    if tier:
        filters.append(f"Tier {tier}")
    if source_schema:
        filters.append(source_schema)
    if variant:
        filters.append(f"variant={variant}")
    filter_str = f" ({', '.join(filters)})" if filters else ""

    print(f"\n{'='*120}")
    print(f"Run Comparison{filter_str}")
    print(f"{'='*120}")
    print(f"{'Model':<25} {'Var':<8} {'F0.5':>7} {'MCC':>7} {'BalAcc':>7} {'Prec':>7} {'Recall':>7} {'Cost':>10} {'TP':>4} {'TN':>4}")
    print("-" * 120)

    for run in runs:
        cost_str = f"${run['total_usd']:.4f}" if run['total_usd'] else "free"
        tp = run.get('tp') or 0
        tn = run.get('tn') or 0
        mcc = run.get('mcc') or 0
        bal_acc = run.get('balanced_accuracy') or 0
        var = (run.get('variant') or 'std')[:7]
        print(f"{run['model_name']:<25} {var:<8} {run['f05'] or 0:>7.3f} {mcc:>7.3f} {bal_acc:>7.3f} {run['precision'] or 0:>7.3f} "
              f"{run['recall'] or 0:>7.3f} {cost_str:>10} {tp:>4} {tn:>4}")


def cmd_costs():
    """Show total costs."""
    tracker = ExperimentTracker()
    costs = tracker.get_total_costs()

    print(f"\n{'='*50}")
    print("Total Experiment Costs")
    print(f"{'='*50}")
    print(f"Runs:          {costs.get('run_count', 0)}")
    print(f"Total Cost:    ${costs.get('total_cost', 0) or 0:.4f}")
    print(f"Input Tokens:  {costs.get('total_input', 0) or 0:,}")
    print(f"Output Tokens: {costs.get('total_output', 0) or 0:,}")
    print(f"Cached Tokens: {costs.get('total_cached', 0) or 0:,}")


# ============================================================================
# Management Commands
# ============================================================================

def cmd_delete(run_id: str | None = None):
    """Delete run(s). Interactive if no run_id provided."""
    tracker = ExperimentTracker()

    if run_id:
        if tracker.delete_run(run_id):
            print(f"Deleted: {run_id}")
        else:
            print(f"Not found: {run_id}")
        return

    # Interactive mode
    import questionary

    runs = tracker.list_runs(limit=50)
    if not runs:
        print("No runs found.")
        return

    choices = [
        questionary.Choice(
            title=f"{r['run_id']} | {r['model_name']:<20} | T{r['tier'] or '?'} | {r['status']}",
            value=r['run_id']
        )
        for r in runs
    ]

    selected = questionary.checkbox(
        "Select runs to delete (↑↓ navigate, Space select, Enter confirm):",
        choices=choices,
        instruction=" "
    ).ask()

    if not selected:
        print("No runs selected.")
        return

    print(f"\nSelected {len(selected)} run(s):")
    for rid in selected:
        print(f"  - {rid}")

    if not questionary.confirm(f"Delete {len(selected)} run(s)?", default=False).ask():
        print("Cancelled.")
        return

    for rid in selected:
        if tracker.delete_run(rid):
            print(f"Deleted: {rid}")


def cmd_clear(force: bool = False):
    """Delete all runs."""
    if not force:
        print("This will delete ALL runs. Use --force to confirm.")
        return

    tracker = ExperimentTracker()
    count = tracker.delete_all_runs()
    print(f"Deleted {count} runs.")


# ============================================================================
# Main
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Experiment 1: Schema Mapping Baseline",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Run experiments
    parser.add_argument("--suite", choices=["v1", "v2"], default="v1",
                        help="Model suite: v1 (Jan 2026, default) or v2 (Nov 2026 refresh, outputs/v2/)")
    run_group = parser.add_argument_group("run experiments")
    run_group.add_argument("--embedding", choices=list(EMBEDDING_MODELS.keys()),
                           metavar="ID", help="Run embedding model (E-01 to E-04)")
    run_group.add_argument("--llm", choices=list(LLM_MODELS.keys()),
                           metavar="ID", help="Run LLM model (L-01 to L-08)")
    run_group.add_argument("--batch", action="store_true",
                           help="Run batch mapping (all fields in one API call)")
    run_group.add_argument("--target-to-source", action="store_true",
                           help="Run target-to-source direction (LIF→source) instead of source-to-target")
    run_group.add_argument("--tier", type=int, choices=[1, 2, 3],
                           help="Run all models in tier")
    run_group.add_argument("--all", action="store_true", help="Run all experiments")
    run_group.add_argument("--schema", choices=["pdp", "cdtl"],
                           help="Source schema (required for runs, evaluates both if omitted)")
    run_group.add_argument("--all-schemas", action="store_true",
                           help="Run on both PDP and CDTL schemas")
    run_group.add_argument("--variant", choices=["standard", "batch", "t2s"],
                           help="Filter by experiment variant (for list/compare)")

    # View results
    view_group = parser.add_argument_group("view results")
    view_group.add_argument("--list", action="store_true", help="List recent runs")
    view_group.add_argument("--compare", action="store_true", help="Compare runs")
    view_group.add_argument("--costs", action="store_true", help="Show total costs")

    # Evaluate runs
    eval_group = parser.add_argument_group("evaluate runs")
    eval_group.add_argument("--evaluate", action="store_true",
                            help="Evaluate/re-evaluate runs against a reference")
    eval_group.add_argument("--reference", choices=["gold", "silver", "goldb"],
                            help="Reference dataset for evaluation (goldb = enhanced with Tara verification)")
    eval_group.add_argument("--run-id", metavar="ID",
                            help="Specific run ID to evaluate (default: all LLM runs)")
    eval_group.add_argument("--compare-refs", action="store_true",
                            help="Compare gold vs silver metrics")

    # Manage runs
    mgmt_group = parser.add_argument_group("manage runs")
    mgmt_group.add_argument("--delete", nargs="?", const="INTERACTIVE", metavar="RUN_ID",
                            help="Delete run(s). No ID = interactive")
    mgmt_group.add_argument("--clear", action="store_true", help="Delete all (needs --force)")
    mgmt_group.add_argument("--force", action="store_true", help="Confirm destructive ops")

    args = parser.parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # View commands
    if args.list:
        cmd_list(variant=args.variant)
    elif args.compare:
        cmd_compare(tier=args.tier, source_schema=args.schema, variant=args.variant)
    elif args.costs:
        cmd_costs()
    # Evaluate commands
    elif args.compare_refs:
        schemas = [args.schema] if args.schema else ["pdp", "cdtl"]
        for schema in schemas:
            compare_references(schema=schema)
    elif args.evaluate:
        if not args.reference:
            print("Error: --evaluate requires --reference (gold or silver)")
            sys.exit(1)
        # Evaluate both schemas if not specified
        schemas = [args.schema] if args.schema else ["pdp", "cdtl"]
        for schema in schemas:
            evaluate_runs(
                reference_id=args.reference,
                schema=schema,
                run_id=args.run_id,
                force=args.force
            )
            if args.reference in ("gold", "goldb") and not args.run_id:
                evaluate_embedding_runs(reference_id=args.reference, schema=schema, force=args.force)
    # Management commands
    elif args.delete:
        cmd_delete(None if args.delete == "INTERACTIVE" else args.delete)
    elif args.clear:
        cmd_clear(force=args.force)
    # Run commands (require --schema or --all-schemas)
    elif args.all or args.tier or args.embedding or args.llm:
        if not args.schema and not args.all_schemas:
            print("Error: Run commands require --schema <pdp|cdtl> or --all-schemas")
            sys.exit(1)
        schemas = ["pdp", "cdtl"] if args.all_schemas else [args.schema]

        if args.all:
            for schema in schemas:
                for t in [1, 2, 3]:
                    run_tier(t, schema)
        elif args.tier:
            for schema in schemas:
                run_tier(args.tier, schema)
        elif args.embedding:
            for schema in schemas:
                run_embedding_experiment(args.embedding, schema)
        elif args.llm:
            for schema in schemas:
                if args.batch:
                    run_batch_llm_experiment(args.llm, schema)
                elif args.target_to_source:
                    run_t2s_llm_experiment(args.llm, schema)
                else:
                    run_llm_experiment(args.llm, schema)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
