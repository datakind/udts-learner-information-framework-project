"""
Evaluation module for re-computing metrics against different reference datasets.

This allows separating prediction (expensive LLM calls) from evaluation (cheap computation).
Predictions are stored once, then can be evaluated against gold, silver, or future references.
"""

from dataclasses import dataclass

from .tracker import ExperimentTracker
from .data_loader import (
    load_gold_eval, load_silver_data, load_lif_fields,
    get_silver_mapping_dict, get_lif_field_keys,
    get_goldb_mapping_dict,
    GoldEvalData, GoldMapping, SilverMapping
)
from .evaluator import Evaluator, EvaluationMetrics, Tier2Metrics
from .llm_mapper import LLMPrediction


def silver_to_gold_eval(silver_mappings: list[SilverMapping], lif_keys: set[str]) -> GoldEvalData:
    """Convert silver mappings to GoldEvalData format for evaluation.

    This allows using Silver (Opus) as the ground truth for evaluation.
    """
    positive_mappings = []
    all_matched_targets = set()

    for m in silver_mappings:
        if m.mapping_type != "NO_MATCH" and m.targets:
            positive_mappings.append(GoldMapping(
                source=m.source,
                source_description=m.source_description,
                targets=m.targets,
                mapping_type=m.mapping_type
            ))
            all_matched_targets.update(m.targets)

    # Invalid targets = all LIF fields that have no source in silver
    invalid_targets = lif_keys - all_matched_targets

    return GoldEvalData(
        source_schema="silver",
        positive_mappings=positive_mappings,
        invalid_targets=invalid_targets,
        all_valid_targets=all_matched_targets
    )


def predictions_to_llm_predictions(predictions: list[dict]) -> list[LLMPrediction]:
    """Convert database predictions to LLMPrediction objects for evaluation."""
    result = []
    for p in predictions:
        pred = LLMPrediction(
            source_field=p["source_field"],
            mapping_type=p["mapping_type"] or "NO_MATCH",
            target_fields=p["target_fields"],
            requires_transform=bool(p.get("requires_transform", False)),
            transform_description=p.get("transform_description"),
            confidence=p.get("confidence") or 0,
            reasoning=p.get("reasoning") or "",
            raw_response="",  # Not stored in DB, not needed for evaluation
        )
        result.append(pred)
    return result


def evaluate_single_run(
    tracker: ExperimentTracker,
    run_id: str,
    reference_id: str,
    gold_eval: GoldEvalData,
    tier2_dict: dict[str, SilverMapping],
    lif_keys: set[str],
    force: bool = False
) -> tuple[EvaluationMetrics | None, Tier2Metrics | None]:
    """Evaluate a single run against a reference dataset.

    Args:
        tracker: ExperimentTracker instance
        run_id: The run to evaluate
        reference_id: 'gold', 'goldb', or 'silver'
        gold_eval: GoldEvalData for this reference (pairing evaluation)
        tier2_dict: Mapping dict for Tier 2 metrics (type/transform evaluation)
                   Uses Gold-B when reference_id='goldb', otherwise silver
        lif_keys: Set of valid LIF field keys
        force: If True, delete existing metrics and recompute

    Returns:
        Tuple of (EvaluationMetrics, Tier2Metrics) or (None, None) if skipped
    """
    # Check if metrics already exist
    if tracker.has_metrics_for_reference(run_id, reference_id):
        if not force:
            return None, None
        # Delete existing metrics
        tracker.delete_metrics_for_reference(run_id, reference_id)

    # Load predictions from database
    predictions = tracker.get_predictions_for_evaluation(run_id)
    if not predictions:
        return None, None

    # Convert to LLMPrediction objects
    llm_predictions = predictions_to_llm_predictions(predictions)

    # Create evaluator and compute metrics
    evaluator = Evaluator(gold_eval, lif_keys)
    metrics = evaluator.evaluate_llm_predictions(llm_predictions)

    # Compute Tier 2 metrics (against tier2_dict - Gold-B when ref='goldb', else silver)
    tier2_metrics = evaluator.evaluate_tier2_metrics(llm_predictions, tier2_dict)

    # Store metrics
    metrics_dict = {
        "precision": metrics.precision.point,
        "precision_ci": [metrics.precision.lower, metrics.precision.upper],
        "recall": metrics.recall.point,
        "recall_ci": [metrics.recall.lower, metrics.recall.upper],
        "f05": metrics.f05.point,
        "f1": metrics.f1.point,
        "accuracy": metrics.accuracy,
        "balanced_accuracy": metrics.balanced_accuracy,
        "mcc": metrics.mcc,
        "specificity": metrics.specificity,
        "hallucination_rate": metrics.hallucination_rate.point,
        "confusion": {
            "tp": metrics.confusion.tp,
            "fp": metrics.confusion.fp,
            "fn": metrics.confusion.fn,
            "tn": metrics.confusion.tn,
            "hallucinations": metrics.confusion.hallucinations
        }
    }
    tracker.log_metrics(run_id, metrics_dict, reference_id=reference_id)

    # Store Tier 2 metrics
    tracker.log_tier2_metrics(
        run_id,
        type_accuracy=tier2_metrics.type_accuracy.point,
        type_accuracy_ci=(tier2_metrics.type_accuracy.lower, tier2_metrics.type_accuracy.upper),
        transform_accuracy=tier2_metrics.transform_accuracy.point,
        transform_accuracy_ci=(tier2_metrics.transform_accuracy.lower, tier2_metrics.transform_accuracy.upper),
        transform_precision=tier2_metrics.transform_precision.point,
        transform_recall=tier2_metrics.transform_recall.point,
        correct_pairings_evaluated=tier2_metrics.correct_pairings_evaluated,
        per_type_precision=tier2_metrics.per_type_precision,
        per_type_recall=tier2_metrics.per_type_recall,
        reference_id=reference_id
    )

    return metrics, tier2_metrics


