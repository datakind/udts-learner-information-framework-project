"""
Experiment runners for Tier 1 (embeddings) and Tier 2-3 (LLMs).
"""

from dataclasses import asdict
from datetime import datetime

from .config import THRESHOLDS, MODEL_THRESHOLDS, EMBEDDING_MODELS, LLM_MODELS, BATCH_PROMPT_VERSION
from .data_loader import (
    load_source_schema, load_lif_fields, load_gold_eval,
    get_lif_field_keys, get_gold_mapping_dict,
    load_silver_data, get_silver_mapping_dict,
    get_source_field_names, build_t2s_gold_eval
)
from .embeddings import create_embedding_mapper, EmbeddingPrediction
from .llm_mapper import LLMMapper, T2SLLMMapper, BatchLLMMapper
from .evaluator import Evaluator, T2SEvaluator, format_metrics_report, format_tier2_report
from .tracker import ExperimentTracker


def run_embedding_experiment(
    model_id: str,
    source_schema: str = "pdp",
    thresholds: list[float] | None = None,
    tracker: ExperimentTracker | None = None
) -> dict:
    """Run embedding experiment for a specific model."""
    # Use model-specific thresholds if available (e.g., BGE needs higher thresholds)
    thresholds = thresholds or MODEL_THRESHOLDS.get(model_id, THRESHOLDS)
    config = EMBEDDING_MODELS[model_id]
    tracker = tracker or ExperimentTracker()

    print(f"\n{'='*60}")
    print(f"Running {config.name} ({model_id})")
    print(f"{'='*60}")

    # Load data
    print("Loading data...")
    sources = load_source_schema(source_schema)
    lif_fields = load_lif_fields()
    gold_eval = load_gold_eval(source_schema)
    valid_keys = get_lif_field_keys(lif_fields)
    gold_dict = get_gold_mapping_dict(gold_eval)

    # Create mapper and index targets
    print(f"Initializing {config.name}...")
    mapper = create_embedding_mapper(model_id)
    mapper.index_targets(lif_fields)

    # Create evaluator
    evaluator = Evaluator(gold_eval, valid_keys)

    # Run predictions once (threshold applied at eval time)
    print(f"Running predictions for {len(sources)} source fields...")
    predictions = mapper.predict_batch(sources, threshold=0.0, top_k=10)

    # Find best threshold first
    best_threshold = 0.7
    best_f05 = 0.0

    for threshold in thresholds:
        thresholded = [
            EmbeddingPrediction(
                source_field=p.source_field,
                predicted_target=p.predicted_target if p.similarity_score >= threshold else None,
                similarity_score=p.similarity_score,
                all_scores=p.all_scores
            )
            for p in predictions
        ]
        metrics = evaluator.evaluate_embedding_predictions(thresholded, threshold)
        if metrics.f05.point > best_f05:
            best_f05 = metrics.f05.point
            best_threshold = threshold

    # Create run
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"{model_id}_{source_schema}_{timestamp}"

    tracker.start_run(
        run_id=run_id,
        model_id=model_id,
        model_name=config.name,
        source_schema=source_schema,
        tier=1,
        field_count=len(sources)
    )

    # Evaluate at each threshold and log
    results = {
        "run_id": run_id,
        "model_id": model_id,
        "model_name": config.name,
        "source_schema": source_schema,
        "timestamp": datetime.now().isoformat(),
        "field_count": len(sources),
        "threshold_results": {},
        "predictions": []
    }

    print("\nEvaluating at thresholds:")
    for threshold in thresholds:
        thresholded_preds = [
            EmbeddingPrediction(
                source_field=p.source_field,
                predicted_target=p.predicted_target if p.similarity_score >= threshold else None,
                similarity_score=p.similarity_score,
                all_scores=p.all_scores
            )
            for p in predictions
        ]

        metrics = evaluator.evaluate_embedding_predictions(thresholded_preds, threshold)

        metrics_dict = {
            "threshold": threshold,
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
            "confusion": asdict(metrics.confusion)
        }
        results["threshold_results"][str(threshold)] = metrics_dict
        tracker.log_metrics(run_id, metrics_dict, threshold=threshold)

        cm = metrics.confusion
        print(f"  T={threshold}: P={metrics.precision.point:.3f} R={metrics.recall.point:.3f} F0.5={metrics.f05.point:.3f} Acc={metrics.accuracy:.3f} MCC={metrics.mcc:.3f} (TP={cm.tp} FP={cm.fp} FN={cm.fn} TN={cm.tn})")

    # Store detailed predictions
    for pred in predictions:
        target = pred.predicted_target if pred.similarity_score >= best_threshold else None
        is_correct = None
        is_hallucination = False

        if target:
            if target not in valid_keys:
                is_hallucination = True
                is_correct = False
            elif pred.source_field in gold_dict:
                is_correct = target in gold_dict[pred.source_field].targets
            else:
                is_correct = False

        pred_data = {
            "source_field": pred.source_field,
            "predicted_target": target,
            "similarity_score": pred.similarity_score,
            "top_5_candidates": pred.all_scores[:5],
            "is_correct": is_correct,
            "is_hallucination": is_hallucination
        }
        results["predictions"].append(pred_data)

        tracker.log_prediction(
            run_id=run_id,
            source_field=pred.source_field,
            predicted_target=target,
            similarity_score=pred.similarity_score,
            is_correct=is_correct,
            is_hallucination=is_hallucination
        )

    results["best_threshold"] = best_threshold
    results["best_f05"] = best_f05

    tracker.log_costs(run_id, 0.0, None, 0, 0, 0)
    tracker.complete_run(run_id)
    tracker.save_run_json(run_id, results)

    print(f"\nBest threshold: {best_threshold} (F0.5={best_f05:.3f})")
    print(f"Run saved: {run_id}")

    return results


