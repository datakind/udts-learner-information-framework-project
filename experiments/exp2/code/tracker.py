"""
Experiment tracker for Experiment 2.

SQLite-based tracking of runs, metrics, and predictions.
"""

import json
import os
import sqlite3
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from .config import DB_PATH, RUNS_DIR, SUITE
from .generator import GeneratedExpression
from .evaluator import EvaluationMetrics


class ExperimentTracker:
    """Track experiment runs in SQLite database."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    model_id TEXT NOT NULL,
                    schema TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    status TEXT DEFAULT 'running',
                    prompt_version TEXT
                );

                CREATE TABLE IF NOT EXISTS metrics (
                    run_id TEXT PRIMARY KEY,
                    total INTEGER,
                    syntax_valid INTEGER,
                    functions_valid INTEGER,
                    execution_success INTEGER,
                    output_correct INTEGER,
                    syntax_validity_rate REAL,
                    functions_validity_rate REAL,
                    execution_success_rate REAL,
                    output_correctness_rate REAL,
                    full_pass_rate REAL,
                    total_cost_usd REAL,
                    cost_per_expression REAL,
                    total_time_seconds REAL,
                    avg_time_seconds REAL,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    source_field TEXT,
                    target_field TEXT,
                    jsonata_expression TEXT,
                    explanation TEXT,
                    confidence INTEGER,
                    syntax_valid INTEGER,
                    functions_valid INTEGER,
                    execution_success INTEGER,
                    output_correct INTEGER,
                    validation_error TEXT,
                    cost_usd REAL,
                    time_seconds REAL,
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                );
            """)

    def create_run(self, model_id: str, schema: str, prompt_version: str) -> str:
        """Create a new run and return its ID."""
        # v1 results are frozen (tag v1.0). New runs go to the v2 suite.
        if SUITE == "v1" and os.getenv("ED_SCHEMA_ALLOW_V1_WRITES") != "1":
            raise RuntimeError(
                "v1 suite is frozen; run with --suite v2 "
                "(set ED_SCHEMA_ALLOW_V1_WRITES=1 to override)"
            )
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_id = f"{model_id}_{schema}_{timestamp}"

        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute(
                "INSERT INTO runs (run_id, model_id, schema, timestamp, prompt_version) VALUES (?, ?, ?, ?, ?)",
                (run_id, model_id, schema, timestamp, prompt_version)
            )

        return run_id

    def save_prediction(self, run_id: str, expr: GeneratedExpression):
        """Save a generated expression prediction."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT INTO predictions
                (run_id, source_field, target_field, jsonata_expression, explanation,
                 confidence, syntax_valid, functions_valid, execution_success, output_correct,
                 validation_error, cost_usd, time_seconds)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                expr.source_field,
                expr.target_field,
                expr.jsonata_expression,
                expr.explanation,
                expr.confidence,
                1 if expr.syntax_valid else 0 if expr.syntax_valid is not None else None,
                1 if expr.functions_valid else 0 if expr.functions_valid is not None else None,
                1 if expr.execution_success else 0 if expr.execution_success is not None else None,
                1 if expr.output_correct else 0 if expr.output_correct is not None else None,
                expr.validation_error,
                expr.cost_usd,
                expr.time_seconds,
            ))

    def save_metrics(self, run_id: str, metrics: EvaluationMetrics):
        """Save evaluation metrics for a run."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO metrics
                (run_id, total, syntax_valid, functions_valid, execution_success, output_correct,
                 syntax_validity_rate, functions_validity_rate, execution_success_rate,
                 output_correctness_rate, full_pass_rate, total_cost_usd, cost_per_expression,
                 total_time_seconds, avg_time_seconds)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                metrics.total,
                metrics.syntax_valid,
                metrics.functions_valid,
                metrics.execution_success,
                metrics.output_correct,
                metrics.syntax_validity_rate,
                metrics.functions_validity_rate,
                metrics.execution_success_rate,
                metrics.output_correctness_rate,
                metrics.full_pass_rate,
                metrics.total_cost_usd,
                metrics.cost_per_expression,
                metrics.total_time_seconds,
                metrics.avg_time_seconds,
            ))

    def complete_run(self, run_id: str, status: str = "completed"):
        """Mark a run as completed."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute(
                "UPDATE runs SET status = ? WHERE run_id = ?",
                (status, run_id)
            )

    def save_run_json(
        self,
        run_id: str,
        expressions: list[GeneratedExpression],
        metrics: EvaluationMetrics,
        model_id: str | None = None,
        schema: str | None = None,
    ):
        """Save full run data to JSON file."""
        output_path = RUNS_DIR / f"{run_id}.json"

        # Get run metadata from DB if not provided
        if model_id is None or schema is None:
            run_data = self.get_run(run_id)
            if run_data:
                model_id = model_id or run_data.get("model_id")
                schema = schema or run_data.get("schema")

        data = {
            "run_id": run_id,
            "model_id": model_id,
            "schema": schema,
            "timestamp": datetime.now().isoformat(),
            "metrics": asdict(metrics),
            "predictions": [
                {
                    "source_field": e.source_field,
                    "target_field": e.target_field,
                    "jsonata_expression": e.jsonata_expression,
                    "explanation": e.explanation,
                    "assumptions": e.assumptions,
                    "confidence": e.confidence,
                    "syntax_valid": e.syntax_valid,
                    "functions_valid": e.functions_valid,
                    "execution_success": e.execution_success,
                    "output_correct": e.output_correct,
                    "validation_error": e.validation_error,
                    "cost_usd": e.cost_usd,
                    "time_seconds": e.time_seconds,
                    "raw_response": e.raw_response,
                }
                for e in expressions
            ]
        }

        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)

    def list_runs(self, limit: int = 20) -> list[dict]:
        """List recent runs."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT r.*, m.syntax_validity_rate, m.full_pass_rate, m.total_cost_usd,
                       m.total_time_seconds, m.avg_time_seconds
                FROM runs r
                LEFT JOIN metrics m ON r.run_id = m.run_id
                ORDER BY r.timestamp DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_run(self, run_id: str) -> dict | None:
        """Get details for a specific run."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT r.*, m.*
                FROM runs r
                LEFT JOIN metrics m ON r.run_id = m.run_id
                WHERE r.run_id = ?
            """, (run_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def delete_run(self, run_id: str):
        """Delete a run and its associated data."""
        with sqlite3.connect(self.db_path, timeout=120) as conn:
            conn.execute("DELETE FROM predictions WHERE run_id = ?", (run_id,))
            conn.execute("DELETE FROM metrics WHERE run_id = ?", (run_id,))
            conn.execute("DELETE FROM runs WHERE run_id = ?", (run_id,))

        # Also delete JSON file if exists
        json_path = RUNS_DIR / f"{run_id}.json"
        json_path.unlink(missing_ok=True)
