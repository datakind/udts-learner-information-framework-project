# 4. Discussion

## 4.1 Summary of Hypothesis Tests

**Experiment 1: Schema Mapping**

| Hypothesis | Plain Language | Result | Key Evidence |
|------------|----------------|--------|--------------|
| **H1** | Can traditional methods achieve reliable accuracy? | ❌ Failed | Best MCC = 0.37 on PDP, 0.13 on CDTL (threshold: 0.50) |
| **H2** | Do larger AI models give better results? | ✅ Confirmed (diminishing returns) | T1→T2: +93%; T2→T3: +2% |
| **H3** | Can AI detect when transformation is needed? | ⚠️ Partial | 94%+ on PDP, 78-92% on CDTL; some batch over-prediction |
| **H4** | Does type classification scale with model size? | ❌ Refuted | Every model achieves 95%+ |

**Experiment 2: Transform Expression Generation**

| Hypothesis | Plain Language | Result | Key Evidence |
|------------|----------------|--------|--------------|
| **H5** | Can LLMs produce syntactically valid JSONata? | ✅ Confirmed | 96.4-100% syntax validity across all models |
| **H6** | Can LLMs be constrained to approved functions? | ✅ Confirmed | 98.1-100% function compliance; 1 hallucination total |

### What This Means

**Traditional methods are insufficient.** These approaches cannot reliably map education data schemas, and larger embedding models do not change this: the 7.6-billion-parameter model scored below the 7.7-million-parameter model on PDP. Schema mapping requires understanding meaning, not just comparing text representations.

**AI language models represent a genuine capability leap.** The 93% improvement in F0.5 from Tier 1 to Tier 2 is not incremental. These models can reason about concepts like "students are people" and "delivery method relates to instructional delivery."

**Bigger is not meaningfully better.** The 2% improvement from Tier 2 to Tier 3 does not justify 4-30x higher costs. Among open-weights models with published sizes, a 27.8-billion-parameter model outscored a 320-billion-parameter model on both schemas.

**Task complexity varies.** Type classification is easy (95%+ for all models); field pairing is moderate (94% precision on PDP and 76% on CDTL for the best model); transform detection is model-dependent.

## 4.2 The Over-Matching Problem

All methods, both traditional and AI, share a common failure mode: proposing mappings for fields that should have no match.

### How Over-Matching Manifests

Consider a field like `time_to_credential` in PDP. There is no corresponding field in LIF; it should be marked "no match." However, EmbeddingGemma 2 proposes `Credential.Requirements.minimumDuration` with a similarity of 0.80, and blink-8M proposes `Credential.name`. The connection is plausible enough to fool automated methods.

AI models over-match less often, but they still do. On PDP in batch mode, the eight models proposed between 2 and 31 incorrect mappings per run. Examples: GPT-6 Luna and Gemini 3.8 Flash mapped `section_id` to `Course.identifier`; GLM-5.3-Flash and GPT-6 Luna mapped `grade` to `Course.resultType`; Gemini 3.8 Flash mapped `math_placement` to `Assessment.AssessmentPerformanceLevel.label`. Gold-B marks all three source fields as having no LIF equivalent.

### The Human Review Implication

This over-matching behavior means:

1. **AI cannot fully automate schema mapping.** Human experts must review proposals.

2. **AI changes the human task.** Instead of searching 521 options, humans verify about 30 proposals. This is faster but still requires expertise.

3. **False positives are the primary failure mode.** Our emphasis on precision (via F0.5) was appropriate; wrong mappings that look plausible can slip through review.

### Quantifying the Review Burden

For PDP with the best model (Gemini 3.1 Pro batch):

| Category | Count | Human Action Required |
|----------|-------|----------------------|
| Correct proposals | 29 | Verify and approve |
| Wrong proposals | 2 | Reject |
| Correct "no match" | 103 | Spot-check sample |
| Missed mappings | 9 | Search manually |

*Missed mappings = 38 Gold-B mappings minus 29 found.*

With the recommended value model (GLM-5.3-Flash batch), the counts are 29 correct proposals, 5 wrong proposals, 102 correct "no match" and 9 missed mappings.

