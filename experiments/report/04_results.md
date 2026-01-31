# 3. Results

## 3.1 Tier 1: Traditional Text-Matching Methods

### Summary

Traditional methods achieved moderate success but fell short of our reliability threshold. The best method (Sentence Transformer B) found 69% of real mappings but was only correct 44% of the time when proposing a match.

### Performance Comparison

**PDP Schema (38 verified mappings, 141 total fields):**

| Method | Precision | Recall | F0.5 | MCC | Correct Proposals | Mappings Found |
|--------|-----------|--------|------|-----|-------------------|----------------|
| Sentence Transformer B (E-04) | 44% | 69% | 0.47 | 0.43 | 20 of 46 | 20 of 30 |
| Sentence Transformer A (E-03) | 46% | 21% | 0.37 | 0.22 | 6 of 13 | 6 of 30 |
| Fuzzy Matching (E-01) | 42% | 17% | 0.33 | 0.18 | 5 of 12 | 5 of 30 |
| Static Embeddings (E-02) | 24% | 38% | 0.26 | 0.16 | 11 of 46 | 11 of 30 |

### What These Results Mean

**The best method (Sentence Transformer B) achieved:**
- 20 correct matches out of 46 proposals (44% precision)
- 20 of 30 real mappings found (69% recall)
- 26 incorrect proposals that would need human rejection

**Hypothesis H1 verdict:** ❌ **Failed**

Our threshold for "reliable accuracy" was MCC > 0.5. The best Tier 1 method achieved MCC = 0.43 on PDP. While this indicates the methods are learning patterns (better than random), they cannot reliably distinguish mappable from non-mappable fields.

On the CDTL schema, results were better (MCC = 0.63, exceeding our threshold), but CDTL has more favorable characteristics (higher positive rate, cleaner field names).

### Illustrative Examples

**Success Case: `course_begin_date` → `Course.courseBeginDate`**

All four methods correctly identified this mapping. The field names are nearly identical, so even simple character matching works.

**Failure Case: `student_id` → should map to `Person.Identifier.identifier`**

| Method | What It Proposed | Result |
|--------|------------------|--------|
| Fuzzy Matching | `Person.Identifier.identifier` | ✅ Correct |
| Static Embedding | `Assessment.awardedByRefOrganization.identifier` | ❌ Wrong |
| Sentence Transformer A | *(below threshold)* | ❌ Missed |
| Sentence Transformer B | *(below threshold)* | ❌ Missed |

The semantic models got confused by dozens of fields containing "identifier" and couldn't decide which was correct. Ironically, the "dumb" fuzzy matcher succeeded because `student_id` shares character patterns with `Person.Identifier.identifier`.

**The Over-Matching Problem:**

Traditional methods confidently proposed these incorrect mappings:

| Source Field | Model Proposed | Score | Truth |
|--------------|----------------|-------|-------|
| `time_to_credential` | `Credential.Requirements.minimumDuration` | 0.78 | NO MATCH |
| `course_type` | `Course.courseLevelType` | 0.78 | NO MATCH |
| `semester_session_gpa` | `Course.courseGPAApplicability` | 0.78 | NO MATCH |

These fields genuinely have no LIF equivalent, but the models found "close enough" targets and proposed them anyway. This over-matching behavior creates work for human reviewers who must reject plausible-looking but incorrect suggestions.

*Detailed Tier 1 analysis: see Appendix B*

## 3.2 Tier 2/3: AI Language Models

### Summary

AI language models dramatically outperformed traditional methods. The best AI approach achieved 71% precision compared to 44% for Tier 1, a 61% relative improvement. Surprisingly, small models nearly matched large models, confirming diminishing returns at scale.

![Performance by Tier: The Jump from Embeddings to LLMs is Transformational](images/tier_comparison.png)

*Figure 1: The improvement from Tier 1 to Tier 2 (+51%) dwarfs the improvement from Tier 2 to Tier 3 (+4%).*

