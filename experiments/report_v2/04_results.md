# 3. Results

All Experiment 1 results in this chapter use the Gold-B reference dataset (38 verified PDP mappings, 99 verified CDTL mappings) unless stated otherwise.

## 3.1 Tier 1: Traditional Text-Matching Methods

### Summary

Traditional methods achieved moderate success but fell short of our reliability threshold. On PDP, the best method (blink-8M, a static embedding model) was correct 44% of the time when proposing a match and found half of the real mappings.

### Performance Comparison

**PDP Schema (38 verified mappings, 141 total fields):**

| Method | Precision | Recall | F0.5 [95% CI] | MCC | Correct Proposals | Mappings Found |
|--------|-----------|--------|------|-----|-------------------|----------------|
| blink-8M (E-02) | 44% | 50% | 0.45 [0.31, 0.60] | 0.37 | 19 of 43 | 19 of 38 |
| UltraBERT-Embed-150M (E-03) | 53% | 24% | 0.42 [0.24, 0.63] | 0.24 | 9 of 17 | 9 of 38 |
| Qwen3-Embedding-0.6B (E-05) | 80% | 11% | 0.34 [0.14, 0.60] | 0.23 | 4 of 5 | 4 of 38 |
| Qwen3-Embedding-8B (E-06) | 100% | 8% | 0.30 [0.11, 0.57] | 0.24 | 3 of 3 | 3 of 38 |
| Fuzzy Matching (E-01) | 42% | 13% | 0.29 [0.13, 0.52] | 0.13 | 5 of 12 | 5 of 38 |
| EmbeddingGemma 2 (E-04) | 30% | 18% | 0.27 [0.14, 0.46] | 0.10 | 7 of 23 | 7 of 38 |

*Each method is shown at its best threshold (by F0.5). Recall is computed over all 38 Gold-B mappings.*

**CDTL Schema (99 verified mappings, 139 total fields):**

| Method | Precision | Recall | F0.5 [95% CI] | MCC |
|--------|-----------|--------|------|-----|
| UltraBERT-Embed-150M (E-03) | 78% | 28% | 0.58 [0.44, 0.70] | 0.12 |
| EmbeddingGemma 2 (E-04) | 84% | 16% | 0.46 [0.31, 0.60] | 0.13 |
| Qwen3-Embedding-8B (E-06) | 49% | 33% | 0.45 [0.34, 0.56] | -0.09 |
| Qwen3-Embedding-0.6B (E-05) | 64% | 18% | 0.43 [0.29, 0.57] | -0.01 |
| Fuzzy Matching (E-01) | 48% | 29% | 0.42 [0.31, 0.54] | -0.19 |
| blink-8M (E-02) | 47% | 29% | 0.42 [0.31, 0.53] | -0.13 |

### What These Results Mean

**The best PDP method (blink-8M) achieved:**
- 19 correct matches out of 43 proposals (44% precision)
- 19 of 38 real mappings found (50% recall)
- 24 incorrect proposals that would need human rejection

**Hypothesis H1 verdict:** ❌ **Failed**

Our threshold for "reliable accuracy" was MCC > 0.5. The best Tier 1 method achieved MCC = 0.37 on PDP and MCC = 0.13 on CDTL. While the PDP result indicates the methods are learning patterns (MCC > 0.3), they cannot reliably distinguish mappable from non-mappable fields.

**Model size did not help.** The largest embedding model (Qwen3-Embedding-8B, 7.6 billion parameters) ranked fourth on PDP. The smallest (blink-8M, 7.7 million parameters) ranked first. Within the Qwen3 family, the 8B model scored below the 0.6B model on PDP (0.30 vs. 0.34) and slightly above it on CDTL (0.45 vs. 0.43). The larger embedding models became confident on very few fields: at their best thresholds, Qwen3-Embedding-8B proposed 3 PDP mappings and Qwen3-Embedding-0.6B proposed 5.

