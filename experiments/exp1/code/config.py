"""
Configuration for Experiment 1: Schema Mapping Baseline.

Paths, model configurations, thresholds, and prompt templates.
"""

from pathlib import Path
from dataclasses import dataclass

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REFERENCE_DIR = DATA_DIR / "reference"
PROCESSED_DIR = DATA_DIR / "processed"
EXP_DIR = PROJECT_ROOT / "experiments" / "exp1"
OUTPUT_DIR = EXP_DIR / "outputs"

# Reference data files
PDP_GOLD_EVAL = REFERENCE_DIR / "pdp_gold_eval.json"
CDTL_GOLD_EVAL = REFERENCE_DIR / "cdtl_gold_eval.json"
LIF_FIELDS = REFERENCE_DIR / "lif_fields.json"

# Gold-B reference data (enhanced with Tara's verification)
PDP_GOLDB_EVAL = REFERENCE_DIR / "pdp_goldb_eval.json"
CDTL_GOLDB_EVAL = REFERENCE_DIR / "cdtl_goldb_eval.json"

# Processed schema files
PDP_SCHEMA = PROCESSED_DIR / "pdp_schema.json"
CDTL_SCHEMA = PROCESSED_DIR / "cdtl_schema.json"
LIF_SCHEMA = PROCESSED_DIR / "lif_schema.json"

# Silver data files (Opus-generated, used as oracle for type/transform evaluation)
SILVER_DIR = DATA_DIR / "silver"
PDP_SILVER = SILVER_DIR / "pdp_silver.json"
CDTL_SILVER = SILVER_DIR / "cdtl_silver.json"

# Experiment parameters
TEMPERATURE = 0.0
MAX_TOKENS = 2000  # Ample space for field-by-field JSON response

# Similarity thresholds for evaluation
# Standard thresholds for most embedding models
THRESHOLDS = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]

# BGE-specific thresholds (BGE scores are compressed into [0.6, 1.0] range)
# See: https://huggingface.co/BAAI/bge-large-en-v1.5
BGE_THRESHOLDS = [0.70, 0.75, 0.78, 0.80, 0.82, 0.85]

# Model-specific threshold overrides
MODEL_THRESHOLDS = {
    "E-04": BGE_THRESHOLDS,  # BGE-large needs higher thresholds
}

# Embedding model configurations
@dataclass
class EmbeddingConfig:
    id: str
    name: str
    model_name: str
    dimensions: int

EMBEDDING_MODELS = {
    "E-01": EmbeddingConfig("E-01", "Fuzzy Matching", "rapidfuzz", 0),
    "E-02": EmbeddingConfig("E-02", "Static Embedding", "minishlab/potion-retrieval-32M", 512),
    "E-03": EmbeddingConfig("E-03", "Sentence Transformer A", "all-MiniLM-L6-v2", 384),
    "E-04": EmbeddingConfig("E-04", "Sentence Transformer B", "BAAI/bge-large-en-v1.5", 1024),
}

# LLM model configurations (using lib/ai.py shortcuts)
@dataclass
class LLMConfig:
    id: str
    name: str
    model_shortcut: str
    tier: int
    batch_max_tokens: int = 16000  # Default, override for models with lower limits

LLM_MODELS = {
    # Tier 2: Small LLMs (ordered by model size)
    "L-01": LLMConfig("L-01", "GPT OSS 120b", "gpt-oss", 2, batch_max_tokens=8000),  # Groq limit
    "L-02": LLMConfig("L-02", "Llama 4 Maverick", "llama-maverick", 2, batch_max_tokens=8000),  # Groq limit
    "L-03": LLMConfig("L-03", "Claude Haiku 4.5", "claude-haiku", 2),  # ~20B
    "L-04": LLMConfig("L-04", "GPT-5-mini", "gpt-5-mini", 2),      # ~25B
    "L-05": LLMConfig("L-05", "Gemini Flash 3", "gemini-flash", 2),    # ~30B
    # Tier 3: Large LLMs
    "L-06": LLMConfig("L-06", "Claude Sonnet 4.5", "claude-sonnet", 3),
    "L-07": LLMConfig("L-07", "Gemini Pro 3", "gemini-pro", 3),
    "L-08": LLMConfig("L-08", "GPT-5.2", "gpt-5.2", 3),
}

# Mapping types
MAPPING_TYPES = ["CLEAN_MATCH", "SPLIT", "MERGE", "NO_MATCH"]


def get_schema_stats(schema: str = "pdp") -> dict:
    """Get statistics for a schema from gold eval data.

    Returns dict with:
        - source_fields: Total number of source fields
        - positive_mappings: Number of fields with verified mappings
        - no_match_fields: Number of fields with no valid target
        - baseline_accuracy: Accuracy of always predicting "no match"
        - invalid_targets: Number of LIF fields with no source
    """
    import json

    # Load gold eval data
    gold_path = PDP_GOLD_EVAL if schema == "pdp" else CDTL_GOLD_EVAL
    with open(gold_path) as f:
        gold_data = json.load(f)

    # Load source schema for field count
    schema_path = PDP_SCHEMA if schema == "pdp" else CDTL_SCHEMA
    with open(schema_path) as f:
        schema_data = json.load(f)

    source_fields = schema_data["field_count"]
    positive_mappings = gold_data["positive_mappings"]["count"]
    invalid_targets = gold_data["invalid_targets"]["count"]
    no_match_fields = source_fields - positive_mappings
    baseline_accuracy = no_match_fields / source_fields if source_fields > 0 else 0

    return {
        "source_fields": source_fields,
        "positive_mappings": positive_mappings,
        "no_match_fields": no_match_fields,
        "baseline_accuracy": baseline_accuracy,
        "invalid_targets": invalid_targets,
    }


