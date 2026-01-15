# Sprint 1: Schema Mapping Experiment

**Project:** AI-Enabled Schema Mapping for LIF
**Duration:** 5-7 working days | Target Completion: January 21, 2026
**Owner:** Olivier Mills (Baobab Tech)
**Status:** FINAL | Revised Draft (incorporating experimental design refinements from January 7 discussion) \- Updated January 14th, 2026

---

## Experiment Overview

### Purpose

This experiment establishes baseline measurements for AI-assisted schema mapping, comparing traditional NLP approaches against large language models of varying sizes. The goal is to determine the minimum viable model complexity required for reliable schema mapping, identifying where expensive models provide genuine value versus where simpler approaches suffice.

**Rationale:** Previous experimentation in this space suffered from insufficient control over variables. Multiple factors changed between runs (prompts, model sizes, preprocessing steps), making it impossible to attribute improvements to specific changes. This experiment enforces strict variable isolation: when comparing models, prompts remain identical; when comparing prompts, models remain fixed.

### Core Questions

1. Can traditional embedding approaches achieve acceptable accuracy on field pairing tasks?
2. At what model tier do we observe diminishing returns on pairing accuracy?
3. Can models reliably classify mapping types (clean match, split, merge, no match)?
4. Does the transform flag (requiring data conversion logic) correlate with model capability?

---

## Mapping Type Framework

### Types

The relationship between any source field and target schema falls into exactly one of four categories:

| Type | Definition | Example |
| :---- | :---- | :---- |
| **Clean Match** | Direct 1:1 correspondence; field semantics align | `first_name` → `Person.firstName` |
| **Split** | One source field maps to multiple target fields | `full_name` → `firstName` \+ `lastName` |
| **Merge** | Multiple source fields combine into one target | `street_1` \+ `street_2` → `fullAddress` |
| **No Match** | Source field has no corresponding target | Field exists in PDP but not in LIF |

**Design Decision:** We treat these as mutually exclusive categories. A field cannot be both a split and a merge.

### Transform Flag

Orthogonal to mapping type, any mapping may require transformation logic. This is captured as a binary flag, not a separate type.

| Transform Required | Meaning | Example |
| :---- | :---- | :---- |
| **Yes** | Data conversion needed beyond renaming | Date format change, enum mapping, unit conversion |
| **No** | Direct value transfer works | String to string, no format change |

**Rationale:** Separating type from transform requirement allows cleaner analysis. A clean match that requires date format conversion is fundamentally different from a split that requires no transformation. Keeping these dimensions separate lets us measure model performance on each independently.

---

## Evaluation Framework

### The Two-Tier Reality

The gold dataset provides two types of ground truth for evaluation:

| Data Type | Count (PDP) | Description |
| :---- | :---- | :---- |
| **Positive mappings** | 29 | Verified source→target pairs (TP if matched) |
| **Invalid targets** | 479 | LIF fields with NO source (FP if predicted) |

This gives us 508 evaluation data points for PDP (29 + 479). Any prediction to an invalid target is definitively wrong.

### Ground Truth Construction

**Gold Dataset (from `*_gold_eval.json`):**

- Source: Tara's manual mapping work
- Contents:
  - `positive_mappings`: Verified source→target pairs
  - `invalid_targets`: LIF fields reviewed as having no source
- Verification: 100% human-verified
- Use: Pairing accuracy evaluation (TP/FP detection)

**Silver Dataset (Tier 2):**

- Source: Claude Opus 4.5 generation
- Contents: Mapping type classification, transform flag, reasoning
- Verification: 30% human-verified by Tara
- Use: Type classification and transform detection evaluation

**Reporting Approach:** All Tier 2 metrics will be reported twice:

1. Against the 30% verified subset (smaller N, true gold standard)
2. Against the full silver dataset (larger N, potential bias toward Opus behavior)

If these numbers diverge significantly, the silver dataset has systematic issues and we'll note this limitation.

---

## Metrics Framework

### Tier 1: Field Pairing Metrics

Since mappings are 1:1, each source field has exactly one correct answer (a specific target field or "no match"). The model proposes pairings, and we evaluate against gold.

#### Confusion Matrix Components

