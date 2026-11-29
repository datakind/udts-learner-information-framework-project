# Experiment 1: Schema Mapping Baseline (v2 Model Suite)

*v2 protocol, November 2026. The experiment design, data, prompts, metrics and evaluation code are those of v1 (January 2026). This document differs from the v1 protocol only in the model lists, model configuration, threshold grid, provider route, data storage paths and pricing. Section "v2 Protocol Changes" lists every difference.*

## Objective

Compare embedding/NLP methods against LLMs for mapping PDP fields to LIF schema. Determine minimum viable model complexity for reliable schema mapping.

## Data Files

**Raw CSV** (in `/data/schemas/` and `/data/gold/`):
- `pdp_schema_20260108.csv` - Source schema (141 fields)
- `reduced_lif_schema_20260108.csv` - Target schema (521 fields)
- `pdp_to_lif_mapping_20260109_w_manual_check.csv` - Ground truth

**Reference JSON** (in `/data/reference/`, run `python data/scripts/build_reference.py`):
```
/data/reference/
├── pdp_gold_eval.json   # 29 positive + 479 invalid targets
├── cdtl_gold_eval.json  # 64 positive + 323 invalid targets
└── lif_fields.json      # 521 LIF fields with has_source flag
```

**Evaluation data:**

| Schema | Positive Mappings | Invalid Targets | Total Eval Points |
|--------|-------------------|-----------------|-------------------|
| PDP    | 29 (28 CLEAN, 1 SPLIT) | 492 | 521 |
| CDTL   | 66 (64 CLEAN, 2 SPLIT) | 454 | 520 |

- **Positive mappings:** Verified source→target pairs (TP if matched)
- **Invalid targets:** LIF fields with NO source (FP if predicted)

**LIF combined status (`lif_fields.json`):**
- `has_source=true`: 92 fields
- `has_source=false`: 422 fields
- `has_source=null`: 7 fields

**Path format:** `Schema.Path.Field` (e.g., `Person.Name.firstName`).

## Mapping Types

| Type | Definition |
|------|------------|
| CLEAN_MATCH | Direct 1:1 correspondence |
| SPLIT | One source → multiple targets |
| MERGE | Multiple sources → one target |
| NO_MATCH | No corresponding target |

## Model Tiers to Test

### Tier 1: Embedding/NLP (Free, Local)

| ID | Method | Library | Notes |
|----|--------|---------|-------|
| E-01 | Fuzzy Matching | RapidFuzz | Multi-algorithm ensemble (6 algorithms incl. Jaro-Winkler, best score wins) with component-weighted scoring. Unchanged from v1. |
| E-02 | blink-8M | model2vec (`minishlab/blink-8M`) | Static embedding, 7.7M parameters, 256-dim. Released November 2026; its model card states it supersedes potion-base-8M. |
| E-03 | UltraBERT-Embed-150M | sentence-transformers (`dmis-lab/UltraBERT-Embed-150M`) | 151M parameters, 768-dim. MTEB(eng, v2) 67.24 per its model card. |
| E-04 | EmbeddingGemma 2 | sentence-transformers (`google/embeddinggemma-2`) | 740M parameters in total (270M text backbone), 768-dim. Only text is encoded. |
| E-05 | Qwen3-Embedding-0.6B | sentence-transformers (`Qwen/Qwen3-Embedding-0.6B`) | 0.6B parameters, 1024-dim. |
| E-06 | Qwen3-Embedding-8B | Vercel AI Gateway (`alibaba/qwen3-embedding-8b`, nebius host, zero data retention) | 7.6B parameters, 4096-dim. Served remotely; all other Tier 1 methods run locally. |

All Tier 1 models are used as released (zero-shot); no model is trained or fine-tuned. E-02 to E-06 are open-weights models under the MIT or Apache 2.0 licence.