**Estimated time savings:** Manual mapping of 141 fields is estimated to take 8-16 hours. Reviewing about 31-34 proposals plus spot-checking might take 1-3 hours, a 70-80% reduction but not elimination. These time figures are estimates, not measurements.

## 4.3 Cost-Effectiveness Analysis

### The Pareto Frontier

Some models offer strictly better cost-accuracy tradeoffs than others (PDP, batch mode):

| Configuration | F0.5 | Cost | Dominated By |
|---------------|------|------|--------------|
| GPT-6 Luna batch | 0.77 | $0.004 | None (lowest cost) |
| GLM-5.3-Flash batch | 0.83 | $0.005 | None (best value) |
| Qwen 3.8 27B batch | 0.87 | $0.027 | None |
| Gemini 3.1 Pro batch | 0.90 | $0.114 | None (best accuracy) |
| Claude Haiku 5.5 batch | 0.79 | $0.009 | GLM-5.3-Flash |
| Claude Sonnet 5.5 batch | 0.85 | $0.128 | Qwen 3.8 27B, Gemini 3.1 Pro |
| GPT-6.2 Sol batch | 0.79 | $0.074 | GLM-5.3-Flash |
| Gemini 3.8 Flash batch | 0.53 | $0.032 | Every model above |
| Claude Sonnet 5.5 standard | 0.79 | $7.55 | Every batch model except Gemini 3.8 Flash |

**Pareto-optimal choices:** GPT-6 Luna, GLM-5.3-Flash, Qwen 3.8 27B and Gemini 3.1 Pro, all in batch mode. All other options cost more for equal or worse performance.

**CDTL:** The frontier has two points: GPT-6 Luna batch (F0.5 0.67, $0.004) and Gemini 3.1 Pro batch (0.71, $0.111). Claude Haiku 5.5, Claude Sonnet 5.5 and Qwen 3.8 27B tie Luna's F0.5 at higher cost.

### When to Pay More

| Scenario | Recommended Model | Rationale |
|----------|-------------------|-----------|
| Cost-constrained, PDP-like schema | GLM-5.3-Flash batch | $0.005, 93% of best accuracy |
| Higher accuracy at low cost, PDP-like schema | Qwen 3.8 27B batch | $0.027, 98% of best accuracy |
| Maximum accuracy required, any schema | Gemini 3.1 Pro batch | $0.11, best F0.5 on both schemas |
| Technical schema (CDTL-like), cost-constrained | GPT-6 Luna batch | $0.004, ties Claude Sonnet 5.5 on F0.5 |
| Transform detection critical | Claude Haiku 5.5 or GPT-6 Luna batch | 100% on PDP, 87-90% on CDTL |

## 4.4 Limitations of This Study

### Ground Truth Quality

Our Gold-B reference dataset contains 38 PDP mappings (12 requiring transforms) and 99 CDTL mappings (44 requiring transforms). While carefully constructed from human expert manual verification plus AI-assisted expansion, this remains a moderate sample. Statistical confidence is limited:

- Differences of a few points in precision correspond to one or two mappings on PDP
- The 95% confidence interval of the best PDP model spans 0.75-0.96 in F0.5; the intervals of the top seven PDP models overlap
- Differences smaller than about 10% may not be statistically significant
- Each result except the multi-run pilot is a single run

Larger ground truth datasets would enable more precise conclusions.

### Single Prompt Version

We froze our prompt (v1.0) before execution to enable controlled comparison. However:

- Alternative prompt designs might yield different results
- Prompt optimization is a known technique for improving LLM performance
- Our results represent a lower bound on achievable accuracy

### Schema Generalizability

PDP and CDTL have distinct characteristics:

- PDP: Flat structure, simple names, 27% positive rate
- CDTL: Nested structure, technical vocabulary, 71% positive rate

Results may not generalize to schemas with different characteristics (e.g., very flat schemas, non-English field names, extremely high or low positive rates).

### Model Configuration

Three models (Claude Haiku 5.5, Claude Sonnet 5.5, GPT-6.2 Sol) do not accept a temperature setting and ran at their provider default. All models received the same reasoning-effort setting ("low"), but each provider translates it differently.

