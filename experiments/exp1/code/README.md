# Experiment 1: Schema Mapping Baseline

Code for comparing embedding/NLP methods against LLMs for PDP→LIF schema mapping.

## Quick Start

```bash
# Run a single embedding model
uv run python -m experiments.exp1.code.run_experiment --embedding E-03

# Run a single LLM
uv run python -m experiments.exp1.code.run_experiment --llm L-01

# Run all Tier 1 (embeddings) - PDP only (default)
uv run python -m experiments.exp1.code.run_experiment --tier 1

# Run all Tier 1 on BOTH schemas (PDP and CDTL)
uv run python -m experiments.exp1.code.run_experiment --tier 1 --all-schemas

# Run all Tier 2 (small LLMs)
uv run python -m experiments.exp1.code.run_experiment --tier 2

# Run all Tier 3 (large LLMs)
uv run python -m experiments.exp1.code.run_experiment --tier 3

# Run a specific model on both schemas
uv run python -m experiments.exp1.code.run_experiment --embedding E-03 --all-schemas

# Compare completed runs
uv run python -m experiments.exp1.code.run_experiment --compare

# Show total costs
uv run python -m experiments.exp1.code.run_experiment --costs

# List recent runs
uv run python -m experiments.exp1.code.run_experiment --list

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
├── data_loader.py       # Load schemas and gold evaluation data
├── embeddings.py        # Tier 1: Fuzzy matching, static embeddings, sentence transformers
├── llm_mapper.py        # Tier 2-3: LLM API calls via lib/ai.py
├── evaluator.py         # Metrics: precision, recall, F0.5, Wilson CIs
├── tracker.py           # SQLite + JSON experiment tracking
├── run_experiment.py    # CLI orchestrator
├── README.md            # This file
└── docs/                # Detailed approach documentation
    ├── E-01_fuzzy_matching.md
    ├── E-02_static_embeddings.md
    └── E-03_E-04_sentence_transformers.md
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

| ID | Model | Provider |
|----|-------|----------|
| L-01 | Claude Haiku 4.5 | Anthropic |
| L-02 | Gemini Flash 3 | Google |
| L-03 | GPT OSS 120b | OpenAI (Open) via Groq |
| L-04 | GPT-5-mini | OpenAI |
| L-05 | Llama 4 Scout | Meta via Groq |

### Tier 3: Large LLMs

| ID | Model | Provider |
|----|-------|----------|
| L-06 | Claude Sonnet 4.5 | Anthropic |
| L-07 | Claude Opus 4.5 | Anthropic |
| L-08 | Gemini Pro 3 | Google |
| L-09 | GPT-5.2 | OpenAI |

## Output Structure

All outputs are stored in `experiments/exp1/outputs/`:

```
outputs/
├── experiment.db          # SQLite database (queryable metadata)
├── runs/                  # JSON files (detailed predictions)
│   ├── E-01_pdp_20260117-143022.json
│   ├── L-07_pdp_20260117-150145.json
│   └── ...
└── runs_summary.csv       # Auto-exported comparison table
```

### SQLite Database Schema

**runs** - Run metadata
```sql
run_id, model_id, model_name, tier, source_schema,
timestamp, git_commit, prompt_version, field_count, status, json_file
```

**metrics** - Evaluation results
```sql
run_id, threshold, precision, precision_lower, precision_upper,
recall, recall_lower, recall_upper, f05, f1, hallucination_rate,
tp, fp, fn, tn, hallucinations
```

**costs** - Token usage and costs
```sql
run_id, total_usd, cost_per_correct,
total_input_tokens, total_output_tokens, total_cached_tokens
```

**predictions** - Per-field results
```sql
run_id, source_field, predicted_target, mapping_type, confidence,
similarity_score, input_tokens, output_tokens, cached_tokens, cost_usd,
is_correct, is_hallucination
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
  "cost_usd": 0.0023,
  "is_correct": true,
  "is_hallucination": false
}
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
```

### Via SQLite

```bash
# Best models by F0.5
sqlite3 experiments/exp1/outputs/experiment.db \
  "SELECT model_name, f05, precision, recall, total_usd
   FROM runs r
   JOIN metrics m ON r.run_id = m.run_id
   JOIN costs c ON r.run_id = c.run_id
   WHERE status = 'completed'
   ORDER BY f05 DESC"