| Outcome | Definition |
| :---- | :---- |
| **True Positive (TP)** | Model proposes correct target for a source field (matches `positive_mappings`) |
| **False Positive (FP)** | Model proposes wrong target, OR proposes a target in `invalid_targets` |
| **False Negative (FN)** | Model proposes "no match" when gold has a target, OR model fails to propose anything for a mappable field |
| **True Negative (TN)** | Model correctly identifies "no match" (limited: we lack verified NO_MATCH source fields) |
| **Hallucination** | Model proposes a target field that doesn't exist in the LIF schema (subset of FP) |

**Note on TN:** The gold data tells us which LIF targets have no source (479 invalid targets), but not which source fields have no valid target. TN measurement is limited to sources not in `positive_mappings` where model correctly predicts NO_MATCH.

#### Primary Metrics

**Precision**

$$\text{Precision} = \frac{TP}{TP + FP}$$

*Interpretation:* "When the model makes a positive prediction (proposes a mapping), how often is it correct?"

**Rationale for emphasis:** In the intended workflow, human reviewers will examine model suggestions. A wrong mapping that looks plausible can slip through review and cause downstream errors. A missing mapping (recall failure) is immediately visible and prompts manual investigation. Therefore, **false positives are more dangerous than false negatives**, and precision deserves emphasis.

**Recall**

$$\text{Recall} = \frac{TP}{TP + FN}$$

*Interpretation:* "Of all the mappings that exist in gold, what fraction did the model find?"

**F0.5 Score**

$$F_{0.5} = \frac{(1 + 0.5^2) \times \text{Precision} \times \text{Recall}}{0.5^2 \times \text{Precision} + \text{Recall}} = \frac{1.25 \times \text{Precision} \times \text{Recall}}{0.25 \times \text{Precision} + \text{Recall}}$$

*Interpretation:* Weighted harmonic mean that values precision twice as much as recall.

**Rationale:** Standard F1 weights precision and recall equally. Given our assessment that false positives carry higher risk in this context, F0.5 provides a summary metric aligned with operational priorities. We will still report F1 for comparability with other work.

**Hallucination Rate**

$$\text{Hallucination Rate} = \frac{\text{Predictions with invalid target fields}}{\text{Total predictions made}}$$

*Interpretation:* "How often does the model invent a field that doesn't exist?"

**Rationale:** This captures a failure mode specific to generative models. Structured output controls can catch these, but the rate indicates model reliability. High hallucination rates suggest the model lacks grounding in the actual schema.

**No-Match Precision**

$$\text{No-Match Precision} = \frac{\text{True no-match predictions}}{\text{All no-match predictions}}$$

*Interpretation:* "When the model says 'this field has no target,' how often is it correct?"

**Rationale:** The ability to recognize unmappable fields is distinct from the ability to find correct mappings. A model that aggressively proposes mappings might have high recall but poor no-match precision.

#### Secondary Metrics

| Metric | Formula | Use Case |
| :---- | :---- | :---- |
| **Accuracy** | $(TP + TN) / (TP + TN + FP + FN)$ | Overall correctness, but can be misleading if classes are imbalanced |
| **F1 Score** | $2 \times (P \times R) / (P + R)$ | Standard balanced metric for comparability |

### Tier 2: Type Classification Metrics