### Illustrative Examples

**Success Case: `course_begin_date` → `Course.courseBeginDate`**

All six methods correctly identified this mapping. The field names are nearly identical, so even simple character matching works.

**Failure Case: `student_id` → should map to `Person.Identifier.identifier`**

| Method | What It Proposed | Result |
|--------|------------------|--------|
| Fuzzy Matching | `Person.Identifier.identifier` | ✅ Correct |
| blink-8M | `Program.offeredByRefOrganization.identifier` | ❌ Wrong |
| UltraBERT-Embed-150M | *(below threshold; top candidate `Course.identifier`)* | ❌ Missed |
| EmbeddingGemma 2 | *(below threshold; top candidate `Course.Identifier.identifierType`)* | ❌ Missed |
| Qwen3-Embedding-0.6B | *(below threshold; top candidate `Course.Identifier.identifierType`)* | ❌ Missed |
| Qwen3-Embedding-8B | *(below threshold; top candidate `Course.Identifier.identifierType`)* | ❌ Missed |

The semantic models were drawn to the many LIF fields containing "identifier" and ranked a course or organization identifier first. The fuzzy matcher succeeded because `student_id` shares character patterns with `Person.Identifier.identifier`.

**The Over-Matching Problem:**

Traditional methods confidently proposed these incorrect mappings:

| Source Field | Method | Proposed | Score | Truth |
|--------------|--------|----------|-------|-------|
| `time_to_credential` | EmbeddingGemma 2 | `Credential.Requirements.minimumDuration` | 0.80 | NO MATCH |
| `semester_session_gpa` | blink-8M | `Course.courseGPAApplicability` | 0.71 | NO MATCH |
| `time_to_credential` | blink-8M | `Credential.name` | 0.68 | NO MATCH |

These fields have no LIF equivalent, but the models found "close enough" targets and proposed them anyway. This over-matching behavior creates work for human reviewers who must reject plausible-looking but incorrect suggestions.

*Detailed Tier 1 analysis: see Appendix B*

## 3.2 Tier 2/3: AI Language Models

### Summary

AI language models dramatically outperformed traditional methods. The best AI approach achieved 94% precision compared to 44% for Tier 1. Small models nearly matched large models: the best Tier 2 model reached 97% of the best Tier 3 F0.5.

![Performance by Tier: The Jump from Embeddings to LLMs](images/tier_comparison.png)

*Figure 1: The improvement from Tier 1 to Tier 2 (+93% F0.5 on PDP) dwarfs the improvement from Tier 2 to Tier 3 (+2%).*

### PDP Schema Results (Batch Mode, Gold-B Reference)

| Model | Tier | Precision | Recall | F0.5 [95% CI] | MCC | Cost |
|-------|------|-----------|--------|------|-----|------|
| **Gemini 3.1 Pro** | 3 | 94% | 76% | 0.90 [0.75, 0.96] | 0.83 | $0.114 |
| Qwen 3.8 27B | 2 | 91% | 76% | 0.87 [0.72, 0.95] | 0.83 | $0.027 |
| Claude Sonnet 5.5 | 3 | 88% | 76% | 0.85 [0.70, 0.93] | 0.82 | $0.128 |
| GLM-5.3-Flash | 2 | 85% | 76% | 0.83 [0.68, 0.92] | 0.81 | $0.005 |
| GPT-6.2 Sol | 3 | 82% | 71% | 0.79 [0.63, 0.90] | 0.76 | $0.074 |
| Claude Haiku 5.5 | 2 | 79% | 79% | 0.79 [0.64, 0.89] | 0.84 | $0.009 |
| GPT-6 Luna | 2 | 78% | 74% | 0.77 [0.61, 0.88] | 0.75 | $0.004 |
| Gemini 3.8 Flash | 2 | 49% | 79% | 0.53 [0.40, 0.65] | 0.60 | $0.032 |

No PDP batch run proposed a non-existent target field.

