# L-01 to L-08: LLM-Based Schema Mapping

**Model IDs:** L-01 through L-08 (Tier 2 and Tier 3)
**Type:** Cloud LLMs via API
**Implementation:** `experiments/exp1/code/llm_mapper.py`

## Overview

LLM-based schema mapping uses large language models to predict field mappings between source schemas (PDP, CDTL) and the LIF target schema. Unlike embedding methods which only predict field pairings, LLMs also:

- Classify mapping type (CLEAN_MATCH, SPLIT, MERGE, NO_MATCH)
- Detect if data transformation is required
- Provide reasoning and confidence scores

All 8 LLM models use the same infrastructure (`LLMMapper` class), prompt template, and output format. The only differences are model capability, cost, and provider.

## Models

### Tier 2: Small LLMs (Lower Cost, Faster)

| ID | Model | Provider | Active Params | Reasoning Model | Notes |
|----|-------|----------|---------------|-----------------|-------|
| L-01 | GPT OSS 120b | OpenAI (OSS) | ~5B | Yes | Distilled from GPT-4 family, very fast |
| L-02 | Llama 4 Maverick | Meta (Groq) | 17Bx128E MoE | No | Open weights, 128k context |
| L-03 | Claude Haiku 4.5 | Anthropic | ~20B | No | Good instruction following |
| L-04 | GPT-5-mini | OpenAI | ~25B | Yes | Efficient, strong reasoning for size |
| L-05 | Gemini Flash 3 | Google | ~30B | Yes | Speed-optimized |

### Tier 3: Large LLMs (Higher Cost, Stronger Reasoning)

| ID | Model | Provider | Reasoning Model | Notes |
|----|-------|----------|-----------------|-------|
| L-06 | Claude Sonnet 4.5 | Anthropic | No | Strong reasoning, balanced cost |
| L-07 | Gemini Pro 3 | Google | Yes | Google's SOTA model |
| L-08 | GPT-5.2 | OpenAI | Yes | OpenAI's flagship |

**Reasoning Models:** GPT-5 series, GPT-OSS-120b, and Gemini 3 use internal multi-pass reasoning. We set `reasoning_effort="low"` to minimize token consumption while maintaining reliable output.

## Prompt Template (v1.0)

All models use the same frozen prompt template defined in `config.py`:

### System Prompt

```
You are a data schema mapping expert. Map source fields to target schema fields with precision.
```

### User Prompt

```
Map the source field to the target schema.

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
{
  "source_field": "{source_field_name}",
  "mapping_type": "<CLEAN_MATCH|SPLIT|MERGE|NO_MATCH>",
  "target_fields": ["<field1>", "<field2>"] or "NO_MATCH",
  "requires_transform": <true|false>,
  "transform_description": "<if applicable, otherwise null>",
  "confidence": <1-5>,
  "reasoning": "<brief explanation>"
}

IMPORTANT:
- target_fields must contain ONLY fields from the TARGET SCHEMA FIELDS list above
- If no match exists, use mapping_type "NO_MATCH" and target_fields "NO_MATCH"
```

## Output Format

Each prediction returns structured JSON with these fields:

| Field | Type | Description |
|-------|------|-------------|
| `source_field` | string | Name of source field being mapped |
| `mapping_type` | enum | CLEAN_MATCH, SPLIT, MERGE, or NO_MATCH |
| `target_fields` | list | Target field(s) or "NO_MATCH" |
| `requires_transform` | bool | Whether data transformation is needed |
| `transform_description` | string | Description of required transformation |
| `confidence` | int | 1-5 confidence score |
| `reasoning` | string | Brief explanation of mapping decision |

### Mapping Types

| Type | Definition | Example |
|------|------------|---------|
| CLEAN_MATCH | Direct 1:1 correspondence | `first_name` → `Person.firstName` |
| SPLIT | One source → multiple targets | `full_name` → `firstName` + `lastName` |
| MERGE | Multiple sources → one target | `street_1` + `street_2` → `fullAddress` |
| NO_MATCH | No corresponding target exists | Field in PDP but not in LIF |

## Algorithm

### Prediction Flow

1. **Prompt Construction**: Format user prompt with source field info and full LIF schema
2. **API Call**: Send to LLM via `lib/ai.py` with:
   - `temperature=0.0` (or omitted for GPT-5 models)
   - `max_tokens=500`
   - `reasoning_effort="low"` (for reasoning models)
   - `cache_system=True` (caches system prompt for efficiency)
3. **Response Parsing**: Extract JSON from response (handles markdown code blocks)
4. **Validation**: Check mapping_type is valid, target_fields exist in schema

### Prompt Caching

The system prompt and LIF field list are cached after the first call. Subsequent calls use cached tokens (10x cheaper for Anthropic models). This significantly reduces cost for batch predictions.

## Evaluation Metrics

LLM predictions are evaluated on two tiers:

### Tier 1 Metrics (Field Pairing)

Same as embedding methods - measures if the predicted target is correct:

- **Precision, Recall, F0.5**: Core pairing accuracy
- **MCC**: Matthews Correlation Coefficient (handles class imbalance)
- **Hallucination Rate**: Predictions to non-existent fields

### Tier 2 Metrics (Type Classification)

Unique to LLMs - evaluated against silver dataset (Opus-generated, 30% human-verified):

| Metric | Description |
|--------|-------------|
| **Type Accuracy** | Correctly classified mapping types |
| **Per-Type Precision/Recall** | Performance on each type (CLEAN, SPLIT, MERGE, NO_MATCH) |
| **Transform Accuracy** | Correct `requires_transform` flag predictions |
| **Transform Precision/Recall** | How well model identifies transformations |