def evaluate_runs(
    reference_id: str,
    schema: str = "pdp",
    run_id: str | None = None,
    force: bool = False
) -> dict:
    """Evaluate runs against a reference dataset.

    Args:
        reference_id: 'gold' or 'silver'
        schema: 'pdp' or 'cdtl'
        run_id: Specific run ID, or None for all LLM runs
        force: If True, recompute even if metrics exist

    Returns:
        Dict with evaluation summary
    """
    tracker = ExperimentTracker()

    # Load reference data
    lif_fields = load_lif_fields()
    lif_keys = get_lif_field_keys(lif_fields)

    if reference_id == "gold":
        gold_eval = load_gold_eval(schema, reference="gold")
        # Use raw silver for tier2 (original behavior for backward compat)
        silver_data = load_silver_data(schema)
        tier2_dict = get_silver_mapping_dict(silver_data)
    elif reference_id == "goldb":
        gold_eval = load_gold_eval(schema, reference="goldb")
        # Use Gold-B for tier2 (verified transform ground truth)
        tier2_dict = get_goldb_mapping_dict(schema)
    elif reference_id == "silver":
        silver_data = load_silver_data(schema)
        gold_eval = silver_to_gold_eval(silver_data, lif_keys)
        tier2_dict = get_silver_mapping_dict(silver_data)
    else:
        raise ValueError(f"Unknown reference: {reference_id}")

    print(f"\nEvaluating against '{reference_id}' ({len(gold_eval.positive_mappings)} positive mappings)")
    print("=" * 70)

    results = {"success": 0, "skipped": 0, "errors": [], "metrics": []}

    if run_id:
        # Single run
        runs = [{"run_id": run_id, "model_id": run_id.split("_")[0]}]
    else:
        # All runs for schema
        runs = tracker.get_runs_for_schema(schema)

    for run in runs:
        rid = run["run_id"]
        model_id = run["model_id"]

        # Only process LLM runs (they have full prediction data)
        if not model_id.startswith("L-"):
            results["skipped"] += 1
            continue
        # T2S runs predict in the target-to-source direction; the source-to-target
        # evaluator does not apply to them (they keep the gold metrics logged at run time)
        if "_t2s_" in rid:
            results["skipped"] += 1
            continue

        metrics, tier2 = evaluate_single_run(
            tracker, rid, reference_id, gold_eval, tier2_dict, lif_keys, force
        )

        if metrics:
            print(f"  {rid}: Prec={metrics.precision.point:.3f}, Recall={metrics.recall.point:.3f}, MCC={metrics.mcc:.3f}")
            results["success"] += 1
            results["metrics"].append({
                "run_id": rid,
                "model_id": model_id,
                "precision": metrics.precision.point,
                "recall": metrics.recall.point,
                "mcc": metrics.mcc
            })
        else:
            if not force:
                print(f"  {rid}: skipped (metrics exist, use --force)")
            results["skipped"] += 1

    print(f"\nCompleted: {results['success']} evaluated, {results['skipped']} skipped")
    return results