*95% confidence intervals (CI) for F0.5 are derived from the Wilson intervals of precision and recall. With 38 reference mappings, the intervals of the top seven models overlap; only Gemini 3.8 Flash is clearly separated. Differences of a few hundredths between models are not statistically meaningful.*

### The Tier Jump

| Metric | Tier 1 Best | Tier 2 Best | Tier 3 Best | T1→T2 Gain | T2→T3 Gain |
|--------|-------------|-------------|-------------|------------|------------|
| F0.5 | 0.45 | 0.87 | 0.90 | **+93%** | +2% |
| Precision | 44% | 91% | 94% | **+105%** | +3% |
| MCC | 0.37 | 0.84 | 0.83 | **+125%** | -1% |

**Hypothesis H2 verdict:** ✅ **Confirmed**

The improvement from Tier 1 to Tier 2 is large (+93% F0.5). The improvement from Tier 2 to Tier 3 is small (+2% F0.5), and the best Tier 2 MCC exceeds the best Tier 3 MCC. Larger models provide diminishing returns for this task.

The 95% intervals support this reading. The best Tier 1 interval (0.31-0.60) does not overlap the best Tier 2 interval (0.72-0.95), so the Tier 1 to Tier 2 gain is statistically clear. The best Tier 2 and Tier 3 intervals (0.72-0.95 and 0.75-0.96) overlap almost entirely.

### The Cost-Performance Surprise

Several Tier 2 models came close to the best model at a small fraction of its cost:

| Model | F0.5 | Cost | % of Best Accuracy | Cost Relative |
|-------|------|------|---------------------|---------------|
| Gemini 3.1 Pro | 0.90 | $0.114 | 100% | 31x |
| Qwen 3.8 27B | 0.87 | $0.027 | 98% | 7x |
| GLM-5.3-Flash | 0.83 | $0.005 | 93% | 1.4x |
| GPT-6 Luna | 0.77 | $0.004 | 86% | 1x |

**Practical implication:** For most use cases, a Tier 2 model is the best choice. GLM-5.3-Flash delivers 93% of the best accuracy at one twenty-second of the cost of Gemini 3.1 Pro.

![Cost vs. Accuracy](images/cost_vs_accuracy.png)

*Figure 2: The Pareto frontier runs through GPT-6 Luna, GLM-5.3-Flash, Qwen 3.8 27B and Gemini 3.1 Pro. Every other configuration costs more for lower accuracy than a point on the frontier.*

![Precision vs. Recall across all models](images/precision_recall.png)

*Figure 3: LLMs achieve a better precision-recall balance than Tier 1 methods (shown as square marker).*

### Model Size and Accuracy

Parameter counts are published only for the open-weights models. Among them, size did not predict accuracy:

| Model | Total Parameters | Active Parameters | PDP F0.5 | CDTL F0.5 | PDP Cost |
|-------|------------------|-------------------|----------|-----------|----------|
| Qwen 3.8 27B | 27.8B | 27.8B (dense) | 0.87 | 0.67 | $0.027 |
| GLM-5.3-Flash | 320B | 18B (mixture of experts) | 0.83 | 0.60 | $0.005 |

Qwen 3.8 27B has one twelfth of the total parameters of GLM-5.3-Flash and scored higher on both schemas. It also has more active parameters per token (27.8B vs. 18B), so "smaller" depends on which count is used. GLM-5.3-Flash remained cheaper per run.

![Score vs. Model Size](images/size_vs_score.png)

*Figure 4: F0.5 against published parameter count for open-weights language models (left; filled markers show total parameters, hollow markers active parameters) and embedding models (right). Grey markers show the January 2026 models for reference.*

*Detailed LLM analysis: see Appendix C*

## 3.3 Batch Mode vs. Standard Mode

### Summary

Processing all fields in a single AI call ("batch mode") costs 93-98% less than processing each field individually ("standard mode"). Its effect on accuracy depends on the model: on PDP, batch mode raised F0.5 for five of eight models, left one unchanged, and lowered it for two.

