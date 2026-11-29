"""
Main experiment runner for Experiment 2.

Usage:
    uv run python -m experiments.exp2.code.run_experiment --model L-06 --schema pdp
    uv run python -m experiments.exp2.code.run_experiment --list
"""

import argparse
import os
import sys

from lib.ai import TraceMetadata, flush_traces
from .config import MODELS, PROMPT_VERSION
from .data_loader import load_transform_mappings
from .generator import generate_jsonata
from .validator import validate_expression
from .evaluator import evaluate_expressions
from .tracker import ExperimentTracker


def run_experiment(model_id: str, schema: str, limit: int | None = None) -> str | list[str]:
    """
    Run JSONata generation experiment.

    Args:
        model_id: Model ID from config (e.g., "L-06")
        schema: Schema to process ("pdp", "cdtl", or "all")
        limit: Optional limit on number of transforms to process

    Returns:
        Run ID (or list of run IDs if schema="all")
    """
    if model_id not in MODELS:
        raise ValueError(f"Unknown model: {model_id}. Available: {list(MODELS.keys())}")

    # If "all", run each schema separately
    if schema == "all":
        run_ids = []
        for s in ["pdp", "cdtl"]:
            run_id = _run_single_schema(model_id, s, limit)
            if run_id:
                run_ids.append(run_id)
        flush_traces()
        return run_ids

    run_id = _run_single_schema(model_id, schema, limit)
    flush_traces()
    return run_id


def _run_single_schema(model_id: str, schema: str, limit: int | None = None) -> str:
    """Run experiment for a single schema."""
    model_config = MODELS[model_id]
    print(f"\n=== Running {model_config['name']} on {schema} transforms ===\n")

    # Load transform mappings
    mappings = load_transform_mappings(schema)
    total_available = len(mappings)

    # Apply limit if specified
    if limit and limit < len(mappings):
        mappings = mappings[:limit]
        print(f"Loaded {len(mappings)} of {total_available} transform mappings (limited)")
    else:
        print(f"Loaded {len(mappings)} transform mappings")

    if not mappings:
        print("No transform mappings found!")
        return ""

    # Initialize tracker
    tracker = ExperimentTracker()
    run_id = tracker.create_run(model_id, schema, PROMPT_VERSION)
    print(f"Run ID: {run_id}")

    # Generate expressions
    expressions = []
    for i, mapping in enumerate(mappings):
        print(f"  [{i+1}/{len(mappings)}] {mapping.source_field} -> {mapping.target_field}")

        trace = TraceMetadata(
            name="jsonata-generation",
            session_id=run_id,
            tags=["exp2", schema, model_id],
            metadata={"source_field": mapping.source_field},
        )

        expr = generate_jsonata(mapping, model_id, trace=trace)

        # Validate
        expr = validate_expression(expr)

        # Save prediction
        tracker.save_prediction(run_id, expr)
        expressions.append(expr)

        # Display result
        status = "OK" if expr.syntax_valid else "FAIL"
        expr_preview = expr.jsonata_expression[:60] if expr.jsonata_expression else "(empty)"
        if len(expr.jsonata_expression) > 60:
            expr_preview += "..."
        print(f"      {status}: {expr_preview}")

    # Compute and save metrics
    metrics = evaluate_expressions(expressions)
    tracker.save_metrics(run_id, metrics)
    tracker.complete_run(run_id)

    # Save full JSON
    tracker.save_run_json(run_id, expressions, metrics, model_id, schema)

    # Print summary
    print(f"\n=== Results for {schema.upper()} ===")
    print(f"Total: {metrics.total}")
    print(f"Syntax valid: {metrics.syntax_valid} ({metrics.syntax_validity_rate:.1%})")
    print(f"Functions valid: {metrics.functions_valid} ({metrics.functions_validity_rate:.1%})")
    print(f"Full pass (syntax + functions): {metrics.full_pass_rate:.1%}")
    print(f"Total cost: ${metrics.total_cost_usd:.4f}")
    print(f"Total time: {metrics.total_time_seconds:.1f}s (avg {metrics.avg_time_seconds:.2f}s/transform)")

    return run_id


