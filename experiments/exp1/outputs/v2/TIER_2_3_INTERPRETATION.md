# Tier 2/3 Experiments: Interpretation Report (v2)

**Summary:** In batch mode, Gemini 3.1 Pro (Tier 3) achieved the highest F0.5 on both schemas (PDP 0.895, CDTL 0.714), and Qwen 3.8 27B (Tier 2) reached 0.873 on PDP at 23% of the Gemini 3.1 Pro cost. Batch mode cost 14 to 59 times less than standard mode and produced equal or higher F0.5 in 10 of 14 model and schema pairs. CDTL is the harder schema (best F0.5 0.714); each CDTL batch run produced between 0 and 5 hallucinations, and no single model family is required for CDTL.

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

*Note: The L-01 standard PDP cost is recorded for a completed run whose Gold-B metrics are not yet available. The gateway model identifier for L-07 is `google/gemini-3.1-pro-preview`.*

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
| GLM-5.3-Flash | 2 | 0.747 | 74.4% | 76.3% | 0.744 | 29 | 10 | 0 | $0.072 |
| Gemini 3.1 Pro | 3 | 0.737 | 73.7% | 73.7% | 0.739 | 28 | 10 | 0 | $3.91 |
| Gemini 3.8 Flash | 2 | 0.732 | 72.5% | 76.3% | 0.768 | 29 | 11 | 0 | $1.23 |
| Qwen 3.8 27B | 2 | [PENDING: L-01 PDP standard Gold-B metrics] | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] | $1.33 |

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
| Gemini 3.1 Pro | 3 | 0.637 | 65.2% | 58.6% | 0.224 | 58 | 31 | 0 | $3.70 |
| GLM-5.3-Flash | 2 | 0.549 | 55.2% | 53.5% | 0.123 | 53 | 43 | 4 | $0.069 |
| GPT-6 Luna | 2 | 0.542 | 55.8% | 48.5% | 0.121 | 48 | 38 | 0 | $0.22 |
| Qwen 3.8 27B | 2 | [PENDING: L-01 CDTL standard Gold-B metrics] | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] | $1.34 |

*Note: The L-01 (Qwen 3.8 27B) standard runs for both schemas are recorded as completed with costs, but their Gold-B metrics are not yet in the database. A repeat L-01 PDP standard run is in progress. All other standard and batch runs are complete.*

---

## Findings

### 1. Batch Mode Versus Standard Mode

Batch mapping (all fields in one API call) cost 14.1 to 58.8 times less than standard mode (92.9% to 98.3% savings) across the 14 model and schema pairs with both variants evaluated. Batch F0.5 was equal to or higher than standard F0.5 in 10 of these 14 pairs.

| Schema | Best Batch Model | Batch F0.5 | Best Standard Model | Std F0.5 | Cost Savings (Best Batch Model) |
|--------|------------------|------------|---------------------|----------|---------------------------------|
| **PDP** | Gemini 3.1 Pro | 0.895 | GPT-6 Luna | 0.844 | 97.1% ($3.91 to $0.114) |
| **CDTL** | Gemini 3.1 Pro | 0.714 | GPT-6.2 Sol | 0.675 | 97.0% ($3.70 to $0.111) |

*Best standard model excludes L-01 (Qwen 3.8 27B), whose standard metrics are [PENDING: L-01 standard Gold-B metrics].*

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
- All evaluated PDP runs produced zero hallucinations; 5 of 15 evaluated CDTL runs produced at least one.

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

*Gold-B Tier 2 metrics, evaluated on correctly paired fields only. Standard-mode runs range from 100% (all PDP runs) to 95.3% (GPT-6.2 Sol, CDTL).*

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

1. **Batch mode** - 14 to 59 times cheaper; equal or higher F0.5 in 10 of 14 model and schema pairs
2. **Tier 2 LLMs** - T1→T2 F0.5 gain on PDP is +0.421; T2→T3 is +0.022
3. **Any evaluated model family for CDTL** - every CDTL batch run has 5 or fewer hallucinations (at most 5.5% of proposals)
4. **Single runs** - GLM-5.3-Flash PDP standard F0.5 CV = 1.9% over 3 runs; [PENDING: remaining multi-run pilot runs]

### What Does Not Work

- **Gemini 3.8 Flash batch** - Lowest batch precision on both schemas (PDP 49.2%, CDTL 57.7%), and lower F0.5 than its own standard mode
- **GPT-6.2 Sol batch for transform detection** - Flags 1.6 transforms per true transform on PDP
- **Larger models alone** - GPT-6.2 Sol (Tier 3) scores below Qwen 3.8 27B and GLM-5.3-Flash (Tier 2) on PDP batch F0.5
- **Standard mode** - 14 to 59 times more expensive; higher F0.5 than batch in only 4 of 14 model and schema pairs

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