### Direct Comparison

**PDP Schema (Gold-B Reference):**

| Model | Standard F0.5 | Standard Cost (measured) | Standard Cost (list price) | Batch F0.5 | Batch Cost | Improvement | Savings |
|-------|---------------|--------------------------|----------------------------|------------|------------|-------------|---------|
| Gemini 3.1 Pro | 0.74 | $3.91 | $4.01 | **0.90** | $0.114 | +21% | 97% |
| Qwen 3.8 27B | 0.78 | $1.33 | $1.11 | **0.87** | $0.027 | +12% | 98% |
| GLM-5.3-Flash | 0.75 | $0.072 | $0.260 | **0.83** | $0.005 | +11% | 93% |
| Claude Sonnet 5.5 | 0.79 | $7.55 | $6.11 | **0.85** | $0.128 | +8% | 98% |
| GPT-6.2 Sol | 0.79 | $4.29 | $3.46 | 0.79 | $0.074 | +1% | 98% |
| Claude Haiku 5.5 | 0.79 | $0.389 | $0.317 | 0.79 | $0.009 | +0% | 98% |
| GPT-6 Luna | **0.84** | $0.217 | $0.176 | 0.77 | $0.004 | -9% | 98% |
| Gemini 3.8 Flash | **0.73** | $1.23 | $1.43 | 0.53 | $0.032 | -27% | 97% |

**CDTL Schema (Gold-B Reference):**

| Model | Standard F0.5 | Standard Cost (measured) | Standard Cost (list price) | Batch F0.5 | Batch Cost | Improvement | Savings |
|-------|---------------|--------------------------|----------------------------|------------|------------|-------------|---------|
| GPT-6 Luna | 0.54 | $0.215 | $0.174 | **0.67** | $0.004 | +24% | 98% |
| Gemini 3.1 Pro | 0.64 | $3.70 | $3.91 | **0.71** | $0.111 | +12% | 97% |
| GLM-5.3-Flash | 0.55 | $0.069 | $0.256 | **0.60** | $0.005 | +10% | 93% |
| Qwen 3.8 27B | 0.64 | $1.34 | $1.13 | **0.67** | $0.027 | +4% | 98% |
| Claude Sonnet 5.5 | 0.65 | $7.44 | $6.02 | **0.67** | $0.138 | +3% | 98% |
| Claude Haiku 5.5 | 0.67 | $0.395 | $0.324 | 0.67 | $0.010 | +1% | 97% |
| GPT-6.2 Sol | **0.68** | $4.23 | $3.41 | 0.64 | $0.077 | -6% | 98% |
| Gemini 3.8 Flash | **0.66** | $1.16 | $1.40 | 0.60 | $0.032 | -10% | 97% |

*Measured cost is what the gateway billed. List-price cost is input and output tokens multiplied by the serving host's list price, without prompt-cache discounts or premiums. Savings are computed from measured cost.*

### Why Batch Mode Works Better

1. **Context awareness:** When the AI sees all fields together, it can maintain consistency. If it maps `first_name` to `Person.Name.firstName`, it is more likely to correctly map `last_name` to `Person.Name.lastName` rather than proposing an inconsistent target.

2. **Reduced prompt overhead:** In standard mode, the full LIF schema (521 fields) is sent with every request. In batch mode, it is sent once. This accounts for the 93-98% cost reduction.

   *Cost note:* standard-mode costs in this study include no prompt-cache discount. Through the gateway, OpenAI and Claude standard runs received no cached-token pricing, and Claude standard runs were billed a cache-write premium (1.25 times the input price) on every call. With working prompt caching, standard mode would cost less and the batch saving would be smaller. Batch-mode costs (one call per run) are unaffected.

3. **Global reasoning:** The AI can recognize patterns across fields, such as address components that should all map to the same parent entity.

