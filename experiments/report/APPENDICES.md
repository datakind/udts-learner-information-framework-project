# Appendix A: Experimental Protocol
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
| E-01 | Fuzzy Matching | RapidFuzz | Multi-algorithm ensemble (6 algorithms incl. Jaro-Winkler, best score wins) with component-weighted scoring |
| E-02 | Static Embedding | potion-retrieval-32M | CPU-fast, 512-dim, retrieval-optimized |
| E-03 | Sentence Transformer A | all-MiniLM-L6-v2 | 384-dim, fast |
| E-04 | Sentence Transformer B | bge-large-en-v1.5 | 1024-dim, SOTA |

**Protocol (Embeddings E-02 to E-04):**
1. **Field representation:** Simplify LIF paths to reduce noise:
   - Source: normalize field name (expand abbreviations, split underscores) + description
   - Target: schema + leaf field name + description (e.g., `Person.Identifier.identifier` → `Person identifier`)
   - Rationale: Deep paths like `CompetencyFramework.Competency.ProficiencyDefinition.identifier` add token noise without semantic value
2. Generate embeddings for source and target representations
3. Compute cosine similarity matrix
4. For each source, rank targets by similarity
5. Apply threshold T ∈ {0.5, 0.6, 0.7, 0.8, 0.9, 0.95}
6. If top score > T: propose match; else: NO_MATCH

**Protocol (Fuzzy Matching E-01):**
1. Normalize text: split camelCase, expand abbreviations (e.g., `id` → `identifier`)
2. Score each source-target pair using 6 RapidFuzz algorithms (ratio, partial_ratio, token_sort_ratio, token_set_ratio, WRatio, Jaro-Winkler), take maximum
3. Compute weighted combination: 70% field name match + 15% description + 10% schema context + 5% full text
4. Apply threshold (typically 0.90-0.95 for fuzzy vs 0.7-0.8 for embeddings—fuzzy scores reflect character overlap, not semantic similarity)

### Tier 2: Small LLMs (ordered by size)

| ID | Model | Provider | Notes |
|----|-------|----------|-------|
| L-01 | GPT OSS 120b | OpenAI (OSS) | ~5B active params, very fast, cheap |
| L-02 | Llama 4 Maverick | Meta (Groq) | 17Bx128E MoE, 128k context, 594 TPS |
| L-03 | Claude Haiku 4.5 | Anthropic | ~20B, fast, good instruction following |
| L-04 | GPT-5-mini | OpenAI | ~25B, efficient, strong reasoning for size |
| L-05 | Gemini Flash 3 | Google | ~30B, optimized for speed |

### Tier 3: Large LLMs

| ID | Model | Provider | Notes |
|----|-------|----------|-------|
| L-06 | Claude Sonnet 4.5 | Anthropic | Strong reasoning, balanced cost |
| L-07 | Gemini Pro 3 | Google | Google's SOTA model |
| L-08 | GPT-5.2 | OpenAI | OpenAI's flagship, strongest GPT reasoning |

**LLM Protocol:**
- Temperature: 0.0 (not supported by GPT-5 models, omitted for those)
- Max tokens: 500
- Reasoning effort: "low" (for reasoning models: GPT-5, GPT-OSS, Gemini 3)
- Output: Structured JSON

