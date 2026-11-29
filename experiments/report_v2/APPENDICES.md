# Appendix A: Experimental Protocol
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


---

# Appendix B: Tier 1 Analysis
**Summary:** No Tier 1 method reached practical reliability on either schema. The smallest embedding model, blink-8M (8M parameters), produced the best PDP result (F0.5 0.45, MCC 0.37). The two Qwen3 models reached 80% and 100% precision on PDP, but only by proposing 5 and 3 mappings respectively. Fuzzy matching was the only method that mapped `student_id` correctly.

All metrics in this appendix are computed against the Gold-B reference.

---

## What We Tested

Six approaches for automatically matching fields between education data schemas, all run zero-shot without training:

| ID | Method | How It Works |
|----|--------|--------------|
| E-01 | **Fuzzy Matching** (RapidFuzz) | Compares character sequences of field names and descriptions |
| E-02 | **Static Embedding** (minishlab/blink-8M) | Looks up precomputed token vectors and averages them (8M parameters) |
| E-03 | **UltraBERT-Embed-150M** (dmis-lab) | Transformer encoder embedding model (151M parameters) |
| E-04 | **EmbeddingGemma 2** (google/embeddinggemma-2) | Transformer embedding model (740M parameters in total, 270M text backbone) |
| E-05 | **Qwen3-Embedding-0.6B** (Qwen) | Decoder-based embedding model (0.6B parameters) |
| E-06 | **Qwen3-Embedding-8B** (Qwen) | Decoder-based embedding model (8B parameters), served through Vercel AI Gateway with zero data retention |

E-01 to E-05 ran locally. Each embedding model used its documented query and document prompts. Each method was evaluated at every threshold from 0.30 to 0.95 in steps of 0.05; the tables report the threshold with the highest F0.5 for each method.

**Test datasets (Gold-B):**
- **PDP**: 38 verified mappings among 141 source fields (27% of fields have a match)
- **CDTL**: 99 verified mappings among 139 source fields (71% of fields have a match)
- **Candidate targets**: 521 LIF fields for both schemas

---

## Results Summary

**Best performance at optimal threshold for each model (PDP, Gold-B):**

| Model | Schema | Threshold | Precision | Recall | F0.5 | MCC | TP | FP | FN |
|-------|--------|-----------|-----------|--------|------|-----|----|----|-----|
| blink-8M (E-02) | **pdp** | 0.55 | 44.2% | **50.0%** | **0.452** | **0.371** | 19 | 24 | 11 |
| UltraBERT-Embed-150M (E-03) | pdp | 0.50 | 52.9% | 23.7% | 0.425 | 0.241 | 9 | 8 | 26 |
| Qwen3-Embedding-0.6B (E-05) | pdp | 0.70 | 80.0% | 10.5% | 0.345 | 0.234 | 4 | 1 | 33 |
| Qwen3-Embedding-8B (E-06) | pdp | 0.70 | **100.0%** | 7.9% | 0.300 | 0.243 | 3 | 0 | 35 |
| Fuzzy Matching (E-01) | pdp | 0.95 | 41.7% | 13.2% | 0.291 | 0.132 | 5 | 7 | 28 |
| EmbeddingGemma 2 (E-04) | pdp | 0.80 | 30.4% | 18.4% | 0.269 | 0.099 | 7 | 16 | 23 |

**Best performance at optimal threshold for each model (CDTL, Gold-B):**

| Model | Schema | Threshold | Precision | Recall | F0.5 | MCC | TP | FP | FN |
|-------|--------|-----------|-----------|--------|------|-----|----|----|-----|
| UltraBERT-Embed-150M (E-03) | **cdtl** | 0.70 | 77.8% | 28.3% | **0.576** | 0.120 | 28 | 8 | 67 |
| EmbeddingGemma 2 (E-04) | cdtl | 0.90 | **84.2%** | 16.2% | 0.457 | **0.130** | 16 | 3 | 80 |
| Qwen3-Embedding-8B (E-06) | cdtl | 0.70 | 49.3% | **33.3%** | 0.450 | -0.091 | 33 | 34 | 42 |
| Qwen3-Embedding-0.6B (E-05) | cdtl | 0.75 | 64.3% | 18.2% | 0.427 | -0.012 | 18 | 10 | 73 |
| Fuzzy Matching (E-01) | cdtl | 0.95 | 47.5% | 29.3% | 0.423 | -0.192 | 29 | 32 | 52 |
| blink-8M (E-02) | cdtl | 0.75 | 46.8% | 29.3% | 0.418 | -0.129 | 29 | 33 | 46 |

Recall is computed over all Gold-B mappings (38 for PDP, 99 for CDTL). FN counts mappable fields for which the method proposed no target. A proposal of a wrong target for a mappable field counts as FP, so TP + FN is less than the number of Gold-B mappings.

**What these numbers mean (E-02 on PDP):**
- **Precision (44.2%)**: When E-02 proposed a mapping, it was correct in 19 of 43 proposals
- **Recall (50.0%)**: E-02 found 19 of 38 correct mappings, the highest recall of any method at its optimal threshold
- **MCC (0.37)**: Better than random (0) and short of the 0.5 threshold for practical usefulness
- **FP=24**: 16 proposals were for fields with no Gold-B match; 8 proposed a wrong target for a mappable field

---

## Examples from Actual Predictions

Each prediction below is the top-ranked candidate of the stated method. The result is determined at that method's optimal PDP threshold.

### Case 1: `student_id` → Should map to `Person.Identifier.identifier`

| Model | Top Candidate | Score | Result |
|-------|---------------|-------|--------|
| Fuzzy Matching (E-01) | `Person.Identifier.identifier` | 0.955 | Correct |
| blink-8M (E-02) | `Program.offeredByRefOrganization.identifier` | 0.627 | Wrong |
| UltraBERT-Embed-150M (E-03) | `Course.identifier` *(below threshold)* | 0.483 | Missed |
| EmbeddingGemma 2 (E-04) | `Course.Identifier.identifierType` *(below threshold)* | 0.770 | Missed |
| Qwen3-Embedding-0.6B (E-05) | `Course.Identifier.identifierType` *(below threshold)* | 0.568 | Missed |
| Qwen3-Embedding-8B (E-06) | `Course.Identifier.identifierType` *(below threshold)* | 0.602 | Missed |

**Insight:** Fuzzy matching succeeded because "student_id" and "Person.Identifier.identifier" share character patterns. Its margin was 0.005 over the second candidate, `Course.Identifier.identifier` (0.950). E-04, E-05 and E-06 all ranked a Course identifier field first and did not associate "student" with Person. E-02 gave the same score (0.627) to three different identifier fields.

### Case 2: `delivery_method` → Should map to `Course.instructionalDelivery`

| Model | Top Candidate | Score | Result |
|-------|---------------|-------|--------|
| Fuzzy Matching (E-01) | `Course.assessmentReportingMethod` *(below threshold)* | 0.803 | Missed |
| blink-8M (E-02) | `Course.instructionalDelivery` | 0.565 | Correct |
| UltraBERT-Embed-150M (E-03) | `Course.instructionalDelivery` | 0.511 | Correct |
| EmbeddingGemma 2 (E-04) | `Course.instructionalDelivery` *(below threshold)* | 0.791 | Missed |
| Qwen3-Embedding-0.6B (E-05) | `Course.instructionalDelivery` *(below threshold)* | 0.674 | Missed |
| Qwen3-Embedding-8B (E-06) | `Course.instructionalDelivery` *(below threshold)* | 0.674 | Missed |

**Insight:** All five embedding models ranked the correct target first. E-04, E-05 and E-06 scored it below their optimal thresholds (0.80, 0.70 and 0.70), so the correct ranking produced no proposal. Fuzzy matching ranked a lexically similar but wrong target first because the correct target shares few characters with the source name.

### Case 3: High-confidence false positives

The methods proposed these targets for PDP fields that have no Gold-B match:

| Field | Model Predicted | Score | Gold Truth |
|-------|-----------------|-------|------------|
| `section_id` | `Person.Identifier.identifier` (E-01) | 0.958 | **NO MATCH** |
| `number_of_credits_earned` | `Course.courseCreditValue` (E-04) | 0.816 | **NO MATCH** |
| `academic_year` | `Course.courseEndDate` (E-04) | 0.815 | **NO MATCH** |
| `time_to_credential` | `Credential.Requirements.minimumDuration` (E-04) | 0.801 | **NO MATCH** |
| `semester_session_gpa` | `Course.courseGPAApplicability` (E-02) | 0.706 | **NO MATCH** |

**Insight:** These fields have no LIF equivalent in Gold-B, but the methods found nearby targets and proposed them. Over-matching on no-match fields occurred for E-01 (2 fields), E-02 (16), E-03 (5) and E-04 (8). E-05 and E-06 proposed no target for any PDP no-match field at their optimal thresholds. They avoided over-matching by proposing 5 or fewer mappings in total.

---

## Fields All Models Got Right vs. Wrong

**Consistently successful on PDP** (all 6 methods correct):
- `course_begin_date` → `Course.courseBeginDate`
- `course_end_date` → `Course.courseEndDate`

**Correct for 4 of 6 methods on PDP:**
- `course_number` → `Course.courseNumber`
- `credential_engine_identifier` → `Course.ctid`

**Consistently successful on CDTL** (all 6 methods correct): 7 fields, including `AssessmentProfile.alternateName`, `AssessmentProfile.dateEffective`, `AssessmentProfile.description` and `Course.subjectWebpage`.

**Pattern:** Direct lexical matches where field names are nearly identical. The person name fields (`first_name`, `last_name`, `middle_name`, `suffix`) were mapped correctly only by E-02 in all four cases.

**Consistently failed on PDP:**
- 14 of 38 mappable fields were not found by any method
- 6 of these received only wrong proposals: `course_cip`, `course_type`, `institution_id`, `institution_id_type`, `current_state`, `student_email`
- 79 of 103 no-match fields were rejected by all 6 methods; `time_to_credential`, `number_of_credits_earned` and `grade_effective_date` each drew a false positive from 3 methods

**Pattern:** Methods over-match on plausible but incorrect targets, or score the correct target below threshold.

---

## Hypothesis H1 Verdict

**Question:** Can embedding methods reliably distinguish mappable from non-mappable fields?
**Success threshold:** MCC > 0.5

| Schema | Best MCC | Verdict |
|--------|----------|---------|
| CDTL | 0.13 (E-04) | **Fails** |
| PDP | 0.37 (E-02) | **Fails** |

Best MCC is reported at each method's F0.5-optimal threshold. Across the full threshold grid, the highest MCC was 0.37 on PDP (E-02, threshold 0.55) and 0.16 on CDTL (E-06, threshold 0.85).

**Interpretation:** Tier 1 methods fall short of practical usefulness on both schemas. On CDTL, four of six methods have negative MCC at their optimal thresholds. CDTL has 40 no-match fields among 139, and most CDTL false positives are wrong targets for mappable fields (for example, 24 of 34 for E-06). On PDP, the best MCC (0.37) shows that the methods capture some signal but do not separate correct from incorrect matches reliably.

---

## Takeaways

1. **No single method dominates.** Fuzzy matching succeeds on lexically similar names (`student_id`); embedding models succeed on conceptual matches (`delivery_method`).

2. **Model size does not predict Tier 1 performance.** The 8M-parameter blink-8M had the best PDP F0.5 (0.45) and MCC (0.37); the 8B-parameter Qwen3-Embedding-8B had the lowest PDP recall (7.9%).

3. **Over-matching is the main failure mode for E-01 to E-04.** E-02 made 24 false positives on PDP, 16 of them on fields with no Gold-B match.

4. **High precision came only with very low recall.** E-06 reached 100% precision on PDP with 3 of 38 mappings found; E-04 reached 84.2% precision on CDTL with 16 of 99 found.

5. **No common threshold works across methods.** Optimal thresholds ranged from 0.50 (E-03, PDP) to 0.95 (E-01, both schemas). At its optimal threshold, the best PDP method (E-02) was wrong in 24 of 43 proposals.