**Note:** Tier 2 metrics only evaluate correctly-paired fields. If the pairing is wrong, type/transform classification is not meaningful.

## Non-Determinism and Multi-Run Analysis

LLMs exhibit non-deterministic behavior even at `temperature=0.0` due to:
- GPU floating-point rounding variations
- Server-side batching effects
- Internal sampling in reasoning models

For statistical validity, run multiple iterations and compute aggregate statistics. See `MULTI_RUN.md` for:
- Recommended run counts (5 for pilot, 10-30 for production)
- Aggregate metric formulas (mean, std, CV%, 95% CI)
- Interpretation guidelines

## Error Handling

| Error Type | Treatment |
|------------|-----------|
| JSON parse failure | Logged as PARSE_ERROR, excluded from accuracy metrics |
| Invalid target field | Counted as hallucination (FP) |
| Invalid mapping type | Counted as type classification error |
| API error | Logged as API_ERROR with exception message |

## Usage

```python
from experiments.exp1.code.llm_mapper import LLMMapper
from experiments.exp1.code.data_loader import load_source_schema, load_lif_fields

# Load data
sources = load_source_schema('pdp')
lif_fields = load_lif_fields()

# Create mapper (L-01 = GPT OSS 120b)
mapper = LLMMapper("L-01", source_schema_name="Postsecondary Data Partnership (PDP)")
mapper.index_targets(lif_fields)

# Single prediction
pred = mapper.predict(sources[0])
print(f"Mapping: {pred.mapping_type}")
print(f"Target: {pred.target_fields}")
print(f"Transform: {pred.requires_transform}")
print(f"Cost: ${pred.cost_usd:.4f}")

# Batch prediction
def progress(i, total, name):
    print(f"\rProcessing {i}/{total}: {name}", end="")

run_result = mapper.predict_batch(sources, progress_callback=progress)
print(f"\nTotal cost: ${run_result.total_cost_usd:.4f}")
```

### Running Experiments

```bash
# Run specific model
uv run python -m experiments.exp1.code.run_experiment --llm L-01 --schema pdp

# Run all Tier 2 models
uv run python -m experiments.exp1.code.run_experiment --tier 2 --schema pdp

# Run all Tier 3 models
uv run python -m experiments.exp1.code.run_experiment --tier 3 --schema pdp

# Compare results
uv run python -m experiments.exp1.code.run_experiment --compare
```

## Cost Estimates

Estimated costs per schema (141 PDP fields, ~500 output tokens each):

| Model | Est. Cost/Field | Est. Total (PDP) |
|-------|-----------------|------------------|
| L-02 Llama 4 Maverick | ~$0.0002 | ~$0.03 |
| L-01 GPT OSS 120b | ~$0.0003 | ~$0.04 |
| L-04 GPT-5-mini | ~$0.001 | ~$0.14 |
| L-05 Gemini Flash 3 | ~$0.002 | ~$0.28 |
| L-03 Claude Haiku 4.5 | ~$0.003 | ~$0.42 |
| L-07 Gemini Pro 3 | ~$0.006 | ~$0.84 |
| L-08 GPT-5.2 | ~$0.007 | ~$0.98 |
| L-06 Claude Sonnet 4.5 | ~$0.008 | ~$1.12 |

**Note:** Costs benefit from prompt caching. First call creates cache, subsequent calls ~10x cheaper for cached tokens.

## Configuration

Model configurations are defined in `config.py`:

```python
LLM_MODELS = {
    "L-01": LLMConfig("L-01", "GPT OSS 120b", "gpt-oss", 2),
    "L-02": LLMConfig("L-02", "Llama 4 Maverick", "llama-maverick", 2),
    "L-03": LLMConfig("L-03", "Claude Haiku 4.5", "claude-haiku", 2),
    "L-04": LLMConfig("L-04", "GPT-5-mini", "gpt-5-mini", 2),
    "L-05": LLMConfig("L-05", "Gemini Flash 3", "gemini-flash", 2),
    "L-06": LLMConfig("L-06", "Claude Sonnet 4.5", "claude-sonnet", 3),
    "L-07": LLMConfig("L-07", "Gemini Pro 3", "gemini-pro", 3),
    "L-08": LLMConfig("L-08", "GPT-5.2", "gpt-5.2", 3),
}
```

Model shortcuts (e.g., `gpt-oss`, `claude-haiku`) are resolved by `lib/ai.py`.

## Implementation

See `experiments/exp1/code/`:
- `llm_mapper.py`: LLMMapper class, LLMPrediction dataclass, parse_llm_response()
- `config.py`: LLM_MODELS configuration, prompt templates
- `runners.py`: run_llm_experiment() orchestration
- `evaluator.py`: Tier 1 and Tier 2 metric computation
- `tracker.py`: ExperimentTracker for SQLite storage

## Comparison to Embeddings

| Aspect | Embeddings (E-01 to E-04) | LLMs (L-01 to L-08) |
|--------|---------------------------|---------------------|
| Output | Field pairing only | Pairing + type + transform |
| Thresholds | Multiple tested (0.5-0.95) | N/A (model decides) |
| Evaluation | Tier 1 only | Tier 1 + Tier 2 |
| Cost | Free (local) | API costs |
| Determinism | Deterministic | Non-deterministic |
| Speed | Fast | Slower (API latency) |