The accuracy benefit is not universal. Gemini 3.8 Flash scored lower in batch mode on both schemas; in batch mode on PDP it proposed 61 mappings, 31 of them wrong (Section 3.4 and Appendix D). Batch mode remains the default recommendation because of its cost, but the model should be validated in batch mode before use.

![Batch vs. Standard Mode Comparison](images/batch_vs_standard.png)

*Figure 5: Batch mode is 93-98% cheaper for every model (right); its accuracy effect varies by model (left).*

*Detailed batch analysis: see Appendix D*

## 3.4 Schema-Specific Findings

### Summary

CDTL proved significantly harder than PDP. The best F0.5 on PDP was 0.90; on CDTL it was 0.71, a 21% drop.

### PDP vs. CDTL Comparison

| Characteristic | PDP | CDTL |
|----------------|-----|------|
| Best F0.5 | 0.90 | 0.71 |
| Best Precision | 94% | 76% |
| Positive Rate | 27% (38/141) | 71% (99/139) |
| Average Hallucinations (batch) | 0.0 per run | 1.0 per run |

### CDTL Schema Results (Batch Mode, Gold-B Reference)

| Model | Tier | Precision | Recall | F0.5 [95% CI] | MCC | Cost |
|-------|------|-----------|--------|---------------|-----|------|
| Gemini 3.1 Pro | 3 | 76% | 58% | 0.71 [0.61, 0.80] | 0.29 | $0.111 |
| GPT-6 Luna | 2 | 68% | 66% | 0.67 [0.57, 0.76] | 0.33 | $0.004 |
| Claude Haiku 5.5 | 2 | 69% | 60% | 0.67 [0.57, 0.76] | 0.32 | $0.010 |
| Claude Sonnet 5.5 | 3 | 67% | 69% | 0.67 [0.57, 0.75] | 0.40 | $0.138 |
| Qwen 3.8 27B | 2 | 68% | 63% | 0.67 [0.57, 0.76] | 0.37 | $0.027 |
| GPT-6.2 Sol | 3 | 66% | 57% | 0.64 [0.53, 0.73] | 0.25 | $0.077 |
| GLM-5.3-Flash | 2 | 60% | 63% | 0.60 [0.51, 0.69] | 0.27 | $0.005 |
| Gemini 3.8 Flash | 2 | 58% | 72% | 0.60 [0.51, 0.68] | 0.37 | $0.032 |

All seven other CDTL intervals overlap Gemini 3.1 Pro's (0.61-0.80). No CDTL model is statistically separated from the best.

### Why CDTL Is Harder

**Vocabulary Overlap:** CDTL uses terms like "Competency," "Credential," "Assessment," and "Course" extensively. These same terms appear throughout the LIF target schema. The AI finds many "close matches" that the reference does not accept. Some proposals were made by every model:

| CDTL Field | AI Proposed | Models Proposing | Gold-B |
|------------|-------------|------------------|--------|
| `Credential.credentialStatusType` | `Credential.status` | 8 of 8 | No match |
| `AssessmentProfile.LifeCycleStatusType` | `Assessment.status` | 8 of 8 | No match |
| `DurationProfile.minimumDuration` | `Credential.Requirements.minimumDuration` | 8 of 8 | No match |
| `Competency.codedNotation` | `CompetencyFramework.Competency.code` | 8 of 8 | No match |

When all eight models agree on a target that the reference rejects, the case is either a near-miss caused by shared vocabulary or a mapping the reference omits. This study did not adjudicate these cases; they are counted as false positives, which lowers every model's CDTL precision equally.

**Higher Stakes:** With a 71% positive rate (vs. 27% for PDP), there are more mappings to find but also more opportunities for false positives.

### Model Reliability on CDTL

**For PDP:** All models avoided invented targets. Choose based on cost and accuracy.

**For CDTL:** All models remained usable. Hallucinations (proposed target fields that do not exist in LIF) were rare:

