"""
Experiment tracking with SQLite + JSON.

SQLite stores queryable metadata, metrics, and costs.
JSON files store detailed predictions for each run.
"""

import json
import os
import sqlite3
import subprocess
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import OUTPUT_DIR, PROMPT_VERSION, SUITE, get_model_provenance


def get_git_commit() -> str | None:
    """Get current git commit hash."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            cwd=OUTPUT_DIR.parent.parent.parent
        )
        return result.stdout.strip()[:8] if result.returncode == 0 else None
    except Exception:
        return None


class ExperimentTracker:
    """SQLite-based experiment tracker with JSON detail files."""

    def __init__(self, db_path: Path | None = None):
        """Initialize tracker.

        Args:
            db_path: Path to SQLite database. Defaults to OUTPUT_DIR/experiment.db
        """
        self.db_path = db_path or (OUTPUT_DIR / "experiment.db")
        self.runs_dir = OUTPUT_DIR / "runs"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    model_id TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    tier INTEGER,
                    source_schema TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    git_commit TEXT,
                    prompt_version TEXT,
                    field_count INTEGER,
                    status TEXT DEFAULT 'running',
                    json_file TEXT,
                    variant TEXT DEFAULT 'standard'
                );

                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    reference_id TEXT DEFAULT 'gold',
                    threshold REAL,
                    precision REAL,
                    precision_lower REAL,
                    precision_upper REAL,
                    recall REAL,
                    recall_lower REAL,
                    recall_upper REAL,
                    f05 REAL,
                    f1 REAL,
                    accuracy REAL,
                    balanced_accuracy REAL,
                    mcc REAL,
                    specificity REAL,
                    hallucination_rate REAL,
                    tp INTEGER,
                    fp INTEGER,
                    fn INTEGER,
                    tn INTEGER,
                    hallucinations INTEGER,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS costs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    total_usd REAL,
                    cost_per_correct REAL,
                    total_input_tokens INTEGER,
                    total_output_tokens INTEGER,
                    total_cached_tokens INTEGER,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    source_field TEXT NOT NULL,
                    predicted_target TEXT,
                    target_fields_json TEXT,
                    mapping_type TEXT,
                    confidence REAL,
                    similarity_score REAL,
                    requires_transform INTEGER,
                    transform_description TEXT,
                    reasoning TEXT,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    cached_tokens INTEGER,
                    cost_usd REAL,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS tier2_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    reference_id TEXT DEFAULT 'silver',
                    type_accuracy REAL,
                    type_accuracy_lower REAL,
                    type_accuracy_upper REAL,
                    transform_accuracy REAL,
                    transform_accuracy_lower REAL,
                    transform_accuracy_upper REAL,
                    transform_precision REAL,
                    transform_recall REAL,
                    correct_pairings_evaluated INTEGER,
                    per_type_precision_json TEXT,
                    per_type_recall_json TEXT,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );

                CREATE INDEX IF NOT EXISTS idx_runs_model ON runs(model_id);
                CREATE INDEX IF NOT EXISTS idx_runs_tier ON runs(tier);
                CREATE INDEX IF NOT EXISTS idx_runs_variant ON runs(variant);
                CREATE INDEX IF NOT EXISTS idx_metrics_run ON metrics(run_id);
                CREATE INDEX IF NOT EXISTS idx_predictions_run ON predictions(run_id);
                CREATE INDEX IF NOT EXISTS idx_tier2_metrics_run ON tier2_metrics(run_id);
            """)
            # v2 provenance columns. Added only to the v2 database so the v1
            # database file stays unchanged.
            if SUITE == "v2":
                cols = {r[1] for r in conn.execute("PRAGMA table_info(runs)")}
                for col in ("suite", "api_model", "serving_provider"):
                    if col not in cols:
                        conn.execute(f"ALTER TABLE runs ADD COLUMN {col} TEXT")

    def start_run(
        self,
        run_id: str,
        model_id: str,
        model_name: str,
        source_schema: str,
        tier: int | None = None,
        field_count: int = 0,
        variant: str = "standard",
        prompt_version: str | None = None
    ) -> str:
        """Start a new experiment run.

        Args:
            run_id: Unique run identifier
            model_id: Model ID (e.g., L-03)
            model_name: Human-readable model name
            source_schema: 'pdp' or 'cdtl'
            tier: Model tier (1, 2, or 3)
            field_count: Number of fields being mapped
            variant: Experiment variant ('standard', 'batch', 't2s')
            prompt_version: Prompt version (defaults to PROMPT_VERSION from config)

        Returns:
            run_id
        """
        # v1 results are frozen (tag v1.0). New runs go to the v2 suite.
        if SUITE == "v1" and os.getenv("ED_SCHEMA_ALLOW_V1_WRITES") != "1":
            raise RuntimeError(
                "v1 suite is frozen; run with --suite v2 "
                "(set ED_SCHEMA_ALLOW_V1_WRITES=1 to override)"
            )
        timestamp = datetime.now().isoformat()
        git_commit = get_git_commit()
        json_file = f"{run_id}.json"
        pv = prompt_version or PROMPT_VERSION

        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT INTO runs (run_id, model_id, model_name, tier, source_schema,
                                  timestamp, git_commit, prompt_version, field_count, json_file, variant)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (run_id, model_id, model_name, tier, source_schema,
                  timestamp, git_commit, pv, field_count, json_file, variant))
            if SUITE == "v2":
                api_model, host = get_model_provenance(model_id)
                conn.execute(
                    "UPDATE runs SET suite = ?, api_model = ?, serving_provider = ? WHERE run_id = ?",
                    (SUITE, api_model, host, run_id),
                )

        return run_id

    def log_prediction(
        self,
        run_id: str,
        source_field: str,
        predicted_target: str | None,
        target_fields: list[str] | None = None,
        mapping_type: str | None = None,
        confidence: float | None = None,
        similarity_score: float | None = None,
        requires_transform: bool = False,
        transform_description: str | None = None,
        reasoning: str | None = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cached_tokens: int = 0,
        cost_usd: float = 0.0,
    ):
        """Log a single prediction.

        Note: is_correct and is_hallucination are computed during evaluation,
        not stored with the raw prediction.
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT INTO predictions (run_id, source_field, predicted_target, target_fields_json,
                                         mapping_type, confidence, similarity_score,
                                         requires_transform, transform_description, reasoning,
                                         input_tokens, output_tokens, cached_tokens, cost_usd)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id, source_field, predicted_target,
                json.dumps(target_fields) if target_fields else None,
                mapping_type, confidence, similarity_score,
                1 if requires_transform else 0, transform_description, reasoning,
                input_tokens, output_tokens, cached_tokens, cost_usd
            ))

    def log_metrics(
        self,
        run_id: str,
        metrics: dict,
        threshold: float | None = None,
        reference_id: str = "gold"
    ):
        """Log evaluation metrics for a run.

        Args:
            run_id: The run ID
            metrics: Dict with metric values
            threshold: Optional threshold (for embedding methods)
            reference_id: Which reference dataset was used ('gold', 'silver', etc.)
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT INTO metrics (run_id, reference_id, threshold, precision, precision_lower, precision_upper,
                                     recall, recall_lower, recall_upper, f05, f1,
                                     accuracy, balanced_accuracy, mcc, specificity,
                                     hallucination_rate, tp, fp, fn, tn, hallucinations)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id, reference_id, threshold,
                metrics.get("precision"), metrics.get("precision_ci", [None, None])[0],
                metrics.get("precision_ci", [None, None])[1],
                metrics.get("recall"), metrics.get("recall_ci", [None, None])[0],
                metrics.get("recall_ci", [None, None])[1],
                metrics.get("f05"), metrics.get("f1"),
                metrics.get("accuracy"), metrics.get("balanced_accuracy"),
                metrics.get("mcc"), metrics.get("specificity"),
                metrics.get("hallucination_rate"),
                metrics.get("confusion", {}).get("tp"),
                metrics.get("confusion", {}).get("fp"),
                metrics.get("confusion", {}).get("fn"),
                metrics.get("confusion", {}).get("tn"),
                metrics.get("confusion", {}).get("hallucinations")
            ))

    def log_costs(
        self,
        run_id: str,
        total_usd: float,
        cost_per_correct: float | None,
        input_tokens: int,
        output_tokens: int,
        cached_tokens: int
    ):
        """Log cost information for a run."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT INTO costs (run_id, total_usd, cost_per_correct,
                                   total_input_tokens, total_output_tokens, total_cached_tokens)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (run_id, total_usd, cost_per_correct, input_tokens, output_tokens, cached_tokens))

    def log_tier2_metrics(
        self,
        run_id: str,
        type_accuracy: float | None = None,
        type_accuracy_ci: tuple[float, float] | None = None,
        transform_accuracy: float | None = None,
        transform_accuracy_ci: tuple[float, float] | None = None,
        transform_precision: float | None = None,
        transform_recall: float | None = None,
        correct_pairings_evaluated: int | None = None,
        per_type_precision: dict | None = None,
        per_type_recall: dict | None = None,
        reference_id: str = "silver"
    ):
        """Log Tier 2 metrics (type classification and transform detection).

        Args:
            reference_id: Which reference dataset was used ('silver', etc.)
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT INTO tier2_metrics (
                    run_id, reference_id, type_accuracy, type_accuracy_lower, type_accuracy_upper,
                    transform_accuracy, transform_accuracy_lower, transform_accuracy_upper,
                    transform_precision, transform_recall, correct_pairings_evaluated,
                    per_type_precision_json, per_type_recall_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id, reference_id,
                type_accuracy,
                type_accuracy_ci[0] if type_accuracy_ci else None,
                type_accuracy_ci[1] if type_accuracy_ci else None,
                transform_accuracy,
                transform_accuracy_ci[0] if transform_accuracy_ci else None,
                transform_accuracy_ci[1] if transform_accuracy_ci else None,
                transform_precision,
                transform_recall,
                correct_pairings_evaluated,
                json.dumps(per_type_precision) if per_type_precision else None,
                json.dumps(per_type_recall) if per_type_recall else None,
            ))

    def complete_run(self, run_id: str, status: str = "completed"):
        """Mark run as completed."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("UPDATE runs SET status = ? WHERE run_id = ?", (status, run_id))

    def save_run_json(self, run_id: str, data: dict):
        """Save detailed run data to JSON file."""
        json_path = self.runs_dir / f"{run_id}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
        return json_path

    def get_run(self, run_id: str) -> dict | None:
        """Get run metadata."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            return dict(row) if row else None

    def get_run_predictions(self, run_id: str) -> list[dict]:
        """Get all predictions for a run."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM predictions WHERE run_id = ? ORDER BY id", (run_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def compare_runs(
        self,
        model_ids: list[str] | None = None,
        tier: int | None = None,
        source_schema: str | None = None,
        variant: str | None = None,
        reference_id: str = "silver"
    ) -> list[dict]:
        """Compare runs with optional filters.

        Returns list of runs with their best metrics.

        Args:
            model_ids: Filter to specific model IDs
            tier: Filter to specific tier (1, 2, or 3)
            source_schema: Filter to specific schema ('pdp' or 'cdtl')
            variant: Filter to specific variant ('standard', 'batch', 't2s')
            reference_id: Which reference to use for metrics ('gold' or 'silver').
                         Defaults to 'silver'. For embedding runs without silver,
                         falls back to any available metrics.
        """
        query = """
            SELECT r.run_id, r.model_id, r.model_name, r.tier, r.source_schema,
                   r.timestamp, r.status, r.variant,
                   m.threshold, m.precision, m.recall, m.f05, m.f1,
                   m.accuracy, m.balanced_accuracy, m.mcc, m.specificity,
                   m.hallucination_rate, m.tp, m.fp, m.fn, m.tn,
                   c.total_usd, c.cost_per_correct, c.total_input_tokens,
                   c.total_output_tokens, c.total_cached_tokens,
                   t2.type_accuracy, t2.type_accuracy_lower, t2.type_accuracy_upper,
                   t2.transform_accuracy, t2.transform_accuracy_lower, t2.transform_accuracy_upper,
                   t2.transform_precision, t2.transform_recall, t2.correct_pairings_evaluated
            FROM runs r
            LEFT JOIN metrics m ON r.run_id = m.run_id
            LEFT JOIN costs c ON r.run_id = c.run_id
            LEFT JOIN tier2_metrics t2 ON r.run_id = t2.run_id
            WHERE r.status = 'completed'
        """
        params = []

        # Filter by reference_id for metrics
        # For LLM runs use specified reference; embeddings may only have gold
        query += " AND (m.reference_id = ? OR m.reference_id IS NULL OR r.tier = 1)"
        params.append(reference_id)

        if model_ids:
            query += f" AND r.model_id IN ({','.join('?' * len(model_ids))})"
            params.extend(model_ids)
        if tier is not None:
            query += " AND r.tier = ?"
            params.append(tier)
        if source_schema:
            query += " AND r.source_schema = ?"
            params.append(source_schema)
        if variant:
            query += " AND r.variant = ?"
            params.append(variant)

        query += " ORDER BY m.f05 DESC"

        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def get_total_costs(self, since: str | None = None) -> dict:
        """Get total costs, optionally since a date."""
        query = """
            SELECT SUM(total_usd) as total_cost,
                   SUM(total_input_tokens) as total_input,
                   SUM(total_output_tokens) as total_output,
                   SUM(total_cached_tokens) as total_cached,
                   COUNT(DISTINCT run_id) as run_count
            FROM costs c
            JOIN runs r ON c.run_id = r.run_id
            WHERE r.status = 'completed'
        """
        params = []
        if since:
            query += " AND r.timestamp >= ?"
            params.append(since)

        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(query, params).fetchone()
            return dict(row) if row else {}

    def export_summary_csv(self, output_path: Path | None = None) -> Path:
        """Export run summary to CSV."""
        import csv

        output_path = output_path or (OUTPUT_DIR / "runs_summary.csv")
        runs = self.compare_runs()

        if not runs:
            return output_path

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=runs[0].keys())
            writer.writeheader()
            writer.writerows(runs)

        return output_path

    def delete_run(self, run_id: str) -> bool:
        """Delete a run and all associated data.

        Args:
            run_id: Run ID to delete

        Returns:
            True if run was deleted, False if not found
        """
        # Check if run exists
        run = self.get_run(run_id)
        if not run:
            return False

        # Delete from all tables
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("DELETE FROM predictions WHERE run_id = ?", (run_id,))
            conn.execute("DELETE FROM metrics WHERE run_id = ?", (run_id,))
            conn.execute("DELETE FROM costs WHERE run_id = ?", (run_id,))
            conn.execute("DELETE FROM tier2_metrics WHERE run_id = ?", (run_id,))
            conn.execute("DELETE FROM runs WHERE run_id = ?", (run_id,))

        # Delete JSON file
        json_path = self.runs_dir / f"{run_id}.json"
        if json_path.exists():
            json_path.unlink()

        return True

    def delete_all_runs(self) -> int:
        """Delete all runs. Use with caution.

        Returns:
            Number of runs deleted
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            count = conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            conn.execute("DELETE FROM predictions")
            conn.execute("DELETE FROM metrics")
            conn.execute("DELETE FROM costs")
            conn.execute("DELETE FROM tier2_metrics")
            conn.execute("DELETE FROM runs")

        # Delete all JSON files
        for json_file in self.runs_dir.glob("*.json"):
            json_file.unlink()

        return count

    def list_runs(self, limit: int = 20, variant: str | None = None) -> list[dict]:
        """List recent runs.

        Args:
            limit: Maximum number of runs to return
            variant: Filter to specific variant ('standard', 'batch', 't2s')

        Returns:
            List of run metadata dicts
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT run_id, model_id, model_name, tier, source_schema,
                       timestamp, status, variant
                FROM runs
            """
            params = []
            if variant:
                query += " WHERE variant = ?"
                params.append(variant)
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def delete_metrics_for_reference(self, run_id: str, reference_id: str) -> int:
        """Delete metrics for a specific reference to allow recomputation.

        Args:
            run_id: The run ID
            reference_id: Which reference ('gold', 'silver', etc.)

        Returns:
            Number of rows deleted
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            cursor = conn.execute(
                "DELETE FROM metrics WHERE run_id = ? AND reference_id = ?",
                (run_id, reference_id)
            )
            metrics_deleted = cursor.rowcount

            cursor = conn.execute(
                "DELETE FROM tier2_metrics WHERE run_id = ? AND reference_id = ?",
                (run_id, reference_id)
            )
            tier2_deleted = cursor.rowcount

            return metrics_deleted + tier2_deleted

    def has_metrics_for_reference(self, run_id: str, reference_id: str) -> bool:
        """Check if metrics exist for a given reference.

        Args:
            run_id: The run ID
            reference_id: Which reference ('gold', 'silver', etc.)

        Returns:
            True if metrics exist
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM metrics WHERE run_id = ? AND reference_id = ?",
                (run_id, reference_id)
            ).fetchone()
            return row[0] > 0

    def get_predictions_for_evaluation(self, run_id: str) -> list[dict]:
        """Get predictions with all fields needed for re-evaluation.

        Returns predictions with target_fields parsed from JSON.
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT source_field, predicted_target, target_fields_json,
                       mapping_type, confidence, requires_transform,
                       transform_description, reasoning
                FROM predictions
                WHERE run_id = ?
                ORDER BY id
            """, (run_id,)).fetchall()

            predictions = []
            for row in rows:
                pred = dict(row)
                # Parse target_fields from JSON
                if pred["target_fields_json"]:
                    pred["target_fields"] = json.loads(pred["target_fields_json"])
                else:
                    # Fallback to single predicted_target
                    pred["target_fields"] = [pred["predicted_target"]] if pred["predicted_target"] else []
                del pred["target_fields_json"]
                predictions.append(pred)

            return predictions

    def get_runs_for_schema(self, source_schema: str, status: str = "completed") -> list[dict]:
        """Get all runs for a given source schema.

        Args:
            source_schema: 'pdp' or 'cdtl'
            status: Filter by status (default 'completed')

        Returns:
            List of run metadata dicts
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT run_id, model_id, model_name, tier, source_schema,
                       timestamp, status
                FROM runs
                WHERE source_schema = ? AND status = ?
                ORDER BY model_id, timestamp DESC
            """, (source_schema, status)).fetchall()
            return [dict(row) for row in rows]

    def get_metrics_by_reference(self, reference_id: str = "gold") -> list[dict]:
        """Get all metrics for a specific reference.

        Args:
            reference_id: Which reference ('gold', 'silver', etc.)

        Returns:
            List of metric dicts with run info
        """
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT r.run_id, r.model_id, r.model_name, r.tier, r.source_schema,
                       m.reference_id, m.threshold, m.precision, m.recall, m.f05, m.f1,
                       m.accuracy, m.balanced_accuracy, m.mcc, m.specificity,
                       m.hallucination_rate, m.tp, m.fp, m.fn, m.tn, m.hallucinations
                FROM runs r
                JOIN metrics m ON r.run_id = m.run_id
                WHERE m.reference_id = ? AND r.status = 'completed'
                ORDER BY r.tier, r.model_id
            """, (reference_id,)).fetchall()
            return [dict(row) for row in rows]