6. **These methods can narrow the search, not solve it.** They are best used to suggest top 5 to 10 candidates for human review, not to make final decisions.

---

## Observation: The Absolute Threshold Problem

The top-5 candidate lists show a limitation of the absolute threshold rule: if `top_score > T`, propose a match.

**The issue:** Embedding models always rank *something* highest. A score in isolation does not show whether there is a clear winner over the second candidate.

**Evidence from the data (E-02, PDP):**

| Field | Top Score | Margin (1st - 2nd) | Top-5 Pattern | Outcome |
|-------|-----------|-------------------|---------------|---------|
| `course_begin_date` | 0.576 | **0.052** | Correct target first, `Course.courseEndDate` second | Correct |
| `student_id` | 0.627 | **0.000** | Three identifier fields tied at 0.627 | Wrong |
| `time_to_credential` | 0.677 | 0.011 | `Credential.name` and `Credential.abbreviation` clustered | Wrong |
| `course_type` | 0.847 | 0.097 | `Course.resultType` clearly ahead of other type fields | Wrong |

The `student_id` case shows a tie: E-02 gave the same score to `Program.offeredByRefOrganization.identifier`, `Program.demonstratesRefCompetency.identifier` and `Program.identifier`. A margin rule would have flagged this case as uncertain. The `course_type` case shows the limit of a margin rule: the wrong target led by 0.097.

For every method with false positives, the median margin of its false positives was smaller than that of its true positives, on both schemas. For E-02 on PDP, the median margin was 0.107 for true positives and 0.059 for false positives. All 7 E-01 false positives on PDP had a margin below 0.01; 2 of its 5 true positives (including `student_id`) also had a margin below 0.01.

**Future consideration:** A margin-aware rule (`top_score > T AND margin > M`) could reduce false positives where the model finds a semantic neighborhood but no clear winner. It would also remove some correct proposals. The approach is documented in `MARGIN_THRESHOLD.md`.

---

## Implications for Tier 2/3 Experiments

- **LLMs can address the NO_MATCH problem.** In batch mode on PDP, all 8 LLMs returned NO_MATCH for `academic_year` and `semester_session_gpa`, and 6 of 8 did so for `time_to_credential` and `number_of_credits_earned`.
- **LLMs resolve `student_id` → `Person.Identifier.identifier`.** All 8 batch-mode LLMs mapped it correctly, which requires associating students with persons rather than matching on "identifier."
- **Over-matching remains a risk.** 3 of 8 batch-mode LLMs proposed a target for the no-match field `section_id`.

---

*Report generated from experiments E-01 through E-06, run November 29, 2026*
*Data source: SQLite database (`experiments/exp1/outputs/v2/experiment.db`) with 1,680 predictions across 12 runs; reference: Gold-B*
*Full technical details: see `DESIGN.md` and `code/docs/`*


---

# Appendix C: Tier 2/3 Analysis
**Summary:** In batch mode, Gemini 3.1 Pro (Tier 3) achieved the highest F0.5 on both schemas (PDP 0.895, CDTL 0.714), and Qwen 3.8 27B (Tier 2) reached 0.873 on PDP at 23% of the Gemini 3.1 Pro cost. Batch mode cost 14 to 59 times less than standard mode and produced equal or higher F0.5 in 12 of 16 model and schema pairs. CDTL is the harder schema (best F0.5 0.714); each CDTL batch run produced between 0 and 5 hallucinations, and no single model family is required for CDTL.

**Reference:** Gold-B (Enhanced with Human Expert Verification). PDP: 38 mappings (12 transforms), CDTL: 99 mappings (44 transforms).

---

## What We Tested

All LLMs were called through the Vercel AI Gateway with zero data retention and one pinned serving host per model. Temperature was 0 where the model accepts it; Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol reject the temperature parameter and ran at the provider default. Reasoning effort was "low" for all models. Costs below are for the PDP schema.

**Tier 2: Small LLMs** - Fast, low-cost, cloud-hosted models

| ID | Model | Provider (Host) | Active Params | Cost (Standard) | Cost (Batch) |
|----|-------|-----------------|---------------|-----------------|--------------|
| L-01 | Qwen 3.8 27B | Alibaba, open (alibaba) | 27.8B dense | $1.33 | $0.027 |
| L-02 | GLM-5.3-Flash | Z.ai, open (fireworks) | 18B active, 320B total MoE | $0.072 | $0.005 |
| L-03 | Claude Haiku 5.5 | Anthropic (anthropic) | Not disclosed | $0.39 | $0.009 |
| L-04 | GPT-6 Luna | OpenAI (openai) | Not disclosed | $0.22 | $0.004 |
| L-05 | Gemini 3.8 Flash | Google (vertex) | Not disclosed | $1.23 | $0.032 |

**Tier 3: Large LLMs** - Stronger reasoning, higher cost

| ID | Model | Provider (Host) | Cost (Standard) | Cost (Batch) |
|----|-------|-----------------|-----------------|--------------|
| L-06 | Claude Sonnet 5.5 | Anthropic (anthropic) | $7.55 | $0.128 |
| L-07 | Gemini 3.1 Pro | Google (vertex) | $3.91 | $0.114 |
| L-08 | GPT-6.2 Sol | OpenAI (openai) | $4.29 | $0.074 |

*Note: The gateway model identifier for L-07 is `google/gemini-3.1-pro-preview`.*

---

## Results Summary

### PDP Schema - Batch Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **Gemini 3.1 Pro** | 3 | **0.895** | **93.5%** | 76.3% | 0.828 | 29 | 2 | 0 | $0.114 |
| Qwen 3.8 27B | 2 | 0.873 | 90.6% | 76.3% | 0.825 | 29 | 3 | 0 | $0.027 |
| Claude Sonnet 5.5 | 3 | 0.853 | 87.9% | 76.3% | 0.824 | 29 | 4 | 0 | $0.128 |
| GLM-5.3-Flash | 2 | 0.833 | 85.3% | 76.3% | 0.806 | 29 | 5 | 0 | $0.005 |
| GPT-6.2 Sol | 3 | 0.794 | 81.8% | 71.1% | 0.763 | 27 | 6 | 0 | $0.074 |
| Claude Haiku 5.5 | 2 | 0.789 | 78.9% | **78.9%** | **0.835** | 30 | 8 | 0 | $0.009 |
| GPT-6 Luna | 2 | 0.769 | 77.8% | 73.7% | 0.752 | 28 | 8 | 0 | $0.004 |
| Gemini 3.8 Flash | 2 | 0.532 | 49.2% | **78.9%** | 0.595 | 30 | 31 | 0 | $0.032 |

### PDP Schema - Standard Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **GPT-6 Luna** | 2 | **0.844** | **89.7%** | 68.4% | 0.764 | 26 | 3 | 0 | $0.22 |
| Claude Sonnet 5.5 | 3 | 0.789 | 78.9% | **78.9%** | **0.816** | 30 | 8 | 0 | $7.55 |
| GPT-6.2 Sol | 3 | 0.787 | 80.0% | 73.7% | 0.751 | 28 | 7 | 0 | $4.29 |
| Claude Haiku 5.5 | 2 | 0.787 | 80.0% | 73.7% | 0.786 | 28 | 7 | 0 | $0.39 |
| Qwen 3.8 27B | 2 | 0.780 | 78.4% | 76.3% | 0.793 | 29 | 8 | 0 | $1.33 |
| GLM-5.3-Flash | 2 | 0.747 | 74.4% | 76.3% | 0.744 | 29 | 10 | 0 | $0.072 |
| Gemini 3.1 Pro | 3 | 0.737 | 73.7% | 73.7% | 0.739 | 28 | 10 | 0 | $3.91 |
| Gemini 3.8 Flash | 2 | 0.732 | 72.5% | 76.3% | 0.768 | 29 | 11 | 0 | $1.23 |

### CDTL Schema - Batch Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **Gemini 3.1 Pro** | 3 | **0.714** | **76.0%** | 57.6% | 0.285 | 57 | 18 | 0 | $0.111 |
| GPT-6 Luna | 2 | 0.673 | 67.7% | 65.7% | 0.328 | 65 | 31 | 1 | $0.004 |
| Claude Haiku 5.5 | 2 | 0.672 | 69.4% | 59.6% | 0.319 | 59 | 26 | 2 | $0.010 |
| Claude Sonnet 5.5 | 3 | 0.671 | 66.7% | 68.7% | **0.400** | 68 | 34 | 0 | $0.138 |
| Qwen 3.8 27B | 2 | 0.670 | 68.1% | 62.6% | 0.372 | 62 | 29 | 5 | $0.027 |
| GPT-6.2 Sol | 3 | 0.638 | 65.9% | 56.6% | 0.247 | 56 | 29 | 0 | $0.077 |
| GLM-5.3-Flash | 2 | 0.602 | 59.6% | 62.6% | 0.270 | 62 | 42 | 0 | $0.005 |
| Gemini 3.8 Flash | 2 | 0.601 | 57.7% | **71.7%** | 0.369 | 71 | 52 | 0 | $0.032 |

### CDTL Schema - Standard Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **GPT-6.2 Sol** | 3 | **0.675** | **68.9%** | 62.6% | 0.330 | 62 | 28 | 0 | $4.23 |
| Claude Haiku 5.5 | 2 | 0.668 | 67.4% | **64.6%** | **0.333** | 64 | 31 | 1 | $0.39 |
| Gemini 3.8 Flash | 2 | 0.664 | 67.8% | 61.6% | 0.261 | 61 | 29 | 0 | $1.16 |
| Claude Sonnet 5.5 | 3 | 0.652 | 65.3% | **64.6%** | 0.308 | 64 | 34 | 0 | $7.44 |
| Qwen 3.8 27B | 2 | 0.641 | 64.0% | **64.6%** | 0.323 | 64 | 36 | 1 | $1.34 |
| Gemini 3.1 Pro | 3 | 0.637 | 65.2% | 58.6% | 0.224 | 58 | 31 | 0 | $3.70 |
| GLM-5.3-Flash | 2 | 0.549 | 55.2% | 53.5% | 0.123 | 53 | 43 | 4 | $0.069 |
| GPT-6 Luna | 2 | 0.542 | 55.8% | 48.5% | 0.121 | 48 | 38 | 0 | $0.22 |

---

## Findings

### 1. Batch Mode Versus Standard Mode

Batch mapping (all fields in one API call) cost 14.1 to 58.8 times less than standard mode (92.9% to 98.3% savings) across the 16 model and schema pairs with both variants evaluated. Batch F0.5 was equal to or higher than standard F0.5 in 12 of these 16 pairs.

| Schema | Best Batch Model | Batch F0.5 | Best Standard Model | Std F0.5 | Cost Savings (Best Batch Model) |
|--------|------------------|------------|---------------------|----------|---------------------------------|
| **PDP** | Gemini 3.1 Pro | 0.895 | GPT-6 Luna | 0.844 | 97.1% ($3.91 to $0.114) |
| **CDTL** | Gemini 3.1 Pro | 0.714 | GPT-6.2 Sol | 0.675 | 97.0% ($3.70 to $0.111) |

**Observed effects of batch mode:**
- Gemini 3.1 Pro gained the most F0.5 on PDP in batch mode: +0.158 (0.737 to 0.895). It gained +0.077 on CDTL (0.637 to 0.714).
- GPT-6 Luna gained the most F0.5 on CDTL in batch mode: +0.131 (0.542 to 0.673). It lost 0.075 on PDP (0.844 to 0.769).
- Gemini 3.8 Flash lost F0.5 in batch mode on both schemas: PDP 0.732 to 0.532 and CDTL 0.664 to 0.601. Its PDP batch run produced 31 false positives against 11 in standard mode.
- GPT-6.2 Sol lost 0.037 on CDTL (0.675 to 0.638) and gained 0.007 on PDP.
- Claude Haiku 5.5 changed by less than 0.005 on both schemas.

### 2. Schema Difficulty

| Metric | PDP | CDTL |
|--------|-----|------|
| Best F0.5 | 0.895 | 0.714 |
| Best Precision | 93.5% | 76.0% |
| Positive Rate (Gold-B) | 27% (38/141) | 71% (99/139) |
| Avg Hallucinations (batch runs) | 0.0 | 1.0 |

