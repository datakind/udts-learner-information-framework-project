# Batch Mapping Experiment Report

**Summary:** Batch mapping (all fields in one API call) reduces cost by 93% to 98% (14x to 59x) relative to standard field-by-field mapping on PDP. Batch F0.5 is equal to or higher than standard F0.5 for 5 of 7 models on PDP and for 5 of 7 models on CDTL; GPT-6 Luna (PDP), GPT-6.2 Sol (CDTL) and Gemini 3.8 Flash (both schemas) score lower in batch mode. Gemini 3.1 Pro batch achieves the highest F0.5 on PDP (0.895) and on CDTL (0.714). All values in this report use the Gold-B reference.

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
| Batch | 0.873 | 0.906 | 0.763 | $0.027 |
| Standard | [PENDING: L-01 PDP standard Gold-B F0.5] | [PENDING: L-01 PDP standard Gold-B precision] | [PENDING: L-01 PDP standard Gold-B recall] | [PENDING: L-01 PDP standard final cost] |

**Result:** [PENDING: L-01 standard vs batch comparison, both schemas]. CDTL: batch 0.670; standard [PENDING: L-01 CDTL standard Gold-B F0.5].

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

Batch F0.5 relative to standard F0.5, for the 7 models with complete standard runs:

| Model | PDP Change | CDTL Change |
|-------|------------|-------------|
| GLM-5.3-Flash | +11.5% | +9.7% |
| Claude Haiku 5.5 | +0.4% | +0.6% |
| GPT-6 Luna | -8.9% | +24.2% |
| Gemini 3.8 Flash | -27.4% | -9.6% |
| Claude Sonnet 5.5 | +8.0% | +2.9% |
| Gemini 3.1 Pro | +21.5% | +12.1% |
| GPT-6.2 Sol | +1.0% | -5.6% |

Four models score higher or equal in batch mode on both schemas: GLM-5.3-Flash, Claude Haiku 5.5, Claude Sonnet 5.5 and Gemini 3.1 Pro. Gemini 3.8 Flash scores lower in batch mode on both schemas. GPT-6 Luna and GPT-6.2 Sol change direction between schemas. Qwen 3.8 27B is [PENDING: L-01 standard Gold-B metrics].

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
| Qwen 3.8 27B | [PENDING: L-01 PDP standard final cost] |

On CDTL, the reduction ranges from 93.4% (GLM-5.3-Flash) to 98.2% (GPT-6 Luna, GPT-6.2 Sol). Batch runs use 108x to 114x fewer input tokens than standard runs.

### 3. Batch Mode Is Not Uniformly Better

Batch mode raises or holds F0.5 for 5 of 7 models on each schema (Claude Haiku 5.5 changes by less than 1% on both). Both OpenAI models (GPT-6 Luna, GPT-6.2 Sol) score lower in batch mode on one schema each. Batch mode does not improve accuracy for every model.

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
1. **GLM-5.3-Flash, Claude Haiku 5.5, Claude Sonnet 5.5 and Gemini 3.1 Pro:** batch F0.5 is equal to or higher than standard F0.5 on both schemas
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