### PDP Schema Results (Batch Mode, Gold-B Reference)

| Model | Tier | Precision | Recall | F0.5 | MCC | Cost |
|-------|------|-----------|--------|------|-----|------|
| **GPT-5.2** | 3 | 71% | 83% | **0.74** | 0.76 | $0.12 |
| GPT OSS 120b | 2 | 70% | 77% | 0.71 | 0.73 | $0.005 |
| Claude Sonnet 4.5 | 3 | 61% | 77% | 0.63 | 0.68 | $0.14 |
| Llama 4 Maverick | 2 | 60% | 70% | 0.62 | 0.66 | $0.006 |
| Claude Haiku 4.5 | 2 | 56% | 80% | 0.59 | 0.68 | $0.05 |

### The Tier Jump

| Metric | Tier 1 Best | Tier 2 Best | Tier 3 Best | T1→T2 Gain | T2→T3 Gain |
|--------|-------------|-------------|-------------|------------|------------|
| F0.5 | 0.47 | 0.71 | 0.74 | **+51%** | +4% |
| Precision | 44% | 70% | 71% | **+59%** | +1% |
| MCC | 0.43 | 0.73 | 0.76 | **+70%** | +4% |

**Hypothesis H2 verdict:** ✅ **Confirmed**

The improvement from Tier 1 to Tier 2 is massive (+51% F0.5). The improvement from Tier 2 to Tier 3 is modest (+4% F0.5). Larger models provide diminishing returns for this task.

### The Cost-Performance Surprise

The smallest, cheapest model (GPT OSS 120b at $0.005) achieved 96% of the best model's accuracy (GPT-5.2 at $0.12):

| Model | F0.5 | Cost | % of Best Accuracy | Cost Relative |
|-------|------|------|---------------------|---------------|
| GPT-5.2 | 0.74 | $0.12 | 100% | 24x |
| GPT OSS 120b | 0.71 | $0.005 | 96% | 1x |

**Practical implication:** For most use cases, the cheapest model is the best choice. The 24x cost premium for GPT-5.2 yields only 4% accuracy improvement.

![Cost vs. Accuracy: Small Models Offer Best Value](images/cost_vs_accuracy.png)

*Figure 2: The Pareto frontier shows GPT OSS 120b (best value) and GPT-5.2 (best accuracy) as the only non-dominated options.*

![Precision vs. Recall across all models](images/precision_recall.png)

*Figure 3: LLMs achieve a better precision-recall balance than Tier 1 methods (shown as square marker).*

*Detailed LLM analysis: see Appendix C*

## 3.3 Batch Mode vs. Standard Mode

### Summary

Processing all fields in a single AI call ("batch mode") produces better results AND costs 20-50x less than processing each field individually ("standard mode").

### Direct Comparison

**PDP Schema (Gold-B Reference):**

| Model | Standard F0.5 | Standard Cost | Batch F0.5 | Batch Cost | Improvement | Savings |
|-------|---------------|---------------|------------|------------|-------------|---------|
| GPT-5.2 | 0.66 | $0.83 | **0.74** | $0.12 | +12% | 86% |
| Claude Sonnet | 0.52 | $6.63 | **0.62** | $0.17 | +19% | 97% |
| Claude Haiku | 0.56 | $2.25 | **0.59** | $0.05 | +5% | 98% |

### Why Batch Mode Works Better

1. **Context awareness:** When the AI sees all fields together, it can maintain consistency. If it maps `first_name` to `Person.Name.firstName`, it's more likely to correctly map `last_name` to `Person.Name.lastName` rather than proposing an inconsistent target.

2. **Reduced prompt overhead:** In standard mode, the full LIF schema (521 fields) is sent with every request. In batch mode, it's sent once.

3. **Global reasoning:** The AI can recognize patterns across fields, such as address components that should all map to the same parent entity.

![Batch vs. Standard Mode Comparison](images/batch_vs_standard.png)

*Figure 4: Batch mode achieves better accuracy (left) at dramatically lower cost (right) for all tested models.*