**CDTL is harder because:**
- Technical vocabulary overlaps with LIF entity names (Competency, Credential, Assessment, Course).
- A higher positive rate means more source fields require a target, and each proposed target can be wrong.
- CDTL fields frequently map to nested LIF paths; 5 of the 8 CDTL batch hallucinations are truncated parent paths of a valid target (Section 3).
- All evaluated PDP runs produced zero hallucinations; 6 of 16 evaluated CDTL runs produced at least one.

### 3. Model Reliability by Schema

**PDP Schema - All models work reliably:**
- Gemini 3.1 Pro batch leads on F0.5 (0.895) and precision (93.5%).
- GLM-5.3-Flash batch is the lowest-cost run above F0.5 0.80 ($0.005 for F0.5 = 0.833).
- Zero hallucinations in every evaluated run, in both modes.
- Gemini 3.8 Flash batch is the exception on precision (49.2%, 31 false positives).

**CDTL Schema - No model family required:**

| Model | CDTL Batch Status | Hallucinations (Share of Proposals) |
|-------|-------------------|-------------------------------------|
| Gemini 3.1 Pro | Best (F0.5 = 0.714) | 0 (0.0%) |
| GPT-6 Luna | Works (F0.5 = 0.673) | 1 (1.0%) |
| Claude Haiku 5.5 | Works (F0.5 = 0.672) | 2 (2.4%) |
| Claude Sonnet 5.5 | Works (F0.5 = 0.671) | 0 (0.0%) |
| Qwen 3.8 27B | Works, highest hallucination count (F0.5 = 0.670) | 5 (5.5%) |
| GPT-6.2 Sol | Works (F0.5 = 0.638) | 0 (0.0%) |
| GLM-5.3-Flash | Works, low precision (F0.5 = 0.602) | 0 (0.0%) |
| Gemini 3.8 Flash | Works, low precision (F0.5 = 0.601) | 0 (0.0%) |

*Share of proposals = hallucinations / (TP + FP).*

**Observed CDTL batch hallucinations** (targets absent from the LIF field list, checked against `data/reference/lif_fields.json` and `data/reference/cdtl_goldb_eval.json`):
- `Course.accreditedBy` mapped to `Course.accreditedByRefOrganization` by Qwen 3.8 27B and Claude Haiku 5.5. Gold-B target: `Course.accreditedByRefOrganization.name`.
- `Course.approvedBy` mapped to `Course.approvedByRefOrganization` by Qwen 3.8 27B and Claude Haiku 5.5. Gold-B target: `Course.approvedByRefOrganization.name`.
- `Credential.requires` mapped to `Credential.Requirements` by Qwen 3.8 27B. Gold-B target: `Credential.Requirements.Criteria.narrative`.
- `Credential.ceterms:credentialId` mapped to `Credential.ctid` by Qwen 3.8 27B. LIF defines `ctid` on Assessment, Course and Program, not on Credential. Gold-B target: `Credential.identifier`.
- `CompetencyFramework.source` mapped to `CompetencyFramework.generalizationOf` by Qwen 3.8 27B and GPT-6 Luna. Gold-B target: `CompetencyFramework.officialSourceUrl`.

Five of the eight hallucinations name an intermediate object path instead of its leaf field. Three name a field that does not exist on the entity.

**Observed PDP false positives (Gemini 3.8 Flash batch):** The model proposed targets for source fields that Gold-B leaves unmapped, such as `math_placement`, `english_placement` and `reading_placement` (all to `Assessment.AssessmentPerformanceLevel.label`). It also assigned institution fields to the wrong entity, for example `institution_id` to `Course.Identifier.issuedByRefOrganization.identifier` where Gold-B specifies `Person.Identifier.issuedByRefOrganization.identifier`.

### 4. LLMs Versus Embeddings

| Metric | Tier 1 Best | Tier 2 Best (Batch) | Tier 3 Best (Batch) | Δ T1→T2 | Δ T2→T3 |
|--------|-------------|---------------------|---------------------|---------|---------|
| F0.5 (PDP) | 0.452 | 0.873 | 0.895 | **+0.421** | +0.022 |
| MCC (PDP) | 0.371 | 0.835 | 0.828 | **+0.464** | -0.007 |

*Tier 1 best: blink-8M (static), E-02, threshold 0.55. Tier 2 best F0.5: Qwen 3.8 27B; Tier 2 best MCC: Claude Haiku 5.5. Tier 3 best: Gemini 3.1 Pro on both metrics.*

**Verdict on H2 (Diminishing Returns):** Confirmed. The T1→T2 gain in F0.5 (+0.421) is more than 19 times the T2→T3 gain (+0.022). On MCC, the best Tier 2 run exceeds the best Tier 3 run.

### 5. Type Classification Accuracy

All LLMs achieve 95.0% to 100% type classification accuracy in batch mode:

| Model | PDP Type Acc | CDTL Type Acc |
|-------|--------------|---------------|
| Gemini 3.1 Pro | 100% | 99.0% |
| Claude Sonnet 5.5 | 100% | 100% |
| GPT-6.2 Sol | 100% | 95.0% |
| Qwen 3.8 27B | 100% | 99.1% |
| GLM-5.3-Flash | 100% | 99.0% |
| Claude Haiku 5.5 | 100% | 100% |
| GPT-6 Luna | 100% | 97.1% |
| Gemini 3.8 Flash | 100% | 100% |

*Gold-B Tier 2 metrics, evaluated on correctly paired fields only. Standard-mode runs range from 100% (all PDP runs) to 95.1% (Qwen 3.8 27B, CDTL).*

**Verdict on H4:** Refuted. Every Tier 2 model reaches at least 97.1% type accuracy on both schemas in batch mode.

### 6. GPT-6.2 Sol Transform Detection Issue (Batch Mode Only)

GPT-6.2 Sol over-predicts transforms in batch mode:

| Schema | Variant | Transform Accuracy | Transform Precision |
|--------|---------|-------------------|---------------------|
| PDP | Standard | 97.7% | 100.0% |
| PDP | **Batch** | **96.3%** | **61.5%** |
| CDTL | Standard | 84.1% | 87.5% |
| CDTL | **Batch** | **87.1%** | **71.0%** |

In PDP batch mode, GPT-6.2 Sol flagged 1.6 transforms per true transform (recall 100.0% divided by precision 61.5%). Transform accuracy fell by 1.4 percentage points (97.7% to 96.3%), because the over-predicted flags are a small share of the 134 evaluated pairings. GLM-5.3-Flash shows the same pattern on PDP batch (precision 58.3%, recall 70.0%).

**Recommendation:** Do not use GPT-6.2 Sol batch if transform flag precision matters. Use Claude Haiku 5.5, GPT-6 Luna or Claude Sonnet 5.5 batch for PDP (100.0% transform accuracy) or Gemini 3.1 Pro batch for CDTL (92.0% transform accuracy).

---

## Cost-Efficiency Rankings

### PDP Schema (Batch Mode)

| Rank | Model | F0.5 | Cost | F0.5/$ | Recommendation |
|------|-------|------|------|--------|----------------|
| 1 | GPT-6 Luna | 0.769 | $0.0037 | 207.6 | **Best value** |
| 2 | GLM-5.3-Flash | 0.833 | $0.0051 | 163.0 | Higher F0.5 at 1.4x the cost |
| 3 | Claude Haiku 5.5 | 0.789 | $0.0087 | 90.8 | Highest MCC (0.835) |
| 4 | Qwen 3.8 27B | 0.873 | $0.0266 | 32.8 | 98% of best F0.5 |
| 7 | Gemini 3.1 Pro | 0.895 | $0.1136 | 7.9 | **Best accuracy** |

### CDTL Schema (Batch Mode)

| Rank | Model | F0.5 | Cost | F0.5/$ | Recommendation |
|------|-------|------|------|--------|----------------|
| 1 | GPT-6 Luna | 0.673 | $0.0038 | 175.4 | **Best value**, 1 hallucination |
| 2 | GLM-5.3-Flash | 0.602 | $0.0045 | 132.9 | Low precision (59.6%) |
| 3 | Claude Haiku 5.5 | 0.672 | $0.0104 | 64.4 | F0.5 within 0.001 of GPT-6 Luna, 2.7x cost |
| 7 | Gemini 3.1 Pro | 0.714 | $0.1109 | 6.4 | **Best accuracy**, 0 hallucinations |

*Ranks are by F0.5/$ among all 8 batch runs per schema; omitted ranks are listed in the batch results tables.*

---

## Recommendations

### Production Pipeline

| Schema | Recommended Model | Mode | Cost | F0.5 | Notes |
|--------|-------------------|------|------|------|-------|
| **PDP** | GLM-5.3-Flash | Batch | $0.005 | 0.833 | Best value above F0.5 0.80 |
| **PDP** | Gemini 3.1 Pro | Batch | $0.114 | 0.895 | Best accuracy; preview model identifier |
| **CDTL** | GPT-6 Luna | Batch | $0.004 | 0.673 | Best value |
| **CDTL** | Gemini 3.1 Pro | Batch | $0.111 | 0.714 | Best accuracy; zero hallucinations |

### What Works

1. **Batch mode** - 14 to 59 times cheaper; equal or higher F0.5 in 12 of 16 model and schema pairs
2. **Tier 2 LLMs** - T1→T2 F0.5 gain on PDP is +0.421; T2→T3 is +0.022
3. **Any evaluated model family for CDTL** - every CDTL batch run has 5 or fewer hallucinations (at most 5.5% of proposals)
4. **Single runs** - F0.5 CV over 6 PDP standard runs is 3.5% for Qwen 3.8 27B and 2.3% for GLM-5.3-Flash

### What Does Not Work

- **Gemini 3.8 Flash batch** - Lowest batch precision on both schemas (PDP 49.2%, CDTL 57.7%), and lower F0.5 than its own standard mode
- **GPT-6.2 Sol batch for transform detection** - Flags 1.6 transforms per true transform on PDP
- **Larger models alone** - GPT-6.2 Sol (Tier 3) scores below Qwen 3.8 27B and GLM-5.3-Flash (Tier 2) on PDP batch F0.5
- **Standard mode** - 14 to 59 times more expensive; higher F0.5 than batch in only 4 of 16 model and schema pairs

---

## Hypothesis Verdicts

| Hypothesis | Result | Evidence |
|------------|--------|----------|
| **H1:** Embeddings achieve MCC > 0.5 | Failed | Best Tier 1 MCC = 0.371 on PDP (blink-8M) |
| **H2:** Diminishing returns T2→T3 | Confirmed | Δ F0.5 T1→T2 = +0.421, T2→T3 = +0.022 (batch, PDP) |
| **H3:** Transform detection needs reasoning | Not supported | Tier 2 and Tier 3 transform accuracy ranges overlap (PDP 94.1% to 100% across all runs; CDTL Tier 2 78.4% to 89.6%, Tier 3 78.0% to 92.0%) |
| **H4:** Type classification scales with model | Refuted | Every LLM achieves at least 95.0% type accuracy; all PDP runs reach 100% |

---

*Report generated November 29, 2026*
*Data source: `experiments/exp1/outputs/v2/experiment.db` with Gold-B reference (PDP: 38 mappings/12 transforms, CDTL: 99 mappings/44 transforms)*
*Transform ground truth: data/reference/{pdp,cdtl}_goldb_eval.json*
*Full technical details: see `DESIGN.md` and experiment code documentation*


---

# Appendix D: Batch Mode Analysis
**Summary:** Batch mapping (all fields in one API call) reduces cost by 93% to 98% (14x to 59x) relative to standard field-by-field mapping on PDP. Batch F0.5 is equal to or higher than standard F0.5 for 6 of 8 models on PDP and for 6 of 8 models on CDTL; GPT-6 Luna (PDP), GPT-6.2 Sol (CDTL) and Gemini 3.8 Flash (both schemas) score lower in batch mode. Gemini 3.1 Pro batch achieves the highest F0.5 on PDP (0.895) and on CDTL (0.714). All values in this report use the Gold-B reference.

---

## Motivation