| Model | CDTL Batch Hallucinations | Reliability |
|-------|---------------------------|-------------|
| Gemini 3.1 Pro | 0 | ✅ Reliable |
| Claude Sonnet 5.5 | 0 | ✅ Reliable |
| GPT-6.2 Sol | 0 | ✅ Reliable |
| GLM-5.3-Flash | 0 | ✅ Reliable |
| Gemini 3.8 Flash | 0 | ✅ Reliable |
| GPT-6 Luna | 1 | ✅ Reliable |
| Claude Haiku 5.5 | 2 | ✅ Reliable |
| Qwen 3.8 27B | 5 | ✅ Reliable (5% of proposals) |

**Practical implication:** For CDTL or similar technical schemas, the cheapest models are viable. GPT-6 Luna batch ($0.004 per run) and Claude Haiku 5.5 batch ($0.010) matched Claude Sonnet 5.5 (F0.5 = 0.67) at 3-7% of its cost. Gemini 3.1 Pro gave the highest accuracy (0.71) at $0.11.

![Schema Comparison: PDP vs CDTL](images/schema_comparison.png)

*Figure 6: CDTL is harder than PDP for every model (left); hallucinated targets stay at 5 or fewer per run (right).*

*Silver quality analysis: see Appendix E*

## 3.5 Type Classification and Transform Detection

### Summary

All AI models excel at classifying mapping types (95%+ accuracy). Transform detection is accurate on PDP (94-100%) and lower on CDTL (78-92%). No model showed a systematic failure in batch mode.

### Type Classification Results

**Question: Can AI correctly identify whether a mapping is a direct match, split, merge, or "no match"?**

| Model | PDP Type Accuracy | CDTL Type Accuracy |
|-------|-------------------|-------------------|
| Gemini 3.1 Pro | 100% | 99% |
| Claude Sonnet 5.5 | 100% | 100% |
| GPT-6.2 Sol | 100% | 95% |
| Qwen 3.8 27B | 100% | 99% |
| GLM-5.3-Flash | 100% | 99% |
| Claude Haiku 5.5 | 100% | 100% |
| GPT-6 Luna | 100% | 97% |
| Gemini 3.8 Flash | 100% | 100% |

*Batch mode, Gold-B Tier 2 metrics (correct pairings only).*

**Hypothesis H4 verdict:** ❌ **Refuted**

We hypothesized that type classification accuracy would increase with model size. Instead, every model achieves 100% on PDP and 95% or more on CDTL. Type classification is not a reasoning-intensive task; pattern matching suffices.

### Transform Detection Results

**Question: Can AI correctly identify when data values need conversion (e.g., date format changes, code translations)?**

Gold-B reference identifies 12 PDP fields (8.5%) and 44 CDTL fields (31.7%) requiring transforms. Detection accuracy varies by model:

| Model | Mode | PDP Accuracy | CDTL Accuracy | Notes |
|-------|------|--------------|---------------|-------|
| Claude Haiku 5.5 | Batch | **100%** | 90% | Perfect on PDP |
| GPT-6 Luna | Batch | **100%** | 87% | Perfect on PDP |
| Claude Sonnet 5.5 | Batch | **100%** | 79% | Perfect on PDP |
| Qwen 3.8 27B | Batch | 99% | 88% | |
| Gemini 3.8 Flash | Batch | 99% | 82% | |
| Gemini 3.1 Pro | Batch | 98% | **92%** | Highest on CDTL |
| GPT-6.2 Sol | Batch | 96% | 87% | Transform precision 62% on PDP |
| GLM-5.3-Flash | Batch | 94% | 80% | Transform precision 58% on PDP |

### Transform Over-Prediction

Two models over-predict transforms in batch mode on PDP: GPT-6.2 Sol (62% transform precision) and GLM-5.3-Flash (58%). Both flag a few more fields than require transforms. The effect on overall accuracy is small (96% and 94%), and in standard mode GPT-6.2 Sol reaches 100% transform precision on PDP.

