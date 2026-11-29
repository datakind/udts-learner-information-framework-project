"""
Experiment 1 Visualization Package.

Generates interactive HTML reports with Plotly.js charts and Tailwind CSS.

Usage:
    uv run python -m experiments.exp1.code.visualize
    uv run python -m experiments.exp1.code.visualize --tier 1
    uv run python -m experiments.exp1.code.visualize --output custom_report.html
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

from ..config import OUTPUT_DIR
from ..tracker import ExperimentTracker
from .html import generate_html, load_documentation


def load_run_data(run_id: str) -> dict | None:
    """Load run data from JSON file."""
    runs_dir = OUTPUT_DIR / "runs"
    for f in runs_dir.glob(f"{run_id}*.json"):
        with open(f) as fp:
            return json.load(fp)
    return None


def get_metrics_for_reference(tracker: ExperimentTracker, run_id: str, reference_id: str = "silver") -> dict | None:
    """Get metrics for a run from the database for a specific reference.

    Args:
        tracker: ExperimentTracker instance
        run_id: The run to get metrics for
        reference_id: 'gold', 'silver', or 'goldb'
    """
    import sqlite3
    conn = sqlite3.connect(tracker.db_path)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT precision, recall, f05, f1, accuracy, balanced_accuracy, mcc,
               specificity, hallucination_rate, tp, fp, fn, tn
        FROM metrics
        WHERE run_id = ? AND reference_id = ?
    ''', (run_id, reference_id))
    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            'precision': row[0],
            'recall': row[1],
            'f05': row[2],
            'f1': row[3],
            'accuracy': row[4],
            'balanced_accuracy': row[5],
            'mcc': row[6],
            'specificity': row[7],
            'hallucination_rate': row[8],
            'confusion': {'tp': row[9], 'fp': row[10], 'fn': row[11], 'tn': row[12]},
        }
    return None


def get_completed_runs(tracker: ExperimentTracker, tier: int | None = None, reference: str = "silver") -> list[dict]:
    """Get completed runs with full data.

    Returns only the latest run for each (model_id, source_schema, variant) combination.
    For LLM runs (Tier 2/3), uses the specified reference metrics from the database.

    Args:
        tracker: ExperimentTracker instance
        tier: Filter to specific tier (1, 2, or 3)
        reference: Reference dataset for metrics ('gold', 'silver', or 'goldb')
    """
    runs = tracker.compare_runs(tier=tier, reference_id=reference)

    # Sort by timestamp descending to ensure we pick the latest
    runs.sort(key=lambda r: r['timestamp'] or '', reverse=True)

    # Group by (model_id, schema, variant) and keep latest
    latest_by_key = {}
    for run in runs:
        variant = run.get('variant', 'standard') or 'standard'
        key = (run['model_id'], run['source_schema'], variant)
        if key not in latest_by_key:
            latest_by_key[key] = run

    enriched = []
    for run in latest_by_key.values():
        data = load_run_data(run['run_id'])
        if data:
            # Add variant to data if not present
            if 'variant' not in data:
                data['variant'] = run.get('variant', 'standard')
            # Assign tier to embedding methods
            if data['model_id'].startswith('E-'):
                run['tier'] = 1
            else:
                # For LLM runs (Tier 2/3), override with reference metrics from DB
                ref_metrics = get_metrics_for_reference(tracker, run['run_id'], reference)
                if ref_metrics:
                    data['metrics'] = ref_metrics
            enriched.append({**run, 'data': data})
    return enriched


def generate_report(output_path: Path | None = None, tier_filter: int | None = None, reference: str = "silver"):
    """Generate the full HTML report.

    Args:
        output_path: Path for output HTML file
        tier_filter: Filter to specific tier (1, 2, or 3)
        reference: Reference dataset for LLM metrics ('gold', 'silver', or 'goldb')
    """
    tracker = ExperimentTracker()
    runs = get_completed_runs(tracker, tier=tier_filter, reference=reference)

    if not runs:
        print("No completed runs found.")
        return

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    docs = load_documentation()

    html = generate_html(runs, docs, timestamp, reference=reference)

    if output_path is None:
        output_path = OUTPUT_DIR / 'report.html'

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html)
    print(f"Report generated: {output_path}")
    print(f"  Reference: {reference}")
    print(f"  Runs included: {len(runs)}")
    print(f"  Documentation sections: {len(docs)}")


def main():
    parser = argparse.ArgumentParser(description="Generate interactive visualization report")
    parser.add_argument('--output', '-o', type=Path, help="Output HTML path")
    parser.add_argument('--suite', choices=['v1', 'v2'], default='v1',
                        help="Model suite (read by config at import; v2 writes outputs/v2/report.html)")
    parser.add_argument('--tier', type=int, choices=[1, 2, 3], help="Filter to specific tier")
    parser.add_argument('--reference', '-r', choices=['gold', 'silver', 'goldb'], default='silver',
                        help="Reference dataset for LLM metrics (default: silver)")
    args = parser.parse_args()

    generate_report(output_path=args.output, tier_filter=args.tier, reference=args.reference)


if __name__ == '__main__':
    main()