Standard LLM mapping sends each source field individually, resulting in:
- 141 API calls for the PDP schema (139 for CDTL)
- Repeated system prompt overhead (1,660,385 to 2,880,465 input tokens per PDP standard run)
- Per-run cost of $0.072 to $7.55 on PDP

**Hypothesis:** Sending all fields at once could reduce cost while potentially improving consistency (the model sees the full schema context).

---

## Method

### Batch Approach
- Single API call with all 141 PDP source fields (139 CDTL source fields)
- LIF target schema in system prompt (same as standard)
- Simplified output format (no reasoning or confidence)
- Output: JSON array with source, target, type, transform
- Prompt version v1.0-batch; maximum output tokens 16000 for all models
- All models accessed through Vercel AI Gateway with zero data retention and a pinned serving host; costs are the per-request cost reported by the Gateway

### Models Tested
- **Tier 2:** L-01 (Qwen 3.8 27B), L-02 (GLM-5.3-Flash), L-03 (Claude Haiku 5.5), L-04 (GPT-6 Luna), L-05 (Gemini 3.8 Flash)
- **Tier 3:** L-06 (Claude Sonnet 5.5), L-07 (Gemini 3.1 Pro), L-08 (GPT-6.2 Sol)

---

## Results

### Successful Runs (PDP, Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | Cost | Hallucinations |
|-------|------|------|-----------|--------|------|----------------|
| **Gemini 3.1 Pro** | 3 | **0.895** | **0.935** | 0.763 | $0.114 | 0 |
| Qwen 3.8 27B | 2 | 0.873 | 0.906 | 0.763 | $0.027 | 0 |
| Claude Sonnet 5.5 | 3 | 0.853 | 0.879 | 0.763 | $0.128 | 0 |
| GLM-5.3-Flash | 2 | 0.833 | 0.853 | 0.763 | $0.005 | 0 |
| GPT-6.2 Sol | 3 | 0.794 | 0.818 | 0.711 | $0.074 | 0 |
| Claude Haiku 5.5 | 2 | 0.789 | 0.789 | **0.789** | $0.009 | 0 |
| GPT-6 Luna | 2 | 0.769 | 0.778 | 0.737 | **$0.004** | 0 |
| Gemini 3.8 Flash | 2 | 0.532 | 0.492 | **0.789** | $0.032 | 0 |

### Failed Runs

No batch run failed in v2. All 16 batch runs (8 models, 2 schemas) completed in one API call, returned parseable JSON, and covered every source field (0 parse errors, 0 missing fields).

---

## Batch vs Standard Comparison

Each subsection reports PDP values. The CDTL line under each table reports the CDTL F0.5 for both modes. Percentages are relative changes from standard to batch. The GLM-5.3-Flash PDP standard value is the first of its three standard runs (L-02_pdp_20261129-131612), the same run used in the main report tables.

### Qwen 3.8 27B (L-01)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.873** | **0.906** | 0.763 | **$0.027** |
| Standard | 0.780 | 0.784 | 0.763 | $1.33 |

**Batch higher:** +12.0% F0.5, +15.6% precision, 50x cheaper. CDTL: batch 0.670 vs standard 0.641 (+4.4%).

### GLM-5.3-Flash (L-02)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.833** | **0.853** | 0.763 | **$0.005** |
| Standard | 0.747 | 0.744 | 0.763 | $0.072 |

**Batch higher:** +11.5% F0.5, +14.7% precision, 14x cheaper. CDTL: batch 0.602 vs standard 0.549 (+9.7%). The two later complete PDP standard runs with Gold-B metrics scored 0.773, which is also below batch.

### Claude Haiku 5.5 (L-03)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.789** | 0.789 | **0.789** | **$0.009** |
| Standard | 0.787 | **0.800** | 0.737 | $0.389 |

**Equivalent accuracy:** +0.4% F0.5, -1.3% precision, 45x cheaper. CDTL: batch 0.672 vs standard 0.668 (+0.6%).

### GPT-6 Luna (L-04)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| Batch | 0.769 | 0.778 | **0.737** | **$0.004** |
| **Standard** | **0.844** | **0.897** | 0.684 | $0.217 |

**Standard higher on PDP:** -8.9% F0.5 and -13.2% precision in batch mode, 59x cheaper. CDTL: batch 0.673 vs standard 0.542 (+24.2%), so batch is higher on CDTL.

### Gemini 3.8 Flash (L-05)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| Batch | 0.532 | 0.492 | **0.789** | **$0.032** |
| **Standard** | **0.732** | **0.725** | 0.763 | $1.23 |

**Standard higher:** -27.4% F0.5 and -32.2% precision in batch mode, 38x cheaper. CDTL: batch 0.601 vs standard 0.664 (-9.6%).

### Claude Sonnet 5.5 (L-06)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.853** | **0.879** | 0.763 | **$0.128** |
| Standard | 0.789 | 0.789 | **0.789** | $7.55 |

**Batch higher:** +8.0% F0.5, +11.3% precision, 59x cheaper. CDTL: batch 0.671 vs standard 0.652 (+2.9%).

### Gemini 3.1 Pro (L-07)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.895** | **0.935** | **0.763** | **$0.114** |
| Standard | 0.737 | 0.737 | 0.737 | $3.91 |

**Batch higher:** +21.5% F0.5, +27.0% precision, 34x cheaper. CDTL: batch 0.714 vs standard 0.637 (+12.1%).

### GPT-6.2 Sol (L-08)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.794** | **0.818** | 0.711 | **$0.074** |
| Standard | 0.787 | 0.800 | **0.737** | $4.29 |

**Batch slightly higher on PDP:** +1.0% F0.5, +2.3% precision, 58x cheaper. CDTL: batch 0.638 vs standard 0.675 (-5.6%), so standard is higher on CDTL.

---

## Key Findings

### 1. Batch Effect Varies by Model and Schema

Batch F0.5 relative to standard F0.5, for the 8 models:

| Model | PDP Change | CDTL Change |
|-------|------------|-------------|
| Qwen 3.8 27B | +12.0% | +4.4% |
| GLM-5.3-Flash | +11.5% | +9.7% |
| Claude Haiku 5.5 | +0.4% | +0.6% |
| GPT-6 Luna | -8.9% | +24.2% |
| Gemini 3.8 Flash | -27.4% | -9.6% |
| Claude Sonnet 5.5 | +8.0% | +2.9% |
| Gemini 3.1 Pro | +21.5% | +12.1% |
| GPT-6.2 Sol | +1.0% | -5.6% |

Five models score higher or equal in batch mode on both schemas: Qwen 3.8 27B, GLM-5.3-Flash, Claude Haiku 5.5, Claude Sonnet 5.5 and Gemini 3.1 Pro. Gemini 3.8 Flash scores lower in batch mode on both schemas. GPT-6 Luna and GPT-6.2 Sol change direction between schemas.

### 2. Cost Reduction

| Model | Cost Reduction (PDP) |
|-------|----------------------|
| GLM-5.3-Flash | 92.9% ($0.072 → $0.005) |
| Claude Haiku 5.5 | 97.8% ($0.389 → $0.009) |
| GPT-6 Luna | 98.3% ($0.217 → $0.004) |
| Gemini 3.8 Flash | 97.4% ($1.23 → $0.032) |
| Claude Sonnet 5.5 | 98.3% ($7.55 → $0.128) |
| Gemini 3.1 Pro | 97.1% ($3.91 → $0.114) |
| GPT-6.2 Sol | 98.3% ($4.29 → $0.074) |
| Qwen 3.8 27B | 98.0% ($1.33 → $0.027) |

On CDTL, the reduction ranges from 93.4% (GLM-5.3-Flash) to 98.2% (GPT-6 Luna, GPT-6.2 Sol). Batch runs use 108x to 114x fewer input tokens than standard runs.

### 3. Batch Mode Is Not Uniformly Better

Batch mode raises or holds F0.5 for 6 of 8 models on each schema (Claude Haiku 5.5 changes by less than 1% on both). Both OpenAI models (GPT-6 Luna, GPT-6.2 Sol) score lower in batch mode on one schema each. Batch mode does not improve accuracy for every model.

### 4. Gemini Models Diverge

Both Gemini models completed in batch mode on both schemas. Gemini 3.1 Pro achieves the highest batch F0.5 on PDP (0.895) and CDTL (0.714). Gemini 3.8 Flash has the lowest batch F0.5 on PDP (0.532) and the lowest precision (0.492, 31 false positives against 2 for Gemini 3.1 Pro). Gemini 3.8 Flash batch CDTL F0.5 is 0.601.

### 5. Hallucinations Limited to CDTL

No model produced a hallucinated target in PDP batch mode. In CDTL batch mode, three Tier 2 models produced hallucinated targets: Qwen 3.8 27B (5), Claude Haiku 5.5 (2) and GPT-6 Luna (1). All Tier 3 models produced 0 hallucinations in both schemas.

---

## Tier 2 Metrics (Type/Transform)

PDP batch runs, Gold-B reference.

| Model | Type Accuracy | Transform Accuracy |
|-------|---------------|-------------------|
| Gemini 3.1 Pro | 100.0% | 97.8% |
| Qwen 3.8 27B | 100.0% | 99.3% |
| Claude Sonnet 5.5 | 100.0% | 100.0% |
| GLM-5.3-Flash | 100.0% | 94.1% |
| GPT-6.2 Sol | 100.0% | 96.3% |
| Claude Haiku 5.5 | 100.0% | 100.0% |
| GPT-6 Luna | 100.0% | 100.0% |
| Gemini 3.8 Flash | 100.0% | 99.1% |

Type classification accuracy is 100.0% for all models on PDP. Transform accuracy ranges from 94.1% (GLM-5.3-Flash) to 100.0% (Claude Sonnet 5.5, Claude Haiku 5.5, GPT-6 Luna). On CDTL batch runs, type accuracy ranges from 95.0% (GPT-6.2 Sol) to 100.0%, and transform accuracy ranges from 78.8% (Claude Sonnet 5.5) to 92.0% (Gemini 3.1 Pro).

---

## Recommendations

### Use Batch Mode For:
1. **Qwen 3.8 27B, GLM-5.3-Flash, Claude Haiku 5.5, Claude Sonnet 5.5 and Gemini 3.1 Pro:** batch F0.5 is equal to or higher than standard F0.5 on both schemas
2. **Cost-sensitive applications:** batch runs cost 14x to 59x less than standard runs on PDP
3. **Prototyping:** every PDP batch run costs $0.128 or less
4. **Production with GLM-5.3-Flash or Claude Haiku 5.5:** $0.005 and $0.009 per PDP run

### Use Standard Mode For:
1. **GPT-6 Luna on PDP:** standard achieves 0.844 F0.5 against 0.769 in batch mode
2. **GPT-6.2 Sol on CDTL:** standard achieves 0.675 F0.5 against 0.638 in batch mode
3. **Debugging individual mappings:** per-field reasoning is only produced in standard mode
4. **When confidence scores are required**

### Avoid Batch Mode For:
1. **Gemini 3.8 Flash:** batch F0.5 is 27.4% lower on PDP and 9.6% lower on CDTL than standard
2. **When detailed transform descriptions are required**

---

## Cost-Efficiency Rankings

Cost-adjusted performance (F0.5 per dollar), PDP, Gold-B reference:

| Rank | Model | F0.5 | Cost | F0.5/$ |
|------|-------|------|------|--------|
| 1 | GPT-6 Luna (batch) | 0.769 | $0.004 | 207.6 |
| 2 | GLM-5.3-Flash (batch) | 0.833 | $0.005 | 163.0 |
| 3 | Claude Haiku 5.5 (batch) | 0.789 | $0.009 | 90.8 |
| 4 | Qwen 3.8 27B (batch) | 0.873 | $0.027 | 32.8 |
| 5 | Gemini 3.8 Flash (batch) | 0.532 | $0.032 | 16.5 |
| 6 | GPT-6.2 Sol (batch) | 0.794 | $0.074 | 10.8 |
| 7 | GLM-5.3-Flash (standard) | 0.747 | $0.072 | 10.3 |
| 8 | Gemini 3.1 Pro (batch) | 0.895 | $0.114 | 7.9 |
| 9 | Claude Sonnet 5.5 (batch) | 0.853 | $0.128 | 6.6 |
| 10 | GPT-6 Luna (standard) | 0.844 | $0.217 | 3.9 |

