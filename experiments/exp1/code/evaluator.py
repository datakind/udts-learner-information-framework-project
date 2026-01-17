"""
Evaluation metrics for schema mapping experiment.

Computes precision, recall, F0.5, F1, hallucination rate, and confidence intervals.
"""

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np

from .data_loader import GoldEvalData, GoldMapping
from .embeddings import EmbeddingPrediction
from .llm_mapper import LLMPrediction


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

    p = successes / trials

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