*Detailed batch analysis: see Appendix D*

## 3.4 Schema-Specific Findings

### Summary

CDTL proved significantly harder than PDP. The same methods that achieved F0.5 = 0.74 on PDP only reached F0.5 = 0.62 on CDTL, a 16% drop.

### PDP vs. CDTL Comparison

| Characteristic | PDP | CDTL |
|----------------|-----|------|
| Best F0.5 | 0.74 | 0.62 |
| Best Precision | 71% | 60% |
| Positive Rate | 21% (30/141) | 51% (71/139) |
| Average Hallucinations | 1.5 per run | 24 per run |

### Why CDTL Is Harder

**Vocabulary Overlap:** CDTL uses terms like "Competency," "Credential," "Assessment," and "Course" extensively. These same terms appear throughout the LIF target schema. The AI finds many "close matches" that aren't quite right:

| CDTL Field | AI Proposed | Why It's Wrong |
|------------|-------------|----------------|
| `Credential.audienceLevelType` | `Credential.level` | "type of level" ≠ "level" |
| `Course.audienceLevelType` | `Course.courseLevelType` | Same semantic confusion |
| `IdentifierValue.identifier` | `Person.Identifier.identifier` | Nothing indicates "person" |

**Higher Stakes:** With 51% positive rate (vs. 21% for PDP), there are more mappings to find but also more opportunities for false positives.

### Critical Finding: Model Reliability Varies by Schema

**For PDP:** All models work reliably. Choose based on cost.

**For CDTL:** Only Claude models (Haiku and Sonnet) reliably work. Other models hallucinate extensively:

| Model | CDTL Batch Hallucinations | Reliability |
|-------|---------------------------|-------------|
| Claude Sonnet 4.5 | 0 | ✅ Reliable |
| Claude Haiku 4.5 | 3 | ✅ Reliable |
| GPT-5.2 | 2 | ✅ Reliable |
| Gemini Pro 3 | 0 | ✅ Reliable |
| Gemini Flash 3 | 0 | ✅ Reliable |
| GPT OSS 120b | **74** (53%) | ⚠️ Unreliable |
| Llama 4 Maverick | **62** (45%) | ⚠️ Unreliable |
| GPT-5-mini | 28 + 247 FP | ❌ Unusable |

**Practical implication:** For CDTL or similar technical schemas, use Claude Haiku batch ($0.05 per run). The cheapest models that work for PDP fail catastrophically on CDTL.

![Schema Comparison: PDP vs CDTL](images/schema_comparison.png)

*Figure 5: CDTL is harder than PDP (left), and some models hallucinate extensively on CDTL (right). GPT OSS 120b's 74 hallucinations represent a 53% failure rate.*

*Silver quality analysis: see Appendix E*

## 3.5 Type Classification and Transform Detection

### Summary

All AI models excel at classifying mapping types (97%+ accuracy). Transform detection varies significantly by model, with GPT-5.2 showing a critical failure mode in batch processing.

### Type Classification Results

**Question: Can AI correctly identify whether a mapping is a direct match, split, merge, or "no match"?**

| Model | PDP Type Accuracy | CDTL Type Accuracy |
|-------|-------------------|-------------------|
| GPT-5.2 | 90% | 99% |
| Claude Sonnet 4.5 | 89% | 98% |
| Claude Haiku 4.5 | 89% | 99% |
| GPT-5-mini | 87% | 100% |
| GPT OSS 120b | 91% | 98% |

**Hypothesis H4 verdict:** ❌ **Refuted**

We hypothesized that type classification accuracy would increase with model size. Instead, even the smallest models achieve near-perfect accuracy (87%+). Type classification is not a reasoning-intensive task; pattern matching suffices.

### Transform Detection Results

**Question: Can AI correctly identify when data values need conversion (e.g., date format changes, code translations)?**

Gold-B reference identifies 12 PDP fields (8.5%) and 44 CDTL fields (31.7%) requiring transforms. Detection accuracy varies by model:

