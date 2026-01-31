# 4. Discussion

## 4.1 Summary of Hypothesis Tests

**Experiment 1: Schema Mapping**

| Hypothesis | Plain Language | Result | Key Evidence |
|------------|----------------|--------|--------------|
| **H1** | Can traditional methods achieve reliable accuracy? | ❌ Failed | Best MCC = 0.43 (threshold: 0.50) |
| **H2** | Do larger AI models give better results? | ✅ Confirmed (diminishing returns) | T1→T2: +51%; T2→T3: +4% |
| **H3** | Can AI detect when transformation is needed? | ⚠️ Partial | >85% accuracy, but GPT-5.2 batch fails |
| **H4** | Does type classification scale with model size? | ❌ Refuted | Even smallest models achieve 87%+ |

**Experiment 2: Transform Expression Generation**

| Hypothesis | Plain Language | Result | Key Evidence |
|------------|----------------|--------|--------------|
| **H5** | Can LLMs produce syntactically valid JSONata? | ✅ Confirmed | 91-98% syntax validity across all models |
| **H6** | Can LLMs be constrained to approved functions? | ✅ Confirmed | 97.5-100% function compliance; 1 hallucination total |

### What This Means

**Traditional methods are insufficient.** Despite decades of research on text similarity, these approaches cannot reliably map education data schemas. The fundamental problem is that schema mapping requires understanding meaning, not just comparing strings.

**AI language models represent a genuine capability leap.** The 51% improvement from Tier 1 to Tier 2 is not incremental; it is transformational. These models can reason about concepts like "students are people" and "delivery method relates to instructional delivery."

**Bigger is not meaningfully better.** The 4% improvement from Tier 2 to Tier 3 does not justify 5-50x higher costs. For schema mapping, model size has reached a point of diminishing returns.

**Task complexity varies.** Type classification is easy (87%+ for all models); field pairing is moderate (71% precision for best model); transform detection is model-dependent.

## 4.2 The Over-Matching Problem

All methods, both traditional and AI, share a common failure mode: proposing mappings for fields that should have no match.

### How Over-Matching Manifests

Consider a field like `semester_session_gpa` in PDP. There is no corresponding field in LIF; it should be marked "no match." However:

- Embedding methods find `Course.courseGPAApplicability` (similarity: 0.77) and propose it
- AI models reason that "GPA" relates to "GPA" and propose a mapping

Both are wrong. `courseGPAApplicability` describes whether a course counts toward GPA calculation, not a student's actual GPA value. But the connection is plausible enough to fool automated methods.

### The Human Review Implication

This over-matching behavior means:

1. **AI cannot fully automate schema mapping.** Human experts must review proposals.

2. **AI changes the human task.** Instead of searching 521 options, humans verify ~30 proposals. This is faster but still requires expertise.

3. **False positives are the primary failure mode.** Our emphasis on precision (via F0.5) was appropriate; wrong mappings that look plausible can slip through review.

### Quantifying the Review Burden

For PDP with our best model (GPT-5.2 batch):

| Category | Count | Human Action Required |
|----------|-------|----------------------|
| Correct proposals | 25 | Verify and approve |
| Wrong proposals | 10 | Reject |
| Correct "no match" | ~100 | Spot-check sample |
| Missed mappings | 5 | Search manually |

**Estimated time savings:** Manual mapping of 141 fields might take 8-16 hours. AI-assisted review of 35 proposals plus spot-checking might take 1-3 hours, a 70-80% reduction but not elimination.

## 4.3 Cost-Effectiveness Analysis

### The Pareto Frontier

Some models offer strictly better cost-accuracy tradeoffs than others:

| Configuration | F0.5 | Cost | Dominated By |
|---------------|------|------|--------------|
| GPT OSS 120b batch | 0.71 | $0.005 | None (best value) |
| GPT-5.2 batch | 0.74 | $0.12 | None (best accuracy) |
| Claude Haiku batch | 0.59 | $0.05 | GPT OSS 120b |
| Claude Sonnet standard | 0.52 | $6.63 | Everything |

**Pareto-optimal choices:** GPT OSS 120b batch (best value) and GPT-5.2 batch (best accuracy). All other options are dominated: they cost more for equal or worse performance.

**Exception for CDTL:** The cost analysis changes because GPT OSS 120b fails on CDTL (53% hallucination rate). For CDTL, Claude Haiku batch becomes the Pareto-optimal choice.

### When to Pay More

| Scenario | Recommended Model | Rationale |
|----------|-------------------|-----------|
| Cost-constrained, PDP-like schema | GPT OSS 120b batch | $0.005, 96% of best accuracy |
| Maximum accuracy required, any schema | GPT-5.2 batch | $0.12, best overall performance |
| Technical schema (CDTL-like) | Claude Haiku batch | $0.05, only reliable option |
| Transform detection critical | Claude models (any) | GPT-5.2 has batch mode bug |

