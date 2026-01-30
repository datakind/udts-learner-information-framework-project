"""
Evaluation metrics for schema mapping experiment.

Computes precision, recall, F0.5, F1, hallucination rate, and confidence intervals.
"""

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np

from .data_loader import GoldEvalData, GoldMapping, SilverMapping, T2SGoldEvalData, T2SGoldMapping
from .embeddings import EmbeddingPrediction
from .llm_mapper import LLMPrediction, T2SLLMPrediction
from .config import MAPPING_TYPES


@dataclass
class ConfusionMatrix:
    """Confusion matrix components."""
    tp: int = 0  # True positives: correct target predicted
    fp: int = 0  # False positives: wrong target predicted
    fn: int = 0  # False negatives: missed mappings
    tn: int = 0  # True negatives: correct no-match
    hallucinations: int = 0  # Predictions with non-existent targets


@dataclass
class ConfidenceInterval:
    """Confidence interval for a metric."""
    lower: float
    point: float
    upper: float

    def __str__(self) -> str:
        return f"{self.point:.3f} [{self.lower:.3f}, {self.upper:.3f}]"


@dataclass
class EvaluationMetrics:
    """Complete evaluation metrics with confidence intervals."""
    # Primary metrics
    precision: ConfidenceInterval
    recall: ConfidenceInterval
    f05: ConfidenceInterval
    f1: ConfidenceInterval
    hallucination_rate: ConfidenceInterval
    no_match_precision: ConfidenceInterval | None

    # Secondary metrics for imbalanced classes
    accuracy: float
    balanced_accuracy: float
    mcc: float  # Matthews Correlation Coefficient
    specificity: float  # TN / (TN + FP)

    # Raw counts
    confusion: ConfusionMatrix
    total_predictions: int
    total_gold_positives: int

    # Cost metrics (for LLM runs)
    cost_usd: float | None = None
    cost_per_correct: float | None = None


@dataclass
class TypeConfusionMatrix:
    """Confusion matrix for mapping type classification."""
    # Rows = predicted, Cols = actual (silver)
    # Matrix[i][j] = count of predicted type i when silver had type j
    matrix: dict[str, dict[str, int]]
    per_type_correct: dict[str, int]
    per_type_total: dict[str, int]


@dataclass
class Tier2Metrics:
    """Tier 2 metrics: type classification and transform detection.

    Only evaluated on predictions where pairing was correct (per design decision).
    """
    # Type classification (on correct pairings only)
    type_accuracy: ConfidenceInterval
    type_confusion: TypeConfusionMatrix
    per_type_precision: dict[str, float]  # For each type
    per_type_recall: dict[str, float]

    # Transform detection (on correct pairings only)
    transform_accuracy: ConfidenceInterval
    transform_precision: ConfidenceInterval  # When predicted True
    transform_recall: ConfidenceInterval  # Of actual True

    # Sample sizes
    correct_pairings_evaluated: int
    total_predictions: int


def wilson_ci(successes: int, trials: int, confidence: float = 0.95) -> ConfidenceInterval:
    """Calculate Wilson score confidence interval.

    Args:
        successes: Number of successes
        trials: Total number of trials
        confidence: Confidence level (default 0.95)

    Returns:
        ConfidenceInterval with lower, point estimate, upper
    """
    if trials == 0:
        return ConfidenceInterval(0.0, 0.0, 0.0)

    # Clamp p to [0, 1] to handle edge cases
    p = max(0.0, min(1.0, successes / trials))

    # Z-score for confidence level
    z = 1.96 if confidence == 0.95 else 2.576  # 95% or 99%

    denominator = 1 + z**2 / trials
    center = (p + z**2 / (2 * trials)) / denominator
    spread = z * math.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2)) / denominator

    lower = max(0.0, center - spread)
    upper = min(1.0, center + spread)

    return ConfidenceInterval(lower, p, upper)