def run_llm_experiment(
    model_id: str,
    source_schema: str = "pdp",
    tracker: ExperimentTracker | None = None
) -> dict:
    """Run LLM experiment for a specific model."""
    config = LLM_MODELS[model_id]
    tracker = tracker or ExperimentTracker()

    print(f"\n{'='*60}")
    print(f"Running {config.name} ({model_id}) - Tier {config.tier}")
    print(f"{'='*60}")

    # Load data
    print("Loading data...")
    sources = load_source_schema(source_schema)
    lif_fields = load_lif_fields()
    gold_eval = load_gold_eval(source_schema)
    valid_keys = get_lif_field_keys(lif_fields)
    gold_dict = get_gold_mapping_dict(gold_eval)

    # Load silver data for Tier 2 evaluation
    silver_data = load_silver_data(source_schema)
    silver_dict = get_silver_mapping_dict(silver_data)
    print(f"  Loaded {len(silver_data)} silver mappings for Tier 2 evaluation")

    schema_name = "Postsecondary Data Partnership (PDP)" if source_schema == "pdp" else "CDTL"

    # Create run
    timestamp_str = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"{model_id}_{source_schema}_{timestamp_str}"

    tracker.start_run(
        run_id=run_id,
        model_id=model_id,
        model_name=config.name,
        source_schema=source_schema,
        tier=config.tier,
        field_count=len(sources)
    )

    # Create mapper
    print(f"Initializing {config.name}...")
    mapper = LLMMapper(model_id, source_schema_name=schema_name, session_id=run_id)
    mapper.index_targets(lif_fields)

    evaluator = Evaluator(gold_eval, valid_keys)

    # Run predictions
    def progress(i, total, name):
        print(f"\r  Mapping {i}/{total}: {name[:40]:<40}", end="", flush=True)

    print(f"Running predictions for {len(sources)} source fields...")
    run_result = mapper.predict_batch(sources, progress_callback=progress)
    print()

    # Evaluate Tier 1 metrics (pairing accuracy)
    metrics = evaluator.evaluate_llm_predictions(
        run_result.predictions,
        cost_usd=run_result.total_cost_usd
    )

    print("\n" + format_metrics_report(metrics, f"{config.name} ({model_id})"))

    # Evaluate Tier 2 metrics (type classification and transform detection)
    tier2_metrics = evaluator.evaluate_tier2_metrics(
        run_result.predictions,
        silver_dict
    )

    print("\n" + format_tier2_report(tier2_metrics, f"{config.name} ({model_id})"))

    # Build results
    predictions_data = []
    for pred in run_result.predictions:
        primary_target = pred.target_fields[0] if pred.target_fields else None
        is_correct = None
        is_hallucination = False

        if primary_target:
            if primary_target not in valid_keys:
                is_hallucination = True
                is_correct = False
            elif pred.source_field in gold_dict:
                is_correct = primary_target in gold_dict[pred.source_field].targets
            else:
                is_correct = False

        pred_data = {
            "source_field": pred.source_field,
            "mapping_type": pred.mapping_type,
            "target_fields": pred.target_fields,
            "requires_transform": pred.requires_transform,
            "transform_description": pred.transform_description,
            "confidence": pred.confidence,
            "reasoning": pred.reasoning,
            "raw_response": pred.raw_response,
            "parse_error": pred.parse_error,
            "input_tokens": pred.input_tokens,
            "output_tokens": pred.output_tokens,
            "cached_tokens": pred.cached_tokens,
            "cost_usd": pred.cost_usd,
            "is_correct": is_correct,
            "is_hallucination": is_hallucination
        }
        predictions_data.append(pred_data)

        tracker.log_prediction(
            run_id=run_id,
            source_field=pred.source_field,
            predicted_target=primary_target,
            target_fields=pred.target_fields,
            mapping_type=pred.mapping_type,
            confidence=pred.confidence,
            requires_transform=pred.requires_transform,
            transform_description=pred.transform_description,
            reasoning=pred.reasoning,
            input_tokens=pred.input_tokens,
            output_tokens=pred.output_tokens,
            cached_tokens=pred.cached_tokens,
            cost_usd=pred.cost_usd,
        )

    results = {
        "run_id": run_id,
        "model_id": model_id,
        "model_name": config.name,
        "tier": config.tier,
        "source_schema": source_schema,
        "timestamp": run_result.timestamp,
        "field_count": len(sources),
        "metrics": {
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
            "confusion": asdict(metrics.confusion)
        },
        "cost": {
            "total_usd": run_result.total_cost_usd,
            "per_correct": metrics.cost_per_correct,
            "input_tokens": run_result.total_input_tokens,
            "output_tokens": run_result.total_output_tokens,
            "cached_tokens": run_result.total_cached_tokens
        },
        "tier2_metrics": {
            "type_accuracy": tier2_metrics.type_accuracy.point,
            "type_accuracy_ci": [tier2_metrics.type_accuracy.lower, tier2_metrics.type_accuracy.upper],
            "per_type_precision": tier2_metrics.per_type_precision,
            "per_type_recall": tier2_metrics.per_type_recall,
            "transform_accuracy": tier2_metrics.transform_accuracy.point,
            "transform_accuracy_ci": [tier2_metrics.transform_accuracy.lower, tier2_metrics.transform_accuracy.upper],
            "transform_precision": tier2_metrics.transform_precision.point,
            "transform_recall": tier2_metrics.transform_recall.point,
            "correct_pairings_evaluated": tier2_metrics.correct_pairings_evaluated,
        },
        "errors": run_result.errors,
        "predictions": predictions_data
    }

    tracker.log_metrics(run_id, results["metrics"])
    tracker.log_costs(
        run_id,
        run_result.total_cost_usd,
        metrics.cost_per_correct,
        run_result.total_input_tokens,
        run_result.total_output_tokens,
        run_result.total_cached_tokens
    )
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
    )
    tracker.complete_run(run_id)
    tracker.save_run_json(run_id, results)

    print(f"\nRun saved: {run_id}")
    print(f"Total cost: ${run_result.total_cost_usd:.4f}")

    return results