def list_runs():
    """List recent experiment runs."""
    tracker = ExperimentTracker()
    runs = tracker.list_runs()

    if not runs:
        print("No runs found.")
        return

    print(f"\n{'Run ID':<40} {'Status':<12} {'Syntax%':<10} {'Pass%':<10} {'Cost':<10} {'Avg Time':<10}")
    print("-" * 102)

    for run in runs:
        syntax_rate = run.get('syntax_validity_rate')
        pass_rate = run.get('full_pass_rate')
        cost = run.get('total_cost_usd')
        avg_time = run.get('avg_time_seconds')

        print(
            f"{run['run_id']:<40} "
            f"{run['status']:<12} "
            f"{f'{syntax_rate:.1%}' if syntax_rate is not None else 'N/A':<10} "
            f"{f'{pass_rate:.1%}' if pass_rate is not None else 'N/A':<10} "
            f"{f'${cost:.4f}' if cost is not None else 'N/A':<10} "
            f"{f'{avg_time:.2f}s' if avg_time is not None else 'N/A':<10}"
        )


def main():
    parser = argparse.ArgumentParser(description="Experiment 2: JSONata Generation")

    # Run experiments
    parser.add_argument("--suite", choices=["v1", "v2"], default="v1",
                        help="Model suite: v1 (Jan 2026, default) or v2 (Nov 2026 refresh, outputs/v2/)")
    run_group = parser.add_argument_group("run experiments")
    run_group.add_argument("--model", "-m", choices=list(MODELS.keys()), help="Model to run")
    run_group.add_argument("--schema", "-s", choices=["pdp", "cdtl", "all"], default="all", help="Schema to process")
    run_group.add_argument("--limit", "-n", type=int, help="Limit number of transforms to process (for testing)")

    # View results
    view_group = parser.add_argument_group("view results")
    view_group.add_argument("--list", "-l", action="store_true", help="List recent runs")
    view_group.add_argument("--run-id", type=str, help="Show details for specific run")

    # Manage runs
    manage_group = parser.add_argument_group("manage runs")
    manage_group.add_argument("--delete", metavar="RUN_ID", help="Delete a run")

    args = parser.parse_args()

    if args.list:
        list_runs()
    elif args.run_id:
        show_run(args.run_id)
    elif args.delete:
        delete_run(args.delete)
    elif args.model:
        run_experiment(args.model, args.schema, limit=args.limit)
    else:
        parser.print_help()


def show_run(run_id: str):
    """Show details for a specific run."""
    tracker = ExperimentTracker()
    run = tracker.get_run(run_id)

    if not run:
        print(f"Run not found: {run_id}")
        return

    print(f"\n=== Run: {run_id} ===")
    print(f"Model: {run.get('model_id')}")
    print(f"Schema: {run.get('schema')}")
    print(f"Status: {run.get('status')}")
    print(f"\nMetrics:")
    print(f"  Total: {run.get('total')}")
    print(f"  Syntax valid: {run.get('syntax_valid')} ({run.get('syntax_validity_rate', 0):.1%})")
    print(f"  Execution success: {run.get('execution_success')} ({run.get('execution_success_rate', 0):.1%})")
    print(f"  Full pass rate: {run.get('full_pass_rate', 0):.1%}")
    print(f"  Total cost: ${run.get('total_cost_usd', 0):.4f}")
    total_time = run.get('total_time_seconds', 0)
    avg_time = run.get('avg_time_seconds', 0)
    print(f"  Total time: {total_time:.1f}s (avg {avg_time:.2f}s/transform)")


def delete_run(run_id: str):
    """Delete a run."""
    tracker = ExperimentTracker()
    run = tracker.get_run(run_id)

    if not run:
        print(f"Run not found: {run_id}")
        return

    tracker.delete_run(run_id)
    print(f"Deleted: {run_id}")


if __name__ == "__main__":
    main()