def bootstrap_ci(
    values: list[float],
    n_bootstrap: int = 1000,
    confidence: float = 0.95
) -> ConfidenceInterval:
    """Calculate bootstrap confidence interval.

    Args:
        values: List of metric values to bootstrap
        n_bootstrap: Number of bootstrap samples
        confidence: Confidence level

    Returns:
        ConfidenceInterval with percentile bounds
    """
    if not values:
        return ConfidenceInterval(0.0, 0.0, 0.0)

    values_arr = np.array(values)
    point = float(np.mean(values_arr))

    # Bootstrap resampling
    rng = np.random.default_rng(42)  # Reproducible
    bootstrap_means = []
    for _ in range(n_bootstrap):
        sample = rng.choice(values_arr, size=len(values_arr), replace=True)
        bootstrap_means.append(np.mean(sample))

    alpha = 1 - confidence
    lower = float(np.percentile(bootstrap_means, alpha / 2 * 100))
    upper = float(np.percentile(bootstrap_means, (1 - alpha / 2) * 100))

    return ConfidenceInterval(lower, point, upper)


def compute_f_score(precision: float, recall: float, beta: float = 1.0) -> float:
    """Compute F-score with given beta.

    Args:
        precision: Precision value
        recall: Recall value
        beta: Beta parameter (0.5 for F0.5, 1.0 for F1)

    Returns:
        F-score value
    """
    if precision + recall == 0:
        return 0.0
    return (1 + beta**2) * precision * recall / (beta**2 * precision + recall)


def compute_mcc(tp: int, tn: int, fp: int, fn: int) -> float:
    """Compute Matthews Correlation Coefficient.

    MCC considers all four quadrants of the confusion matrix and is suitable
    for imbalanced datasets. Range: -1 (perfect inverse) to +1 (perfect).
    0 indicates random prediction.

    Formula: (TP*TN - FP*FN) / sqrt((TP+FP)(TP+FN)(TN+FP)(TN+FN))
    """
    numerator = (tp * tn) - (fp * fn)
    denominator_sq = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)

    if denominator_sq == 0:
        return 0.0

    return numerator / math.sqrt(denominator_sq)


def compute_balanced_accuracy(recall: float, specificity: float) -> float:
    """Compute Balanced Accuracy.

    Balanced accuracy is the average of recall (sensitivity) and specificity.
    Useful for imbalanced datasets where accuracy can be misleading.

    Formula: (Recall + Specificity) / 2
    """
    return (recall + specificity) / 2