def get_baseline_accuracies() -> dict[str, float]:
    """Get baseline accuracies for all schemas.

    Returns dict mapping schema name to baseline accuracy
    (accuracy of always predicting "no match").
    """
    return {
        "pdp": get_schema_stats("pdp")["baseline_accuracy"],
        "cdtl": get_schema_stats("cdtl")["baseline_accuracy"],
    }

# =============================================================================
# Source-to-Target Prompts (original direction)
# =============================================================================

PROMPT_VERSION = "v1.0"

SYSTEM_PROMPT = """You are a data schema mapping expert. Map source fields to target schema fields with precision."""

USER_PROMPT_TEMPLATE = """Map the source field to the target schema.

SOURCE SCHEMA: {source_schema_name}
TARGET SCHEMA: Learner Information Framework (LIF)

TARGET SCHEMA FIELDS:
{target_field_list}

SOURCE FIELD:
- Name: {source_field_name}
- Description: {source_field_description}

TASK:
1. Identify the best matching target field(s), or indicate NO_MATCH if none exists
2. Classify the mapping type: CLEAN_MATCH, SPLIT, MERGE, or NO_MATCH
3. Indicate if data transformation is required (beyond simple renaming)

Respond ONLY with valid JSON:
{{
  "source_field": "{source_field_name}",
  "mapping_type": "<CLEAN_MATCH|SPLIT|MERGE|NO_MATCH>",
  "target_fields": ["<field1>", "<field2>"] or "NO_MATCH",
  "requires_transform": <true|false>,
  "transform_description": "<if applicable, otherwise null>",
  "confidence": <1-5>,
  "reasoning": "<brief explanation>"
}}

IMPORTANT:
- target_fields must contain ONLY fields from the TARGET SCHEMA FIELDS list above
- If no match exists, use mapping_type "NO_MATCH" and target_fields "NO_MATCH"
"""

# =============================================================================
# Batch Mapping Prompts (all fields in one call)
# =============================================================================

BATCH_PROMPT_VERSION = "v1.0-batch"
BATCH_MAX_TOKENS = 16000  # ~113 tokens per field for 141 fields

BATCH_SYSTEM_PROMPT = """You are a data schema mapping expert. Map source fields to target schema fields with precision."""

BATCH_USER_PROMPT_TEMPLATE = """Map ALL source fields to the target schema in a single response.

SOURCE SCHEMA: {source_schema_name}
TARGET SCHEMA: Learner Information Framework (LIF)

TARGET SCHEMA FIELDS:
{target_field_list}

SOURCE FIELDS TO MAP ({field_count} fields):
{all_source_fields}

For EACH source field, identify the best matching target field(s).

Respond with JSON containing all {field_count} mappings:
{{
  "mappings": [
    {{"source": "<field_name>", "target": "<LIF.Path.field>", "type": "<CLEAN_MATCH|SPLIT|NO_MATCH>", "transform": <true|false>}},
    ...
  ]
}}

Rules:
- target: Use exact field name from TARGET SCHEMA FIELDS, or "NO_MATCH"
- For SPLIT mappings (one source to multiple targets): target should be an array ["field1", "field2"]
- type: CLEAN_MATCH (1:1 mapping), SPLIT (1:many), NO_MATCH (no valid target)
- transform: true if data transformation needed (format conversion, enum mapping, etc.)
- Include ALL {field_count} source fields in output - do not skip any
- Output ONLY valid JSON, no additional text
"""

# =============================================================================
# Target-to-Source Prompts (inverted direction)
# =============================================================================

T2S_PROMPT_VERSION = "v1.0"

T2S_SYSTEM_PROMPT = """You are a data schema mapping expert. Identify which source fields map to a given target field."""

T2S_USER_PROMPT_TEMPLATE = """Find the source field that maps to this target field.

SOURCE SCHEMA: {source_schema_name}
TARGET SCHEMA: Learner Information Framework (LIF)

SOURCE SCHEMA FIELDS:
{source_field_list}

TARGET FIELD:
- Name: {target_field_name}
- Description: {target_field_description}

TASK:
1. Identify which source field(s) map to this target, or indicate NO_MATCH if none exists
2. Classify the mapping type: CLEAN_MATCH, SPLIT, MERGE, or NO_MATCH
3. Indicate if data transformation is required (beyond simple renaming)

Respond ONLY with valid JSON:
{{
  "target_field": "{target_field_name}",
  "mapping_type": "<CLEAN_MATCH|SPLIT|MERGE|NO_MATCH>",
  "source_fields": ["<field1>", "<field2>"] or "NO_MATCH",
  "requires_transform": <true|false>,
  "transform_description": "<if applicable, otherwise null>",
  "confidence": <1-5>,
  "reasoning": "<brief explanation>"
}}

IMPORTANT:
- source_fields must contain ONLY fields from the SOURCE SCHEMA FIELDS list above
- If no source field maps to this target, use mapping_type "NO_MATCH" and source_fields "NO_MATCH"
- Most LIF fields have no source mapping - NO_MATCH is expected for many fields
"""