## 4.4 Limitations of This Study

### Ground Truth Quality

Our Gold-B reference dataset contains 38 PDP mappings (12 requiring transforms) and 99 CDTL mappings (44 requiring transforms). While carefully constructed from human expert manual verification plus AI-assisted expansion, this remains a moderate sample. Statistical confidence is limited:

- Observed precision of 71% has a 95% confidence interval of approximately ±12%
- Differences smaller than ~10% may not be statistically significant

Larger ground truth datasets would enable more precise conclusions.

### Single Prompt Version

We froze our prompt (v1.0) before execution to enable controlled comparison. However:

- Alternative prompt designs might yield different results
- Prompt optimization is a known technique for improving LLM performance
- Our results represent a lower bound on achievable accuracy

### Schema Generalizability

PDP and CDTL have distinct characteristics:

- PDP: Flat structure, simple names, 21% positive rate
- CDTL: Nested structure, technical vocabulary, 51% positive rate

Results may not generalize to schemas with different characteristics (e.g., very flat schemas, non-English field names, extremely high or low positive rates).

### Temporal Validity

AI capabilities and costs change rapidly:

- Model performance improves through updates
- Pricing typically decreases over time
- New models emerge regularly

Our results represent January 2026 conditions. The specific cost figures will become outdated; the relative rankings may shift.

### Reference Data Uncertainty

Even Gold-B contains judgment calls:

- Some mappings are debatable (e.g., does `country` map to `countryCode` or `residenceCountry`?)
- The silver quality analysis (Appendix E) documents cases where AI and human experts disagreed

We cannot claim our ground truth is definitively correct, only that it represents careful expert judgment.

## 4.5 Comparison to Prior Work

### Schema Matching Literature

Schema mapping has been studied extensively in database research. Traditional approaches include:

- **Linguistic matchers:** Compare names and descriptions (similar to our Tier 1)
- **Structure matchers:** Use schema structure (parent-child relationships)
- **Instance matchers:** Compare actual data values
- **Hybrid approaches:** Combine multiple techniques

Our Tier 1 results are consistent with this literature: linguistic matching alone achieves moderate precision (30-50%) but struggles with semantic relationships.

### LLM Applications to Data Tasks

Recent work has applied LLMs to data integration tasks:

- Entity matching (determining if two records refer to the same entity)
- Schema inference (determining data types and relationships)
- Data transformation (generating code to convert formats)

Our results contribute evidence that LLMs can assist with schema mapping specifically, with the important finding that smaller models suffice.

### Novel Contributions

This study contributes:

1. **Rigorous comparison across tiers:** Traditional methods vs. small LLMs vs. large LLMs with controlled variables

2. **Batch mode discovery:** The finding that single-call batch processing outperforms field-by-field approaches appears to be novel

3. **Schema-specific reliability:** The finding that certain models fail specifically on technical vocabularies (CDTL) has practical implications

4. **Cost-accuracy tradeoffs:** Concrete data showing diminishing returns from model size, with specific recommendations

## 4.6 Experiment 2: Transform Expression Generation

### Why Tier 2 Outperformed Tier 3

Experiment 2 produced a counterintuitive result: smaller models generated better transform expressions than larger ones. We propose three explanations:

**1. Task Constraint Reduces Complexity Advantage**

Schema mapping is an open-ended search problem (521 possible targets). Transform generation is a constrained code-writing problem (limited function vocabulary, clear input/output types). The additional reasoning capacity of Tier 3 models provides no benefit for constrained tasks.

**2. Overthinking Leads to Errors**

Larger models may generate more elaborate solutions when simpler ones suffice. For example, GPT-5.2 sometimes produced complex nested conditionals when a simple `$lookup` would work, increasing the chance of syntax errors.

**3. Training Data Alignment**

Tier 2 models may have encountered more JSONata examples during training, or their training emphasized code correctness over sophistication.

### The Custom Functions Approach

The near-elimination of function hallucinations (1 instance across 224 generations) validates the custom function approach:

- **Without constraints:** Models invent functions like `$countryNameToCode()` that do not exist
- **With constraints:** Models reliably use only approved functions

This suggests a general principle: when deploying LLMs for code generation, define a limited function vocabulary and explicitly enumerate allowed operations in the prompt.

### Production Readiness

Experiment 2 results are promising but not production-ready:

| Aspect | Status | Gap |
|--------|--------|-----|
| Syntax validity | ✅ 91-98% | Prompt improvements could reach 99%+ |
| Function compliance | ✅ 97.5-100% | Acceptable |
| Execution correctness | ❓ Not tested | Requires sample data validation |
| Edge case handling | ❓ Not tested | Null values, malformed input |

The next validation step is execution testing against sample data to verify that syntactically valid expressions produce semantically correct output.