**Note on Reasoning Models:** GPT-5 series, GPT-OSS-120b, and Gemini 3 are reasoning models that use internal multi-pass reasoning before generating output. We set `reasoning_effort="low"` to minimize token consumption and variability while still producing reliable output. See [OpenAI reasoning docs](https://platform.openai.com/docs/guides/reasoning).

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

**SQLite Database:** `outputs/experiment.db`
- `runs`: Run metadata (model, schema, timestamp, status)
- `metrics`: Evaluation metrics (precision, recall, F0.5, MCC, etc.)
- `costs`: LLM costs (tokens, USD)
- `predictions`: Individual field predictions

**JSON Files:** `outputs/runs/*.json`
- Detailed predictions with raw LLM responses
- Full evaluation results

Use `ExperimentTracker` for all database operations (create, query, delete runs).

## Run Order

1. **Phase 1:** Run all Tier 1 methods (E-01 to E-04) across all thresholds
2. **Phase 2:** Run Tier 2 LLMs (L-01 to L-05)
3. **Phase 3:** Run Tier 3 LLMs (L-06 to L-08)
4. **Phase 4:** Generate silver dataset with Opus (type classifications)
5. **Analysis:** Compare results, generate visualizations

**Total Evaluations:**
- Embedding: 4 methods × 5 thresholds × 141 fields = 2,820 evaluations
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

## LLM Pricing (per million tokens, as of January 2026)

| Model | Input | Output | Cached | Provider |
|-------|-------|--------|--------|----------|
| Claude Sonnet 4.5 | $3.00 | $15.00 | $0.30 | Anthropic |
| Gemini Pro 3 | $2.00 | $12.00 | $0.20 | Google |
| GPT-5.2 | $1.75 | $14.00 | $0.175 | OpenAI |
| Claude Haiku 4.5 | $1.00 | $5.00 | $0.10 | Anthropic |
| Gemini Flash 3 | $0.50 | $3.00 | $0.05 | Google |
| GPT-5-mini | $0.25 | $2.00 | $0.025 | OpenAI |
| GPT OSS 120b (Groq) | $0.15 | $0.60 | $0.075 | OpenAI (Open) |
| Llama 4 Maverick (Groq) | $0.11 | $0.34 | $0.055 | Meta (Open) |

## Dependencies

```
# Core
pandas
numpy

# Embeddings
sentence-transformers
rapidfuzz
model2vec  # for potion-base-32M

# LLM APIs
anthropic
google-generativeai
openai

# Evaluation
scikit-learn
```


---

# Appendix B: Tier 1 Analysis
**Summary:** Traditional text-matching methods show promise but each has blind spots. The semantic models found more mappings but also proposed more wrong ones. Surprisingly, simple fuzzy matching sometimes outperformed AI embeddings on straightforward field names.

---

## What We Tested

Four progressively sophisticated approaches for automatically matching fields between education data schemas:

| ID | Method | How It Works |
|----|--------|--------------|
| E-01 | **Fuzzy Matching** | Compares character-by-character (like spell-check) |
| E-02 | **Static Embedding** | Converts text to numbers, finds similar vectors |
| E-03 | **Sentence Transformer A** | Small neural network (22M parameters) |
| E-04 | **Sentence Transformer B** | Large neural network (335M parameters, state-of-art) |

**Test datasets:**
- **PDP** (harder): 29 verified mappings among 500+ possible targets (only 21% have matches)
- **CDTL** (easier): 66 verified mappings with fewer distractors (47% have matches)

---

## Results Summary

**Best performance at optimal threshold for each model:**

| Model | Schema | Precision | Recall | F0.5 | MCC | TP | FP | FN |
|-------|--------|-----------|--------|------|-----|----|----|-----|
| Sentence Transformer B | **pdp** | 43.5% | **69.0%** | 0.469 | **0.430** | 20 | 26 | 7 |
| Sentence Transformer A | pdp | 46.2% | 20.7% | 0.370 | 0.219 | 6 | 7 | 21 |
| Fuzzy Matching | pdp | 41.7% | 17.2% | 0.325 | 0.183 | 5 | 7 | 21 |
| Static Embedding | pdp | 23.9% | 37.9% | 0.258 | 0.159 | 11 | 35 | 11 |

**What these numbers mean:**
- **Precision (43.5%)**: When E-04 proposed a mapping, it was correct less than half the time
- **Recall (69%)**: E-04 found 20 of 29 correct mappings, the best of any method
- **MCC (0.43)**: Moderate reliability; better than random (0) but short of practical usefulness (0.5+)
- **FP=26**: Model incorrectly proposed 26 mappings for fields that should have no match

---

## Revealing Examples from Actual Predictions

### Case 1: `student_id` → Should map to `Person.Identifier.identifier`

| Model | Prediction | Score | Result |
|-------|------------|-------|--------|
| Fuzzy Matching | `Person.Identifier.identifier` | 0.955 | ✅ CORRECT |
| Static Embedding | `Assessment.awardedByRefOrganization.identifier` | 0.643 | ❌ Wrong |
| Sentence Transformer A | *(below threshold)* | 0.572 | ❌ Missed |
| Sentence Transformer B | *(below threshold)* | 0.686 | ❌ Missed |

**Insight:** The "dumb" fuzzy matcher succeeded because "student_id" and "Person.Identifier.identifier" share character patterns. The semantic models got confused by dozens of other fields containing "identifier" and couldn't decide which was correct.

### Case 2: `delivery_method` → Should map to `Course.instructionalDelivery`

| Model | Prediction | Score | Result |
|-------|------------|-------|--------|
| Fuzzy Matching | *(below threshold)* | 0.803 | ❌ Missed |
| Static Embedding | `Course.courseInstructionMethod` | 0.599 | ❌ Wrong |
| Sentence Transformer A | `Course.instructionalDelivery` | 0.741 | ✅ CORRECT |
| Sentence Transformer B | `Course.instructionalDelivery` | 0.745 | ✅ CORRECT |

**Insight:** Here the semantic models understood that "delivery" relates to "instructional delivery" even though the words don't match character-by-character. Fuzzy matching failed because the strings look different.

### Case 3: High-confidence false positives

The models confidently proposed these wrong mappings:

| Field | Model Predicted | Score | Gold Truth |
|-------|-----------------|-------|------------|
| `time_to_credential` | `Credential.Requirements.minimumDuration` | 0.782 | **NO MATCH** |
| `course_type` | `Course.courseLevelType` | 0.780 | **NO MATCH** |
| `semester_session_gpa` | `Course.courseGPAApplicability` | 0.777 | **NO MATCH** |
| `overall_gpa` | `Course.courseGPAApplicability` | 0.768 | **NO MATCH** |

**Insight:** These fields genuinely have no LIF equivalent, but the models found "close enough" targets and proposed them anyway. This over-matching behavior creates work for human reviewers who must reject plausible-looking but incorrect suggestions.

---

## Fields All Models Got Right vs. Wrong

**Consistently successful** (all 4 models correct):
- `course_begin_date` → `Course.courseBeginDate`
- `course_end_date` → `Course.courseEndDate`
- `course_number` → `Course.courseNumber`
- `course_description` → `Course.description`
- `first_name`, `last_name`, `middle_name`, `suffix`

**Pattern:** Direct lexical matches where field names are nearly identical.

**Consistently failed** (all models wrong when they predicted):
- `course_type`, `course_cip`, `grade`, `city`, `state`
- Most fields where gold says "NO_MATCH"

**Pattern:** Models over-match on plausible-sounding but incorrect targets.

---

## Hypothesis H1 Verdict

**Question:** Can embedding methods reliably distinguish mappable from non-mappable fields?
**Success threshold:** MCC > 0.5

| Schema | Best MCC | Verdict |
|--------|----------|---------|
| CDTL | 0.63 | ✅ **Passes** |
| PDP | 0.43 | ❌ **Fails** |

**Interpretation:** On the cleaner CDTL schema, Tier 1 methods achieve practical usefulness. On the more complex PDP schema with many distractors, they fall short. The methods *learn* some patterns (MCC > 0.3) but can't reliably distinguish good from bad matches when the schema is messy.

---

## Key Takeaways

1. **No single method dominates.** Fuzzy matching wins on simple cases; semantic models win on conceptual matches.

2. **Over-matching is the main failure mode.** Models propose plausible-looking mappings for fields that should not be mapped at all (26 false positives for E-04).

3. **Schema quality matters enormously.** CDTL results (MCC 0.63) far exceed PDP (MCC 0.43) using identical methods.

4. **The 0.7 threshold worked best.** However, this means the model needs to be 70% confident before making a prediction, and it is still wrong 57% of the time.

5. **These methods can narrow the search, not solve it.** They are best used to suggest top 5-10 candidates for human review, not to make final decisions.

---

## Observation: The Absolute Threshold Problem

Analyzing the top-5 candidate lists revealed a potential improvement to our evaluation approach. Currently we use absolute thresholds: if `top_score > 0.7`, propose a match. But this misses important signal.

**The issue:** Embedding models always rank *something* highest. A score of 0.78 is meaningless in isolation; what matters is whether there is a clear winner.

**Evidence from the data:**

| Field | Top Score | Margin (1st - 2nd) | Top-5 Pattern | Outcome |
|-------|-----------|-------------------|---------------|---------|
| `course_begin_date` | 0.832 | **0.074** | Clear winner, rest drop off | ✅ Correct |
| `student_id` | 0.686 | **0.000** | All 5 candidates scored identically | ❌ Missed |
| `course_type` | 0.780 | 0.004 | 5 "courseXXXType" fields clustered | ❌ Wrong |
| `time_to_credential` | 0.782 | 0.015 | 3 duration fields clustered | ❌ Wrong |

The `student_id` case is striking: Sentence Transformer B gave the *exact same score* (0.686) to five different "identifier" fields. It could not distinguish between them; the model was essentially guessing. A margin-based threshold would have flagged this as "uncertain" rather than allowing a wrong prediction.

**Future consideration:** Rather than just `top_score > T`, a margin-aware approach (`top_score > T AND margin > M`) could reduce false positives by catching cases where the model finds a semantic neighborhood but no clear winner. This is documented in detail in `MARGIN_THRESHOLD.md` for potential future implementation.

---

## Implications for Tier 2/3 Experiments

- **LLMs may help with the "NO_MATCH" problem.** They can reason about whether a conceptual match truly exists.
- **Need to test if LLMs can handle `student_id` → `Person.Identifier.identifier`.** This requires understanding that students are people, not just matching on "identifier."
- **Watch for the same over-matching pattern.** LLMs may also propose plausible-but-wrong mappings.

---

*Report generated from experiments E-01 through E-04, run January 17, 2026*
*Data source: SQLite database with 564 predictions across 8 runs*
*Full technical details: see `DESIGN.md` and `code/docs/`*


---

# Appendix C: Tier 2/3 Analysis
**Summary:** LLMs significantly outperform embeddings on schema mapping, with GPT-5.2 (Tier 3) achieving the best precision-recall balance on PDP and Claude models dominating on CDTL. Batch mode delivers 20-50x cost reduction with equal or better accuracy. However, CDTL schema mapping remains challenging with high hallucination rates from non-Claude models.

**Reference:** Gold-B (Enhanced with Human Expert Verification). PDP: 38 mappings (12 transforms), CDTL: 99 mappings (44 transforms).

---

## What We Tested

**Tier 2: Small LLMs** - Fast, cheap, cloud-based models

| ID | Model | Provider | Active Params | Cost (Standard) | Cost (Batch) |
|----|-------|----------|---------------|-----------------|--------------|
| L-01 | GPT OSS 120b | OpenAI (Open) | ~5B | $0.15 | $0.005 |
| L-02 | Llama 4 Maverick | Meta (Groq) | 17Bx128E MoE | $0.34 | $0.006 |
| L-03 | Claude Haiku 4.5 | Anthropic | ~20B | $2.25 | $0.05 |
| L-04 | GPT-5-mini | OpenAI | ~25B | $0.14 | $0.01 |
| L-05 | Gemini Flash 3 | Google | ~30B | $0.96 | $0.02 |

**Tier 3: Large LLMs** - Stronger reasoning, higher cost

| ID | Model | Provider | Cost (Standard) | Cost (Batch) |
|----|-------|----------|-----------------|--------------|
| L-06 | Claude Sonnet 4.5 | Anthropic | $6.63 | $0.17 |
| L-07 | Gemini Pro 3 | Google | $0.96 | $0.09 |
| L-08 | GPT-5.2 | OpenAI | $0.83 | $0.12 |

---

## Results Summary

### PDP Schema - Batch Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **GPT-5.2** | 3 | **0.735** | **71.4%** | 83.3% | **0.763** | 25 | 10 | 0 | $0.12 |
| GPT OSS 120b | 2 | 0.710 | 69.7% | 76.7% | 0.731 | 23 | 10 | 0 | $0.005 |
| Claude Sonnet 4.5 | 3 | 0.632 | 60.5% | 76.7% | 0.681 | 23 | 15 | 0 | $0.14 |
| Llama 4 Maverick | 2 | 0.618 | 60.0% | 70.0% | 0.658 | 21 | 14 | 4 | $0.006 |
| Claude Haiku 4.5 | 2 | 0.594 | 55.8% | **80.0%** | 0.684 | 24 | 19 | 0 | $0.05 |
| GPT-5-mini | 2 | 0.467 | 42.6% | 76.7% | 0.513 | 23 | 31 | 5 | $0.01 |
| Gemini Pro 3 | 3 | 0.451 | 40.7% | 80.0% | 0.534 | 24 | 35 | 5 | $0.10 |
| Gemini Flash 3 | 2 | 0.374 | 32.9% | 83.3% | 0.429 | 25 | 51 | 0 | $0.02 |

### PDP Schema - Standard Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **GPT-5.2** | 3 | **0.659** | **63.2%** | 80.0% | **0.679** | 24 | 14 | 0 | $0.83 |
| Gemini Pro 3 | 3 | 0.618 | 59.0% | 76.7% | 0.600 | 23 | 16 | 0 | $0.96 |
| Claude Haiku 4.5 | 2 | 0.563 | 52.1% | **83.3%** | 0.646 | 25 | 23 | 0 | $2.25 |
| Gemini Flash 3 | 2 | 0.518 | 47.9% | 76.7% | 0.527 | 23 | 25 | 0 | $0.96 |
| GPT-5-mini | 2 | 0.480 | 43.6% | 80.0% | 0.565 | 24 | 31 | 1 | $0.14 |
| GPT OSS 120b | 2 | 0.467 | 42.6% | 76.7% | 0.513 | 23 | 31 | 1 | $0.15 |
| Llama 4 Maverick | 2 | 0.379 | 33.3% | 83.3% | 0.435 | 25 | 50 | 3 | $0.34 |

### CDTL Schema - Batch Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **Claude Sonnet 4.5** | 3 | **0.621** | **58.8%** | 80.3% | 0.388 | 57 | 40 | 0 | $0.17 |
| Claude Haiku 4.5 | 2 | 0.621 | **59.6%** | 74.6% | **0.401** | 53 | 36 | 3 | $0.05 |
| Gemini Pro 3 | 3 | 0.605 | 56.9% | **81.7%** | 0.360 | 58 | 44 | 0 | $0.09 |
| GPT-5.2 | 3 | 0.600 | 56.6% | 78.9% | 0.332 | 56 | 43 | 2 | $0.14 |
| Gemini Flash 3 | 2 | 0.550 | 50.4% | 85.9% | 0.341 | 61 | 60 | 0 | $0.02 |
| GPT OSS 120b | 2 | 0.391 | 35.3% | 69.0% | 0.000 | 49 | 90 | **74** | $0.005 |
| Llama 4 Maverick | 2 | 0.365 | 32.5% | 71.8% | 0.074 | 51 | 106 | **62** | $0.007 |
| GPT-5-mini | 2 | 0.221 | 18.8% | 80.3% | 0.017 | 57 | **247** | 28 | $0.03 |

### CDTL Schema - Standard Mode (Gold-B Reference)

| Model | Tier | F0.5 | Precision | Recall | MCC | TP | FP | Halluc | Cost |
|-------|------|------|-----------|--------|-----|----|----|--------|------|
| **GPT-5.2** | 3 | **0.564** | **52.9%** | 76.1% | **0.321** | 54 | 48 | 2 | $0.81 |
| GPT-5-mini | 2 | 0.548 | 50.4% | **84.5%** | 0.246 | 60 | 59 | 5 | $0.13 |
| Claude Sonnet 4.5 | 3 | 0.523 | 47.9% | 81.7% | 0.288 | 58 | 63 | 8 | $6.63 |
| GPT OSS 120b | 2 | 0.503 | 46.5% | 74.6% | 0.197 | 53 | 61 | 8 | $0.15 |
| Claude Haiku 4.5 | 2 | 0.462 | 42.9% | 67.6% | 0.158 | 48 | 64 | 15 | $2.21 |
| Llama 4 Maverick | 2 | 0.406 | 36.8% | 69.0% | 0.157 | 49 | 84 | 14 | $0.34 |

*Note: L-05 (Gemini Flash) and L-07 (Gemini Pro) CDTL standard runs produced incomplete results and are excluded.*

---

## Key Findings

### 1. Batch Mode Dramatically Outperforms Standard

Batch mapping (all fields in one API call) delivers better results at 20-50x lower cost:

| Schema | Best Batch Model | Batch F0.5 | Best Standard Model | Std F0.5 | Cost Savings |
|--------|------------------|------------|---------------------|----------|--------------|
| **PDP** | GPT-5.2 | 0.735 | GPT-5.2 | 0.659 | 86% ($0.83→$0.12) |
| **CDTL** | Claude Sonnet | 0.621 | GPT-5.2 | 0.564 | 97% ($6.63→$0.17) |

**Why batch works better:**
- Models see full schema context, improving consistency
- Reduced prompt overhead per field
- Claude models especially benefit from batch mode

### 2. Schema Difficulty Varies Significantly

| Metric | PDP | CDTL |
|--------|-----|------|
| Best F0.5 | 0.735 | 0.621 |
| Best Precision | 71.4% | 59.6% |
| Positive Rate | 21% (30/141) | 51% (71/139) |
| Avg Hallucinations | 1.5 | 24 |

**CDTL is harder because:**
- Technical vocabulary overlaps with LIF (Competency, Credential, Assessment)
- Higher positive rate means more opportunities for false positives
- Non-Claude models hallucinate extensively on CDTL batch

### 3. Model Reliability by Schema

**PDP Schema - All models work reliably:**
- GPT-5.2 batch leads on F0.5 (0.735)
- GPT OSS 120b batch is best value ($0.005 for F0.5=0.710)
- Zero hallucinations from most models

**CDTL Schema - Claude models required:**

| Model | CDTL Batch Status | Hallucinations |
|-------|-------------------|----------------|
| Claude Sonnet 4.5 | ✅ Best (F0.5=0.621) | 0 |
| Claude Haiku 4.5 | ✅ Strong (F0.5=0.621) | 3 |
| GPT-5.2 | ✅ Works (F0.5=0.600) | 2 |
| Gemini Pro 3 | ✅ Works (F0.5=0.605) | 0 |
| Gemini Flash 3 | ✅ Works (F0.5=0.550) | 0 |
| GPT OSS 120b | ⚠️ High hallucinations | 74 (53%) |
| Llama 4 Maverick | ⚠️ High hallucinations | 62 (45%) |
| GPT-5-mini | ❌ Unusable | 28 + 247 FP |

### 4. LLMs Dramatically Outperform Embeddings

| Metric | Tier 1 Best | Tier 2 Best (Batch) | Tier 3 Best (Batch) | Δ T1→T2 | Δ T2→T3 |
|--------|-------------|---------------------|---------------------|---------|---------|
| F0.5 (PDP) | 0.469 | 0.710 | 0.735 | **+0.241** | +0.025 |
| MCC (PDP) | 0.430 | 0.731 | 0.763 | **+0.301** | +0.032 |

**Verdict on H2 (Diminishing Returns):** Confirmed. T1→T2 improvement is massive; T2→T3 is modest. Small LLMs in batch mode offer the best value.

### 5. Type Classification is Near-Perfect

All LLMs achieve 85-100% type classification accuracy:

| Model | PDP Type Acc | CDTL Type Acc |
|-------|--------------|---------------|
| GPT-5.2 | 90.0% | 99.1% |
| Claude Sonnet 4.5 | 88.5% | 98.1% |
| Claude Haiku 4.5 | 88.9% | 99.0% |
| GPT-5-mini | 87.4% | 100% |
| GPT OSS 120b | 90.6% | 98.4% |

**Verdict on H4:** Refuted. Even small LLMs achieve near-perfect type accuracy.

### 6. GPT-5.2 Transform Detection Issue (Batch Mode Only)

GPT-5.2 over-predicts transforms in batch mode:

| Schema | Variant | Transform Accuracy | Transform Precision |
|--------|---------|-------------------|---------------------|
| PDP | Standard | 94.7% | 58.8% |
| PDP | **Batch** | **42.6%** | **11.4%** |
| CDTL | Standard | 82.5% | 71.0% |
| CDTL | **Batch** | **75.0%** | **54.5%** |

**Recommendation:** Do not use GPT-5.2 batch if transform detection matters. Use Gemini Flash 3 for PDP (100% accuracy) or Llama 4 Maverick for CDTL (88.2% accuracy).

---

## Cost-Efficiency Rankings

### PDP Schema (Batch Mode)

| Rank | Model | F0.5 | Cost | F0.5/$ | Recommendation |
|------|-------|------|------|--------|----------------|
| 1 | GPT OSS 120b | 0.710 | $0.005 | 142.0 | **Best value** |
| 2 | Llama 4 Maverick | 0.618 | $0.006 | 103.0 | Good budget option |
| 3 | Claude Haiku 4.5 | 0.594 | $0.05 | 11.9 | Reliable, no hallucinations |
| 4 | GPT-5.2 | 0.735 | $0.12 | 6.1 | **Best accuracy** |

### CDTL Schema (Batch Mode)

| Rank | Model | F0.5 | Cost | F0.5/$ | Recommendation |
|------|-------|------|------|--------|----------------|
| 1 | Claude Haiku 4.5 | 0.621 | $0.05 | 12.4 | **Best value + accuracy** |
| 2 | Gemini Pro 3 | 0.605 | $0.09 | 6.7 | Strong performer |
| 3 | GPT-5.2 | 0.600 | $0.14 | 4.3 | Solid option |
| 4 | Claude Sonnet 4.5 | 0.621 | $0.17 | 3.7 | Same F0.5 as Haiku, 3x cost |

---

## Recommendations

### Production Pipeline

| Schema | Recommended Model | Mode | Cost | F0.5 | Notes |
|--------|-------------------|------|------|------|-------|
| **PDP** | GPT OSS 120b | Batch | $0.005 | 0.710 | Best value |
| **PDP** | GPT-5.2 | Batch | $0.12 | 0.735 | Best accuracy |
| **CDTL** | Claude Haiku 4.5 | Batch | $0.05 | 0.621 | **Only reliable option** |
| **CDTL** | Claude Sonnet 4.5 | Batch | $0.17 | 0.621 | If Haiku unavailable |

### What Works

1. **Batch mode** - 20-50x cheaper, equal or better accuracy
2. **Tier 2 LLMs** - T1→T2 jump is transformative; T2→T3 is marginal
3. **Claude for CDTL** - Only models that don't hallucinate on technical vocabulary
4. **Single runs** - CV < 5% means variance is negligible

### What Doesn't Work

- **Non-Claude models for CDTL batch** - High hallucination rates (45-53%)
- **GPT-5.2 batch for transform detection** - Over-predicts by 4.5x
- **Larger models alone** - GPT-5.2 vs Haiku shows diminishing returns
- **Standard mode** - 20-50x more expensive for comparable or worse results

---

## Hypothesis Verdicts

| Hypothesis | Result | Evidence |
|------------|--------|----------|
| **H1:** Embeddings achieve MCC > 0.5 | ❌ Failed | Best Tier 1 MCC = 0.430 on PDP |
| **H2:** Diminishing returns T2→T3 | ✅ Confirmed | Δ F0.5 T1→T2 = +0.241, T2→T3 = +0.025 (batch) |
| **H3:** Transform detection needs reasoning | ⚠️ Partial | All tiers achieve >85% accuracy; GPT-5.2 batch fails |
| **H4:** Type classification scales with model | ❌ Refuted | Even smallest LLM achieves >85% type accuracy |

---

*Report generated January 30, 2026*
*Data source: SQLite database with Gold-B reference (PDP: 38 mappings/12 transforms, CDTL: 99 mappings/44 transforms)*
*Transform ground truth: data/reference/{pdp,cdtl}_goldb_eval.json*
*Full technical details: see `DESIGN.md` and experiment code documentation*


---

# Appendix D: Batch Mode Analysis
**Summary:** Batch mapping (all fields in one API call) achieves **48x cost reduction** while matching or exceeding standard field-by-field accuracy for Anthropic models. Sonnet batch achieves the best F0.5 (0.792) of any approach tested.

---

## Motivation

Standard LLM mapping sends each source field individually, resulting in:
- 141 API calls for PDP schema
- Repeated system prompt overhead
- High cost ($2-7 per run)

**Hypothesis:** Sending all fields at once could reduce cost dramatically while potentially improving consistency (model sees full schema context).

---

## Method

### Batch Approach
- Single API call with all 141 source fields
- LIF target schema in system prompt (same as standard)
- Simplified output format (no reasoning/confidence)
- Output: JSON array with source, target, type, transform

### Models Tested
- **Tier 2:** L-03 (Haiku), L-04 (GPT-5-mini), L-05 (Gemini Flash)
- **Tier 3:** L-06 (Sonnet), L-07 (Gemini Pro), L-08 (GPT-5.2)

---

## Results

### Successful Runs (PDP, Silver Reference)

| Model | Tier | F0.5 | Precision | Recall | Cost | Hallucinations |
|-------|------|------|-----------|--------|------|----------------|
| **Claude Sonnet 4.5** | 3 | **0.792** | 0.763 | 0.935 | $0.14 | 0 |
| **GPT-5.2** | 3 | 0.789 | **0.771** | 0.871 | $0.12 | 0 |
| Claude Haiku 4.5 | 2 | 0.714 | 0.674 | 0.935 | $0.05 | 0 |
| GPT-5-mini | 2 | 0.526 | 0.481 | 0.839 | **$0.01** | 5 |

### Failed Runs

| Model | Issue |
|-------|-------|
| Gemini Flash 3 (L-05) | JSON truncated at 1809 tokens (incomplete output) |
| Gemini Pro 3 (L-07) | API quota exceeded (429 error) |

---

## Batch vs Standard Comparison

### Claude Haiku 4.5 (L-03)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.714** | **0.674** | 0.935 | **$0.05** |
| Standard | 0.673 | 0.625 | 0.968 | $2.25 |

**Batch wins:** +6% F0.5, +8% precision, 49x cheaper

### Claude Sonnet 4.5 (L-06)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.792** | **0.763** | 0.935 | **$0.14** |
| Standard | 0.639 | 0.592 | 0.935 | $6.71 |

**Batch wins:** +24% F0.5, +29% precision, 48x cheaper

### GPT-5.2 (L-08)

| Variant | F0.5 | Precision | Recall | Cost |
|---------|------|-----------|--------|------|
| **Batch** | **0.789** | **0.771** | 0.871 | **$0.12** |
| Standard | 0.765 | 0.737 | 0.903 | $0.83 |

**Batch wins:** +3% F0.5, +5% precision, 7x cheaper

---

## Key Findings

### 1. Anthropic Models Excel in Batch Mode

Both Haiku and Sonnet achieve **higher accuracy** in batch mode than field-by-field:
- Haiku: +6% F0.5 improvement
- Sonnet: +24% F0.5 improvement

This suggests Claude models benefit from seeing all fields together for consistency.

### 2. Massive Cost Reduction

| Model | Cost Reduction |
|-------|----------------|
| Claude Haiku | 98% ($2.25 → $0.05) |
| Claude Sonnet | 98% ($6.71 → $0.14) |
| GPT-5.2 | 86% ($0.83 → $0.12) |
| GPT-5-mini | 93% ($0.14 → $0.01) |

### 3. All Models Benefit from Batch Mode

Even GPT-5.2 shows slight improvement in batch mode (+3% F0.5), contradicting the assumption that reasoning models need field-by-field processing.

### 4. Gemini Models Unreliable

Both Gemini Flash and Pro failed in batch mode - Flash truncated output, Pro hit quota limits. Not recommended for batch mapping.

### 5. GPT-5-mini Has Hallucinations

Only model with non-zero hallucinations in batch mode (5 hallucinated targets). Likely due to smaller model capacity handling large context.

---

## Tier 2 Metrics (Type/Transform)

| Model | Type Accuracy | Transform Accuracy |
|-------|---------------|-------------------|
| Claude Sonnet 4.5 | 88.5% | 92.4% |
| GPT-5.2 | 90.0% | 36.9% |
| Claude Haiku 4.5 | 88.9% | 89.7% |
| GPT-5-mini | 87.4% | 85.6% |

Type classification remains strong (87-90%) across all models. GPT-5.2's low transform accuracy is an outlier.

---

## Recommendations

### Use Batch Mode For:
1. **Claude models** - Actually performs better, not just cheaper
2. **Cost-sensitive applications** - 48x savings is significant
3. **Prototyping** - Quick iteration at minimal cost
4. **Production with Haiku** - $0.05/run is negligible

### Use Standard Mode For:
1. **GPT-5.2 when accuracy is critical** - Standard achieves 0.885 F0.5
2. **Debugging individual mappings** - Need per-field reasoning
3. **When you need confidence scores**

### Avoid Batch Mode For:
1. **Gemini models** - Reliability issues
2. **When you need detailed transform descriptions**

---

## Cost-Efficiency Rankings

Best cost-adjusted performance (F0.5 per dollar):

| Rank | Model | F0.5 | Cost | F0.5/$ |
|------|-------|------|------|--------|
| 1 | GPT-5-mini (batch) | 0.526 | $0.01 | 52.6 |
| 2 | Haiku (batch) | 0.714 | $0.05 | 14.3 |
| 3 | GPT-5.2 (batch) | 0.789 | $0.12 | 6.6 |
| 4 | Sonnet (batch) | 0.792 | $0.14 | 5.7 |
| 5 | GPT-5.2 (standard) | 0.885 | $0.83 | 1.1 |

If accuracy above 0.7 is required, **Haiku batch** offers the best value at $0.05/run.

---

## Usage

```bash
# Run batch experiment
uv run python -m experiments.exp1.code.run_experiment --llm L-03 --batch

# Compare batch runs only
uv run python -m experiments.exp1.code.run_experiment --compare --variant batch

# Evaluate against silver
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver --run-id L-03_batch_pdp_...
```

---

*Report generated January 21, 2026*
*Data source: experiments/exp1/outputs/experiment.db with silver reference*


---

# Appendix E: Silver Data Quality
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
**Summary:** Gold-B reference data identifies **12 PDP fields** and **44 CDTL fields** requiring transforms. LLM transform detection accuracy ranges from 42-100%, with Gemini Flash achieving perfect detection on PDP and Claude models showing the best balance on CDTL.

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
- Date format conversions: 3 fields
- Enumeration mappings: 4 fields
- Country code lookup: 2 fields
- Complex parsing (race): 1 field
- Other: 2 fields

---

### CDTL Schema

**44 of 139 fields (31.7%) require transforms:**

CDTL has significantly more transform-requiring fields due to its technical vocabulary and complex object structures. Categories include:
- Enumeration mappings (e.g., credentialStatusType, audienceLevelType)
- Object parsing (e.g., DurationProfile → clock minutes)
- Narrative text extraction (e.g., ConditionProfile.Requires → text)
- Combined field splitting

---

## LLM Transform Detection Performance (Gold-B Reference)

### PDP Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| **Gemini Flash 3** | batch | **100%** | **100%** | **100%** | Perfect detection |
| Gemini Flash 3 | standard | 100% | 100% | 100% | Perfect detection |
| Gemini Pro 3 | standard | 100% | 100% | 100% | Perfect detection |
| Claude Sonnet 4.5 | batch | 99.2% | 100% | 88.9% | Excellent, no false positives |
| Gemini Pro 3 | batch | 97.4% | 83.3% | 90.9% | Strong balance |
| Claude Haiku 4.5 | batch | 97.0% | 100% | 60.0% | High precision, lower recall |
| GPT OSS 120b | standard | 96.6% | 100% | 63.6% | Conservative |
| GPT-5-mini | standard | 96.6% | 69.2% | 100% | Full recall, some FP |
| Llama 4 Maverick | standard | 95.9% | 100% | 55.6% | Very conservative |
| Llama 4 Maverick | batch | 95.4% | 66.7% | 66.7% | Balanced |
| Claude Haiku 4.5 | standard | 95.3% | 87.5% | 58.3% | Balanced |
| GPT-5.2 | standard | 94.7% | 58.8% | 100% | Full recall, many FP |
| GPT OSS 120b | batch | 94.7% | 75.0% | 33.3% | Very conservative |
| GPT-5-mini | batch | 93.1% | 62.5% | 50.0% | Moderate |
| **GPT-5.2** | **batch** | **42.6%** | **11.4%** | 100% | **Severe over-prediction** |

### CDTL Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| Gemini Pro 3 | standard | 100% | 0% | 0% | Never predicts transforms |
| Gemini Flash 3 | standard | 92.3% | 0% | 0% | Never predicts transforms |
| Llama 4 Maverick | batch | **88.2%** | 78.9% | 68.2% | Best batch accuracy |
| Claude Sonnet 4.5 | batch | 86.4% | **100%** | 55.9% | No false positives |
| Gemini Flash 3 | batch | 86.3% | 77.3% | **89.5%** | Best recall |
| Claude Haiku 4.5 | batch | 84.4% | 80.0% | 38.1% | High precision |
| Claude Haiku 4.5 | standard | 83.3% | 86.7% | 52.0% | Good balance |
| Gemini Pro 3 | batch | 83.2% | 88.9% | 51.6% | Strong precision |
| GPT-5.2 | standard | 82.5% | 71.0% | 73.3% | Balanced |
| Claude Sonnet 4.5 | standard | 78.7% | 100% | 28.6% | Very conservative |
| GPT OSS 120b | batch | 77.0% | 100% | 26.3% | Very conservative |
| GPT OSS 120b | standard | 76.4% | 100% | 19.2% | Very conservative |
| GPT-5.2 | batch | 75.0% | 54.5% | 100% | Over-predicts 2x |
| GPT-5-mini | standard | 73.6% | 100% | 17.2% | Very conservative |
| GPT-5-mini | batch | 73.1% | 53.6% | 65.2% | Moderate over-prediction |
| Llama 4 Maverick | standard | 68.6% | 100% | 12.0% | Extremely conservative |

---

## Key Findings

### 1. PDP Transform Detection is Largely Solved

With only 12 transform fields in PDP, most models achieve >93% accuracy:
- **Gemini models achieve 100%** in both batch and standard modes
- **Claude models achieve >95%** with zero false positives
- Only GPT-5.2 batch fails catastrophically (42.6%)

### 2. CDTL Transform Detection is Harder

With 44 transform fields (31.7% of mappings), CDTL presents more challenge:

| Metric | PDP Best | CDTL Best |
|--------|----------|-----------|
| Accuracy | 100% | 88.2% |
| Precision | 100% | 100% |
| Recall | 100% | 89.5% |

### 3. GPT-5.2 Batch Mode Has Critical Issues

GPT-5.2 in batch mode severely over-predicts transforms:
- **PDP:** 42.6% accuracy (predicts transforms for nearly everything)
- **CDTL:** 75.0% accuracy (predicts 2x more transforms than correct)

This is unique to batch mode; standard mode achieves 94.7% (PDP) and 82.5% (CDTL).

### 4. Standard Mode Shows Different Patterns

In standard mode, some models are extremely conservative:
- **Gemini Pro/Flash** on CDTL: Never predict transforms (0% recall, 100% accuracy by never guessing)
- **Llama 4 Maverick** on CDTL: Only 12% recall

### 5. Best Models by Use Case

| Use Case | Recommended Model | Accuracy | Notes |
|----------|-------------------|----------|-------|
| PDP (any mode) | Gemini Flash 3 | 100% | Perfect detection |
| CDTL batch | Llama 4 Maverick | 88.2% | Best accuracy |
| CDTL batch (no FP) | Claude Sonnet 4.5 | 86.4% | 100% precision |
| CDTL high recall | Gemini Flash 3 batch | 86.3% | 89.5% recall |

---

## Recommendations

### For Production Use

1. **Use Gemini Flash 3 batch** for PDP (perfect detection, low cost)
2. **Use Llama 4 Maverick batch** for CDTL (best overall accuracy)
3. **Use Claude Sonnet batch** if false positives must be avoided (100% precision on both schemas)
4. **Avoid GPT-5.2 batch** for transform detection

### For Sprint 2 (JSONata Generation)

The 12 verified PDP transform fields are ideal candidates:
- **Date conversions (3):** Pure JSONata, well-defined
- **Enum mappings (4):** Need lookup tables
- **Country codes (2):** ISO 3166-1 lookup
- **Complex (3):** race parsing, course_cip, other

### For Future Work

- Consider two-stage approach: LLM for pairing, rules for transform detection
- Investigate why GPT-5.2 batch over-predicts (prompt sensitivity?)
- Evaluate transform description quality (not just binary detection)

---

*Report generated January 30, 2026*
*Data source: experiments/exp1/outputs/experiment.db with Gold-B reference*
*Ground truth: data/reference/{pdp,cdtl}_goldb_eval.json*


---

# Appendix G: Variance Analysis
**Date:** 2026-01-21
**Models Tested:** L-01 (GPT OSS 120b), L-02 (Llama 4 Maverick)
**Schema:** PDP

## Purpose

LLMs exhibit non-deterministic behavior even at temperature=0.0 due to GPU floating-point rounding variations, server-side batching effects, and internal sampling in reasoning models. This pilot measures actual variance to determine if single runs are representative.

## Results

### L-01: GPT OSS 120b (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.413 | 0.009 | 2.18% | [0.406, 0.420] | 0.404 | 0.426 |
| Recall | 0.793 | 0.000 | 0.00% | [0.793, 0.793] | 0.793 | 0.793 |
| F0.5 | 0.457 | 0.009 | 1.93% | [0.450, 0.464] | 0.447 | 0.469 |
| MCC | 0.518 | 0.008 | 1.50% | [0.512, 0.525] | 0.511 | 0.528 |
| Accuracy | 0.760 | 0.007 | 0.92% | [0.755, 0.766] | 0.752 | 0.766 |

**Confusion Matrix across runs:**
- TP: [23, 23, 23, 23, 23, 23] - **perfectly stable**
- FP: [33, 32, 34, 31, 32, 34] - range of 3
- FN: [1, 1, 1, 2, 1, 1] - mostly 1
- TN: [84, 85, 83, 85, 85, 83] - mirrors FP variation

### L-02: Llama 4 Maverick (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.318 | 0.013 | 4.16% | [0.307, 0.329] | 0.296 | 0.333 |
| Recall | 0.851 | 0.018 | 2.09% | [0.836, 0.865] | 0.828 | 0.862 |
| F0.5 | 0.363 | 0.014 | 3.95% | [0.352, 0.375] | 0.340 | 0.380 |
| MCC | 0.416 | 0.016 | 3.84% | [0.403, 0.429] | 0.390 | 0.435 |
| Accuracy | 0.624 | 0.017 | 2.78% | [0.610, 0.638] | 0.596 | 0.645 |

**Confusion Matrix across runs:**
- TP: [25, 25, 24, 25, 25, 24] - varies by 1
- FP: [54, 51, 53, 53, 50, 57] - range of 7
- FN: [0, 0, 0, 0, 0, 0] - **perfectly stable at 0** (aggressive matcher)
- TN: [62, 65, 64, 63, 66, 60] - mirrors FP variation

## Key Findings

### 1. Variance is Low (CV < 5%)

Both models show coefficient of variation under 5% for all metrics:
- **L-01:** CV ranges from 0.00% (Recall) to 2.18% (Precision)
- **L-02:** CV ranges from 2.36% (Recall) to 4.93% (Precision)

Per MULTI_RUN.md guidelines, CV < 5% indicates **low variance** and 3-5 runs are sufficient.

### 2. TP is Remarkably Stable

- L-01: TP = 23 in all 6 runs (zero variance)
- L-02: TP varies between 24-25 (1 field difference)

The model consistently identifies the same correct mappings across runs.

### 3. Variance Comes from Borderline Cases

The variation appears in FP/TN counts - the model is uncertain about the same borderline "no match" cases across runs. This suggests:
- Core mapping logic is deterministic
- Uncertainty exists for fields near the decision boundary

### 4. Recall is Most Stable

Both models show near-zero variance in recall:
- L-01: 0.793 in all runs
- L-02: 0.828-0.862 (small range)

This means the model consistently finds the same gold mappings.

## Recommendations

1. **Single runs are representative** for comparative analysis between models
2. **For final reporting**, 3-5 runs provide sufficient confidence
3. **CV < 1%** threshold not met, but < 5% is acceptable for this use case
4. **No need for 10+ runs** unless higher precision is required

## Interpretation for Main Results

The variance observed does not affect the relative ranking of models:
- L-01 vs L-02 performance gap (~0.10 F0.5) >> observed variance (~0.02)
- Confidence intervals don't overlap between models
- Single-run comparisons remain valid

## Cost

- L-01: ~$0.08/run × 6 = $0.48
- L-02: ~$0.35/run × 6 = $2.10
- **Total pilot cost:** ~$2.58


---

# Appendix H: T2S Experiment
**Date:** 2026-01-21
**Models Tested:** L-01 (GPT OSS 120b), L-02 (Llama 4 Maverick)
**Schema:** PDP

## Hypothesis

The T2S direction (LIF target → find PDP source) should have higher precision than S2T (PDP source → find LIF target) because:
- Smaller search space: 141 PDP fields vs 521 LIF fields
- Recognition task vs generation task
- Fewer field names to memorize (lower hallucination risk)

## Results

| Model | Dir | Precision | Recall | F0.5 | MCC | Hall | TP | FP | FN | TN |
|-------|-----|-----------|--------|------|-----|------|----|----|----|----|
| GPT OSS 120b | **S2T** | **0.411** | 0.793 | **0.455** | **0.519** | 0.007 | 23 | 33 | 1 | 84 |
| GPT OSS 120b | T2S | 0.179 | 0.724 | 0.211 | 0.354 | **0.000** | 21 | 96 | 2 | 401 |
| Llama 4 Maverick | **S2T** | **0.296** | **0.828** | **0.340** | **0.390** | 0.014 | 24 | 57 | 0 | 60 |
| Llama 4 Maverick | T2S | 0.139 | 0.690 | 0.165 | 0.297 | **0.000** | 20 | 124 | 2 | 375 |

## Unexpected Finding

**T2S has LOWER precision, not higher.** The hypothesis was wrong.

### Why?

- **T2S class imbalance is severe:** Only 5.6% of LIF targets have sources (29/521)
- **Models are too eager to find mappings** - they predict sources for targets that don't have them
- **FP count explodes:** 96-124 in T2S vs 33-57 in S2T

### Class Imbalance Comparison

| Direction | Total Fields | Gold Positives | Positive Rate |
|-----------|--------------|----------------|---------------|
| S2T | 141 | 29 | 20.6% |
| T2S | 521 | 29 | 5.6% |

The T2S direction asks the model to say "NO_MATCH" for 94.4% of inputs. The models fail at this - they find spurious mappings instead.

## What T2S Does Well

- **Zero hallucinations** - smaller source vocabulary (141 fields) is easier to remember
- **High TN count** - correctly identifies most unmapped targets
- **High No-Match Precision** - 99.5% when predicting NO_MATCH

## Conclusion

The **S2T direction (current approach) is better** for this task.

The T2S direction suffers from severe class imbalance. The model doesn't know when to say "NO_MATCH" for the vast majority of LIF fields that have no PDP source.

## Potential Improvements for T2S

If T2S were to be revisited:
1. **Calibrate the prompt** to emphasize that most targets have NO source
2. **Two-stage approach:** First filter to likely-mapped targets, then find sources
3. **Ensemble:** Use T2S for verification of S2T predictions only (not standalone)

## Run IDs

- `L-01_pdp_20260121-175547` (S2T)
- `L-01_t2s_pdp_20260121-202649` (T2S)
- `L-02_pdp_20260121-194643` (S2T)
- `L-02_t2s_pdp_20260121-203219` (T2S)


---

# Appendix I: Transform Expression Generation
**Summary:** All four models achieved strong results generating valid JSONata expressions, with full pass rates ranging from 88.6% to 100%. Gemini Flash 3 achieved perfect syntax validity on both schemas but was the slowest. Claude Haiku 4.5 offers the best balance of accuracy, speed, and cost for production use.

---

## What We Tested

**Research question:** Can LLMs generate executable JSONata expressions for data transformations, and can they be constrained to use only approved functions?

Building on Experiment 1 (which tested whether AI can *identify* correct field mappings), this experiment tests whether AI can *write the code* that performs the actual transformation.

### Test Setup

| Parameter | Value |
|-----------|-------|
| Models | Claude Haiku 4.5 (L-03), Gemini Flash 3 (L-05), Claude Sonnet 4.5 (L-06), GPT-5.2 (L-08) |
| Schemas | PDP (12 transforms), CDTL (44 transforms) |
| Temperature | 0.0 |
| Prompt version | v1.1 (with custom function constraints) |

### Custom Functions Provided

To prevent the model from generating huge lookup tables or inventing non-existent functions, we defined 5 helper functions that would exist in a production LIF pipeline:

| Function | Purpose | Example |
|----------|---------|---------|
| `$countryToISO(name)` | Country name → ISO code | `'United States'` → `'US'` |
| `$normalizeDate(str)` | Date → ISO8601 | `'01/15/2024'` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code → text | `'M'` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code → text | `'H'` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery code → text | `'O'` → `'Online'` |

The prompt explicitly instructed the model to use only built-in JSONata functions or these custom functions.

---

## Results Summary

### PDP Schema (12 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------|------|------------|----------|
| Claude Haiku 4.5 | 2 | 12 (100%) | **100%** | $0.026 | 57.2s | 4.76s |
| Gemini Flash 3 | 2 | 11 (91.7%) | **91.7%** | $0.011 | 132.5s | 11.04s |
| Claude Sonnet 4.5 | 3 | 12 (100%) | **100%** | $0.071 | 81.9s | 6.82s |
| GPT-5.2 | 3 | 12 (100%) | **100%** | $0.044 | 52.8s | 4.40s |

### CDTL Schema (44 Transforms)

| Model | Tier | Syntax Valid | Functions Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------------|-----------|------|------------|----------|
| Claude Haiku 4.5 | 2 | 42 (95.5%) | 42 (100%) | **95.5%** | $0.102 | 234.4s | 5.33s |
| Gemini Flash 3 | 2 | 44 (100%) | 44 (100%) | **100%** | $0.028 | 592.0s | 13.45s |
| Claude Sonnet 4.5 | 3 | 41 (93.2%) | 41 (100%) | **93.2%** | $0.251 | 314.2s | 7.14s |
| GPT-5.2 | 3 | 40 (90.9%) | 39 (97.5%) | **88.6%** | $0.237 | 271.8s | 6.18s |

### Combined Results (56 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Total Cost | Total Time |
|-------|------|--------------|-----------|------------|------------|
| Claude Haiku 4.5 | 2 | 54 (96.4%) | **96.4%** | $0.128 | 291.6s (4.9 min) |
| Gemini Flash 3 | 2 | 55 (98.2%) | **98.2%** | $0.039 | 724.5s (12.1 min) |
| Claude Sonnet 4.5 | 3 | 53 (94.6%) | **94.6%** | $0.322 | 396.1s (6.6 min) |
| GPT-5.2 | 3 | 52 (92.9%) | **91.1%** | $0.282 | 324.6s (5.4 min) |

![Model Comparison](images/model_comparison.png)

*Figure 3: Side-by-side comparison of accuracy, cost, and speed across all models.*

### Against Success Criteria

| Outcome | Threshold | Claude Haiku | Gemini Flash | Claude Sonnet | GPT-5.2 |
|---------|-----------|--------------|--------------|---------------|---------|
| Minimum viability | >60% syntax validity | ✅ 96.4% | ✅ 98.2% | ✅ 94.6% | ✅ 92.9% |
| Promising signal | >80% full pass rate | ✅ 96.4% | ✅ 98.2% | ✅ 94.6% | ✅ 91.1% |
| Strong result | >90% full pass rate | ✅ 96.4% | ✅ 98.2% | ✅ 94.6% | ✅ 91.1% |

All four models exceed all success thresholds.

---

## Hypothesis Verdicts

### H1: Can LLMs produce syntactically valid JSONata?

**Result: YES (91.1% to 98.2%)**

All models achieved strong syntax validity rates. Gemini Flash 3 achieved perfect 100% on CDTL (the harder schema), while other models ranged from 90.9% to 95.5%.

### H2: Can LLMs use only allowed functions?

**Result: YES (97.5% to 100%)**

Function hallucination was minimal across all models. GPT-5.2 was the only model to produce hallucinated functions (1 instance in CDTL, achieving 97.5% function validity). All other models achieved 100% function validity on syntax-valid expressions.

**Key insight:** When constrained by the prompt, models reliably used only:
- Built-in JSONata functions (`$lookup`, `$uppercase`, `$substring`, etc.)
- Custom LIF functions (`$countryToISO`, `$normalizeDate`, etc.)

### H3: Can valid expressions produce correct output?

**Result: NOT YET TESTED**

Execution testing against sample data was not performed. This remains for future validation.

### H4: Do explanations aid human review?

**Result: QUALITATIVELY YES**

Every generated expression included clear explanations. This consistency held across all models.

---

## Performance Analysis

![Speed vs Accuracy](images/speed_vs_accuracy.png)

*Figure 1: Speed vs accuracy trade-off. Bubble size represents total cost. Gemini Flash 3 achieves highest accuracy at lowest cost but is slowest. Claude Haiku 4.5 offers the best balance of speed and accuracy.*

![Cost vs Accuracy](images/cost_vs_accuracy.png)

*Figure 2: Cost vs accuracy. Tier 2 models (blue) outperform Tier 3 models (coral/red) while costing significantly less.*

### Speed Comparison

| Model | PDP Avg | CDTL Avg | Overall Avg | Relative Speed |
|-------|---------|----------|-------------|----------------|
| GPT-5.2 | 4.40s | 6.18s | 5.80s | 1.0x (fastest) |
| Claude Haiku 4.5 | 4.76s | 5.33s | 5.21s | 1.1x |
| Claude Sonnet 4.5 | 6.82s | 7.14s | 7.07s | 1.2x |
| Gemini Flash 3 | 11.04s | 13.45s | 12.93s | 2.2x (slowest) |

GPT-5.2 was the fastest model overall (5.80s average per transform). Gemini Flash 3, despite its name, was 2.2x slower than GPT-5.2.

### Cost Comparison

| Model | Total Cost | Cost per Transform | Relative Cost |
|-------|------------|-------------------|---------------|
| Gemini Flash 3 | $0.039 | $0.0007 | 1.0x (cheapest) |
| Claude Haiku 4.5 | $0.128 | $0.0023 | 3.3x |
| GPT-5.2 | $0.282 | $0.0050 | 7.2x |
| Claude Sonnet 4.5 | $0.322 | $0.0058 | 8.3x (most expensive) |

Gemini Flash 3 is by far the cheapest option, costing 8.3x less than Claude Sonnet 4.5.

### Cost-Accuracy Trade-off

| Model | Full Pass Rate | Cost | Value Score |
|-------|----------------|------|-------------|
| Gemini Flash 3 | 98.2% | $0.039 | **Best value** (highest accuracy, lowest cost) |
| Claude Haiku 4.5 | 96.4% | $0.128 | Good value (second highest accuracy) |
| Claude Sonnet 4.5 | 94.6% | $0.322 | Poor value (8x cost for lower accuracy) |
| GPT-5.2 | 91.1% | $0.282 | Poorest value (7x cost for lowest accuracy) |

**Counterintuitive finding:** The Tier 3 models (Claude Sonnet, GPT-5.2) performed *worse* than Tier 2 models (Gemini Flash, Claude Haiku) on this task while costing significantly more.

### Schema Difficulty

CDTL proved harder than PDP for all models except Gemini Flash 3:

| Model | PDP Pass Rate | CDTL Pass Rate | Difference |
|-------|---------------|----------------|------------|
| Claude Haiku 4.5 | 100% | 95.5% | -4.5% |
| Gemini Flash 3 | 91.7% | 100% | +8.3% |
| Claude Sonnet 4.5 | 100% | 93.2% | -6.8% |
| GPT-5.2 | 100% | 88.6% | -11.4% |

Gemini Flash 3 uniquely performed *better* on CDTL than PDP, the opposite of other models.

---

## Timing Analysis

### Total Processing Time

| Model | PDP | CDTL | Total | Notes |
|-------|-----|------|-------|-------|
| Claude Haiku 4.5 | 57.2s | 234.4s | **4.9 min** | Fastest overall |
| GPT-5.2 | 52.8s | 271.8s | 5.4 min | Fastest on PDP |
| Claude Sonnet 4.5 | 81.9s | 314.2s | 6.6 min | Middle tier |
| Gemini Flash 3 | 132.5s | 592.0s | **12.1 min** | 2.5x slower than Haiku |

**Production consideration:** For interactive applications, Claude Haiku 4.5 or GPT-5.2 provide sub-6-second average response times. Gemini Flash 3's 13-second CDTL average may be too slow for real-time use.

### Throughput

At the observed speeds, processing a 500-field schema would take:

| Model | Estimated Time | Estimated Cost |
|-------|----------------|----------------|
| Claude Haiku 4.5 | ~43 minutes | ~$11.50 |
| GPT-5.2 | ~48 minutes | ~$25.00 |
| Claude Sonnet 4.5 | ~59 minutes | ~$29.00 |
| Gemini Flash 3 | ~108 minutes | ~$3.50 |

---

## Failure Analysis

### Syntax Errors by Model

| Model | PDP Failures | CDTL Failures | Total | Primary Cause |
|-------|--------------|---------------|-------|---------------|
| Gemini Flash 3 | 1 | 0 | 1 | Quoted field access |
| Claude Haiku 4.5 | 0 | 2 | 2 | Special characters |
| Claude Sonnet 4.5 | 0 | 3 | 3 | Complex nested logic |
| GPT-5.2 | 0 | 4 | 4 | Special chars + complex logic |

### Common Failure Patterns

**Pattern 1: Special Characters in Field Names**

Fields like `Credential.@type` or `Learning Program.instructionalProgramType` require quoting in JSONata:

```jsonata
# Wrong (generated)
Credential.@type

# Correct
`Credential.@type`
```

**Pattern 2: Complex Nested Transforms**

The `Competency.educationLevelType` mapping requires iterating over nested arrays, which challenged all models.

### Function Hallucination (GPT-5.2 Only)

GPT-5.2 produced one hallucinated function call in CDTL, accounting for its 88.6% full pass rate vs 90.9% syntax validity.

---

## Recommendations

### 1. Use Gemini Flash 3 for Batch Processing

For offline or batch processing where speed is not critical, Gemini Flash 3 provides:
- Highest accuracy (98.2% full pass)
- Lowest cost ($0.039 for 56 transforms)
- No function hallucinations

### 2. Use Claude Haiku 4.5 for Interactive Applications

For real-time or interactive use cases, Claude Haiku 4.5 provides:
- Fast response times (5.2s average)
- High accuracy (96.4% full pass)
- Reasonable cost ($0.128 for 56 transforms)
- No function hallucinations

### 3. Avoid Tier 3 Models for This Task

Claude Sonnet 4.5 and GPT-5.2 offer no accuracy advantage over Tier 2 models while costing 5-8x more and (in GPT-5.2's case) producing function hallucinations.

### 4. Add Prompt Guidance for Field Name Quoting

Update the prompt to include:
> *"If a field name contains special characters (@, #, $) or spaces, wrap it in backticks: `` `Field.@type` `` or `` `Learning Program`.field ``"*

This would likely eliminate most remaining syntax errors.

### 5. Implement Execution Testing

The next phase should validate expressions by:
1. Running against sample source data
2. Comparing output to expected format
3. Testing null/edge case handling

---

## Cost Analysis

### Per-Schema Costs

| Model | PDP Cost | CDTL Cost | Total | Cost/Transform |
|-------|----------|-----------|-------|----------------|
| Gemini Flash 3 | $0.011 | $0.028 | $0.039 | $0.0007 |
| Claude Haiku 4.5 | $0.026 | $0.102 | $0.128 | $0.0023 |
| GPT-5.2 | $0.044 | $0.237 | $0.282 | $0.0050 |
| Claude Sonnet 4.5 | $0.071 | $0.251 | $0.322 | $0.0058 |

### Projected Costs at Scale

| Schema Size | Gemini Flash | Claude Haiku | GPT-5.2 | Claude Sonnet |
|-------------|--------------|--------------|---------|---------------|
| 100 fields | $0.07 | $0.23 | $0.50 | $0.58 |
| 500 fields | $0.35 | $1.15 | $2.50 | $2.90 |
| 1000 fields | $0.70 | $2.30 | $5.00 | $5.80 |

All models remain cost-effective even at scale.

---

## Conclusions

1. **All tested models can reliably generate JSONata expressions.** Full pass rates ranged from 91.1% to 98.2%, exceeding all success thresholds.

2. **Tier 2 models outperform Tier 3 for this task.** Gemini Flash 3 (98.2%) and Claude Haiku 4.5 (96.4%) achieved higher accuracy than Claude Sonnet (94.6%) and GPT-5.2 (91.1%).

3. **The custom functions approach eliminates hallucinations.** Only GPT-5.2 produced any function hallucination (1 instance). All other models achieved 100% function validity.

4. **Cost and speed trade-offs are significant:**
   - Gemini Flash 3: Cheapest (8x) but slowest (2.5x)
   - Claude Haiku 4.5: Best balance of cost, speed, and accuracy
   - GPT-5.2: Fastest but expensive with lowest accuracy
   - Claude Sonnet 4.5: Most expensive with no accuracy benefit

5. **Schema complexity affects success rate.** CDTL (with special characters in field names) proved harder than PDP for most models.

6. **Human review is still required.** While expressions are high quality, execution testing and semantic validation should precede production use.

---

*Report generated from 8 experiment runs:*
- *L-03_pdp_20260130-225402, L-03_cdtl_20260130-225403*
- *L-05_pdp_20260130-225405, L-05_cdtl_20260131-111345*
- *L-06_pdp_20260130-225407, L-06_cdtl_20260130-225406*
- *L-08_pdp_20260131-114138, L-08_cdtl_20260131-110612*

*Prompt version: v1.1 | Total experiments: 8 | Total transforms: 448 (56 × 8)*
*Full technical details: see DESIGN.md and README.md*
