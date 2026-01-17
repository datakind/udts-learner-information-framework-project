"""
Experiment 1: Schema Mapping Baseline

Code for comparing embedding/NLP methods against LLMs for schema mapping.
"""

from .config import (
    EMBEDDING_MODELS,
    LLM_MODELS,
    THRESHOLDS,
    PROMPT_VERSION,
)
from .data_loader import (
    load_source_schema,
    load_lif_fields,
    load_gold_eval,
    SourceField,
    LIFField,
    GoldMapping,
    GoldEvalData,
)
from .embeddings import (
    create_embedding_mapper,
    EmbeddingMapper,
    EmbeddingPrediction,
)
from .llm_mapper import (
    LLMMapper,
    LLMPrediction,
    LLMRunResult,
)
from .evaluator import (
    Evaluator,
    EvaluationMetrics,
    ConfusionMatrix,
    format_metrics_report,
)
from .tracker import ExperimentTracker

__all__ = [
    # Config
    "EMBEDDING_MODELS",
    "LLM_MODELS",
    "THRESHOLDS",
    "PROMPT_VERSION",
    # Data
    "load_source_schema",
    "load_lif_fields",
    "load_gold_eval",
    "SourceField",
    "LIFField",
    "GoldMapping",
    "GoldEvalData",
    # Embeddings
    "create_embedding_mapper",
    "EmbeddingMapper",
    "EmbeddingPrediction",
    # LLM
    "LLMMapper",
    "LLMPrediction",
    "LLMRunResult",
    # Evaluation
    "Evaluator",
    "EvaluationMetrics",
    "ConfusionMatrix",
    "format_metrics_report",
    # Tracking
    "ExperimentTracker",
]