def run_tier(tier: int, source_schema: str = "pdp"):
    """Run all experiments for a tier."""
    from .config import OUTPUT_DIR
    tracker = ExperimentTracker()

    if tier == 1:
        for model_id in EMBEDDING_MODELS:
            try:
                run_embedding_experiment(model_id, source_schema, tracker=tracker)
            except Exception as e:
                print(f"Error running {model_id}: {e}")
    else:
        tier_models = [m for m in LLM_MODELS if LLM_MODELS[m].tier == tier]
        for model_id in tier_models:
            try:
                run_llm_experiment(model_id, source_schema, tracker=tracker)
            except Exception as e:
                print(f"Error running {model_id}: {e}")

    tracker.export_summary_csv()
    print(f"\nSummary exported to: {OUTPUT_DIR / 'runs_summary.csv'}")


# =============================================================================
# Target-to-Source (T2S) Experiment Runner
# =============================================================================

def run_t2s_llm_experiment(
    model_id: str,
    source_schema: str = "pdp",
    tracker: ExperimentTracker | None = None
) -> dict:
    """Run target-to-source LLM experiment.

    Maps LIF target fields to source schema fields (inverted direction).
    Processes ALL 521 LIF fields and asks: "What source field maps to this target?"

    Args:
        model_id: LLM model ID (e.g., L-01, L-07)
        source_schema: "pdp" or "cdtl"
        tracker: Optional experiment tracker

    Returns:
        Dict with run results
    """
    config = LLM_MODELS[model_id]
    tracker = tracker or ExperimentTracker()

    print(f"\n{'='*60}")
    print(f"Running T2S {config.name} ({model_id}) - Tier {config.tier}")
    print(f"{'='*60}")

    # Load data
    print("Loading data...")
    sources = load_source_schema(source_schema)
    lif_fields = load_lif_fields()
    gold_eval = load_gold_eval(source_schema)
    valid_sources = get_source_field_names(sources)

    print(f"  Source fields: {len(sources)}")
    print(f"  LIF target fields: {len(lif_fields)}")

    # Build T2S gold evaluation data
    t2s_gold = build_t2s_gold_eval(gold_eval, lif_fields, sources)
    print(f"  T2S positive mappings: {len(t2s_gold.positive_mappings)}")
    print(f"  T2S unmapped targets: {len(t2s_gold.unmapped_targets)}")

    schema_name = "Postsecondary Data Partnership (PDP)" if source_schema == "pdp" else "CDTL"

    # Create run
    timestamp_str = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"{model_id}_t2s_{source_schema}_{timestamp_str}"

    tracker.start_run(
        run_id=run_id,
        model_id=model_id,
        model_name=f"{config.name} (T2S)",
        source_schema=source_schema,
        tier=config.tier,
        field_count=len(lif_fields)
    )

    # Create T2S mapper
    print(f"Initializing T2S {config.name}...")
    mapper = T2SLLMMapper(model_id, source_schema_name=schema_name, session_id=run_id)
    mapper.index_sources(sources)

    # Create T2S evaluator
    evaluator = T2SEvaluator(t2s_gold, valid_sources)

    # Run predictions on ALL LIF fields
    def progress(i, total, name):
        print(f"\r  Mapping {i}/{total}: {name[:50]:<50}", end="", flush=True)

    print(f"Running T2S predictions for {len(lif_fields)} LIF targets...")
    run_result = mapper.predict_batch(lif_fields, progress_callback=progress)
    print()

    # Evaluate
    metrics = evaluator.evaluate_t2s_predictions(
        run_result.predictions,
        cost_usd=run_result.total_cost_usd
    )

    print("\n" + format_metrics_report(metrics, f"{config.name} T2S ({model_id})"))

    # Build results
    predictions_data = []
    gold_dict = {m.target: m for m in t2s_gold.positive_mappings}

    for pred in run_result.predictions:
        primary_source = pred.source_fields[0] if pred.source_fields else None
        is_correct = None
        is_hallucination = False

        if primary_source:
            if primary_source not in valid_sources:
                is_hallucination = True
                is_correct = False
            elif pred.target_field in gold_dict:
                is_correct = primary_source in gold_dict[pred.target_field].sources
            else:
                is_correct = False

        pred_data = {
            "target_field": pred.target_field,
            "mapping_type": pred.mapping_type,
            "source_fields": pred.source_fields,
            "requires_transform": pred.requires_transform,
            "transform_description": pred.transform_description,
            "confidence": pred.confidence,
            "reasoning": pred.reasoning,
            "raw_response": pred.raw_response,
            "parse_error": pred.parse_error,
            "input_tokens": pred.input_tokens,
            "output_tokens": pred.output_tokens,
            "cached_tokens": pred.cached_tokens,
            "cost_usd": pred.cost_usd,
            "is_correct": is_correct,
            "is_hallucination": is_hallucination
        }
        predictions_data.append(pred_data)

        # Log prediction to tracker
        tracker.log_prediction(
            run_id=run_id,
            source_field=pred.target_field,  # Using source_field column for target
            predicted_target=primary_source,  # Using predicted_target for source
            target_fields=pred.source_fields,
            mapping_type=pred.mapping_type,
            confidence=pred.confidence,
            requires_transform=pred.requires_transform,
            transform_description=pred.transform_description,
            reasoning=pred.reasoning,
            input_tokens=pred.input_tokens,
            output_tokens=pred.output_tokens,
            cached_tokens=pred.cached_tokens,
            cost_usd=pred.cost_usd,
        )

    results = {
        "run_id": run_id,
        "model_id": model_id,
        "model_name": config.name,
        "tier": config.tier,
        "direction": "target_to_source",
        "source_schema": source_schema,
        "timestamp": run_result.timestamp,
        "field_count": len(lif_fields),
        "metrics": {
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
            "confusion": asdict(metrics.confusion)
        },
        "cost": {
            "total_usd": run_result.total_cost_usd,
            "per_correct": metrics.cost_per_correct,
            "input_tokens": run_result.total_input_tokens,
            "output_tokens": run_result.total_output_tokens,
            "cached_tokens": run_result.total_cached_tokens
        },
        "errors": run_result.errors,
        "predictions": predictions_data
    }

    tracker.log_metrics(run_id, results["metrics"])
    tracker.log_costs(
        run_id,
        run_result.total_cost_usd,
        metrics.cost_per_correct,
        run_result.total_input_tokens,
        run_result.total_output_tokens,
        run_result.total_cached_tokens
    )
    tracker.complete_run(run_id)
    tracker.save_run_json(run_id, results)

    print(f"\nRun saved: {run_id}")
    print(f"Total cost: ${run_result.total_cost_usd:.4f}")

    return results


