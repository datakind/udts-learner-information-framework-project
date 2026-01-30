# Experiment 1: Schema Mapping Baseline

Code for comparing embedding/NLP methods against LLMs for PDP→LIF schema mapping.

## Quick Start

```bash
# Run a single embedding model (--schema required for all run commands)
uv run python -m experiments.exp1.code.run_experiment --embedding E-03 --schema pdp

# Run a single LLM (field-by-field, default)
uv run python -m experiments.exp1.code.run_experiment --llm L-01 --schema pdp

# Run batch experiment (all fields in one API call)
uv run python -m experiments.exp1.code.run_experiment --llm L-03 --batch --schema pdp

# Run all Tier 1 (embeddings) on PDP
uv run python -m experiments.exp1.code.run_experiment --tier 1 --schema pdp

# Run all Tier 1 on BOTH schemas (PDP and CDTL)
uv run python -m experiments.exp1.code.run_experiment --tier 1 --all-schemas

# Run all Tier 2 (small LLMs) - --schema is required for run commands
uv run python -m experiments.exp1.code.run_experiment --tier 2 --schema pdp

# Run all Tier 3 (large LLMs)
uv run python -m experiments.exp1.code.run_experiment --tier 3 --schema pdp

# Compare completed runs
uv run python -m experiments.exp1.code.run_experiment --compare

# Compare only batch runs
uv run python -m experiments.exp1.code.run_experiment --compare --variant batch

# Show total costs
uv run python -m experiments.exp1.code.run_experiment --costs

# List recent runs (filter by variant: standard, batch, t2s)
uv run python -m experiments.exp1.code.run_experiment --list
uv run python -m experiments.exp1.code.run_experiment --list --variant batch
```

### Evaluate/Re-evaluate Runs

Predictions are stored separately from metrics, allowing re-evaluation against different reference datasets.
By default, `--evaluate` runs for both PDP and CDTL schemas. Use `--schema` to evaluate a single schema.

```bash
# Re-evaluate all LLM runs against silver (both schemas)
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver

# Re-evaluate only PDP runs
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver --schema pdp

# Re-evaluate a specific run
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver --run-id L-06_pdp_20260121-164138

# Force re-evaluation (overwrite existing metrics)
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference gold --force

# Compare gold vs silver evaluation metrics (both schemas by default)
uv run python -m experiments.exp1.code.run_experiment --compare-refs
```

### Manage Runs

```bash
# Delete a specific run
uv run python -m experiments.exp1.code.run_experiment --delete RUN_ID

# Delete interactively (shows list, prompts for selection)
uv run python -m experiments.exp1.code.run_experiment --delete

# Delete all runs (requires --force)
uv run python -m experiments.exp1.code.run_experiment --clear --force
```

## Code Structure

```
experiments/exp1/code/
├── __init__.py          # Package exports
├── config.py            # Paths, model configs, thresholds, prompt template
├── data_loader.py       # Load schemas, gold, and silver data
├── embeddings.py        # Tier 1: Fuzzy matching, static embeddings, sentence transformers
├── llm_mapper.py        # Tier 2-3: LLM API calls via lib/ai.py
├── evaluator.py         # Metrics: precision, recall, F0.5, MCC, Wilson CIs
├── evaluate.py          # Re-evaluation against different references
├── tracker.py           # SQLite + JSON experiment tracking
├── runners.py           # Experiment orchestration
├── run_experiment.py    # CLI entry point
├── README.md            # This file
└── docs/                # Detailed approach documentation
    ├── E-01_fuzzy_matching.md
    ├── E-02_static_embeddings.md
    ├── E-03_E-04_sentence_transformers.md
    └── L-01_to_L-08_LLM_Mapper.md
```

## Models

### Tier 1: Embedding/NLP (Free, Local)

| ID | Method | Library | Notes | Docs |
|----|--------|---------|-------|------|
| E-01 | Fuzzy Matching | RapidFuzz | 6-algo ensemble with Jaro-Winkler | [Details](docs/E-01_fuzzy_matching.md) |
| E-02 | Static Embedding | potion-retrieval-32M | CPU-fast, 512-dim, retrieval-optimized | [Details](docs/E-02_static_embeddings.md) |
| E-03 | Sentence Transformer A | all-MiniLM-L6-v2 | 384-dim, fast | [Details](docs/E-03_E-04_sentence_transformers.md) |
| E-04 | Sentence Transformer B | bge-large-en-v1.5 | 1024-dim, SOTA | [Details](docs/E-03_E-04_sentence_transformers.md) |

### Tier 2: Small LLMs