def compare_references(schema: str = "pdp"):
    """Compare metrics between gold and silver references.

    Prints a table comparing performance when evaluated against gold vs silver.
    """
    tracker = ExperimentTracker()

    gold_metrics = tracker.get_metrics_by_reference("gold")
    silver_metrics = tracker.get_metrics_by_reference("silver")

    # Filter by schema
    gold_metrics = [m for m in gold_metrics if m.get("source_schema") == schema]
    silver_metrics = [m for m in silver_metrics if m.get("source_schema") == schema]

    # Build lookup by run_id
    gold_by_run = {m["run_id"]: m for m in gold_metrics}
    silver_by_run = {m["run_id"]: m for m in silver_metrics}

    # Find runs with both
    both_runs = set(gold_by_run.keys()) & set(silver_by_run.keys())

    print(f"\n{'='*80}")
    print(f"Reference Comparison: Gold vs Silver ({schema.upper()})")
    print(f"{'='*80}")

    if not both_runs:
        print("No runs have metrics for both gold and silver references.")
        print(f"  Runs with gold metrics: {len(gold_by_run)}")
        print(f"  Runs with silver metrics: {len(silver_by_run)}")
        print("\nRun with --evaluate --reference <gold|silver> to compute metrics.")
        return

    print(f"\n{'Model':<12} | {'Precision':^23} | {'Recall':^23} | {'MCC':^19}")
    print(f"{'':12} | {'Gold':^11} {'Silver':^11} | {'Gold':^11} {'Silver':^11} | {'Gold':^9} {'Silver':^9}")
    print("-" * 80)

    # Group by model_id and take latest run per model
    model_runs = {}
    for run_id in sorted(both_runs):
        model_id = run_id.split("_")[0]
        # Keep latest (sorted alphabetically, timestamp in ID)
        if model_id not in model_runs or run_id > model_runs[model_id]:
            model_runs[model_id] = run_id

    for model_id in sorted(model_runs.keys()):
        run_id = model_runs[model_id]
        g = gold_by_run[run_id]
        s = silver_by_run[run_id]

        print(f"{model_id:<12} | {g['precision']:>10.3f} {s['precision']:>10.3f} | "
              f"{g['recall']:>10.3f} {s['recall']:>10.3f} | "
              f"{g['mcc']:>8.3f} {s['mcc']:>8.3f}")

    print("-" * 80)

    # Summary stats
    gold_prec_avg = sum(gold_by_run[model_runs[m]]["precision"] for m in model_runs) / len(model_runs)
    silver_prec_avg = sum(silver_by_run[model_runs[m]]["precision"] for m in model_runs) / len(model_runs)
    print(f"\nAverage Precision: Gold={gold_prec_avg:.3f}, Silver={silver_prec_avg:.3f}")
    if gold_prec_avg > 0:
        print(f"Silver vs Gold: {(silver_prec_avg - gold_prec_avg) / gold_prec_avg * 100:+.1f}%")


def evaluate_embedding_runs(reference_id: str, schema: str = "pdp", force: bool = False) -> dict:
    """Re-score Tier 1 runs against another reference (e.g. Gold-B).

    Tier 1 runs are scored against gold when they run. The predictions table
    keeps only targets above the best gold threshold, so this reads the top
    candidate and its score from each run's JSON file and repeats the same
    threshold sweep against the requested reference. Metrics are logged per
    threshold with the given reference_id.
    """
    import json
    from .config import MODEL_THRESHOLDS, THRESHOLDS
    from .embeddings import EmbeddingPrediction

    if reference_id not in ("gold", "goldb"):
        raise ValueError("Tier 1 re-evaluation supports 'gold' and 'goldb'")
    tracker = ExperimentTracker()
    lif_keys = get_lif_field_keys(load_lif_fields())
    evaluator = Evaluator(load_gold_eval(schema, reference=reference_id), lif_keys)
    results = {"success": 0, "skipped": 0}

    for run in tracker.get_runs_for_schema(schema):
        rid, model_id = run["run_id"], run["model_id"]
        if not model_id.startswith("E-"):
            continue
        if tracker.has_metrics_for_reference(rid, reference_id):
            if not force:
                results["skipped"] += 1
                continue
            tracker.delete_metrics_for_reference(rid, reference_id)
        data = json.loads((tracker.runs_dir / f"{rid}.json").read_text())
        preds = []
        for p in data["predictions"]:
            top = p.get("top_5_candidates") or []
            target, score = (top[0][0], float(top[0][1])) if top else (None, p["similarity_score"] or 0.0)
            preds.append(EmbeddingPrediction(p["source_field"], target, score, top))
        for threshold in MODEL_THRESHOLDS.get(model_id, THRESHOLDS):
            thresholded = [
                EmbeddingPrediction(p.source_field, p.predicted_target if p.similarity_score >= threshold else None,
                                    p.similarity_score, p.all_scores)
                for p in preds
            ]
            m = evaluator.evaluate_embedding_predictions(thresholded, threshold)
            tracker.log_metrics(rid, {
                "precision": m.precision.point, "precision_ci": [m.precision.lower, m.precision.upper],
                "recall": m.recall.point, "recall_ci": [m.recall.lower, m.recall.upper],
                "f05": m.f05.point, "f1": m.f1.point, "accuracy": m.accuracy,
                "balanced_accuracy": m.balanced_accuracy, "mcc": m.mcc, "specificity": m.specificity,
                "hallucination_rate": m.hallucination_rate.point, "confusion": {
                    "tp": m.confusion.tp, "fp": m.confusion.fp, "fn": m.confusion.fn, "tn": m.confusion.tn,
                    "hallucinations": m.confusion.hallucinations},
            }, threshold=threshold, reference_id=reference_id)
        results["success"] += 1
        print(f"  {rid}: re-scored against {reference_id}")
    print(f"\nTier 1 completed: {results['success']} evaluated, {results['skipped']} skipped")
    return results