# =============================================================================
# Batch Mapping Experiment Runner
# =============================================================================

def run_batch_llm_experiment(
    model_id: str,
    source_schema: str = "pdp",
    tracker: ExperimentTracker | None = None
) -> dict:
    """Run batch LLM experiment (all fields in one API call).

    Args:
        model_id: LLM model ID (e.g., L-03, L-06)
        source_schema: "pdp" or "cdtl"
        tracker: Optional experiment tracker

    Returns:
        Dict with run results
    """
    config = LLM_MODELS[model_id]
    tracker = tracker or ExperimentTracker()

    print(f"\n{'='*60}")
    print(f"Running BATCH {config.name} ({model_id}) - Tier {config.tier}")
    print(f"{'='*60}")

    # Load data
    print("Loading data...")
    sources = load_source_schema(source_schema)
    lif_fields = load_lif_fields()
    gold_eval = load_gold_eval(source_schema)
    valid_keys = get_lif_field_keys(lif_fields)
    gold_dict = get_gold_mapping_dict(gold_eval)

    # Load silver data for Tier 2 evaluation
    silver_data = load_silver_data(source_schema)
    silver_dict = get_silver_mapping_dict(silver_data)
    print(f"  Loaded {len(silver_data)} silver mappings for Tier 2 evaluation")

    schema_name = "Postsecondary Data Partnership (PDP)" if source_schema == "pdp" else "CDTL"

    # Create run
    timestamp_str = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"{model_id}_batch_{source_schema}_{timestamp_str}"

    tracker.start_run(
        run_id=run_id,
        model_id=model_id,
        model_name=f"{config.name} (Batch)",
        source_schema=source_schema,
        tier=config.tier,
        field_count=len(sources),
        variant="batch",
        prompt_version=BATCH_PROMPT_VERSION
    )

    # Create batch mapper
    print(f"Initializing Batch {config.name}...")
    mapper = BatchLLMMapper(model_id, source_schema_name=schema_name, session_id=run_id)
    mapper.index_targets(lif_fields)

    evaluator = Evaluator(gold_eval, valid_keys)

    # Run predictions (single API call)
    print(f"Running BATCH prediction for {len(sources)} source fields (single API call)...")
    run_result = mapper.predict_all(sources)

    if run_result.errors:
        print(f"  Warnings: {len(run_result.errors)}")
        for err in run_result.errors[:5]:  # Show first 5
            print(f"    - {err}")
    if run_result.missing_fields:
        print(f"  Missing fields: {len(run_result.missing_fields)}")

    # Evaluate Tier 1 metrics (pairing accuracy)
    metrics = evaluator.evaluate_llm_predictions(
        run_result.predictions,
        cost_usd=run_result.total_cost_usd
    )

    print("\n" + format_metrics_report(metrics, f"{config.name} Batch ({model_id})"))

    # Evaluate Tier 2 metrics (type classification and transform detection)
    tier2_metrics = evaluator.evaluate_tier2_metrics(
        run_result.predictions,
        silver_dict
    )

    print("\n" + format_tier2_report(tier2_metrics, f"{config.name} Batch ({model_id})"))

    # Build results
    predictions_data = []
    for pred in run_result.predictions:
        primary_target = pred.target_fields[0] if pred.target_fields else None
        is_correct = None
        is_hallucination = False

        if primary_target:
            if primary_target not in valid_keys:
                is_hallucination = True
                is_correct = False
            elif pred.source_field in gold_dict:
                is_correct = primary_target in gold_dict[pred.source_field].targets
            else:
                is_correct = False

        pred_data = {
            "source_field": pred.source_field,
            "mapping_type": pred.mapping_type,
            "target_fields": pred.target_fields,
            "requires_transform": pred.requires_transform,
            "transform_description": pred.transform_description,
            "confidence": pred.confidence,
            "reasoning": pred.reasoning,
            "raw_response": pred.raw_response[:500] + "..." if len(pred.raw_response) > 500 else pred.raw_response,  # Truncate for JSON
            "parse_error": pred.parse_error,
            "input_tokens": pred.input_tokens,
            "output_tokens": pred.output_tokens,
            "cached_tokens": pred.cached_tokens,
            "cost_usd": pred.cost_usd,
            "is_correct": is_correct,
            "is_hallucination": is_hallucination
        }
        predictions_data.append(pred_data)

        tracker.log_prediction(
            run_id=run_id,
            source_field=pred.source_field,
            predicted_target=primary_target,
            target_fields=pred.target_fields,
            mapping_type=pred.mapping_type,
            confidence=pred.confidence,
            requires_transform=pred.requires_transform,
            transform_description=pred.transform_description,
            reasoning=pred.reasoning,
            input_tokens=pred.input_tokens,
            output_tokens=pred.output_tokens,
            cached_tokens=pred.cached_tokens,
            cost_usd=pred.cost_usd,
        )

    results = {
        "run_id": run_id,
        "model_id": model_id,
        "model_name": config.name,
        "tier": config.tier,
        "variant": "batch",
        "source_schema": source_schema,
        "timestamp": run_result.timestamp,
        "field_count": len(sources),
        "api_calls": 1,  # Single batch call
        "metrics": {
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
            "confusion": asdict(metrics.confusion)
        },
        "cost": {
            "total_usd": run_result.total_cost_usd,
            "per_correct": metrics.cost_per_correct,
            "input_tokens": run_result.total_input_tokens,
            "output_tokens": run_result.total_output_tokens,
            "cached_tokens": run_result.total_cached_tokens
        },
        "tier2_metrics": {
            "type_accuracy": tier2_metrics.type_accuracy.point,
            "type_accuracy_ci": [tier2_metrics.type_accuracy.lower, tier2_metrics.type_accuracy.upper],
            "per_type_precision": tier2_metrics.per_type_precision,
            "per_type_recall": tier2_metrics.per_type_recall,
            "transform_accuracy": tier2_metrics.transform_accuracy.point,
            "transform_accuracy_ci": [tier2_metrics.transform_accuracy.lower, tier2_metrics.transform_accuracy.upper],
            "transform_precision": tier2_metrics.transform_precision.point,
            "transform_recall": tier2_metrics.transform_recall.point,
            "correct_pairings_evaluated": tier2_metrics.correct_pairings_evaluated,
        },
        "errors": run_result.errors,
        "missing_fields": run_result.missing_fields,
        "predictions": predictions_data
    }

    tracker.log_metrics(run_id, results["metrics"])
    tracker.log_costs(
        run_id,
        run_result.total_cost_usd,
        metrics.cost_per_correct,
        run_result.total_input_tokens,
        run_result.total_output_tokens,
        run_result.total_cached_tokens
    )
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
    )
    tracker.complete_run(run_id)
    tracker.save_run_json(run_id, results)

    print(f"\nRun saved: {run_id}")
    print(f"Total cost: ${run_result.total_cost_usd:.4f} (1 API call)")

    return results