class Evaluator:
    """Evaluates predictions against gold data."""

    def __init__(self, gold_eval: GoldEvalData, valid_lif_keys: set[str]):
        """Initialize evaluator.

        Args:
            gold_eval: Gold evaluation data
            valid_lif_keys: Set of all valid LIF field keys
        """
        self.gold_eval = gold_eval
        self.valid_lif_keys = valid_lif_keys
        self.gold_mapping_dict = {m.source: m for m in gold_eval.positive_mappings}

    def _is_hallucination(self, target: str) -> bool:
        """Check if target is a hallucination (doesn't exist in schema)."""
        return target not in self.valid_lif_keys

    def _is_correct_target(self, source: str, predicted_target: str) -> bool:
        """Check if predicted target matches gold for source."""
        if source not in self.gold_mapping_dict:
            return False
        gold = self.gold_mapping_dict[source]
        return predicted_target in gold.targets

    def _is_invalid_target(self, target: str) -> bool:
        """Check if target is in the invalid targets list (no source mapping)."""
        return target in self.gold_eval.invalid_targets

    def evaluate_embedding_predictions(
        self,
        predictions: list[EmbeddingPrediction],
        threshold: float
    ) -> EvaluationMetrics:
        """Evaluate embedding-based predictions.

        Args:
            predictions: List of embedding predictions
            threshold: Similarity threshold used

        Returns:
            EvaluationMetrics with all computed metrics
        """
        cm = ConfusionMatrix()
        no_match_correct = 0
        no_match_total = 0

        for pred in predictions:
            source = pred.source_field
            target = pred.predicted_target
            has_gold = source in self.gold_mapping_dict

            if target is None:
                # Predicted NO_MATCH
                no_match_total += 1
                if not has_gold:
                    cm.tn += 1
                    no_match_correct += 1
                else:
                    cm.fn += 1
            else:
                # Predicted a target
                if self._is_hallucination(target):
                    cm.hallucinations += 1
                    cm.fp += 1
                elif self._is_invalid_target(target):
                    cm.fp += 1
                elif has_gold and self._is_correct_target(source, target):
                    cm.tp += 1
                else:
                    cm.fp += 1

        return self._compute_metrics(cm, no_match_correct, no_match_total, len(predictions))

    def evaluate_llm_predictions(
        self,
        predictions: list[LLMPrediction],
        cost_usd: float | None = None
    ) -> EvaluationMetrics:
        """Evaluate LLM-based predictions.

        For LLM predictions, we consider the primary target (first in list).
        Split mappings get partial credit handled separately.

        Args:
            predictions: List of LLM predictions
            cost_usd: Total cost of the run

        Returns:
            EvaluationMetrics with all computed metrics
        """
        cm = ConfusionMatrix()
        no_match_correct = 0
        no_match_total = 0

        for pred in predictions:
            source = pred.source_field
            targets = pred.target_fields
            mapping_type = pred.mapping_type
            has_gold = source in self.gold_mapping_dict

            # Handle parse/API errors
            if mapping_type in ["PARSE_ERROR", "API_ERROR"]:
                if has_gold:
                    cm.fn += 1
                continue

            if mapping_type == "NO_MATCH" or not targets:
                # Predicted NO_MATCH
                no_match_total += 1
                if not has_gold:
                    cm.tn += 1
                    no_match_correct += 1
                else:
                    cm.fn += 1
            else:
                # Predicted target(s)
                primary_target = targets[0]

                # Check for hallucinations
                hallucinated = [t for t in targets if self._is_hallucination(t)]
                if hallucinated:
                    cm.hallucinations += len(hallucinated)

                if self._is_hallucination(primary_target):
                    cm.fp += 1
                elif self._is_invalid_target(primary_target):
                    cm.fp += 1
                elif has_gold and self._is_correct_target(source, primary_target):
                    cm.tp += 1
                else:
                    cm.fp += 1

        metrics = self._compute_metrics(cm, no_match_correct, no_match_total, len(predictions))
        metrics.cost_usd = cost_usd
        if cost_usd and cm.tp > 0:
            metrics.cost_per_correct = cost_usd / cm.tp

        return metrics

    def evaluate_tier2_metrics(
        self,
        predictions: list[LLMPrediction],
        silver_dict: dict[str, SilverMapping]
    ) -> Tier2Metrics:
        """Evaluate type classification and transform detection against silver data.

        Only evaluates on predictions where pairing was correct.

        Args:
            predictions: List of LLM predictions
            silver_dict: Dict mapping source field name to SilverMapping

        Returns:
            Tier2Metrics with type and transform accuracy
        """
        # Initialize counters
        type_correct = 0
        transform_correct = 0
        correct_pairings = 0

        # Transform detection confusion matrix
        transform_tp = 0  # Predicted True, Silver True
        transform_fp = 0  # Predicted True, Silver False
        transform_fn = 0  # Predicted False, Silver True
        transform_tn = 0  # Predicted False, Silver False

        # Type confusion matrix
        type_matrix = {t: {s: 0 for s in MAPPING_TYPES} for t in MAPPING_TYPES}
        type_predicted_counts = {t: 0 for t in MAPPING_TYPES}
        type_silver_counts = {t: 0 for t in MAPPING_TYPES}

        for pred in predictions:
            source = pred.source_field
            if source not in silver_dict:
                continue

            silver = silver_dict[source]
            targets = pred.target_fields
            mapping_type = pred.mapping_type

            # Skip errors
            if mapping_type in ["PARSE_ERROR", "API_ERROR"]:
                continue

            # Determine if pairing is correct
            is_correct_pairing = False

            if mapping_type == "NO_MATCH" or not targets:
                # Correct if silver also says NO_MATCH
                is_correct_pairing = silver.mapping_type == "NO_MATCH"
            else:
                # Check if primary target matches silver
                primary_target = targets[0]
                if silver.targets and primary_target in silver.targets:
                    is_correct_pairing = True

            if not is_correct_pairing:
                continue

            # --- Evaluate on correct pairings only ---
            correct_pairings += 1

            # Type classification
            pred_type = mapping_type
            silver_type = silver.mapping_type

            if pred_type in MAPPING_TYPES and silver_type in MAPPING_TYPES:
                type_matrix[pred_type][silver_type] += 1
                type_predicted_counts[pred_type] += 1
                type_silver_counts[silver_type] += 1

                if pred_type == silver_type:
                    type_correct += 1

            # Transform detection
            pred_transform = pred.requires_transform
            silver_transform = silver.requires_transform

            if pred_transform == silver_transform:
                transform_correct += 1

            if pred_transform and silver_transform:
                transform_tp += 1
            elif pred_transform and not silver_transform:
                transform_fp += 1
            elif not pred_transform and silver_transform:
                transform_fn += 1
            else:
                transform_tn += 1

        # Compute metrics
        type_accuracy_ci = wilson_ci(type_correct, correct_pairings)
        transform_accuracy_ci = wilson_ci(transform_correct, correct_pairings)

        # Transform precision/recall
        transform_precision_ci = wilson_ci(transform_tp, transform_tp + transform_fp)
        transform_recall_ci = wilson_ci(transform_tp, transform_tp + transform_fn)

        # Per-type precision and recall
        per_type_precision = {}
        per_type_recall = {}
        for t in MAPPING_TYPES:
            # Precision: of all predicted as type t, how many were actually t
            predicted_as_t = type_predicted_counts[t]
            correct_as_t = type_matrix[t][t]
            per_type_precision[t] = correct_as_t / predicted_as_t if predicted_as_t > 0 else 0.0

            # Recall: of all that were actually t (in silver), how many did we predict as t
            actually_t = type_silver_counts[t]
            per_type_recall[t] = correct_as_t / actually_t if actually_t > 0 else 0.0

        type_confusion = TypeConfusionMatrix(
            matrix=type_matrix,
            per_type_correct={t: type_matrix[t][t] for t in MAPPING_TYPES},
            per_type_total=type_silver_counts
        )

        return Tier2Metrics(
            type_accuracy=type_accuracy_ci,
            type_confusion=type_confusion,
            per_type_precision=per_type_precision,
            per_type_recall=per_type_recall,
            transform_accuracy=transform_accuracy_ci,
            transform_precision=transform_precision_ci,
            transform_recall=transform_recall_ci,
            correct_pairings_evaluated=correct_pairings,
            total_predictions=len(predictions)
        )

    def _compute_metrics(
        self,
        cm: ConfusionMatrix,
        no_match_correct: int,
        no_match_total: int,
        total_predictions: int
    ) -> EvaluationMetrics:
        """Compute all metrics from confusion matrix."""
        total_positives = len(self.gold_eval.positive_mappings)

        # Precision with Wilson CI
        precision_n = cm.tp + cm.fp
        precision_ci = wilson_ci(cm.tp, precision_n) if precision_n > 0 else ConfidenceInterval(0, 0, 0)

        # Recall with Wilson CI
        recall_ci = wilson_ci(cm.tp, total_positives) if total_positives > 0 else ConfidenceInterval(0, 0, 0)

        # F-scores (point estimates, bootstrap for CI would need per-sample data)
        f05_point = compute_f_score(precision_ci.point, recall_ci.point, beta=0.5)
        f1_point = compute_f_score(precision_ci.point, recall_ci.point, beta=1.0)

        # Approximate F-score CIs using Wilson CI bounds
        f05_lower = compute_f_score(precision_ci.lower, recall_ci.lower, 0.5)
        f05_upper = compute_f_score(precision_ci.upper, recall_ci.upper, 0.5)
        f1_lower = compute_f_score(precision_ci.lower, recall_ci.lower, 1.0)
        f1_upper = compute_f_score(precision_ci.upper, recall_ci.upper, 1.0)

        # Hallucination rate
        hall_ci = wilson_ci(cm.hallucinations, total_predictions) if total_predictions > 0 else ConfidenceInterval(0, 0, 0)

        # No-match precision
        no_match_ci = None
        if no_match_total > 0:
            no_match_ci = wilson_ci(no_match_correct, no_match_total)

        # Secondary metrics for imbalanced classes
        total = cm.tp + cm.tn + cm.fp + cm.fn
        accuracy = (cm.tp + cm.tn) / total if total > 0 else 0.0

        # Specificity = TN / (TN + FP) - how well we reject non-matches
        specificity = cm.tn / (cm.tn + cm.fp) if (cm.tn + cm.fp) > 0 else 0.0

        # Balanced accuracy = (Recall + Specificity) / 2
        balanced_acc = compute_balanced_accuracy(recall_ci.point, specificity)

        # Matthews Correlation Coefficient
        mcc = compute_mcc(cm.tp, cm.tn, cm.fp, cm.fn)

        return EvaluationMetrics(
            precision=precision_ci,
            recall=recall_ci,
            f05=ConfidenceInterval(f05_lower, f05_point, f05_upper),
            f1=ConfidenceInterval(f1_lower, f1_point, f1_upper),
            hallucination_rate=hall_ci,
            no_match_precision=no_match_ci,
            accuracy=accuracy,
            balanced_accuracy=balanced_acc,
            mcc=mcc,
            specificity=specificity,
            confusion=cm,
            total_predictions=total_predictions,
            total_gold_positives=total_positives
        )