These metrics apply only to correctly paired fields (or when evaluating against silver's pairings).

#### Type Classification Accuracy

$$\text{Type Accuracy} = \frac{\text{Correctly classified mappings}}{\text{Total mappings evaluated}}$$

*Interpretation:* "Given a source-target pair, did the model correctly identify whether it's a clean match, split, merge, or no match?"

#### Per-Type Precision and Recall

For each mapping type $t \in \{\text{clean}, \text{split}, \text{merge}, \text{no-match}\}$:

$$\text{Precision}_t = \frac{TP_t}{TP_t + FP_t}$$

$$\text{Recall}_t = \frac{TP_t}{TP_t + FN_t}$$

*Interpretation:* Identifies which types the model handles well versus poorly.

#### Partial Credit for Splits

For split mappings, the model must identify that a split is required AND name the target fields. We apply partial credit:

$$\text{Split Score} = \frac{\text{Correct targets identified}}{\text{Total targets in gold}}$$

*Example:* If gold says `full_name` splits into `firstName`, `lastName`, and `middleName`, and the model identifies `firstName` and `lastName` but misses `middleName`, the split score is $2/3 = 0.67$.

**Rationale:** Requiring perfect identification of all split targets is overly punitive. Identifying that a split is needed and finding most targets is valuable, even if incomplete.

#### Transform Flag Accuracy

$$\text{Transform Accuracy} = \frac{\text{Correct transform flag predictions}}{\text{Total mappings evaluated}}$$

*Interpretation:* "Did the model correctly identify which mappings require transformation logic?"

This metric is independent of type classification. A model might correctly identify a clean match but incorrectly flag (or fail to flag) the need for transformation.

### Statistical Reporting Requirements

Given the limited gold dataset size (29 unique PDP fields, 28 CLEAN_MATCH cases), all metrics will be reported with confidence intervals:

**Confidence Interval Method:** Wilson score interval (95% confidence level)

**Reporting Format:** All precision, recall, and F-scores will be reported as:
- Point estimate with 95% CI: e.g., "Precision: 0.82 [0.64, 0.93]"

**Bootstrap Resampling:** For composite metrics like F0.5 and ACR, we will use bootstrap resampling (n=1000) to estimate confidence intervals.

**Rationale:** With small sample sizes, point estimates alone can be misleading. A model at 90% accuracy (26/29) vs 79% (23/29) may not be statistically distinguishable. Reporting CIs allows stakeholders to make informed decisions about the reliability of observed differences.

### Cost-Efficiency Metrics

**Cost Per Correct Mapping**

$$\text{Cost per Correct} = \frac{\text{Total API cost}}{\text{Number of True Positives}}$$

*Interpretation:* "How much did each correct mapping cost us?"

**Rationale:** Raw cost per mapping doesn't account for accuracy. A cheap model that's wrong half the time may cost more per *useful* result than an expensive accurate model.

**Accuracy-Cost Ratio**

$$\text{ACR} = \frac{\text{F0.5 Score}}{\text{Cost per mapping (normalized)}}$$

Where cost is normalized to Opus 4.5 = 1.0.

*Interpretation:* Higher ACR indicates better value. Allows comparison across model tiers.

**Important Caveat:** LLM pricing has dropped approximately 99.6% over the past 12 months. Any cost figures represent a snapshot and will become obsolete rapidly. Cost metrics should inform relative comparisons within this experiment, not long-term planning.

---

## Model Tiers

### Tier Structure

Based on meeting discussion, we consolidate into three tiers representing fundamentally different approaches:

| Tier | Approach | Representative Methods | Characteristics |
| :---- | :---- | :---- | :---- |
| **Tier 1: Embedding/NLP** | Traditional ML | Sentence transformers, cosine similarity, fuzzy matching | Free, offline-capable, deterministic, fast |
| **Tier 2: Small LLM** | Cloud-based small models | Claude Haiku 4.5, Gemini Flash 3, Llama 4 Scout, GPT-5-mini | Low cost, fast inference, may struggle with nuance |
| **Tier 3: Large LLM** | Cloud-based large models | Claude Sonnet 4.5, Claude Opus 4.5, Gemini Pro 3, GPT-5.2 | Higher cost, slower, strongest reasoning |

**Rationale for three tiers:** The original draft included nine models. This creates combinatorial complexity and makes controlled comparison difficult. Three tiers with 2-3 representative models each allows meaningful comparison while maintaining manageable scope.

### Tier 1: Embedding/NLP Methods

| Method | Model/Library | Dimensionality | Notes |
| :---- | :---- | :---- | :---- |
| **Fuzzy Matching** | E.g RapidFuzz (Levenshtein) | N/A | String-based baseline, no semantic understanding |
| **Static Embedding** | potion-base-8M  (by Minish) | 256 | Distilled static form bge\_base, newer approach embedding by Minish Lab: extremely fast on CPU. |
| **Sentence Transformer A** | all-MiniLM-L6-v2 | 384 | Fast, widely used baseline |
| **Sentence Transformer B** | bge-large-en-v1.5 | 1024 | Top performer on semantic benchmarks |

**Selection Rationale:**

- *all-MiniLM*: Industry standard, extremely fast, good baseline
- *bge-large*: Represents current state-of-art in open embeddings
- *Fuzzy matching*: Non-ML baseline; if this works well, we know the task is primarily syntactic
- *Static Embeddings*: a new technique from 2024 which is a pre-computed numerical representation of data that does not change with context, making it faster but less flexible than normal embedding models which use context-based computations to generate embeddings dynamically.

### Tier 2: Small Cloud LLMs

| Model | Provider | Active Params | Cost Factor | Notes |
| :---- | :---- | :---- | :---- | :---- |
| **GPT OSS 120b** | OpenAI (Open) | \~5B | 1/35x Opus | Very Fast, Small and cheap |
| **Llama 4 Scout** | Meta (Open) | 17Bx16E | 1/55x Opus | MoE, 128k context, 594 TPS |
| **Gemini Flash 3** | Google | \~30B | 1/8x Opus | Optimized for speed |
| **Claude Haiku 4.5** | Anthropic | \~20B | 1/5x Opus | Fast, good instruction following |
| **GPT-5-mini** | OpenAI | \~25B | 1/15x Opus | OpenAI's efficient small model, strong reasoning for size |

**Selection Rationale:**

- *Haiku*: Same family as Opus, allows controlled comparison of scale effects
- *Gemini Flash*: Different architecture/training, tests generalizability
- *OSS-120b*: Open weights, GPT architecture, distilled+RL from GPT v4 family
- *GPT-5-mini*: OpenAI's latest efficient model, provides coverage of OpenAI's current generation

### Tier 3: Large Cloud LLMs

| Model | Provider | Cost Factor | Notes |
| :---- | :---- | :---- | :---- |
| **Claude Opus 4.5** | Anthropic | 1x (baseline) | Maximum capability, ceiling benchmark |
| **Claude Sonnet 4.5** | Anthropic | 1/2x Opus | Strong reasoning, balanced cost |
| **Gemini Pro 3** | Google | 1/2.5x Opus | Google's SOTA model as of Jan 2025 |
| **GPT-5.2** | OpenAI | 1/2x Opus | OpenAI's flagship model, strongest GPT reasoning |

**Selection Rationale:**

- *Gemini:* Latest SOTA from Google, similar to sonnet per general benchmarks but cheaper
- *Sonnet*: Tests whether Opus-level capability is necessary
- *Opus*: Establishes ceiling performance; also generates silver dataset
- *GPT-5.2*: OpenAI's most capable model, provides cross-vendor comparison at the frontier

**Excluded Models with Justification:**

- *There are 1000s of potential models, we intentionally chose within the spread of SOTA models from leading firms.*

---

## Experimental Protocol

### Variable Control

**Frozen Before Execution:**

- Schema versions (Tara's cleaned versions)
- Prompt templates (versioned, documented)
- Temperature setting (0.0 for all LLM runs)
- Max tokens (500)
- Evaluation dataset

**Tracked Per Run:**

- Model identifier
- Prompt version
- Timestamp
- Full input/output logs
- Cost incurred
- Latency measurements

**Rationale:** Every decision point gets documented. When reviewers ask "why this model?" or "why this prompt?", the answer exists in version-controlled artifacts.

### Prompt Template (v1.0)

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

**Rationale for Prompt Design:**

- Explicit field list prevents hallucination (model can only propose listed fields)
- Structured JSON output enables automated parsing and validation
- Separation of mapping\_type and requires\_transform allows independent analysis
- Confidence score enables threshold-based filtering in production

### Embedding Pipeline Protocol

For Tier 1 methods:

1. **Preprocessing:** Extract field name and description, concatenate with separator
2. **Embedding:** Generate embedding for source field
3. **Comparison:** Compute cosine similarity against all target field embeddings
4. **Ranking:** Sort by similarity score descending
5. **Decision:**
   - If top score \> threshold T: propose as match
   - If top score ≤ threshold T: propose "no match"
6. **Threshold Selection:** Test T ∈ {0.5, 0.6, 0.7, 0.8, 0.9}, report best

**Rationale:** Threshold selection is a hyperparameter. We test multiple values and report results at optimal threshold, with sensitivity analysis showing performance across the range.

---

## Run Matrix

### Phase 1: Embedding Baseline (141 PDP fields)

| Run ID | Method | Threshold Range | Expected Duration |
| :---- | :---- | :---- | :---- |
| E-01 | all-MiniLM-L6-v2 | 0.5-0.9 | \~2 minutes |
| E-02 | bge-large-en-v1.5 | 0.5-0.9 | \~3 minutes |
| E-03 | Fuzzy matching | 0.5-0.9 | \~0.5 seconds |
| E-04 | Static Embedding | 0.5-0.9 | \~1 second |

### Phase 2: Small LLM (141 PDP fields)

| Run ID | Model | Provider | Prompt Version |
| :---- | :---- | :---- | :---- |
| L-01 | Claude Haiku 4.5 | Anthropic | v1.0 |
| L-02 | Gemini Flash 3 | Google | v1.0 |
| L-03 | GPT OSS 120b | OpenAI (OSS) | v1.0 |
| L-04 | GPT-5-mini | OpenAI | v1.0 |
| L-05 | Llama 4 Scout | Meta (Groq) | v1.0 |

### Phase 3: Large LLM (141 PDP fields)

| Run ID | Model | Provider | Prompt Version |
| :---- | :---- | :---- | :---- |
| L-06 | Claude Sonnet 4.5 | Anthropic | v1.0 |
| L-07 | Claude Opus 4.5 | Anthropic | v1.0 |
| L-08 | Gemini Pro 3 | Google | v1.0 |
| L-09 | GPT-5.2 | OpenAI | v1.0 |

### Phase 4: Silver Dataset Generation

| Run ID | Purpose | Model |
| :---- | :---- | :---- |
| S-01 | Generate type classifications for all fields | Claude Opus 4.5 |

### Total Runs

- Embedding: 4 methods × 5 thresholds × 141 fields = 2,820 evaluations
- LLM: 9 models × 141 fields = 1,269 evaluations
- Silver generation: 141 fields

---

## Hypotheses

### H1: Embedding Sufficiency for Clean Matches

**Statement:** Embedding-based approaches (Tier 1\) will achieve precision \> 0.80 on clean match mappings where field names and descriptions have high semantic similarity.

**Test:** Compare Tier 1 precision on clean matches (as identified by silver dataset) against Tier 2/3 precision.

**Statistical Note:** With only 28 CLEAN_MATCH cases in the gold dataset, our statistical power is limited. A model achieving 23/28 correct (82%) has a 95% Wilson confidence interval of approximately [64%, 93%]. We will report confidence intervals alongside point estimates to convey uncertainty appropriately. The threshold was lowered from 0.90 to 0.80 to account for this sample size limitation.

**Implications:**

- If confirmed: Tier 1 methods can handle a substantial portion of mappings at zero marginal cost
- If refuted: Even simple mappings require language model reasoning

### H2: Diminishing Returns at Scale

**Statement:** The accuracy improvement from Tier 2 to Tier 3 will be smaller than from Tier 1 to Tier 2\.

**Test:** Compare delta(F0.5) between tiers.

**Implications:**

- If confirmed: Tier 2 models offer best cost/accuracy tradeoff for most use cases
- If refuted: Complex schema mapping genuinely requires large model capabilities

### H3: Transform Detection Requires Reasoning

**Statement:** Tier 3 models will significantly outperform Tier 1 and Tier 2 on transform flag accuracy, even when pairing accuracy is similar.

**Test:** Compare transform flag accuracy across tiers, controlling for pairing accuracy.

**Implications:**

- If confirmed: A two-stage pipeline (cheap model for pairing, expensive model for transform detection) may be optimal
- If refuted: Transform detection doesn't require sophisticated reasoning

### H4: Type Classification Correlates with Model Scale

**Statement:** Mapping type classification accuracy (clean/split/merge/no-match) will increase monotonically with model tier.

**Test:** Compare type accuracy across tiers using silver dataset (30% verified subset).

**Implications:**

- If confirmed: Type classification is a reasoning-intensive task
- If refuted: Simpler pattern matching may suffice for type detection

---

## Implementation Plan

### Phase 1: Setup (Days 1-2)

**Activities:**

- Finalize gold dataset format with Tara
- Prepare embedding infrastructure (local Python environment)
- Configure API access for all models
- Version and freeze prompt templates
- Create evaluation harness with automated scoring
- Set up experiment tracking (Weights & Biases or equivalent)

**Checkpoint:** Review setup with DataKind before execution

### Phase 2: Tier 1 Experiments (Days 2-3)

**Activities:**

- Run all embedding methods across threshold range
- Automated scoring against gold dataset
- Document accuracy ceiling for free methods

**Output:** Tier 1 results CSV, optimal threshold identification

### Phase 3: Tier 2-3 Experiments (Days 3-4)

**Activities:**

- Run all LLM models
- Track costs meticulously
- Automated scoring against gold dataset
- Generate silver dataset (Opus run)

**Output:** Tier 2-3 results CSV, cost tracking spreadsheet, silver dataset

### Phase 4: Silver Verification (Days 4-5)

**Activities:**

- Tara reviews 30% of silver dataset for type classification and transform flag
- Document disagreements between silver and Tara's assessment
- Create verified subset

**Output:** Verified silver subset, discrepancy analysis

### Phase 5: Tier 2 Evaluation (Day 5\)

**Activities:**

- Score all models on type classification using:
  - Full silver dataset
  - 30% verified subset
- Flag any significant divergence between the two

**Output:** Tier 2 metrics with both ground truth sources

### Phase 6: Analysis & Documentation (Days 6\)

**Activities:**

- Comparative analysis across all methods
- Cost/accuracy tradeoff visualization
- Hypothesis testing
- Recommendations for Sprint Two
- Package code and findings

**Output:** Final report, reusable code, recommendations

---

## Expected Outputs

### Artifacts

| Deliverable | Format | Description |
| :---- | :---- | :---- |
| Gold dataset (final) | CSV | Source-target pairings with no-match entries |
| Silver dataset | CSV | Type classifications, transform flags, reasoning |
| Verified silver subset | CSV | 30% with Tara's verification |
| Tier 1 results | CSV | Embedding method results at all thresholds |
| Tier 2-3 results | CSV | LLM results with full outputs |
| Cost tracking | Spreadsheet | Per-run and per-mapping costs |
| Experiment code | Python | Reproducible pipeline |
| Final report | Document | Analysis, findings, recommendations |

### Key Visualizations

1. **Precision-Recall curves** by model tier
2. **F0.5 vs. Cost scatter plot** (Pareto frontier)
3. **Accuracy by mapping type** (heatmap: model × type)
4. **Threshold sensitivity** for embedding methods
5. **Confusion matrices** for type classification

---

## Decision Points

### After Tier 1 (Embedding Baseline)

| Finding | Action |
| :---- | :---- |
| Precision \> 0.80 on clean matches (lower bound of 95% CI \> 0.60) | Viable for routing strategy; proceed with hybrid pipeline exploration |
| Precision \< 0.50 everywhere | Skip Tier 1 in production; focus on LLM optimization |

### After Tier 2-3 (LLM Experiments)

| Finding | Action |
| :---- | :---- |
| Tier 2 ≈ Tier 3 performance | Recommend Tier 2 for cost efficiency |
| Tier 3 \>\> Tier 2 on transforms | Recommend two-stage pipeline |
| All tiers struggle with splits/merges | Flag as limitation; may require human-in-loop |

### For Sprint Two Scope

| Finding | Recommendation |
| :---- | :---- |
| Transform flag accuracy \> 0.80 | Proceed to JSONata generation experiment |
| Type classification works well | Build routing pipeline |
| Only Tier 3 works | Focus on cost optimization, prompt engineering |

---

## Cost Estimation

### Embedding Methods

Effectively free (local compute only). Runtime estimated at \< 10 minutes for all experiments.

### LLM Methods

**Pricing Reference (per million tokens, as of January 2026):**

| Model | Input | Output | Cached | Provider |
| :---- | :---- | :---- | :---- | :---- |
| Claude Opus 4.5 | $5.00 | $25.00 | $0.50 | Anthropic |
| Claude Sonnet 4.5 | $3.00 | $15.00 | $0.30 | Anthropic |
| Gemini Pro 3 | $2.00 | $12.00 | $0.20 | Google |
| GPT-5.2 | $1.75 | $14.00 | $0.175 | OpenAI |
| Claude Haiku 4.5 | $1.00 | $5.00 | $0.10 | Anthropic |
| Gemini Flash 3 | $0.50 | $3.00 | $0.05 | Google |
| GPT-5-mini | $0.25 | $2.00 | $0.025 | OpenAI |
| GPT OSS 120b (via Groq) | $0.15 | $0.60 | $0.075 | OpenAI (Open) |
| Llama 4 Scout (via Groq) | $0.11 | $0.34 | $0.055 | Meta (Open) |

**Estimated Costs (141 fields, ~500 tokens output each):**

| Model | Est. Cost/Mapping | Est. Total |
| :---- | :---- | :---- |
| Llama 4 Scout | \~$0.0002 | \~$0.08 |
| OSS-120b | \~$0.0003 | \~$0.12 |
| GPT-5-mini | \~$0.001 | \~$0.40 |
| Gemini Flash 3 | \~$0.002 | \~$0.80 |
| Haiku 4.5 | \~$0.003 | \~$1.20 |
| Gemini Pro 3 | \~$0.006 | \~$2.40 |
| GPT-5.2 | \~$0.007 | \~$2.80 |
| Sonnet 4.5 | \~$0.008 | \~$3.20 |
| Opus 4.5 | \~$0.013 | \~$5.20 |

**Total estimated experiment cost:** \~$20-35 (including silver generation and any reruns)

**Note:** These estimates assume single runs. Budget ceiling should accommodate 3x for iterations and debugging.

---

## Risk Mitigation

### Risk: Gold dataset contains errors

**Mitigation:** Small data volumes allow rapid iteration. If errors surface, correct gold dataset and rerun affected experiments (\< 30 minutes, \< $5).

### Risk: Silver dataset biased toward Opus behavior

**Mitigation:** Report all Tier 2 metrics against both full silver and 30% verified subset. Flag divergence explicitly.

### Risk: Prompt sensitivity affects results

**Mitigation:** Freeze prompt before execution. If results suggest prompt issues, document as finding and note prompt refinement for future work rather than mid-experiment changes.

### Risk: Model API changes during experiment

**Mitigation:** Document exact model versions called. Complete all runs for a given model before moving to next.

---

## Appendix A: Metric Calculation Examples

### Example: Tier 1 Metrics Calculation

**Scenario:** 100 source fields evaluated

| Outcome | Count |
| :---- | :---- |
| Correct target proposed | 72 |
| Wrong target proposed | 8 |
| "No match" when gold has target | 5 |
| Correct "no match" | 10 |
| No prediction made | 5 |

**Calculations:**

- TP = 72
- FP = 8
- FN = 5 + 5 = 10 (missed mappings + no predictions)
- TN = 10

$$\text{Precision} = \frac{72}{72 + 8} = \frac{72}{80} = 0.90$$

$$\text{Recall} = \frac{72}{72 + 10} = \frac{72}{82} = 0.878$$

$$F_{0.5} = \frac{1.25 \times 0.90 \times 0.878}{0.25 \times 0.90 + 0.878} = \frac{0.988}{1.103} = 0.896$$

$$F_1 = \frac{2 \times 0.90 \times 0.878}{0.90 + 0.878} = \frac{1.580}{1.778} = 0.889$$

### Example: Split Partial Credit

**Gold:** `full_address` → \[`streetLine1`, `streetLine2`, `city`, `state`, `postalCode`\] (5 targets)

**Model prediction:** \[`streetLine1`, `city`, `postalCode`\] (3 targets)

$$\text{Split Score} = \frac{3}{5} = 0.60$$

---

## Appendix B: Structured Output Validation

All LLM responses undergo validation before scoring:

1. **JSON Parse:** Response must be valid JSON
2. **Schema Validation:** Required fields present with correct types
3. **Target Field Validation:** All `target_fields` entries must exist in target schema
4. **Type Validation:** `mapping_type` must be one of allowed values

**Failure Handling:**

| Failure Type | Treatment |
| :---- | :---- |
| JSON parse failure | Count as system error, exclude from accuracy, log for analysis |
| Invalid target field | Count as hallucination (FP) |
| Invalid mapping type | Count as type classification error |

---

## Appendix C: Experiment Tracking Schema

Each run logged with:

```json
{
  "run_id": "L-03-2026-01-28-001",
  "model": "claude-sonnet-4-5-20250929",
  "prompt_version": "v1.0",
  "timestamp": "2026-01-28T14:32:00Z",
  "source_field": "enrollment_date",
  "input_tokens": 1247,
  "output_tokens": 312,
  "latency_ms": 2341,
  "cost_usd": 0.0084,
  "raw_response": "...",
  "parsed_response": {...},
  "validation_status": "valid",
  "tier1_correct": true,
  "tier2_type_correct": true,
  "tier2_transform_correct": false
}
```

This enables post-hoc analysis by any dimension: model, field, time, cost, etc.