| ID | Model | Provider | Docs |
|----|-------|----------|------|
| L-01 | GPT OSS 120b | OpenAI (OSS) | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |
| L-02 | Llama 4 Maverick | Meta via Groq | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |
| L-03 | Claude Haiku 4.5 | Anthropic | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |
| L-04 | GPT-5-mini | OpenAI | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |
| L-05 | Gemini Flash 3 | Google | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |

### Tier 3: Large LLMs

| ID | Model | Provider | Docs |
|----|-------|----------|------|
| L-06 | Claude Sonnet 4.5 | Anthropic | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |
| L-07 | Gemini Pro 3 | Google | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |
| L-08 | GPT-5.2 | OpenAI | [Details](docs/L-01_to_L-08_LLM_Mapper.md) |

## Experiment Variants

LLM experiments can be run in different modes (variants):

| Variant | Flag | Description | API Calls |
|---------|------|-------------|-----------|
| `standard` | (default) | Field-by-field mapping | N calls (one per field) |
| `batch` | `--batch` | All fields in one API call | 1 call |
| `t2s` | `--target-to-source` | Inverted direction (LIF→source) | N calls |

### Standard vs Batch Comparison

**Standard (field-by-field)**:
- Each source field sent individually
- Full reasoning and confidence per field
- Higher cost due to repeated system prompt
- Better for debugging and per-field analysis

**Batch (all fields at once)**:
- All source fields in one prompt
- Simplified output (no reasoning)
- Much lower cost (~10-20x cheaper)
- Model sees all fields, may improve consistency

```bash
# Run same model with both variants
uv run python -m experiments.exp1.code.run_experiment --llm L-03 --schema pdp          # standard
uv run python -m experiments.exp1.code.run_experiment --llm L-03 --schema pdp --batch  # batch

# Compare variants
uv run python -m experiments.exp1.code.run_experiment --compare --variant standard
uv run python -m experiments.exp1.code.run_experiment --compare --variant batch
```

## Output Structure

All outputs are stored in `experiments/exp1/outputs/`:

```
outputs/
├── experiment.db          # SQLite database (queryable metadata)
├── runs/                  # JSON files (detailed predictions)
│   ├── E-01_pdp_20260117-143022.json
│   ├── L-06_pdp_20260121-164138.json
│   └── ...
├── runs_summary.csv       # Auto-exported comparison table
└── report.html            # Interactive HTML report
```

### SQLite Database Schema

**runs** - Run metadata
```sql
run_id, model_id, model_name, tier, source_schema,
timestamp, git_commit, prompt_version, field_count, status, json_file,
variant  -- 'standard', 'batch', or 't2s'
```

**metrics** - Evaluation results (tagged by reference)
```sql
run_id, reference_id,  -- 'gold' or 'silver'
threshold, precision, precision_lower, precision_upper,
recall, recall_lower, recall_upper, f05, f1,
accuracy, balanced_accuracy, mcc, specificity,
hallucination_rate, tp, fp, fn, tn, hallucinations
```

**tier2_metrics** - Type classification and transform detection
```sql
run_id, reference_id,
type_accuracy, type_accuracy_lower, type_accuracy_upper,
transform_accuracy, transform_accuracy_lower, transform_accuracy_upper,
transform_precision, transform_recall, correct_pairings_evaluated,
per_type_precision_json, per_type_recall_json
```

**costs** - Token usage and costs
```sql
run_id, total_usd, cost_per_correct,
total_input_tokens, total_output_tokens, total_cached_tokens
```

**predictions** - Per-field results (raw predictions, metrics computed at evaluation time)
```sql
run_id, source_field, predicted_target, target_fields_json,
mapping_type, confidence, similarity_score,
requires_transform, transform_description, reasoning,
input_tokens, output_tokens, cached_tokens, cost_usd
```

### JSON Prediction Format (LLM)

Each prediction includes full token/cost tracking:

```json
{
  "source_field": "student_id",
  "mapping_type": "CLEAN_MATCH",
  "target_fields": ["Person.Identifier.identifier"],
  "requires_transform": false,
  "transform_description": null,
  "confidence": 5,
  "reasoning": "Direct semantic match...",
  "raw_response": "{...}",
  "input_tokens": 1247,
  "output_tokens": 312,
  "cached_tokens": 1100,
  "cost_usd": 0.0023
}
```

## Reference Datasets

### Gold (Human-Verified)
- 29 positive mappings for PDP
- Used as ground truth for Tier 1 metrics
- May be incomplete (models can find valid mappings not in gold)

### Silver (Opus-Generated)
- 40 positive mappings for PDP (includes mappings not in gold)
- Generated by Claude Opus with human verification (~30%)
- Used for Tier 2 metrics (type classification, transform detection)
- Can be used as alternative evaluation reference

To compare performance against both:
```bash
uv run python -m experiments.exp1.code.run_experiment --compare-refs
```

## Querying Results

### Via CLI