def format_metrics_report(metrics: EvaluationMetrics, run_name: str = "") -> str:
    """Format metrics as human-readable report."""
    cm = metrics.confusion

    lines = [
        f"=== Evaluation Results{f': {run_name}' if run_name else ''} ===",
        "",
        "Primary Metrics:",
        f"  Precision:         {metrics.precision}",
        f"  Recall:            {metrics.recall}",
        f"  F0.5:              {metrics.f05}",
        f"  F1:                {metrics.f1}",
        f"  Hallucination:     {metrics.hallucination_rate}",
    ]

    if metrics.no_match_precision:
        lines.append(f"  No-Match Precision: {metrics.no_match_precision}")

    lines.extend([
        "",
        "Class-Imbalance Metrics:",
        f"  Accuracy:          {metrics.accuracy:.3f}",
        f"  Balanced Accuracy: {metrics.balanced_accuracy:.3f}",
        f"  MCC:               {metrics.mcc:.3f}",
        f"  Specificity:       {metrics.specificity:.3f}",
        "",
        "Confusion Matrix:",
        f"  TP: {cm.tp}  FP: {cm.fp}",
        f"  FN: {cm.fn}  TN: {cm.tn}",
        f"  Hallucinations: {cm.hallucinations}",
        "",
        f"Total Predictions: {metrics.total_predictions}",
        f"Gold Positives: {metrics.total_gold_positives}",
    ])

    if metrics.cost_usd is not None:
        lines.extend([
            "",
            "Cost Metrics:",
            f"  Total Cost: ${metrics.cost_usd:.4f}",
            f"  Cost/Correct: ${metrics.cost_per_correct:.4f}" if metrics.cost_per_correct else "  Cost/Correct: N/A"
        ])

    return "\n".join(lines)


