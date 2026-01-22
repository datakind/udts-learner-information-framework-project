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


def get_silver_metrics(tracker: ExperimentTracker, run_id: str) -> dict | None:
    """Get silver reference metrics for a run from the database."""
    import sqlite3
    conn = sqlite3.connect(tracker.db_path)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT precision, recall, f05, f1, accuracy, balanced_accuracy, mcc,
               specificity, hallucination_rate, tp, fp, fn, tn
        FROM metrics
        WHERE run_id = ? AND reference_id = 'silver'
    ''', (run_id,))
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


def get_completed_runs(tracker: ExperimentTracker, tier: int | None = None) -> list[dict]:
    """Get completed runs with full data.

    Returns only the latest run for each (model_id, source_schema) combination.
    For LLM runs (Tier 2/3), uses silver reference metrics from the database.
    """
    runs = tracker.compare_runs(tier=tier)

    # Sort by timestamp descending to ensure we pick the latest
    runs.sort(key=lambda r: r['timestamp'] or '', reverse=True)

    # Group by (model_id, schema) and keep latest
    latest_by_key = {}
    for run in runs:
        key = (run['model_id'], run['source_schema'])
        if key not in latest_by_key:
            latest_by_key[key] = run

    enriched = []
    for run in latest_by_key.values():
        data = load_run_data(run['run_id'])
        if data:
            # Assign tier to embedding methods
            if data['model_id'].startswith('E-'):
                run['tier'] = 1
            else:
                # For LLM runs (Tier 2/3), override with silver metrics from DB
                silver_metrics = get_silver_metrics(tracker, run['run_id'])
                if silver_metrics:
                    data['metrics'] = silver_metrics
            enriched.append({**run, 'data': data})
    return enriched


def generate_report(output_path: Path | None = None, tier_filter: int | None = None):
    """Generate the full HTML report."""
    tracker = ExperimentTracker()
    runs = get_completed_runs(tracker, tier=tier_filter)

    if not runs:
        print("No completed runs found.")
        return

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    docs = load_documentation()

    html = generate_html(runs, docs, timestamp)

    if output_path is None:
        output_path = OUTPUT_DIR / 'report.html'

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html)
    print(f"Report generated: {output_path}")
    print(f"  Runs included: {len(runs)}")
    print(f"  Documentation sections: {len(docs)}")


def main():
    parser = argparse.ArgumentParser(description="Generate interactive visualization report")
    parser.add_argument('--output', '-o', type=Path, help="Output HTML path")
    parser.add_argument('--tier', type=int, choices=[1, 2, 3], help="Filter to specific tier")
    args = parser.parse_args()

    generate_report(output_path=args.output, tier_filter=args.tier)


if __name__ == '__main__':
    main()