F0.5/$ is computed from unrounded costs. If F0.5 above 0.8 is required, **GLM-5.3-Flash batch** has the lowest cost at $0.005 per run (F0.5 0.833). The highest PDP F0.5 in either mode is Gemini 3.1 Pro batch (0.895, $0.114 per run).

---

## Usage

```bash
# Run batch experiment (v2 suite)
uv run python -m experiments.exp1.code.run_experiment --suite v2 --llm L-03 --batch --schema pdp

# Compare batch runs only
uv run python -m experiments.exp1.code.run_experiment --suite v2 --compare --variant batch

# Evaluate against Gold-B
uv run python -m experiments.exp1.code.run_experiment --suite v2 --evaluate --reference goldb --run-id L-03_batch_pdp_...
```

---

*Report generated November 29, 2026*
*Data source: experiments/exp1/outputs/v2/experiment.db with Gold-B reference*


---

# Appendix E: Silver Data Quality
*This appendix is unchanged from v1. It describes the reference datasets (Silver, Gold, Gold-B), which v2 reuses without modification; no v2 model output is involved.*

**Summary:** Silver (Opus-generated) mappings achieve **95.7% agreement with gold** on PDP but only **61.2% on CDTL**. Human expert partial verification (~30% of each) confirms silver is reliable for PDP but identifies significant issues with CDTL. This report informs the creation of Gold-B, an enhanced reference dataset.

---

## Data Sources

| Dataset | Description | Records |
|---------|-------------|---------|
| **Gold** | Human expert original manual mappings | PDP: 29, CDTL: 66 |
| **Silver** | Opus-generated AI mappings | PDP: 141, CDTL: 134 |
| **Human Verification** | Human review of silver vs gold | PDP: 42, CDTL: 42 |

---

## Silver vs Gold Agreement

### Overall Agreement Rates

| Schema | Matches Gold | Differs from Gold | Agreement Rate |
|--------|--------------|-------------------|----------------|
| **PDP** | 135 | 6 | **95.7%** |
| **CDTL** | 85 | 54 | **61.2%** |

**Key Insight:** Silver performs significantly better on PDP than CDTL. This is likely because:
- PDP has simpler, more direct field name correspondences
- CDTL's technical vocabulary (Competency, Credential, Assessment) overlaps with LIF terminology, causing confusion

### Where Silver Disagrees with Gold

**PDP (6 disagreements):**
- Most are cases where silver found a valid mapping that gold marked as NO_MATCH
- Example: `course_type` → silver mapped to `Course.courseLevelCharacteristic`, gold said NO_MATCH

**CDTL (54 disagreements):**
- Many involve subtle semantic distinctions silver missed
- Common pattern: silver maps fields that share vocabulary but differ in context
- Example: `Credential.audienceLevelType` → silver mapped to `Credential.level`, but "level type" vs "level" is different

---

## Human Expert Verification Results

### Verification Coverage

| Schema | Verified | Not Verified | Coverage |
|--------|----------|--------------|----------|
| **PDP** | 42 | 99 | 29.8% |
| **CDTL** | 42 | 97 | 30.2% |

### Mapping Type Verification (on verified rows)

| Schema | CORRECT | INCORRECT | Accuracy |
|--------|---------|-----------|----------|
| **PDP** | 41 | 1 | **97.6%** |
| **CDTL** | 31 | 11 | **73.8%** |

**Key Insight:** Silver's mapping type classification is highly reliable for PDP but problematic for CDTL.

### Transform Verification (on verified rows with transform data)

| Schema | CORRECT | INCORRECT | Accuracy |
|--------|---------|-----------|----------|
| **PDP** | 11 | 0 | **100%** |
| **CDTL** | 24 | 1 | **96%** |

**Key Insight:** Transform detection is reliable across both schemas.

---

## Fields Recommended for Gold-B Addition

The human expert flagged these fields for potential addition to gold (flag_change_gold = YES or MAYBE):

### PDP (2 fields)

| Source Field | Silver Target | Gold Target | Flag | Notes |
|--------------|---------------|-------------|------|-------|
| `country` | `Person.Contact.Address.countryCode` | `Person.Contact.Address.residenceCountry` | MAYBE | Both valid; silver's mapping may be more precise |
| `course_type` | `Course.courseLevelCharacteristic` | NO_MATCH | **YES** | Valid mapping missed by original gold |

### CDTL (5 fields)

| Source Field | Silver Target | Gold Target | Flag |
|--------------|---------------|-------------|------|
| `QACredentialOrganization.accredits` | `Credential.Accreditation.accredits` | NO_MATCH | **YES** |
| `Credential.@type` | `Credential.level` | NO_MATCH | **YES** |
| `Learning Program.deliveryType` | `Program.distanceEducationProgram` | NO_MATCH | **YES** |
| `Credential.subjectWebpage` | `Credential.uri` | NO_MATCH | **YES** |
| `Credential.alternateName` | `Credential.abbreviation` | NO_MATCH | **YES** |

---

## Common Error Patterns

### Pattern 1: Semantic Precision (CDTL)

Silver maps fields that share vocabulary but have different semantic scope:
- `Credential.audienceLevelType` → `Credential.level` (INCORRECT: "type of level" ≠ "level")
- `Course.audienceLevelType` → `Course.courseLevelType` (INCORRECT: same issue)

**Verification Note:** "Think this is incorrect because source_field is for _type_ of level whereas target_field is for level."

### Pattern 2: Context Ambiguity (CDTL)

Silver misses context constraints:
- `IdentifierValue.identifier` → `Person.Identifier.identifier` (INCORRECT: nothing indicates person)
- `DurationProfile.minimumDuration` → `Credential.Requirements.minimumDuration` (INCORRECT: duration could be for assessment/learning opportunity)

**Verification Note:** "The source_description is ambiguous as to whether or not the duration refers to a credential."

### Pattern 3: Redundant PDP Fields

PDP has apparent redundancy that complicates mapping:
- `street_line_1` and `current_street_1` both exist
- `zip_postal_code` and `current_zip_postal_code` both exist

**Verification Note:** "SPECIAL CASE; I THINK BOTH ARE VALID; PDP HAS APPARENT (POTENTIAL) REDUNDANCY"

### Pattern 4: Transform Precision

One case where silver incorrectly flagged transformation as needed:
- `CredentialOrganization.agentType` → `Credential.Accreditation.ctdlOrganizationType`

**Verification Note:** "I believe this mapping needs no transformation because the target_source for LIF specifies CDTL/Credential Engine as supplying the credentialing organization type"

---

## Summary Statistics

| Metric | PDP | CDTL |
|--------|-----|------|
| Total source fields | 141 | 139 |
| Original gold mappings | 29 | 66 |
| Silver-gold agreement | 95.7% | 61.2% |
| Human-verified mappings | 42 | 42 |
| Mapping type accuracy (verified) | 97.6% | 73.8% |
| Transform accuracy (verified) | 100% | 96% |
| Fields to add to Gold-B | 2 | 5 |
| INCORRECT mappings found | 1 | 11 |

---

## Recommendations

### 1. Create Gold-B Reference Dataset

Gold-B should incorporate:
- All original gold mappings
- Human expert corrections (11 CDTL fields marked INCORRECT → revert to gold)
- Human expert additions (7 total: 2 PDP + 5 CDTL with flag_change_gold = YES/MAYBE)
- Type and transform corrections from verified rows

### 2. Use Appropriate Reference by Schema

| Schema | Recommended Reference | Rationale |
|--------|----------------------|-----------|
| PDP | Silver or Gold-B | 95.7% agreement makes silver reliable |
| CDTL | Gold-B only | 61.2% agreement means silver is unreliable |

### 3. Caution for Future Silver Generation

When generating silver data for CDTL-like schemas:
- Add explicit disambiguation prompts for "type of X" vs "X"
- Include context constraints in field descriptions
- Consider multi-step verification for ambiguous mappings

---

*Report generated January 30, 2026*
*Data sources: pdp_silver_batch_verified_by_gold_tara_additions_20260126.csv, cdtl_silver_batch_verified_by_gold_tara_additions_20260126.csv*


---

# Appendix F: Transform Detection
**Summary:** Gold-B reference data identifies **12 PDP fields** and **44 CDTL fields** requiring transforms. LLM transform detection accuracy ranges from 94.1% to 100% on PDP and from 78.0% to 92.0% on CDTL. Three batch configurations (Claude Haiku 5.5, GPT-6 Luna, Claude Sonnet 5.5) achieve 100% accuracy, precision and recall on PDP. Gemini 3.1 Pro batch achieves the highest CDTL accuracy (92.0%). No model shows systematic transform over-prediction in batch mode. Type classification accuracy is 100% for every evaluated run on PDP and ranges from 95.0% to 100% on CDTL.

**Reference:** Gold-B (Silver + human expert verification/corrections)

---

## Ground Truth: Fields Requiring Transforms

### PDP Schema

**12 of 141 fields (8.5%) require transforms:**

| Field | Transform Required |
|-------|-------------------|
| `country` | Convert country name to ISO 2-character code |
| `course_begin_date` | Convert YYYYMMDD → ISO 8601 date format |
| `course_cip` | Pass through with type indicator for course code system |
| `course_end_date` | Convert YYYYMMDD → ISO 8601 date format |
| `course_type` | Map PDP values → LIF courseLevelCharacteristic enumeration |
| `current_country` | Convert country name to ISO 2-character code |
| `date_of_birth` | Convert YYYYMMDD → ISO 8601 date format |
| `degree_type_sought` | Map PDP codes (C1, C2, A, B, M, D, etc.) → CEDS credential level |
| `delivery_method` | Map → LIF instructionalDelivery enumeration |
| `ethnicity` | Map PDP codes → LIF ethnicity format |
| `gender` | Map PDP values → LIF sex enumeration |
| `race` | Parse/split single field → multiple boolean race indicators |

**Transform categories:**
- Date format conversions: 3 fields (`course_begin_date`, `course_end_date`, `date_of_birth`)
- Enumeration mappings: 5 fields (`course_type`, `degree_type_sought`, `delivery_method`, `ethnicity`, `gender`)
- Country code lookup: 2 fields (`country`, `current_country`)
- Complex parsing: 1 field (`race`)
- Code system annotation: 1 field (`course_cip`)

---

### CDTL Schema

**44 of 139 fields (31.7%) require transforms:**

CDTL contains more transform-requiring fields than PDP because of its technical vocabulary and nested object structures. Categories include:
- Enumeration mappings (e.g., lifeCycleStatusType, audienceLevelType)
- Object parsing (e.g., Course.estimatedDuration DurationProfile → minutes)
- Narrative text extraction (e.g., Credential.requires ConditionProfile → requirements text)
- Combined field splitting (e.g., creditUnitType and value → separate fields)

---

## LLM Transform Detection Performance (Gold-B Reference)

Tier 2 metrics are computed only on source fields whose pairing is correct (correct primary target, or correct NO_MATCH). True positive counts can therefore be lower than the 12 PDP ground-truth transforms. PDP confusion counts in the Notes column are derived from the v2 predictions table and reproduce the recorded accuracy, precision and recall for every PDP run.