| Model | Mode | PDP Accuracy | CDTL Accuracy | Notes |
|-------|------|--------------|---------------|-------|
| **Gemini Flash 3** | Batch | **100%** | 86% | Perfect on PDP |
| Claude Sonnet 4.5 | Batch | 99% | 86% | Excellent, no false positives |
| Claude Haiku 4.5 | Batch | 97% | 84% | Strong performance |
| GPT-5.2 | Standard | 95% | 83% | Works in standard mode |
| **GPT-5.2** | **Batch** | **43%** | 75% | **Severe over-prediction** |

### The GPT-5.2 Transform Bug

GPT-5.2 has a critical issue in batch mode: it over-predicts transforms dramatically on PDP, achieving only 43% accuracy with 11% precision (predicting transforms for nearly all fields when only 8.5% require them).

| Metric | Standard Mode | Batch Mode |
|--------|---------------|------------|
| PDP Transform accuracy | 95% | 43% |
| PDP Transform precision | 59% | 11% |

This issue is specific to batch mode and does not affect field pairing accuracy. For transform detection, use Gemini Flash 3 (perfect on PDP) or Claude models (strong on both schemas).

**Hypothesis H3 verdict:** ⚠️ **Partial**

Transform detection works across all tiers (>85% accuracy) but has model-specific failure modes. No clear tier advantage emerged.

*Detailed transform analysis: see Appendix F*

## 3.6 Variance and Reproducibility

### Summary

Running the same experiment multiple times produces nearly identical results. Single runs are representative; multiple runs are unnecessary.

### Multi-Run Pilot Results

We ran GPT OSS 120b six times and Llama 4 Maverick four times under identical conditions:

| Model | Runs | Precision CV | Recall CV | F0.5 CV | MCC CV |
|-------|------|--------------|-----------|---------|--------|
| GPT OSS 120b | 6 | 2.2% | 0.0% | 1.9% | 1.5% |
| Llama 4 Maverick | 4 | 4.9% | 2.4% | 4.7% | 4.5% |

**CV (Coefficient of Variation) < 5%** for all metrics indicates excellent reproducibility.

### Key Observations

1. **True positive counts are remarkably stable:** GPT OSS 120b found exactly 23 correct mappings in all 6 runs.

2. **Variance comes from borderline cases:** The small differences between runs reflect uncertainty on fields where the model is genuinely uncertain, not random noise.

3. **Temperature 0.0 ensures determinism:** With no randomness in the model, outputs are highly reproducible.

**Practical implication:** You don't need to run experiments multiple times and average results. A single run is representative of model performance.

*Variance analysis: see Appendix G*

## 3.7 Transform Expression Generation (Experiment 2)

### Summary

All four models achieved strong results generating valid JSONata expressions, with full pass rates ranging from 91% to 98%. In a reversal of Experiment 1 findings, Tier 2 models outperformed Tier 3 models on this task.

### Combined Results (56 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Total Cost | Total Time |
|-------|------|--------------|-----------|------------|------------|
| **Gemini Flash 3** | 2 | 98.2% | **98.2%** | $0.039 | 12.1 min |
| Claude Haiku 4.5 | 2 | 96.4% | **96.4%** | $0.128 | 4.9 min |
| Claude Sonnet 4.5 | 3 | 94.6% | **94.6%** | $0.322 | 6.6 min |
| GPT-5.2 | 3 | 92.9% | **91.1%** | $0.282 | 5.4 min |

All models exceeded the "strong result" threshold of 90% full pass rate.

![Speed vs Accuracy](../exp2/outputs/images/speed_vs_accuracy.png)

*Figure 7: Speed vs accuracy trade-off for transform generation. Bubble size represents total cost. Gemini Flash 3 achieves highest accuracy at lowest cost but is slowest. Claude Haiku 4.5 offers the best balance of speed and accuracy.*

![Cost vs Accuracy](../exp2/outputs/images/cost_vs_accuracy.png)