```bash
# Compare all runs
uv run python -m experiments.exp1.code.run_experiment --compare

# Compare specific tier
uv run python -m experiments.exp1.code.run_experiment --compare --tier 2

# Show costs
uv run python -m experiments.exp1.code.run_experiment --costs

# Compare gold vs silver evaluation
uv run python -m experiments.exp1.code.run_experiment --compare-refs
```

### Via SQLite

```bash
# Best models by F0.5 (against gold)
sqlite3 experiments/exp1/outputs/experiment.db \
  "SELECT r.model_name, m.f05, m.precision, m.recall, c.total_usd
   FROM runs r
   JOIN metrics m ON r.run_id = m.run_id
   JOIN costs c ON r.run_id = c.run_id
   WHERE r.status = 'completed' AND m.reference_id = 'gold'
   ORDER BY m.f05 DESC"

# Compare gold vs silver precision for a model
sqlite3 experiments/exp1/outputs/experiment.db \
  "SELECT m.reference_id, m.precision, m.recall, m.mcc
   FROM metrics m
   WHERE m.run_id LIKE 'L-06%'
   ORDER BY m.reference_id"
```

### Via Python

```python
from experiments.exp1.code import ExperimentTracker

tracker = ExperimentTracker()

# Compare runs
runs = tracker.compare_runs(tier=2)
for r in runs:
    print(f"{r['model_name']}: F0.5={r['f05']:.3f}, ${r['total_usd']:.4f}")

# Get predictions for a run
preds = tracker.get_predictions_for_evaluation("L-06_pdp_20260121-164138")

# Get metrics by reference
gold_metrics = tracker.get_metrics_by_reference("gold")
silver_metrics = tracker.get_metrics_by_reference("silver")
```

## Metrics

### Primary (Tier 1 Evaluation)

| Metric | Description |
|--------|-------------|
| **Precision** | TP / (TP + FP) - When we predict a match, how often is it correct? |
| **Recall** | TP / (TP + FN) - Of all gold mappings, how many did we find? |
| **F0.5** | Precision-weighted F-score (primary metric) |
| **MCC** | Matthews Correlation Coefficient (handles class imbalance) |
| **Hallucination Rate** | Predictions with non-existent target fields |

### Tier 2 Metrics (LLM only)

| Metric | Description |
|--------|-------------|
| **Type Accuracy** | Correct mapping type classification (CLEAN_MATCH, SPLIT, etc.) |
| **Transform Accuracy** | Correct `requires_transform` flag prediction |
| **Per-Type Precision/Recall** | Breakdown by mapping type |

### Confidence Intervals

All metrics include 95% Wilson score confidence intervals:
```
Precision: 0.82 [0.64, 0.93]
```

## Configuration

### Thresholds (Tier 1)

Embedding methods are evaluated at multiple similarity thresholds:
```python
THRESHOLDS = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
BGE_THRESHOLDS = [0.70, 0.75, 0.78, 0.80, 0.82, 0.85]  # BGE-specific
```

### LLM Settings

```python
TEMPERATURE = 0.0      # Deterministic outputs
MAX_TOKENS = 500       # Response limit
PROMPT_VERSION = "v1.0"
```

## Data Dependencies

Reference data in `data/reference/`:
- `pdp_gold_eval.json` - Original gold: 29 positive mappings + invalid targets
- `cdtl_gold_eval.json` - Original gold for CDTL schema
- `pdp_goldb_eval.json` - Gold-B: 38 mappings + **12 transform fields** (verified)
- `cdtl_goldb_eval.json` - Gold-B: 99 mappings + **44 transform fields** (verified)
- `lif_fields.json` - 521 LIF target fields

Silver data in `data/silver/`:
- `pdp_silver.json` - Opus-generated mappings (unverified)
- `cdtl_silver.json` - Silver for CDTL schema

**Note:** Use `--reference goldb` for transform evaluation (verified ground truth).
Use `--reference silver` only for backward compatibility with unverified data.

## Extending

### Add a new embedding method

1. Add config to `EMBEDDING_MODELS` in `config.py`
2. Create mapper class in `embeddings.py` extending `EmbeddingMapper`
3. Update `create_embedding_mapper()` factory function

### Add a new LLM

1. Add model shortcut to `MODELS` in `lib/ai.py`
2. Add pricing to `PRICING` in `lib/ai.py`
3. Add config to `LLM_MODELS` in `config.py`

### Modify the prompt

1. Update `USER_PROMPT_TEMPLATE` in `config.py`
2. Increment `PROMPT_VERSION`
3. Re-run experiments (old runs preserved with their prompt version)

### Add a new reference dataset

1. Create reference file in `data/reference/` or `data/silver/`
2. Add loader function in `data_loader.py`
3. Update `evaluate.py` to support the new reference