### PDP Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| **Claude Haiku 5.5** | batch | **100%** | **100%** | **100%** | 9 TP, 0 FP, 0 FN |
| **GPT-6 Luna** | batch | **100%** | **100%** | **100%** | 11 TP, 0 FP, 0 FN |
| **Claude Sonnet 5.5** | batch | **100%** | **100%** | **100%** | 10 TP, 0 FP, 0 FN |
| Qwen 3.8 27B | batch | 99.3% | 90.0% | 100% | 9 TP, 1 FP, 0 FN |
| Gemini 3.8 Flash | batch | 99.1% | 92.3% | 100% | 12 TP, 1 FP, 0 FN; 116 pairings evaluated |
| Claude Sonnet 5.5 | standard | 98.5% | 100% | 81.8% | 9 TP, 0 FP, 2 FN |
| Gemini 3.8 Flash | standard | 98.5% | 100% | 81.8% | 9 TP, 0 FP, 2 FN |
| Qwen 3.8 27B | standard | 98.5% | 100% | 80.0% | 8 TP, 0 FP, 2 FN |
| Gemini 3.1 Pro | batch | 97.8% | 100% | 62.5% | 5 TP, 0 FP, 3 FN |
| GPT-6.2 Sol | standard | 97.7% | 100% | 66.7% | 6 TP, 0 FP, 3 FN |
| GPT-6 Luna | standard | 97.7% | 100% | 57.1% | 4 TP, 0 FP, 3 FN |
| Gemini 3.1 Pro | standard | 97.7% | 100% | 66.7% | 6 TP, 0 FP, 3 FN |
| GLM-5.3-Flash | standard | 97.0% | 87.5% | 70.0% | 7 TP, 1 FP, 3 FN |
| GPT-6.2 Sol | batch | 96.3% | 61.5% | 100% | 8 TP, 5 FP, 0 FN |
| Claude Haiku 5.5 | standard | 96.2% | 63.6% | 87.5% | 7 TP, 4 FP, 1 FN |
| GLM-5.3-Flash | batch | 94.1% | 58.3% | 70.0% | 7 TP, 5 FP, 3 FN |

GLM-5.3-Flash standard figures are from run `L-02_pdp_20261129-131612`. Two further completed GLM-5.3-Flash PDP standard runs record transform accuracy of 96.2% and 97.0%, precision of 75.0% and 77.8%, and recall of 66.7% and 77.8%.

### CDTL Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| **Gemini 3.1 Pro** | batch | **92.0%** | 90.5% | 76.0% | Highest accuracy |
| Claude Haiku 5.5 | batch | 89.6% | 75.0% | **93.1%** | Highest recall |
| Claude Haiku 5.5 | standard | 88.5% | 85.7% | 75.0% | Highest standard-mode accuracy |
| Qwen 3.8 27B | batch | 87.9% | 77.8% | 75.0% | |
| GPT-6.2 Sol | batch | 87.1% | 71.0% | 84.6% | Lowest batch precision |
| GPT-6 Luna | batch | 86.5% | 94.1% | 55.2% | |
| GPT-6.2 Sol | standard | 84.1% | 87.5% | 48.3% | |
| GLM-5.3-Flash | standard | 82.8% | 81.8% | 40.9% | |
| GPT-6 Luna | standard | 82.8% | **100%** | 25.0% | No false positives |
| Gemini 3.8 Flash | batch | 82.2% | **100%** | 51.3% | No false positives |
| Claude Sonnet 5.5 | standard | 81.9% | **100%** | 36.7% | No false positives |
| Qwen 3.8 27B | standard | 81.4% | 92.3% | 40.0% | |
| GLM-5.3-Flash | batch | 80.4% | 85.7% | 40.0% | |
| Claude Sonnet 5.5 | batch | 78.8% | **100%** | 35.9% | No false positives |
| Gemini 3.8 Flash | standard | 78.4% | **100%** | 21.4% | No false positives |
| Gemini 3.1 Pro | standard | 78.0% | **100%** | 12.0% | Lowest recall |

---

## Key Findings

### 1. PDP Transform Detection

All 16 evaluated PDP configurations achieve at least 94.1% transform accuracy:
- **Claude Haiku 5.5, GPT-6 Luna and Claude Sonnet 5.5** achieve 100% accuracy, precision and recall in batch mode.
- **Claude Sonnet 5.5, Gemini 3.8 Flash, Gemini 3.1 Pro, GPT-6 Luna, GPT-6.2 Sol and Qwen 3.8 27B** record zero false positives in standard mode.
- The lowest PDP accuracy is GLM-5.3-Flash batch (94.1%).

### 2. CDTL Transform Detection

With 44 transform fields (31.7% of source fields), CDTL yields lower accuracy and recall than PDP:

| Metric | PDP Best | CDTL Best |
|--------|----------|-----------|
| Accuracy | 100% | 92.0% |
| Precision | 100% | 100% |
| Recall | 100% | 93.1% |

### 3. GPT-6.2 Sol Batch Mode

GPT-6.2 Sol batch mode does not show systematic transform over-prediction:
- **PDP:** batch accuracy is 96.3%, against 97.7% in standard mode.
- **CDTL:** batch accuracy is 87.1%, against 84.1% in standard mode.

GPT-6.2 Sol batch mode shifts toward over-prediction at a smaller scale:
- **PDP:** precision falls from 100% (standard) to 61.5% (batch); recall rises from 66.7% to 100%.
- **CDTL:** precision falls from 87.5% to 71.0%; recall rises from 48.3% to 84.6%.
- **Raw flag counts:** GPT-6.2 Sol batch flags 14 PDP fields (ground truth: 12) and 45 CDTL fields (ground truth: 44).

GLM-5.3-Flash batch shows the same precision drop on PDP (58.3%, 5 false positives).

Gemini 3.8 Flash batch flags 33 of 141 PDP fields as requiring transforms. Of these, 20 fall on fields with an incorrect pairing and are excluded from Tier 2 metrics. This run also evaluates the fewest correct pairings (116) and records the lowest PDP Gold-B F0.5 among v2 LLM runs (0.53).

### 4. Standard Mode Patterns

In standard mode on CDTL, several models are conservative:
- **Gemini 3.1 Pro:** 12.0% recall at 100% precision
- **Gemini 3.8 Flash:** 21.4% recall at 100% precision
- **GPT-6 Luna:** 25.0% recall at 100% precision

No v2 model records 0% recall on CDTL in standard mode.

### 5. Best Models by Use Case

| Use Case | Recommended Model | Accuracy | Notes |
|----------|-------------------|----------|-------|
| PDP (batch) | GPT-6 Luna batch | 100% | 100% precision and recall; run cost $0.004 |
| PDP (batch) | Claude Haiku 5.5 batch | 100% | 100% precision and recall; run cost $0.009 |
| CDTL batch | Gemini 3.1 Pro batch | 92.0% | Highest accuracy; run cost $0.111 |
| CDTL batch (no FP) | Gemini 3.8 Flash batch | 82.2% | 100% precision, 51.3% recall |
| CDTL high recall | Claude Haiku 5.5 batch | 89.6% | 93.1% recall |

---

## Recommendations

### For Production Use

1. **Use GPT-6 Luna batch or Claude Haiku 5.5 batch** for PDP (100% accuracy, precision and recall; run cost under $0.01).
2. **Use Gemini 3.1 Pro batch** for CDTL (92.0% accuracy).
3. **Use Claude Sonnet 5.5 batch** if false positives must be avoided on both schemas (100% precision on PDP and CDTL).
4. **Review transform flags from GLM-5.3-Flash batch and GPT-6.2 Sol batch** on PDP (precision of 58.3% and 61.5%).

### For Sprint 2 (JSONata Generation)

The 12 verified PDP transform fields fall into these groups:
- **Date conversions (3):** Pure JSONata, well-defined
- **Enum mappings (5):** Need lookup tables
- **Country codes (2):** ISO 3166-1 lookup
- **Complex (2):** race parsing, course_cip code system annotation

### For Future Work

- Consider a two-stage approach: LLM for pairing, rules for transform detection.
- Investigate the batch-mode precision drop on PDP for GPT-6.2 Sol and GLM-5.3-Flash.
- Investigate transform flags on incorrectly paired fields (Gemini 3.8 Flash batch, PDP: 20 fields).
- Evaluate transform description quality (not only binary detection).

---

*Report generated November 29, 2026*
*Data source: experiments/exp1/outputs/v2/experiment.db with Gold-B reference*
*Ground truth: data/reference/{pdp,cdtl}_goldb_eval.json*


---

# Appendix G: Variance Analysis
**Date:** 2026-11-29
**Models Tested:** L-01 (Qwen 3.8 27B), L-02 (GLM-5.3-Flash)
**Schema:** PDP (standard mode)
**Reference:** Gold-B

## Purpose

LLMs exhibit non-deterministic behavior even at temperature=0.0 due to GPU floating-point rounding variations, server-side batching effects, and internal sampling in reasoning models. This pilot measures actual variance to determine if single runs are representative.

Each model ran six times on the same input, prompt and serving host. For Qwen 3.8 27B, runs 1-4 sent field calls one at a time and runs 5-6 sent them 16 at a time; each call is independent, so the two procedures are equivalent. All GLM-5.3-Flash runs sent field calls one at a time.

## Results

### L-01: Qwen 3.8 27B (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.766 | 0.032 | 4.13% | [0.733, 0.800] | 0.718 | 0.806 |
| Recall | 0.759 | 0.011 | 1.42% | [0.747, 0.770] | 0.737 | 0.763 |
| F0.5 | 0.765 | 0.027 | 3.52% | [0.736, 0.793] | 0.722 | 0.797 |
| MCC | 0.774 | 0.019 | 2.47% | [0.754, 0.794] | 0.744 | 0.793 |
| Accuracy | 0.914 | 0.008 | 0.91% | [0.905, 0.922] | 0.901 | 0.922 |

**Confusion Matrix across runs:**
- TP: [29, 29, 28, 29, 29, 29]
- FP: [8, 7, 11, 9, 10, 8]
- FN: [3, 4, 3, 4, 2, 4]
- TN: [101, 101, 99, 99, 100, 100]

**Cost per run:** $1.325, $1.324, $1.330, $1.078, $1.007, $0.335

### L-02: GLM-5.3-Flash (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.754 | 0.022 | 2.86% | [0.731, 0.776] | 0.714 | 0.769 |
| Recall | 0.776 | 0.014 | 1.86% | [0.761, 0.791] | 0.763 | 0.789 |
| F0.5 | 0.758 | 0.017 | 2.30% | [0.740, 0.776] | 0.728 | 0.773 |
| MCC | 0.767 | 0.016 | 2.03% | [0.751, 0.783] | 0.744 | 0.782 |
| Accuracy | 0.909 | 0.007 | 0.77% | [0.902, 0.916] | 0.901 | 0.915 |

**Confusion Matrix across runs:**
- TP: [29, 30, 30, 30, 29, 29]
- FP: [10, 9, 9, 12, 9, 9]
- FN: [4, 3, 3, 2, 3, 4]
- TN: [98, 99, 99, 97, 100, 99]

**Cost per run:** $0.072, $0.065, $0.065, $0.065, $0.065, $0.063

## Findings

### 1. Variance is Low (CV < 5%)

Both models show a coefficient of variation under 5% for all metrics:
- **L-01:** CV ranges from 0.91% (Accuracy) to 4.13% (Precision)
- **L-02:** CV ranges from 0.77% (Accuracy) to 2.86% (Precision)

CV < 5% indicates **low variance**; 3-5 runs are sufficient where repeated runs are needed.

### 2. TP is Stable

- L-01: TP = [28, 29] across six runs (28 to 29)
- L-02: TP = [29, 30] across six runs (29 to 30)

The models identify nearly the same correct mappings in every run.

### 3. Variance Comes from Borderline Cases

The variation appears mainly in the false-positive count (L-01: 7 to 11; L-02: 9 to 12). The models are uncertain about the same borderline "no match" cases across runs. This suggests:
- Core mapping logic is stable
- Uncertainty exists for fields near the decision boundary

### 4. Single-Run Differences Between Similar Models Are Not Meaningful

The F0.5 ranges of the two models overlap: L-01 0.722 to 0.797, L-02 0.728 to 0.773. A difference of 0.03-0.05 between two models in a single run can arise from run-to-run variation alone.

### 5. Cost Varies More Than Accuracy

L-01 cost per run fell from $1.33 to $0.34 across the six runs while F0.5 stayed within its range. Every run sent the same 1.73 million input tokens. The serving host billed none of them at a cached rate in runs 1-3, then 0.44 million (run 4), 0.55 million (run 5) and 1.73 million (run 6), when identical prompts were sent close together. L-02 cost was stable ($0.063 to $0.072). Single-run cost figures for standard mode therefore depend on provider caching.