**Protocol (Embeddings E-02 to E-04):**
1. **Field representation:** Simplify LIF paths to reduce noise:
   - Source: normalize field name (expand abbreviations, split underscores) + description
   - Target: schema + leaf field name + description (e.g., `Person.Identifier.identifier` → `Person identifier`)
   - Rationale: Deep paths like `CompetencyFramework.Competency.ProficiencyDefinition.identifier` add token noise without semantic value
2. Generate embeddings for source and target representations. Models with documented prompts (E-03 to E-06) encode source fields with their "query" prompt and LIF fields with their "document" prompt, as defined in each model's `config_sentence_transformers.json`. v1 applied the same asymmetric encoding to bge-large-en-v1.5. Embeddings are L2-normalized.
3. Compute cosine similarity matrix
4. For each source, rank targets by similarity
5. Apply threshold T ∈ {0.30, 0.35, ..., 0.95} (14 values in 0.05 steps, one grid for all methods)
6. If top score > T: propose match; else: NO_MATCH

**Protocol (Fuzzy Matching E-01):**
1. Normalize text: split camelCase, expand abbreviations (e.g., `id` → `identifier`)
2. Score each source-target pair using 6 RapidFuzz algorithms (ratio, partial_ratio, token_sort_ratio, token_set_ratio, WRatio, Jaro-Winkler), take maximum
3. Compute weighted combination: 70% field name match + 15% description + 10% schema context + 5% full text
4. Apply threshold (typically 0.90-0.95 for fuzzy vs 0.7-0.8 for embeddings—fuzzy scores reflect character overlap, not semantic similarity)

### Tier 2: Small LLMs (ordered by size)

| ID | Model | Provider | Notes |
|----|-------|----------|-------|
| L-01 | Qwen 3.8 27B | Alibaba (open weights) | Dense, 27.8B parameters. Gateway id `alibaba/qwen3.8-27b`, host alibaba. |
| L-02 | GLM-5.3-Flash | Z.ai (open weights) | Mixture-of-experts, 320B total, 18B active parameters. Gateway id `zai/glm-5.3-flash`, host fireworks. |
| L-03 | Claude Haiku 5.5 | Anthropic | Parameter count not disclosed. Gateway id `anthropic/claude-haiku-5.5`, host anthropic. |
| L-04 | GPT-6 Luna | OpenAI | Parameter count not disclosed. Gateway id `openai/gpt-6-luna`, host openai. |
| L-05 | Gemini 3.8 Flash | Google | Parameter count not disclosed. Gateway id `google/gemini-3.8-flash`, host vertex. |

### Tier 3: Large LLMs

| ID | Model | Provider | Notes |
|----|-------|----------|-------|
| L-06 | Claude Sonnet 5.5 | Anthropic | Parameter count not disclosed. Gateway id `anthropic/claude-sonnet-5.5`, host anthropic. |
| L-07 | Gemini 3.1 Pro | Google | Parameter count not disclosed. Gateway id `google/gemini-3.1-pro-preview`, host vertex. |
| L-08 | GPT-6.2 Sol | OpenAI | Parameter count not disclosed. Gateway id `openai/gpt-6.2-sol`, host openai. |

**LLM Protocol:**
- Provider route: Vercel AI Gateway (OpenAI-compatible Chat Completions). Every request sets `zeroDataRetention: true` and pins one serving host (`only: [host]`), so prompts are not retained by the provider and every run of a model uses the same host.
- Temperature: 0.0. Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol reject the parameter; it is omitted for those models, as it was for GPT-5 models in v1.
- Max tokens: 2,000 (standard mode), 16,000 (batch mode) for every model.
- Reasoning effort: "low" for all eight models.
- Output: Structured JSON (`response_format: json_object`).
- Cost: the per-request cost reported by the Gateway.

**Note on Reasoning Models:** All eight v2 models accept a reasoning-effort setting. We set it to "low" for every model to minimize token consumption and variability while still producing reliable output.

## Prompt Template (v1.0)