| Metric (PDP) | GPT-6.2 Sol Standard | GPT-6.2 Sol Batch |
|--------------|----------------------|-------------------|
| Transform accuracy | 98% | 96% |
| Transform precision | 100% | 62% |

**Hypothesis H3 verdict:** ⚠️ **Partial**

Transform detection works across all tiers (94% or more on PDP, 78% or more on CDTL) with model-specific over-prediction. No clear tier advantage emerged.

*Detailed transform analysis: see Appendix F*

## 3.6 Variance and Reproducibility

### Summary

Running the same experiment multiple times produces similar results. Single runs are representative for comparing models with clearly different scores; differences of a few hundredths between similar models are within run-to-run variation.

### Multi-Run Pilot Results

We ran Qwen 3.8 27B six times and GLM-5.3-Flash six times under identical conditions (PDP, standard mode, Gold-B):

| Model | Runs | Precision CV | Recall CV | F0.5 CV | MCC CV | F0.5 Range |
|-------|------|--------------|-----------|---------|--------|------------|
| Qwen 3.8 27B | 6 | 4.1% | 1.4% | 3.5% | 2.5% | 0.72-0.80 |
| GLM-5.3-Flash | 6 | 2.9% | 1.9% | 2.3% | 2.0% | 0.73-0.77 |

**CV (Coefficient of Variation) < 5%** for all metrics indicates good reproducibility.

### Key Observations

1. **True positive counts are stable:** Qwen 3.8 27B found 28 or 29 correct mappings in every run; GLM-5.3-Flash found 29 or 30.

2. **Variance comes from borderline cases:** The differences between runs are mostly in false positives (7-11 for Qwen, 9-12 for GLM), on fields where the model is uncertain whether a mapping exists.

3. **Temperature 0.0 does not guarantee identical outputs:** Even with no sampling randomness requested, server-side effects and internal reasoning produce small run-to-run differences.

4. **Run-to-run variation is comparable to the gaps between leading models:** The F0.5 ranges of the two models overlap (0.72-0.80 and 0.73-0.77). The 95% confidence intervals in Section 3.2 lead to the same conclusion.

**Practical implication:** A single run is representative for broad comparisons, such as Tier 1 against Tier 2. For close comparisons between models, use several runs or report confidence intervals.

*Variance analysis: see Appendix G*

## 3.7 Transform Expression Generation (Experiment 2)

### Summary

Three of four models generated valid JSONata expressions for all 56 transforms; the fourth reached 94.6%. Model tier did not predict accuracy: one Tier 2 and one Tier 3 model shared the top score with another Tier 2 model.

### Combined Results (56 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Total Cost | Total Time |
|-------|------|--------------|-----------|------------|------------|
| **Claude Haiku 5.5** | 2 | 100% | **100%** | $0.024 | 4.1 min |
| **Gemini 3.8 Flash** | 2 | 100% | **100%** | $0.055 | 1.9 min |
| **GPT-6.2 Sol** | 3 | 100% | **100%** | $0.131 | 2.2 min |
| Claude Sonnet 5.5 | 3 | 96.4% | 94.6% | $0.275 | 2.8 min |

All models exceeded the "strong result" threshold of 90% full pass rate.

![Speed vs Accuracy](../exp2/outputs/v2/images/speed_vs_accuracy.png)

*Figure 7: Speed vs accuracy trade-off for transform generation. Bubble size represents total cost.*

![Cost vs Accuracy](../exp2/outputs/v2/images/cost_vs_accuracy.png)

*Figure 8: Cost vs accuracy for transform generation. Tier 2 models (blue) and Tier 3 models (red).*

### Hypothesis Verdicts

**H5: Can LLMs produce syntactically valid JSONata?**

**Result: YES (96.4-100%)**