# Total spend
sqlite3 experiments/exp1/outputs/experiment.db \
  "SELECT SUM(total_usd) as total_cost,
          SUM(total_input_tokens) as input_tokens,
          SUM(total_output_tokens) as output_tokens
   FROM costs"

# Per-field analysis
sqlite3 experiments/exp1/outputs/experiment.db \
  "SELECT source_field, COUNT(*) as attempts,
          SUM(is_correct) as correct
   FROM predictions
   GROUP BY source_field
   ORDER BY correct DESC"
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
preds = tracker.get_run_predictions("L-07_pdp_20260117-150145")

# Total costs
costs = tracker.get_total_costs()
print(f"Total: ${costs['total_cost']:.2f}")
```

## Metrics

### Primary (Tier 1 Evaluation)

| Metric | Description |
|--------|-------------|
| **Precision** | TP / (TP + FP) - When we predict a match, how often is it correct? |
| **Recall** | TP / (TP + FN) - Of all gold mappings, how many did we find? |
| **F0.5** | Precision-weighted F-score (primary metric) |
| **Hallucination Rate** | Predictions with non-existent target fields |

### Confidence Intervals

All metrics include 95% Wilson score confidence intervals:
```
Precision: 0.82 [0.64, 0.93]
```

### Cost Metrics

| Metric | Description |
|--------|-------------|
| **Total USD** | Sum of all API calls |
| **Cost per Correct** | Total USD / TP count |
| **Input Tokens** | Total input tokens (includes cached) |
| **Output Tokens** | Total output tokens |
| **Cached Tokens** | Tokens served from cache (Anthropic) |

## Configuration

### Thresholds (Tier 1)

Embedding methods are evaluated at multiple similarity thresholds:
```python
# Standard thresholds for most models
THRESHOLDS = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]

# BGE-specific thresholds (scores compressed into [0.6, 1.0] range)
BGE_THRESHOLDS = [0.70, 0.75, 0.78, 0.80, 0.82, 0.85]
```

The best threshold (by F0.5) is reported for each model. Optimal thresholds differ by method:

| Method | Optimal Range | Why |
|--------|---------------|-----|
| **Fuzzy (E-01)** | 0.90-0.95 | Character overlap requires near-exact matches |
| **Standard Embeddings (E-02, E-03)** | 0.6-0.8 | Semantic similarity with full score distribution |
| **BGE (E-04)** | 0.78-0.85 | Scores compressed into [0.6, 1.0] due to contrastive training |

**BGE Note:** BGE models use contrastive learning with temperature 0.01, which compresses similarity scores. A score of 0.7 from BGE is NOT equivalent to 0.7 from MiniLM—BGE's scores are artificially high.

### LLM Settings

```python
TEMPERATURE = 0.0      # Deterministic outputs
MAX_TOKENS = 500       # Response limit
PROMPT_VERSION = "v1.0"
```

### Prompt Template

See `config.py` for the full prompt. Key features:
- Explicit LIF field list to prevent hallucination
- Structured JSON output
- Mapping type classification (CLEAN_MATCH, SPLIT, MERGE, NO_MATCH)
- Transform flag for data conversion requirements

## Data Dependencies

Requires reference data in `data/reference/`:
- `pdp_gold_eval.json` - 29 positive mappings + 479 invalid targets
- `cdtl_gold_eval.json` - 64 positive mappings + 323 invalid targets
- `lif_fields.json` - 521 LIF target fields

Generate with:
```bash
uv run python data/scripts/build_reference.py
```

## Cost Tracking

Costs are calculated locally using pricing from `lib/ai.py`:

| Model | Input/1M | Output/1M | Cached/1M |
|-------|----------|-----------|-----------|
| Claude Opus 4.5 | $5.00 | $25.00 | $0.50 |
| Claude Sonnet 4.5 | $3.00 | $15.00 | $0.30 |
| Claude Haiku 4.5 | $1.00 | $5.00 | $0.10 |
| Gemini Pro 3 | $2.00 | $12.00 | $0.20 |
| Gemini Flash 3 | $0.50 | $3.00 | $0.05 |
| GPT-5.2 | $1.75 | $14.00 | $0.175 |
| GPT-5-mini | $0.25 | $2.00 | $0.025 |
| GPT OSS 120b | $0.15 | $0.60 | $0.075 |
| Llama 4 Scout | $0.11 | $0.34 | $0.055 |

No external tracking service required - all costs derived from actual token counts returned by APIs.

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