def format_tier2_report(metrics: Tier2Metrics, run_name: str = "") -> str:
    """Format Tier 2 metrics as human-readable report."""
    lines = [
        f"=== Tier 2 Metrics{f': {run_name}' if run_name else ''} ===",
        f"(Evaluated on {metrics.correct_pairings_evaluated} correct pairings "
        f"out of {metrics.total_predictions} total predictions)",
        "",
        "Type Classification:",
        f"  Accuracy:          {metrics.type_accuracy}",
        "",
        "  Per-Type Precision / Recall:",
    ]

    for t in MAPPING_TYPES:
        prec = metrics.per_type_precision.get(t, 0)
        rec = metrics.per_type_recall.get(t, 0)
        count = metrics.type_confusion.per_type_total.get(t, 0)
        lines.append(f"    {t:<12} P={prec:.3f}  R={rec:.3f}  (n={count})")

    lines.extend([
        "",
        "Transform Detection:",
        f"  Accuracy:          {metrics.transform_accuracy}",
        f"  Precision:         {metrics.transform_precision}",
        f"  Recall:            {metrics.transform_recall}",
    ])

    return "\n".join(lines)


# =============================================================================
# Target-to-Source (T2S) Evaluator
# =============================================================================

class T2SEvaluator:
    """Evaluates target-to-source predictions against T2S gold data."""

    def __init__(self, t2s_gold: T2SGoldEvalData, valid_sources: set[str]):
        """Initialize T2S evaluator.

        Args:
            t2s_gold: Target-to-source gold evaluation data
            valid_sources: Set of all valid source field names
        """
        self.t2s_gold = t2s_gold
        self.valid_sources = valid_sources
        self.gold_mapping_dict = {m.target: m for m in t2s_gold.positive_mappings}

    def _is_hallucination(self, source: str) -> bool:
        """Check if source is a hallucination (doesn't exist in schema)."""
        return source not in self.valid_sources

    def _is_correct_source(self, target: str, predicted_source: str) -> bool:
        """Check if predicted source matches gold for target."""
        if target not in self.gold_mapping_dict:
            return False
        gold = self.gold_mapping_dict[target]
        return predicted_source in gold.sources

    def evaluate_t2s_predictions(
        self,
        predictions: list[T2SLLMPrediction],
        cost_usd: float | None = None
    ) -> EvaluationMetrics:
        """Evaluate target-to-source LLM predictions.

        Args:
            predictions: List of T2S LLM predictions
            cost_usd: Total cost of the run

        Returns:
            EvaluationMetrics with all computed metrics
        """
        cm = ConfusionMatrix()
        no_match_correct = 0
        no_match_total = 0

        for pred in predictions:
            target = pred.target_field
            sources = pred.source_fields
            mapping_type = pred.mapping_type
            has_gold = target in self.gold_mapping_dict

            # Handle parse/API errors
            if mapping_type in ["PARSE_ERROR", "API_ERROR"]:
                if has_gold:
                    cm.fn += 1
                continue

            if mapping_type == "NO_MATCH" or not sources:
                # Predicted NO_MATCH
                no_match_total += 1
                if not has_gold:
                    cm.tn += 1
                    no_match_correct += 1
                else:
                    cm.fn += 1
            else:
                # Predicted source(s)
                primary_source = sources[0]

                # Check for hallucinations
                hallucinated = [s for s in sources if self._is_hallucination(s)]
                if hallucinated:
                    cm.hallucinations += len(hallucinated)

                if self._is_hallucination(primary_source):
                    cm.fp += 1
                elif has_gold and self._is_correct_source(target, primary_source):
                    cm.tp += 1
                else:
                    cm.fp += 1

        metrics = self._compute_metrics(cm, no_match_correct, no_match_total, len(predictions))
        metrics.cost_usd = cost_usd
        if cost_usd and cm.tp > 0:
            metrics.cost_per_correct = cost_usd / cm.tp

        return metrics

    def _compute_metrics(
        self,
        cm: ConfusionMatrix,
        no_match_correct: int,
        no_match_total: int,
        total_predictions: int
    ) -> EvaluationMetrics:
        """Compute all metrics from confusion matrix."""
        total_positives = len(self.t2s_gold.positive_mappings)

        # Precision with Wilson CI
        precision_n = cm.tp + cm.fp
        precision_ci = wilson_ci(cm.tp, precision_n) if precision_n > 0 else ConfidenceInterval(0, 0, 0)

        # Recall with Wilson CI
        recall_ci = wilson_ci(cm.tp, total_positives) if total_positives > 0 else ConfidenceInterval(0, 0, 0)

        # F-scores
        f05_point = compute_f_score(precision_ci.point, recall_ci.point, beta=0.5)
        f1_point = compute_f_score(precision_ci.point, recall_ci.point, beta=1.0)

        # Approximate F-score CIs
        f05_lower = compute_f_score(precision_ci.lower, recall_ci.lower, 0.5)
        f05_upper = compute_f_score(precision_ci.upper, recall_ci.upper, 0.5)
        f1_lower = compute_f_score(precision_ci.lower, recall_ci.lower, 1.0)
        f1_upper = compute_f_score(precision_ci.upper, recall_ci.upper, 1.0)

        # Hallucination rate
        hall_ci = wilson_ci(cm.hallucinations, total_predictions) if total_predictions > 0 else ConfidenceInterval(0, 0, 0)

        # No-match precision
        no_match_ci = None
        if no_match_total > 0:
            no_match_ci = wilson_ci(no_match_correct, no_match_total)

        # Secondary metrics
        total = cm.tp + cm.tn + cm.fp + cm.fn
        accuracy = (cm.tp + cm.tn) / total if total > 0 else 0.0
        specificity = cm.tn / (cm.tn + cm.fp) if (cm.tn + cm.fp) > 0 else 0.0
        balanced_acc = compute_balanced_accuracy(recall_ci.point, specificity)
        mcc = compute_mcc(cm.tp, cm.tn, cm.fp, cm.fn)

        return EvaluationMetrics(
            precision=precision_ci,
            recall=recall_ci,
            f05=ConfidenceInterval(f05_lower, f05_point, f05_upper),
            f1=ConfidenceInterval(f1_lower, f1_point, f1_upper),
            hallucination_rate=hall_ci,
            no_match_precision=no_match_ci,
            accuracy=accuracy,
            balanced_accuracy=balanced_acc,
            mcc=mcc,
            specificity=specificity,
            confusion=cm,
            total_predictions=total_predictions,
            total_gold_positives=total_positives
        )