### Standard-Mode Costs

Standard-mode runs repeat the same 521-field target list in every request, which makes them sensitive to prompt caching. In this study they received no cache discount, and Claude standard runs paid a cache-write premium of 25% on input tokens. Reported standard-mode costs are therefore an upper bound. Batch-mode costs and all accuracy results are unaffected.

### Temporal Validity

AI capabilities and costs change rapidly:

- Model performance improves through updates
- Pricing typically decreases over time
- New models emerge regularly

Our results represent November 2026 conditions. The specific cost figures will become outdated; the relative rankings may shift.

### Reference Data Uncertainty

Even Gold-B contains judgment calls:

- Some mappings are debatable (e.g., does `country` map to `countryCode` or `residenceCountry`?)
- The silver quality analysis (Appendix E) documents cases where AI and human experts disagreed
- On CDTL, all eight models agreed on several targets that Gold-B marks as "no match" (Section 3.4), which suggests the reference may omit some valid mappings

We cannot claim our ground truth is definitively correct, only that it represents careful expert judgment.

## 4.5 Comparison to Prior Work

### Schema Matching Literature

Schema mapping has been studied extensively in database research. Traditional approaches include:

- **Linguistic matchers:** Compare names and descriptions (similar to our Tier 1)
- **Structure matchers:** Use schema structure (parent-child relationships)
- **Instance matchers:** Compare actual data values
- **Hybrid approaches:** Combine multiple techniques

Our Tier 1 results are consistent with this literature: linguistic matching alone achieves moderate precision (30-80% at very different recall levels) but struggles with semantic relationships.

### LLM Applications to Data Tasks

Recent work has applied LLMs to data integration tasks:

- Entity matching (determining if two records refer to the same entity)
- Schema inference (determining data types and relationships)
- Data transformation (generating code to convert formats)

Our results contribute evidence that LLMs can assist with schema mapping specifically, with the finding that smaller models suffice.

### Contributions

This study contributes:

1. **Comparison across tiers:** Traditional methods vs. small LLMs vs. large LLMs with controlled variables

2. **Batch mode cost profile:** Single-call batch processing costs 93-98% less than field-by-field processing, with an accuracy effect that depends on the model

3. **Model size evidence:** Published parameter counts did not predict accuracy, for either language models or embedding models

4. **Cost-accuracy tradeoffs:** Concrete data showing diminishing returns from model size, with specific recommendations

## 4.6 Experiment 2: Transform Expression Generation

### Why Tier Did Not Matter

Experiment 2 produced a ceiling effect: three of four models generated valid expressions for all 56 transforms. We propose two explanations:

**1. Task Constraint Reduces Complexity Advantage**

Schema mapping is an open-ended search problem (521 possible targets). Transform generation is a constrained code-writing problem (limited function vocabulary, clear input/output types). Current models of every size handle this constrained task.

**2. The Benchmark Is Saturated**

With 56 transforms and three models at 100%, the benchmark cannot separate the strongest models. The only failures (3 expressions, all from Claude Sonnet 5.5) are too few to support conclusions about tiers.

### The Custom Functions Approach

The near-elimination of function hallucinations (1 instance across 224 generations) supports the custom function approach:

- **Without constraints:** Models invent functions that do not exist
- **With constraints:** Models reliably use only approved functions

This suggests a general principle: when deploying LLMs for code generation, define a limited function vocabulary and explicitly enumerate allowed operations in the prompt.

### Production Readiness

Experiment 2 results are promising but not production-ready:

| Aspect | Status | Gap |
|--------|--------|-----|
| Syntax validity | ✅ 96.4-100% | Saturated for three of four models |
| Function compliance | ✅ 98.1-100% | Acceptable |
| Execution correctness | ❓ Not tested | Requires sample data validation |
| Edge case handling | ❓ Not tested | Null values, malformed input |

The next validation step is execution testing against sample data to verify that syntactically valid expressions produce semantically correct output. A harder benchmark is also needed to distinguish the leading models.