## Recommendations

1. **Single runs are representative** for comparative analysis between models with clearly different scores
2. **For close comparisons** (F0.5 within about 0.05), use 3-5 runs or report confidence intervals
3. **CV < 1%** threshold not met, but < 5% is acceptable for this use case
4. **No need for 10+ runs** unless higher precision is required

## Interpretation for Main Results

The variance observed does not change the main conclusions:
- The gap between Tier 1 and Tier 2 (about 0.4 in F0.5) is an order of magnitude larger than the observed run-to-run variation (standard deviation about 0.02-0.03)
- Rankings among the top models, which differ by 0.02-0.07 in F0.5, are within the range that run-to-run variation and sample size can produce (see the confidence intervals in Section 3.2)

## Cost

- L-01: $6.40 for six runs
- L-02: $0.40 for six runs
- **Total pilot cost:** $6.79


---

# Appendix H: T2S Experiment
**Date:** 2026-11-29
**Models Tested:** L-01 (Qwen 3.8 27B), L-02 (GLM-5.3-Flash)
**Schema:** PDP
**Reference:** Gold (29 PDP mappings). T2S runs are scored against the Gold reference only, as in the original T2S experiment; the source-to-target rows below use the same reference for a like-for-like comparison.

## Hypothesis

The T2S direction (LIF target → find PDP source) should have higher precision than S2T (PDP source → find LIF target) because:
- Smaller search space: 141 PDP fields vs 521 LIF fields
- Recognition task vs generation task
- Fewer field names to memorize (lower hallucination risk)

## Results

| Model | Dir | Precision | Recall | F0.5 | MCC | Hall | TP | FP | FN | TN |
|-------|-----|-----------|--------|------|-----|------|----|----|----|----|
| Qwen 3.8 27B | **S2T** | **0.649** | **0.828** | **0.678** | **0.714** | 0 | 24 | 13 | 2 | 102 |
| Qwen 3.8 27B | T2S | 0.411 | 0.793 | 0.455 | 0.589 | 0 | 23 | 33 | 2 | 463 |
| GLM-5.3-Flash | **S2T** | **0.615** | **0.828** | **0.649** | **0.666** | 0 | 24 | 15 | 3 | 99 |
| GLM-5.3-Flash | T2S | 0.333 | 0.793 | 0.377 | 0.522 | 0 | 23 | 46 | 2 | 450 |

*S2T rows are each model's first standard-mode PDP run. Both directions use field-by-field (standard) mode.*

## Finding

**T2S has lower precision than S2T for both models. The hypothesis is not supported.**

- Precision falls from 0.649 to 0.411 for Qwen 3.8 27B and from 0.615 to 0.333 for GLM-5.3-Flash.
- Recall is nearly unchanged (0.828 vs 0.793): both directions find almost the same real mappings.
- The difference comes from false positives: T2S produces 33 (Qwen) and 46 (GLM) false positives, against 13 and 15 in S2T.

### Why?

- **T2S class imbalance is severe:** Only 5.6% of LIF targets have sources (29/521)
- **Models propose sources for targets that have none:** each false positive is a LIF field for which the model found a plausible but incorrect PDP source
- **FP count increases:** 33-46 in T2S vs 13-15 in S2T

### Class Imbalance Comparison

| Direction | Total Fields | Gold Positives | Positive Rate |
|-----------|--------------|----------------|---------------|
| S2T | 141 | 29 | 20.6% |
| T2S | 521 | 29 | 5.6% |

The T2S direction asks the model to answer "NO_MATCH" for 94.4% of inputs. Both models answer NO_MATCH correctly for most of them (450-463 correct NO_MATCH answers), but the remaining errors outnumber the S2T errors.

## What T2S Does Well

- **Zero hallucinations** for both models: every proposed source is a real PDP field
- **High TN count:** 463 (Qwen) and 450 (GLM) unmapped targets correctly identified
- **High No-Match Precision:** 99.6% for both models when predicting NO_MATCH

## Cost

| Model | S2T Cost | T2S Cost | T2S Calls |
|-------|----------|----------|-----------|
| Qwen 3.8 27B | $1.33 | $1.93 | 521 |
| GLM-5.3-Flash | $0.07 | $0.11 | 521 |

T2S makes 521 calls (one per LIF target) against 141 for S2T, so it costs more per run.

## Conclusion

The **S2T direction (current approach) is better** for this task.

The T2S direction suffers from severe class imbalance. The models do not reliably answer "NO_MATCH" for the large majority of LIF fields that have no PDP source.

## Potential Improvements for T2S

If T2S were to be revisited:
1. **Calibrate the prompt** to emphasize that most targets have NO source
2. **Two-stage approach:** First filter to likely-mapped targets, then find sources
3. **Ensemble:** Use T2S for verification of S2T predictions only (not standalone)

## Run IDs

- `L-01_pdp_20261129-131613` (S2T)
- `L-01_t2s_pdp_20261129-132835` (T2S)
- `L-02_pdp_20261129-131612` (S2T)
- `L-02_t2s_pdp_20261129-132835` (T2S)


---

# Appendix I: Transform Expression Generation
**Summary:** Three of the four v2 models (Claude Haiku 5.5, Gemini 3.8 Flash and GPT-6.2 Sol) achieved a 100% full pass rate on all 56 transforms. Claude Sonnet 5.5 achieved 94.6%, with 2 syntax errors and 1 expression containing a non-approved function. Gemini 3.8 Flash was the fastest model (2.0s per transform). Claude Haiku 5.5 was the cheapest model ($0.024 for 56 transforms) and the slowest (4.3s per transform).

---

## What We Tested

**Research question:** Can LLMs generate executable JSONata expressions for data transformations, and can they be constrained to use only approved functions?

Experiment 1 tested whether AI can *identify* correct field mappings. This experiment tests whether AI can *write the code* that performs the transformation.

This report covers the November 2026 run. Prompts, data, the custom function library and validation are unchanged from the January 2026 study. All 8 runs used prompt v1.2.

### Test Setup

| Parameter | Value |
|-----------|-------|
| Models | Claude Haiku 5.5 (L-03), Gemini 3.8 Flash (L-05), Claude Sonnet 5.5 (L-06), GPT-6.2 Sol (L-08) |
| Access | Vercel AI Gateway, zero data retention, pinned host |
| Schemas | PDP (12 transforms), CDTL (44 transforms) |
| Temperature | 0.0 for Gemini 3.8 Flash; provider default for Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol (these models reject the temperature parameter) |
| Reasoning effort | low |
| Prompt version | v1.2 (with custom function constraints) |

### Custom Functions Provided

To prevent the model from generating large lookup tables or inventing non-existent functions, the prompt defines 5 helper functions that would exist in a production LIF pipeline:

| Function | Purpose | Example |
|----------|---------|---------|
| `$countryToISO(name)` | Country name → ISO code | `'United States'` → `'US'` |
| `$normalizeDate(str)` | Date → ISO8601 | `'01/15/2024'` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code → text | `'M'` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code → text | `'H'` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery code → text | `'O'` → `'Online'` |

The prompt instructed the model to use only built-in JSONata functions or these custom functions.

---

## Results Summary

### PDP Schema (12 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------|------|------------|----------|
| Claude Haiku 5.5 | 2 | 12 (100%) | **100%** | $0.004 | 35.0s | 2.92s |
| Gemini 3.8 Flash | 2 | 12 (100%) | **100%** | $0.012 | 25.0s | 2.09s |
| Claude Sonnet 5.5 | 3 | 10 (83.3%) | **83.3%** | $0.057 | 35.4s | 2.95s |
| GPT-6.2 Sol | 3 | 12 (100%) | **100%** | $0.031 | 31.4s | 2.62s |

### CDTL Schema (44 Transforms)

| Model | Tier | Syntax Valid | Functions Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------------|-----------|------|------------|----------|
| Claude Haiku 5.5 | 2 | 44 (100%) | 44 (100%) | **100%** | $0.020 | 208.5s | 4.74s |
| Gemini 3.8 Flash | 2 | 44 (100%) | 44 (100%) | **100%** | $0.043 | 87.5s | 1.99s |
| Claude Sonnet 5.5 | 3 | 44 (100%) | 43 (97.7%) | **97.7%** | $0.218 | 130.3s | 2.96s |
| GPT-6.2 Sol | 3 | 44 (100%) | 44 (100%) | **100%** | $0.100 | 100.7s | 2.29s |

### Combined Results (56 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Total Cost | Total Time |
|-------|------|--------------|-----------|------------|------------|
| Claude Haiku 5.5 | 2 | 56 (100%) | **100%** | $0.024 | 243.5s (4.1 min) |
| Gemini 3.8 Flash | 2 | 56 (100%) | **100%** | $0.055 | 112.5s (1.9 min) |
| Claude Sonnet 5.5 | 3 | 54 (96.4%) | **94.6%** | $0.275 | 165.7s (2.8 min) |
| GPT-6.2 Sol | 3 | 56 (100%) | **100%** | $0.131 | 132.1s (2.2 min) |

![Model Comparison](../exp2/outputs/v2/images/model_comparison.png)

*Figure 3: Side-by-side comparison of accuracy, cost and speed across the four v2 models.*

### Against Success Criteria

| Outcome | Threshold | Claude Haiku | Gemini Flash | Claude Sonnet | GPT-6.2 Sol |
|---------|-----------|--------------|--------------|---------------|-------------|
| Minimum viability | >60% syntax validity | ✅ 100% | ✅ 100% | ✅ 96.4% | ✅ 100% |
| Promising signal | >80% full pass rate | ✅ 100% | ✅ 100% | ✅ 94.6% | ✅ 100% |
| Strong result | >90% full pass rate | ✅ 100% | ✅ 100% | ✅ 94.6% | ✅ 100% |

All four models exceed all success thresholds.

---

## Hypothesis Verdicts

### H1: Can LLMs produce syntactically valid JSONata?

**Result: YES (96.4% to 100%)**

Three models produced valid syntax for all 56 transforms. Claude Sonnet 5.5 produced 2 syntax errors, both on PDP date fields; its CDTL syntax validity was 100%.

### H2: Can LLMs use only allowed functions?

**Result: YES (97.7% to 100% on CDTL; 100% on PDP)**

One expression out of 222 syntax-valid expressions across all runs called a non-approved function. Claude Sonnet 5.5 produced it on CDTL; the expression called `$toArray` 5 times. Claude Sonnet 5.5 therefore reached 53 of 54 syntax-valid expressions (98.1%) with only approved functions. The other three models achieved 100% function validity.

When constrained by the prompt, the models used:
- Built-in JSONata functions (`$lookup`, `$substring`, `$string`, `$exists`, etc.)
- Custom LIF functions (`$countryToISO`, `$genderToText`, `$ethnicityToText`, `$deliveryMethodToText`)

All four models called the custom functions on the same number of transforms: `$countryToISO` on 2, `$genderToText` on 1, `$ethnicityToText` on 1 and `$deliveryMethodToText` on 3. No model called `$normalizeDate`; the PDP date fields were converted with `$substring` concatenation instead.

### H3: Can valid expressions produce correct output?

**Result: NOT YET TESTED**

Execution testing against sample data was not performed in v2. This remains for future validation.

### H4: Do explanations aid human review?

**Result: QUALITATIVELY YES, with one exception**

All 224 predictions include an explanation. Claude Sonnet 5.5 returned the explanation text `placeholder` with a confidence value of 1 (on a 1 to 5 scale) for its 2 PDP expressions that failed syntax validation. The low confidence value coincided with the invalid output in both cases.

---

## Performance Analysis

![Speed vs Accuracy](../exp2/outputs/v2/images/speed_vs_accuracy.png)

*Figure 1: Speed vs accuracy trade-off. Bubble size represents total cost. Gemini 3.8 Flash and GPT-6.2 Sol achieve 100% full pass at the shortest average times. Claude Haiku 5.5 achieves 100% full pass at the longest average time.*

![Cost vs Accuracy](../exp2/outputs/v2/images/cost_vs_accuracy.png)