```
You are a data schema mapping expert. Map the source field to the target schema.

SOURCE SCHEMA: Postsecondary Data Partnership (PDP)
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

## Metrics

### Primary (Tier 1 Evaluation)

| Metric | Formula | Priority |
|--------|---------|----------|
| **Precision** | TP / (TP + FP) | High - false positives are dangerous |
| **Recall** | TP / (TP + FN) | Medium |
| **F0.5** | 1.25 × P × R / (0.25P + R) | Primary summary metric |
| **Hallucination Rate** | Invalid targets / Total predictions | High |
| **No-Match Precision** | Correct no-match / All no-match predictions | Medium |

### Class-Imbalance Metrics

These metrics account for the imbalanced dataset (29 positives vs 112 negatives):

| Metric | Formula | What It Measures |
|--------|---------|------------------|
| **Accuracy** | (TP + TN) / Total | Overall correctness including "no match" |
| **Specificity** | TN / (TN + FP) | How well model rejects non-matches |
| **Balanced Accuracy** | (Recall + Specificity) / 2 | Average of finding matches AND rejecting non-matches |
| **MCC** | (TP×TN - FP×FN) / √(...) | Correlation coefficient, -1 to +1 (0 = random) |

**Why these matter:** A model that always says "no match" achieves 79.4% accuracy but 0% recall and 0 MCC. High accuracy alone doesn't indicate useful performance. MCC and Balanced Accuracy penalize this degenerate strategy.

**Interpreting MCC:**
- MCC = +1: Perfect prediction
- MCC = 0: No better than random
- MCC = -1: Perfect inverse (always wrong)

For this task, MCC > 0.3 indicates the model is learning meaningful patterns beyond just being conservative.

### Confusion Matrix Definitions

| Outcome | Definition |
|---------|------------|
| TP | Correct target proposed |
| FP | Wrong target OR target when gold says NO_MATCH |
| FN | NO_MATCH when gold has target OR no prediction made |
| TN | Correct NO_MATCH identification (source has no valid target, model says NO_MATCH) |
| Hallucination | Target field doesn't exist in schema (subset of FP) |

### Cost Metrics

- **Cost per Correct Mapping:** Total API cost / TP count
- **ACR (Accuracy-Cost Ratio):** F0.5 / normalized cost (Opus = 1.0)

## Output Schema

Each run produces:

```json
{
  "run_id": "E-01-2026-01-15-001",
  "method": "all-MiniLM-L6-v2",
  "threshold": 0.7,
  "timestamp": "2026-01-15T10:00:00Z",
  "results": [
    {
      "source_field": "student_id",
      "predicted_target": "Person.identifier",
      "predicted_type": "CLEAN_MATCH",
      "confidence": 0.89,
      "gold_target": "Person.identifier",
      "gold_match": true,
      "is_hallucination": false
    }
  ],
  "metrics": {
    "precision": 0.85,
    "recall": 0.78,
    "f05": 0.83,
    "f1": 0.81,
    "hallucination_rate": 0.02,
    "no_match_precision": 0.70
  },
  "cost_usd": 0.0,
  "latency_ms": 1234
}
```

## Implementation Modules

```
code/
├── config.py           # Paths, model configs, thresholds
├── data_loader.py      # Load schemas and gold dataset
├── embeddings.py       # Tier 1: embedding methods
├── llm_mapper.py       # Tier 2-3: LLM API calls
├── evaluator.py        # Compute metrics against gold
├── tracker.py          # SQLite experiment tracking
├── run_experiment.py   # Main orchestrator
└── utils.py            # JSON validation, logging
```

## Data Storage

**SQLite Database:** `outputs/v2/experiment.db` (v1: `outputs/experiment.db`, frozen)
- `runs`: Run metadata (model, schema, timestamp, status)
- `metrics`: Evaluation metrics (precision, recall, F0.5, MCC, etc.)
- `costs`: LLM costs (tokens, USD)
- `predictions`: Individual field predictions

**JSON Files:** `outputs/v2/runs/*.json`
- Detailed predictions with raw LLM responses
- Full evaluation results

Use `ExperimentTracker` for all database operations (create, query, delete runs).

## Run Order

1. **Phase 1:** Run all Tier 1 methods (E-01 to E-06) across all thresholds
2. **Phase 2:** Run Tier 2 LLMs (L-01 to L-05)
3. **Phase 3:** Run Tier 3 LLMs (L-06 to L-08)
4. **Phase 4:** Generate silver dataset with Opus (type classifications)
5. **Analysis:** Compare results, generate visualizations

**Total Evaluations:**
- Embedding: 6 methods × 14 thresholds × 141 fields = 11,844 evaluations
- LLM: 8 models × 141 fields = 1,128 evaluations
- Silver generation: 141 fields

## Success Criteria

| Hypothesis | Test |
|------------|------|
| H1: Embeddings sufficient for clean matches | Tier 1 MCC > 0.5 (indicates reliable classification beyond chance) |
| H2: Diminishing returns at scale | Δ(F0.5) T1→T2 > Δ(F0.5) T2→T3 |
| H3: Transform detection needs reasoning | Tier 3 >> Tier 1/2 on transform accuracy (see `/synthetic/h3_transforms/`) |
| H4: Type classification scales with model | Type accuracy increases T1 → T2 → T3 (479 invalid targets for FP detection) |

### Statistical Considerations

**Sample Size Limitation:** The gold dataset contains only 29 PDP mappings (28 CLEAN_MATCH, 1 SPLIT) and 66 CDTL mappings. This limits statistical power.

**Why MCC for H1:** Precision alone is misleading with imbalanced data—a model can achieve 100% precision by being extremely conservative (few predictions). MCC captures overall classification quality:
- MCC > 0.3: Model learning patterns beyond chance
- MCC > 0.5: Practically useful classification performance
- MCC = 1.0: Perfect classification

**Reporting Requirements:**
- Point estimates with 95% CI where applicable
- Bootstrap resampling (n=1000) for composite metrics (F0.5, ACR)
- Explicit acknowledgment when differences are not statistically significant

## Transform Ground Truth (Gold-B)

Transform evaluation uses Gold-B, which includes verified transform flags and descriptions.

**Gold-B = Silver (Opus-generated) + human expert verification/corrections**

| Schema | Transform Fields | Categories |
|--------|-----------------|------------|
| PDP | 12 | Date conversion, country codes, enum mappings, race parsing |
| CDTL | 44 | Enum mappings, object parsing, narrative extraction |

**Reference files:** `data/reference/{pdp,cdtl}_goldb_eval.json`

**Generation script:** `data/scripts/build_goldb_reference.py`

Transform data comes from verified CSV files with human expert corrections:
- `data/silver/pdp_silver_batch_verified_by_gold_tara_additions_*.csv`
- `data/silver/cdtl_silver_batch_verified_by_gold_tara_additions_*.csv`

## LLM Pricing (per million tokens, pinned host list price, November 2026)

Run costs in the results use the cost the Gateway reports for each request; this table is for reference.

| Model | Input | Output | Host |
|-------|-------|--------|------|
| Gemini 3.1 Pro | $2.00 | $12.00 | vertex |
| Claude Sonnet 5.5 | $2.00 | $10.00 | anthropic |
| GPT-6.2 Sol | $2.00 | $10.00 | openai |
| Gemini 3.8 Flash | $0.75 | $3.75 | vertex |
| Qwen 3.8 27B | $0.50 | $3.00 | alibaba |
| GLM-5.3-Flash | $0.15 | $0.50 | fireworks |
| Claude Haiku 5.5 | $0.10 | $0.50 | anthropic |
| GPT-6 Luna | $0.10 | $0.50 | openai |
| Qwen3-Embedding-8B | $0.01 | n/a | nebius |

## v2 Protocol Changes

| Item | v1 (January 2026) | v2 (November 2026) |
|------|-------------------|--------------------|
| LLMs | 8 models, see v1 protocol | 8 models in the same slots, listed above |
| Tier 1 methods | 4 (E-01 to E-04) | 6 (E-01 to E-06) |
| Provider route | Direct provider APIs; GPT OSS and Maverick on Groq | Vercel AI Gateway, zero data retention, one pinned host per model |
| Reasoning effort | "low" for GPT-5 and GPT OSS models | "low" for all models |
| Temperature | 0.0, omitted for GPT-5 models | 0.0, omitted for Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol |
| Batch max tokens | 16,000; 8,000 for Groq models | 16,000 for all models |
| Tier 1 threshold grid | 0.5 to 0.95; 0.70 to 0.85 for BGE | 0.30 to 0.95 in 0.05 steps for all methods |
| Primary reference | Gold-B | Gold-B (all tables, including Tier 1) |
| Prompts | v1.0, v1.0-batch, v1.0 (T2S) | unchanged |
| Data and reference files | as of January 30, 2026 | unchanged |

## Reproducing the v2 Results

All commands run from the repository root. Install dependencies with `uv sync` and set `AI_GATEWAY_API_KEY` in `.env` (a Vercel team with zero-data-retention eligibility is required). The v1 results are frozen at git tag `v1.0`; the v1 experiment code refuses to write new runs unless `ED_SCHEMA_ALLOW_V1_WRITES=1` is set.

**1. Run every experiment in parallel** (Experiment 1 batch, standard, multi-run pilot, target-to-source and Tier 1; Experiment 2). Logs go to `experiments/exp1/outputs/v2/logs/`.

```bash
scripts/run_v2_suite.sh --skip-existing
```

**2. Single runs** (examples):

```bash
uv run python -m experiments.exp1.code.run_experiment --suite v2 --llm L-03 --batch --schema pdp
uv run python -m experiments.exp1.code.run_experiment --suite v2 --llm L-01 --schema cdtl
uv run python -m experiments.exp1.code.run_experiment --suite v2 --llm L-02 --target-to-source --schema pdp
uv run python -m experiments.exp1.code.run_experiment --suite v2 --tier 1 --schema pdp
uv run python -m experiments.exp2.code.run_experiment --suite v2 --model L-05 --schema all
```

**3. Score every run against Gold-B and Silver** (Gold is scored when a run completes; Tier 1 runs are re-scored from their stored candidates):

```bash
uv run python -m experiments.exp1.code.run_experiment --suite v2 --evaluate --reference goldb
uv run python -m experiments.exp1.code.run_experiment --suite v2 --evaluate --reference silver
```

**4. Build tables, charts, the HTML report and the DOCX report:**

```bash
uv run python experiments/report_v2/tables.py --suite v2
uv run python experiments/report_v2/generate_charts.py
uv run python -m experiments.exp2.code.visualize --suite v2
uv run python -m experiments.exp1.code.visualize --suite v2 --reference goldb
uv run python experiments/report_v2/build.py
```

**Outputs:** `experiments/exp1/outputs/v2/experiment.db` and `runs/*.json` (Experiment 1), `experiments/exp2/outputs/v2/experiment.db` (Experiment 2), `experiments/exp1/outputs/v2/report.html`, `experiments/report_v2/FINAL_REPORT.docx` and `APPENDICES.docx`.

Model outputs at temperature 0 are close to deterministic but not identical across runs (Section 3.6 of the report). Provider-side model updates may change results over time; each run records the gateway model identifier and serving host.

## Dependencies

```
# Core
pandas
numpy

# Embeddings
sentence-transformers>=6.0
transformers>=5.20
rapidfuzz
model2vec  # for blink-8M

# LLM API (Vercel AI Gateway, OpenAI-compatible)
openai

# Evaluation
scikit-learn
```