All models achieved syntax validity of 96.4% or more. Three models produced no syntax errors. Claude Sonnet 5.5 produced 2 syntax errors, both on PDP date fields.

**H6: Can LLMs be constrained to use only approved functions?**

**Result: YES (98.1-100%)**

Of 222 syntactically valid expressions, one called a function outside the approved set: Claude Sonnet 5.5 used `$toArray` in one CDTL expression (98.1% function validity among its 54 valid expressions). All other models achieved 100%.

### The Tier Comparison

Tier 2 matched or exceeded Tier 3 on every measure:

| Comparison | Tier 2 Best | Tier 3 Best | Winner |
|------------|-------------|-------------|--------|
| Full pass rate | 100% (Haiku 5.5, Gemini 3.8 Flash) | 100% (GPT-6.2 Sol) | **Tie** |
| Cost | $0.024 | $0.131 | **Tier 2** (5x cheaper) |
| Function hallucinations | 0 | 0 (Sol), 1 (Sonnet) | **Tie** |

**Interpretation:** Transform expression generation is a more constrained task than open-ended schema mapping. With three models at 100%, this benchmark no longer separates the strongest models; cost and speed become the deciding factors.

### Speed vs. Cost Trade-off

| Model | Avg Time/Transform | Cost/Transform | Best For |
|-------|-------------------|----------------|----------|
| Gemini 3.8 Flash | 2.0s | $0.0010 | **Interactive use** |
| GPT-6.2 Sol | 2.4s | $0.0023 | — |
| Claude Sonnet 5.5 | 3.0s | $0.0049 | — |
| Claude Haiku 5.5 | 4.3s | $0.0004 | **Batch processing** |

Claude Haiku 5.5 is the cheapest and the slowest. Gemini 3.8 Flash is the fastest at 2.4 times the cost of Haiku per transform.

### Schema Difficulty

| Model | PDP Pass | CDTL Pass | Difference |
|-------|----------|-----------|------------|
| Claude Haiku 5.5 | 100% | 100% | 0% |
| Gemini 3.8 Flash | 100% | 100% | 0% |
| GPT-6.2 Sol | 100% | 100% | 0% |
| Claude Sonnet 5.5 | 83.3% | 97.7% | +14.4% |

Only Claude Sonnet 5.5 failed any transform; its 2 PDP failures account for its lower PDP rate.

### Failure Patterns

The 3 failures (all Claude Sonnet 5.5) fell into two categories:

**1. Invalid Syntax in Date Transforms (2 failures)**

The PDP fields `date_of_birth` and `course_end_date` produced expressions that do not parse (parser error near the token `as`).

**2. Non-Approved Function (1 failure)**

One CDTL expression for `Credential.Accreditation.accreditedBy` called `$toArray`, which is neither a built-in JSONata function nor one of the five approved custom functions.

No model failed on field names containing special characters (such as `@`), the main failure pattern in the v1 study.

### Expression Quality

When expressions succeeded, they were concise and used the approved functions. Examples from Claude Haiku 5.5:

**Simple transforms** used custom functions appropriately:
```jsonata
country ? $countryToISO(country) : null
```

**Date parsing** combined length checks with substring extraction:
```jsonata
$length(date_of_birth) = 8 ? $substring(date_of_birth, 0, 4) & '-' &
  $substring(date_of_birth, 4, 2) & '-' & $substring(date_of_birth, 6, 2) : null
```

**Enum mappings** used built-in `$lookup`, with backtick quoting for special-character field names (GPT-6.2 Sol):
```jsonata
$lookup({"Certificate":"Certificate","AssociateDegree":"Associate",
         "BachelorDegree":"Bachelor","MasterDegree":"Master",
         "DoctoralDegree":"Doctorate"}, Credential.`@type` ?? "") ?? null
```

The two Claude Sonnet 5.5 syntax failures used an `as $d` variable binding, which is not JSONata syntax (JSONata uses `:=`).

*Detailed transform analysis: see Appendix I*