*Figure 2: Cost vs accuracy. Both Tier 2 models and one Tier 3 model (GPT-6.2 Sol) reach 100% full pass. Claude Sonnet 5.5 has the highest cost and the lowest full pass rate.*

### Speed Comparison

| Model | PDP Avg | CDTL Avg | Overall Avg | Relative Speed |
|-------|---------|----------|-------------|----------------|
| Gemini 3.8 Flash | 2.09s | 1.99s | 2.01s | 1.0x (fastest) |
| GPT-6.2 Sol | 2.62s | 2.29s | 2.36s | 1.2x |
| Claude Sonnet 5.5 | 2.95s | 2.96s | 2.96s | 1.5x |
| Claude Haiku 5.5 | 2.92s | 4.74s | 4.35s | 2.2x (slowest) |

Gemini 3.8 Flash was the fastest model overall (2.01s average per transform). Claude Haiku 5.5 was 2.2x slower than Gemini 3.8 Flash. The Claude Haiku 5.5 CDTL run had the longest single response in v2 (11.2s).

### Cost Comparison

| Model | Total Cost | Cost per Transform | Relative Cost |
|-------|------------|-------------------|---------------|
| Claude Haiku 5.5 | $0.024 | $0.0004 | 1.0x (cheapest) |
| Gemini 3.8 Flash | $0.055 | $0.0010 | 2.3x |
| GPT-6.2 Sol | $0.131 | $0.0023 | 5.4x |
| Claude Sonnet 5.5 | $0.275 | $0.0049 | 11.4x (most expensive) |

Claude Haiku 5.5 was the cheapest option. Claude Sonnet 5.5 cost 11.4x more than Claude Haiku 5.5.

### Cost-Accuracy Trade-off

| Model | Full Pass Rate | Cost | Value Score |
|-------|----------------|------|-------------|
| Claude Haiku 5.5 | 100% | $0.024 | **Best value** (100% full pass, lowest cost) |
| Gemini 3.8 Flash | 100% | $0.055 | Second (100% full pass, 2.3x cost, fastest) |
| GPT-6.2 Sol | 100% | $0.131 | Third (100% full pass, 5.4x cost) |
| Claude Sonnet 5.5 | 94.6% | $0.275 | Lowest (11.4x cost, lowest full pass rate) |

**Tier finding:** Model tier did not separate accuracy. Both Tier 2 models and one of the two Tier 3 models (GPT-6.2 Sol) reached 100%; Claude Sonnet 5.5 (Tier 3) reached 94.6%. With three of four models at 100%, the 56-transform benchmark no longer discriminates between those three models.

### Schema Difficulty

CDTL was not harder than PDP for any v2 model:

| Model | PDP Pass Rate | CDTL Pass Rate | Difference |
|-------|---------------|----------------|------------|
| Claude Haiku 5.5 | 100% | 100% | +0.0% |
| Gemini 3.8 Flash | 100% | 100% | +0.0% |
| Claude Sonnet 5.5 | 83.3% | 97.7% | +14.4% |
| GPT-6.2 Sol | 100% | 100% | +0.0% |

Claude Sonnet 5.5 was the only model with different pass rates across schemas, and it scored higher on CDTL than on PDP.

---

## Timing Analysis

### Total Processing Time

| Model | PDP | CDTL | Total | Notes |
|-------|-----|------|-------|-------|
| Gemini 3.8 Flash | 25.0s | 87.5s | **1.9 min** | Fastest overall and on each schema |
| GPT-6.2 Sol | 31.4s | 100.7s | 2.2 min | Second fastest |
| Claude Sonnet 5.5 | 35.4s | 130.3s | 2.8 min | Third |
| Claude Haiku 5.5 | 35.0s | 208.5s | **4.1 min** | 2.2x slower than Gemini 3.8 Flash |

**Production consideration:** All four models averaged under 5 seconds per transform. Gemini 3.8 Flash, GPT-6.2 Sol and Claude Sonnet 5.5 averaged under 3 seconds. Claude Haiku 5.5 averaged 4.74s on CDTL.

### Throughput

At the observed average time and cost per transform, processing a 500-field schema would take (linear extrapolation):

| Model | Estimated Time | Estimated Cost |
|-------|----------------|----------------|
| Gemini 3.8 Flash | ~17 minutes | ~$0.49 |
| GPT-6.2 Sol | ~20 minutes | ~$1.17 |
| Claude Sonnet 5.5 | ~25 minutes | ~$2.45 |
| Claude Haiku 5.5 | ~36 minutes | ~$0.21 |

---

## Failure Analysis

### Syntax Errors by Model

| Model | PDP Failures | CDTL Failures | Total | Primary Cause |
|-------|--------------|---------------|-------|---------------|
| Claude Haiku 5.5 | 0 | 0 | 0 | None |
| Gemini 3.8 Flash | 0 | 0 | 0 | None |
| Claude Sonnet 5.5 | 2 | 0 | 2 | Non-JSONata `as` binding syntax |
| GPT-6.2 Sol | 0 | 0 | 0 | None |

### Common Failure Patterns

**Pattern 1: Non-JSONata Variable Binding**

Both Claude Sonnet 5.5 syntax errors occurred on PDP date fields (`course_end_date` → `Course.courseEndDate`, `date_of_birth` → `Person.Birth.birthDate`). Both expressions bind a variable with an `as $d` clause, which is not JSONata syntax; JSONata binds variables with `:=`. The expressions are also incomplete: neither produces a formatted date.

```jsonata
# Generated by Claude Sonnet 5.5 (course_end_date); validator error: "Expected ), got as"
course_end_date ? (($string(course_end_date) ~> $trim()) as $d | $length($d) = 8) : null

# Generated by Claude Sonnet 5.5 (date_of_birth); validator error: "Syntax error: as"
date_of_birth ? ($string(date_of_birth) ~> $trim()) as $d ? null : null : null
```

The other three models produced valid expressions for the same fields. GPT-6.2 Sol used `:=` binding:

```jsonata
# Generated by GPT-6.2 Sol (course_end_date)
($d := $string(course_end_date ?? ''); $d = '' ? null : $substring($d, 0, 4) & '-' & $substring($d, 4, 2) & '-' & $substring($d, 6, 2))
```

**Pattern 2: Special Characters in Field Names**

Special characters in field names produced no failures in v2. All four models wrapped CDTL fields such as `@type`, `ceterms:sensoryCapabilityType` and `Learning Program` in backticks. The number of CDTL expressions containing backtick-quoted names was 13 (Claude Haiku 5.5), 10 (Gemini 3.8 Flash), 14 (Claude Sonnet 5.5) and 13 (GPT-6.2 Sol). Example:

```jsonata
# Generated by GPT-6.2 Sol (Credential.level)
$lookup({"Certificate":"Certificate","AssociateDegree":"Associate","BachelorDegree":"Bachelor","MasterDegree":"Master","DoctoralDegree":"Doctorate"}, Credential.`@type` ?? "") ?? null
```

### Function Hallucination (Claude Sonnet 5.5 Only)

Claude Sonnet 5.5 produced one expression with a non-approved function on CDTL (`AccreditedBy, ApprovedBy, recognizedBy, regulatedBy` → `Credential.Accreditation.accreditedBy`). This expression accounts for its 97.7% CDTL full pass rate with 100% syntax validity.

```jsonata
# Generated by Claude Sonnet 5.5; validator error: "Hallucinated functions: $toArray" (5 calls)
$exists(AccreditedBy) and $count($toArray(AccreditedBy)) > 0 ? $toArray(AccreditedBy)[0] : ($exists(ApprovedBy) ? $toArray(ApprovedBy)[0] : ($exists(recognizedBy) ? $toArray(recognizedBy)[0] : ($exists(regulatedBy) ? $toArray(regulatedBy)[0] : null)))
```

`$toArray` is not a JSONata built-in function and is not in the custom function library.

---

## Recommendations

### 1. Use Gemini 3.8 Flash for Interactive Applications

For real-time or interactive use cases, Gemini 3.8 Flash provides:
- 100% full pass rate on 56 transforms
- The shortest response times (2.01s average)
- Low cost ($0.055 for 56 transforms)
- No function hallucinations

### 2. Use Claude Haiku 5.5 for Batch Processing

For offline or batch processing where speed is not critical, Claude Haiku 5.5 provides:
- 100% full pass rate on 56 transforms
- The lowest cost ($0.024 for 56 transforms)
- No function hallucinations

GPT-6.2 Sol also reached 100% full pass at 2.36s average and $0.131 for 56 transforms.

### 3. Do Not Use Claude Sonnet 5.5 for This Task

Claude Sonnet 5.5 had the lowest full pass rate (94.6%) and the highest cost (11.4x Claude Haiku 5.5). It was the only v2 model with syntax errors or function hallucinations.

### 4. Field Name Quoting Guidance Is No Longer Required

The v1.2 system prompt contains no guidance on quoting field names with special characters, and no model produced a quoting error. Quoting guidance is not needed for these models.

### 5. Implement Execution Testing and Harder Test Cases

Three of four models reached 100% on syntax and function validity. Further discrimination between models requires:
1. Running expressions against sample source data
2. Comparing output to expected format
3. Testing null and edge case handling
4. Adding transforms beyond the 56 Gold-B mappings

---

## Cost Analysis

### Per-Schema Costs

| Model | PDP Cost | CDTL Cost | Total | Cost/Transform |
|-------|----------|-----------|-------|----------------|
| Claude Haiku 5.5 | $0.004 | $0.020 | $0.024 | $0.0004 |
| Gemini 3.8 Flash | $0.012 | $0.043 | $0.055 | $0.0010 |
| GPT-6.2 Sol | $0.031 | $0.100 | $0.131 | $0.0023 |
| Claude Sonnet 5.5 | $0.057 | $0.218 | $0.275 | $0.0049 |

### Projected Costs at Scale

Linear extrapolation from the observed cost per transform:

| Schema Size | Claude Haiku | Gemini Flash | GPT-6.2 Sol | Claude Sonnet |
|-------------|--------------|--------------|-------------|---------------|
| 100 fields | $0.04 | $0.10 | $0.23 | $0.49 |
| 500 fields | $0.21 | $0.49 | $1.17 | $2.45 |
| 1000 fields | $0.43 | $0.99 | $2.34 | $4.90 |

The projected cost for 1000 fields is under $5 for every model.

---

## Conclusions

1. **All tested models generate valid JSONata expressions.** Full pass rates ranged from 94.6% to 100%, exceeding all success thresholds.

2. **Tier did not predict accuracy.** Claude Haiku 5.5 (Tier 2), Gemini 3.8 Flash (Tier 2) and GPT-6.2 Sol (Tier 3) reached 100%. Claude Sonnet 5.5 (Tier 3) reached 94.6%.

3. **The custom functions approach limits hallucinations.** One expression out of 222 syntax-valid expressions (Claude Sonnet 5.5) called a non-approved function. The other three models achieved 100% function validity.

4. **Cost and speed trade-offs:**
   - Claude Haiku 5.5: cheapest ($0.024) and slowest (4.35s average)
   - Gemini 3.8 Flash: fastest (2.01s average) at 2.3x the cost of Claude Haiku 5.5
   - GPT-6.2 Sol: 100% full pass at 5.4x the cost of Claude Haiku 5.5
   - Claude Sonnet 5.5: most expensive (11.4x) with the lowest full pass rate

5. **Schema complexity no longer affects success rate.** No model scored lower on CDTL than on PDP. All models quoted special-character field names correctly.

6. **The benchmark is saturated for three models.** Execution testing and harder transforms are needed to separate them.

7. **Human review is still required.** Execution testing and semantic validation should precede production use.

---

*Report generated from 8 experiment runs:*
- *L-03_pdp_20261129-125405, L-03_cdtl_20261129-131536*
- *L-05_pdp_20261129-131536, L-05_cdtl_20261129-131537*
- *L-06_pdp_20261129-131535, L-06_cdtl_20261129-131537*
- *L-08_pdp_20261129-131535, L-08_cdtl_20261129-131537*

*Prompt version: v1.2 | Total experiments: 8 | Total transform generations: 224 (56 transforms × 4 models)*
*Full technical details: see DESIGN.md and README.md*