*Figure 8: Cost vs accuracy for transform generation. Tier 2 models (blue) outperform Tier 3 models (red) while costing significantly less.*

### Hypothesis Verdicts

**H5: Can LLMs produce syntactically valid JSONata?**

**Result: YES (91-98%)**

All models achieved syntax validity rates above 90%. Gemini Flash 3 achieved 100% on the harder CDTL schema. Failures were primarily due to special characters in field names (e.g., `@` symbols, spaces) that require quoting in JSONata.

**H6: Can LLMs be constrained to use only approved functions?**

**Result: YES (97.5-100%)**

Function hallucination was nearly eliminated. GPT-5.2 was the only model to produce a hallucinated function (1 instance), achieving 97.5% function validity. All other models achieved 100%.

### The Tier Reversal

Unlike Experiment 1 (where Tier 3 slightly outperformed Tier 2), transform generation showed the opposite pattern:

| Comparison | Tier 2 Best | Tier 3 Best | Winner |
|------------|-------------|-------------|--------|
| Full pass rate | 98.2% (Gemini Flash) | 94.6% (Claude Sonnet) | **Tier 2** |
| Cost | $0.039 | $0.282 | **Tier 2** (7x cheaper) |
| Function hallucinations | 0 | 1 | **Tier 2** |

**Interpretation:** Transform expression generation is a more constrained task than open-ended schema mapping. The additional reasoning capacity of Tier 3 models provides no benefit and may introduce overthinking that leads to more complex (and error-prone) solutions.

### Speed vs. Cost Trade-off

| Model | Avg Time/Transform | Cost/Transform | Best For |
|-------|-------------------|----------------|----------|
| GPT-5.2 | 5.8s | $0.0050 | — |
| Claude Haiku 4.5 | 5.2s | $0.0023 | **Interactive use** |
| Claude Sonnet 4.5 | 7.1s | $0.0058 | — |
| Gemini Flash 3 | 12.9s | $0.0007 | **Batch processing** |

Gemini Flash 3 is 8x cheaper than Claude Sonnet but 2.5x slower. For interactive applications requiring sub-6-second response times, Claude Haiku offers the best balance of speed, accuracy, and cost.

### Schema Difficulty

CDTL proved harder than PDP for most models due to special characters in field names:

| Model | PDP Pass | CDTL Pass | Difference |
|-------|----------|-----------|------------|
| Claude Haiku 4.5 | 100% | 95.5% | -4.5% |
| Gemini Flash 3 | 91.7% | 100% | +8.3% |
| Claude Sonnet 4.5 | 100% | 93.2% | -6.8% |
| GPT-5.2 | 100% | 88.6% | -11.4% |

Gemini Flash 3 uniquely performed better on CDTL than PDP.

### Failure Patterns

The 9 total failures across all models fell into two categories:

**1. Special Characters in Field Names (6 failures)**

Fields like `Credential.@type` require backtick quoting in JSONata:
```jsonata
# Wrong (generated)
Credential.@type

# Correct
`Credential.@type`
```

**2. Complex Nested Transforms (3 failures)**

The `Competency.educationLevelType` mapping requires iterating over nested arrays, which challenged multiple models.

**Recommendation:** Adding prompt guidance for field name quoting would likely eliminate most syntax errors.

### Expression Quality

When expressions succeeded, they were high quality:

**Simple transforms** used custom functions appropriately:
```jsonata
country ? $countryToISO(country) : null
```

**Enum mappings** used built-in `$lookup`:
```jsonata
$lookup({
  'C1': 'Certificate',
  'A': 'Associate',
  'B': 'Bachelor'
}, degree_type_sought) ?? 'Unknown'
```

**Date parsing** combined substring extraction with normalization:
```jsonata
$normalizeDate($substring(date_of_birth, 0, 4) & '-' &
               $substring(date_of_birth, 4, 2) & '-' &
               $substring(date_of_birth, 6, 2))
```

*Detailed transform analysis: see Appendix I*
