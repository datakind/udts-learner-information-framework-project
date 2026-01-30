# Final Report Plan: Experiment 1 — AI-Assisted Schema Mapping

## Purpose of This Document

This plan outlines the structure and content for a **narrative final report** summarizing Experiment 1's findings. The report should be:

- **Accessible to non-ML experts** (education data professionals, stakeholders)
- **Scientifically rigorous** with clear methodology and evidence
- **Self-contained** for executive reading, with appendices for technical depth
- **Actionable** with clear recommendations

---

## Target Audience

1. **Primary:** DataKind stakeholders, education data professionals
2. **Secondary:** Technical reviewers who may implement recommendations
3. **Tertiary:** Future researchers building on this work

**Assumption:** Readers understand data schemas conceptually but may not know ML terminology like "F0.5 score" or "embeddings."

---

## Report Structure

### Cover Page
- Title: "Can AI Map Education Data Schemas? Findings from Experiment 1"
- Subtitle: "Comparing Traditional and AI Approaches to Automating PDP-to-LIF Field Mapping"
- Author, Date, Version

---

### Executive Summary (1 page)

**Purpose:** Busy readers should get the full story in one page.

**Content:**
1. **The Problem** (2-3 sentences)
   - Manual schema mapping is time-consuming
   - PDP and CDTL schemas need mapping to LIF
   - We tested whether AI can help

2. **What We Tested** (2-3 sentences)
   - 12 methods: 4 traditional text-matching, 8 AI language models
   - Across 2 schemas (PDP, CDTL) with ~140 fields each
   - 33 experiment runs, evaluated against human-verified ground truth

3. **Key Findings** (bullet points)
   - AI language models dramatically outperform traditional methods (+51% improvement)
   - Small AI models match large ones at 1/50th the cost
   - "Batch mode" (all fields at once) works better than one-by-one
   - CDTL schema is harder than PDP due to vocabulary overlap with target
   - Best result: 73.5% of proposed mappings correct, 83% of real mappings found

4. **Bottom Line Recommendation**
   - For PDP: Use GPT OSS 120b batch ($0.005/run, F0.5=0.71)
   - For CDTL: Use Claude Haiku batch ($0.05/run, F0.5=0.62)
   - Human review still required; AI narrows choices from 500+ to ~30

---

### 1. Introduction (2-3 pages)

#### 1.1 Background and Motivation

**Explain the problem in plain language:**
- What is schema mapping? (Translate: "A database has fields like `student_id`, `first_name`, etc. When moving data between systems, you need to know which field goes where. `first_name` → `Person.firstName` is obvious; `delivery_method` → `Course.instructionalDelivery` is not.")
- Why LIF matters (brief context on education data standards)
- Why automation matters (manual mapping is slow, expensive, error-prone)

**Historical context:**
- Previous attempts at this task
- Why this experiment was designed differently (controlled variables, frozen prompts)

#### 1.2 Research Questions

State the four hypotheses in plain language:

| Question | Plain Language |
|----------|----------------|
| H1 | Can simple text-matching find the right field pairs? |
| H2 | Do bigger AI models give better results? |
| H3 | Can AI detect when data transformation is needed? |
| H4 | Can AI classify mapping types (direct, split, merge)? |

#### 1.3 Scope and Limitations

- What we tested (PDP and CDTL to LIF)
- What we didn't test (CDTL to PDP, other schemas, production deployment)
- Known limitations of ground truth data

---

### 2. Methods (3-4 pages)

#### 2.1 Experimental Design

**Explain the tiered approach:**

```
Tier 1: Traditional Methods (Free, Instant)
├── Fuzzy Matching: "Are the words spelled similarly?"
├── Static Embeddings: "Do the descriptions share meaning?"
└── Sentence Transformers: "Does AI find semantic similarity?"

Tier 2: Small AI Models (~$0.01-0.15 per run)
├── GPT OSS 120b, Llama 4 Maverick, Claude Haiku, etc.
└── Can read instructions, output structured JSON

Tier 3: Large AI Models (~$0.80-6.60 per run)
├── GPT-5.2, Claude Sonnet, Gemini Pro
└── Strongest reasoning, highest cost
```

**Visual:** Diagram showing the approach hierarchy

#### 2.2 Data Sources

**Explain ground truth construction:**
- **Gold standard:** Tara's manual mappings (human expert)
- **Gold-B:** Enhanced with additional verification
- **Silver:** AI-generated, partially human-verified (explain why we used this)

**Table:** Dataset statistics
| Schema | Source Fields | Target Fields | Verified Mappings | Positive Rate |
|--------|---------------|---------------|-------------------|---------------|
| PDP | 141 | 521 | 30 | 21% |
| CDTL | 139 | 521 | 71 | 51% |

**Explain the needle-in-haystack problem:** "For each source field, the AI must pick the right target from 521 options—or correctly say 'none of these match.'"

#### 2.3 Evaluation Metrics

**Explain metrics in plain language with examples:**

| Metric | What It Measures | Example |
|--------|------------------|---------|
| **Precision** | "When AI proposes a match, how often is it right?" | 70% = 7 of 10 proposals are correct |
| **Recall** | "Of all real mappings, how many did AI find?" | 80% = found 24 of 30 |
| **F0.5** | Combined score (favoring precision) | We care more about avoiding wrong answers than missing some |
| **Hallucination Rate** | "Did AI invent fields that don't exist?" | 5% = made up fake targets |

**Why F0.5?** "A wrong mapping that looks plausible can slip through review and cause data errors. A missed mapping is immediately visible. So we penalize wrong answers more than missed ones."

#### 2.4 Experimental Protocol

- Temperature setting (0.0 for reproducibility)
- Prompt design (frozen, versioned)
- Two variants tested: Standard (one field at a time) vs. Batch (all fields at once)

**Reference:** Appendix A (DESIGN.md) for full technical protocol

---

### 3. Results (5-6 pages)

#### 3.1 Tier 1: Traditional Methods

**Key finding:** "Text-matching methods show promise but can't reliably distinguish mappable from unmappable fields."

**Explain with example:**
> "When we asked fuzzy matching to map `student_id`, it correctly found `Person.Identifier.identifier` because the words look similar. But when we asked about `delivery_method`, it failed—the correct target `Course.instructionalDelivery` doesn't share enough characters."

**Table:** Best Tier 1 results (simplified)
| Method | Correct Proposals | Found Mappings | Best Combined Score |
|--------|-------------------|----------------|---------------------|
| Sentence Transformer B | 44% | 69% | 0.47 |
| Sentence Transformer A | 46% | 21% | 0.37 |
| Fuzzy Matching | 42% | 17% | 0.33 |
| Static Embedding | 24% | 38% | 0.26 |

**Hypothesis H1 verdict:** ❌ Failed on PDP (MCC=0.43 < 0.50 threshold)

**Visual:** [PLACEHOLDER: Bar chart comparing Tier 1 methods]

**Reference:** Appendix B (TIER1_INTERPRETATION.md) for detailed analysis

#### 3.2 Tier 2/3: AI Language Models

**Key finding:** "AI language models dramatically outperform text-matching, achieving 70%+ precision where traditional methods managed 44%."

**The tier jump:**
| Metric | Tier 1 Best | Tier 2 Best | Improvement |
|--------|-------------|-------------|-------------|
| Precision | 44% | 70% | +26 points |
| F0.5 | 0.47 | 0.71 | +51% |

**Hypothesis H2 verdict:** ✅ Confirmed—diminishing returns from Tier 2 to Tier 3

**Table:** Best LLM results (PDP, batch mode)
| Model | Tier | Precision | Recall | F0.5 | Cost |
|-------|------|-----------|--------|------|------|
| GPT-5.2 | 3 | 71% | 83% | 0.74 | $0.12 |
| GPT OSS 120b | 2 | 70% | 77% | 0.71 | $0.005 |
| Claude Haiku | 2 | 56% | 80% | 0.59 | $0.05 |

**The surprising finding:** "The smallest, cheapest model (GPT OSS 120b at half a cent per run) performed nearly as well as the largest model (GPT-5.2 at 12 cents). This 24x cost difference yielded only 4% accuracy improvement."

**Visual:** [PLACEHOLDER: Cost vs. Accuracy scatter plot with Pareto frontier]

**Reference:** Appendix C (TIER_2_3_INTERPRETATION.md) for detailed analysis

#### 3.3 Batch vs. Standard Mode

**Key finding:** "Processing all fields at once ('batch mode') works better AND costs 20-50x less."

**Table:** Batch vs. Standard comparison
| Model | Standard F0.5 | Standard Cost | Batch F0.5 | Batch Cost | Savings |
|-------|---------------|---------------|------------|------------|---------|
| Claude Sonnet | 0.52 | $6.63 | 0.62 | $0.17 | 97% |
| GPT-5.2 | 0.66 | $0.83 | 0.74 | $0.12 | 86% |

**Why batch works better:** "When the AI sees all fields together, it can maintain consistency. Field-by-field processing loses context between calls."

**Reference:** Appendix D (BATCH_EXPERIMENT_REPORT.md)

#### 3.4 Schema-Specific Findings

**Key finding:** "CDTL schema is significantly harder than PDP—same methods score 15-20% lower."

| Schema | Best F0.5 | Best Precision | Challenge |
|--------|-----------|----------------|-----------|
| PDP | 0.74 | 71% | Finding needles in haystack |
| CDTL | 0.62 | 60% | Vocabulary overlap confuses AI |

**The CDTL problem explained:**
> "CDTL uses terms like 'Competency', 'Credential', and 'Assessment' extensively. These same terms appear in the LIF target schema. The AI finds many 'close matches' that aren't quite right—like matching `Credential.audienceLevelType` to `Credential.level` (incorrect: 'type of level' ≠ 'level')."

**Critical finding for CDTL:**
> "Non-Claude AI models hallucinate extensively on CDTL—inventing target fields that don't exist. GPT OSS 120b hallucinated 53% of the time. Only Claude models (Haiku, Sonnet) reliably work for CDTL."

**Reference:** Appendix E (SILVER_QUALITY_REPORT.md) for CDTL analysis

#### 3.5 Type Classification and Transform Detection

**Key finding:** "AI excels at classifying mapping types (97%+ accuracy) but transform detection varies by model."

**Hypothesis H4 verdict:** ❌ Refuted—even small models achieve near-perfect type classification

**Table:** Type and Transform accuracy
| Model | Type Accuracy | Transform Accuracy |
|-------|---------------|-------------------|
| Claude Sonnet | 98% | 93% |
| GPT-5.2 | 99% | 37% (batch) / 92% (standard) |
| Claude Haiku | 99% | 92% |

**The GPT-5.2 transform bug:**
> "GPT-5.2 works well for finding field pairs but over-predicts transforms in batch mode—flagging 64% of fields as needing transformation when only 14% actually do. Use Claude models if transform detection matters."

**Reference:** Appendix F (TRANSFORM_REPORT.md)

#### 3.6 Variance and Reproducibility

**Key finding:** "Single runs are representative—running the same experiment multiple times produces nearly identical results."

**Evidence:** Coefficient of variation < 5% across 6 runs of GPT OSS 120b

**Reference:** Appendix G (MULTI_RUN_PILOT_EXPERIMENT_REPORT.md)

---

### 4. Discussion (2-3 pages)

#### 4.1 Summary of Hypothesis Tests

| Hypothesis | Result | Implication |
|------------|--------|-------------|
| H1: Traditional methods sufficient | ❌ Failed | Need AI for reliable mapping |
| H2: Diminishing returns at scale | ✅ Confirmed | Small AI models offer best value |
| H3: Transform detection needs reasoning | ⚠️ Partial | Works, but model-specific issues |
| H4: Type classification scales with model | ❌ Refuted | Even small models excel |

#### 4.2 The Over-Matching Problem

**All methods share this failure mode:**
1. Find semantically similar target fields
2. Propose mappings for fields that should be "no match"
3. Create work for human reviewers

**Visual:** [PLACEHOLDER: Example of over-matching with confusion matrix]

**This limits practical deployment:** "AI can narrow 521 options to ~30 candidates, but humans must still verify. Full automation remains out of reach."

#### 4.3 Cost-Effectiveness Analysis

**Table:** Recommended configurations by use case
| Use Case | Model | Cost | Expected Accuracy | ROI |
|----------|-------|------|-------------------|-----|
| Budget-constrained | GPT OSS 120b batch | $0.005 | F0.5=0.71 | Best value |
| Maximum accuracy | GPT-5.2 batch | $0.12 | F0.5=0.74 | 24x cost for 4% gain |
| CDTL schemas | Claude Haiku batch | $0.05 | F0.5=0.62 | Only reliable option |

#### 4.4 Limitations

1. **Ground truth quality:** Gold-B has 30-71 verified mappings; larger test sets would increase confidence
2. **Single prompt version:** We froze prompts; optimization may improve results
3. **Two schemas only:** PDP and CDTL may not generalize to all education data
4. **Snapshot in time:** AI model capabilities and costs change rapidly

#### 4.5 Comparison to Prior Work

- How do these results compare to other schema mapping approaches?
- What's novel about this study?

---

### 5. Recommendations (1-2 pages)

#### 5.1 For Production Deployment

**Immediate recommendations:**

1. **Use batch mode** — 20-50x cheaper, equal or better accuracy
2. **Choose model by schema:**
   - PDP: GPT OSS 120b ($0.005, F0.5=0.71)
   - CDTL: Claude Haiku ($0.05, F0.5=0.62)
3. **Maintain human review** — AI narrows options, humans verify

**Workflow diagram:**
```
Source Schema (141 fields)
        ↓
   AI Batch Mapping
   (30 seconds, $0.05)
        ↓
   ~30 proposed mappings
   ~110 "no match" classifications
        ↓
   Human Expert Review
   (estimated 1-2 hours vs. 8+ hours manual)
        ↓
   Verified Mappings
```

#### 5.2 For Future Research

1. **Retrieval-augmented pipeline** — Use embeddings to pre-filter candidates, then LLM to verify
2. **Confidence calibration** — Route low-confidence predictions to human review
3. **Prompt optimization** — Test alternative prompting strategies
4. **Cross-schema testing** — Validate on additional education data schemas

#### 5.3 What Won't Help

- **Larger models alone** — Diminishing returns confirmed
- **Field-by-field processing** — Batch mode is superior
- **Non-Claude models for CDTL** — Hallucination rates too high

---

### 6. Conclusion (0.5 page)

**Restate the key message:**

AI language models can meaningfully assist schema mapping, reducing manual effort by narrowing 521 possible targets to ~30 candidates with 70%+ precision. Small, inexpensive models perform nearly as well as large ones. However, full automation remains out of reach—human expertise is still required to verify proposals and catch the 30% of suggestions that are wrong.

**The practical impact:**

For a 141-field schema like PDP, AI can:
- Process all fields in under a minute for $0.005-0.12
- Correctly identify ~25 of 30 real mappings
- Correctly classify ~100 of 111 "no match" fields
- Reduce human review time from 8+ hours to 1-2 hours

**Final word on model selection:**

The era of "bigger is always better" doesn't apply here. A $0.005 model achieves 96% of the accuracy of a $0.12 model. Choose based on schema characteristics and cost constraints, not marketing claims.

---

### Appendices

| Appendix | Document | Content |
|----------|----------|---------|
| A | DESIGN.md | Full experimental protocol |
| B | TIER1_INTERPRETATION.md | Detailed Tier 1 analysis |
| C | TIER_2_3_INTERPRETATION.md | Detailed LLM analysis |
| D | BATCH_EXPERIMENT_REPORT.md | Batch vs. standard comparison |
| E | SILVER_QUALITY_REPORT.md | Reference data quality |
| F | TRANSFORM_REPORT.md | Transform detection analysis |
| G | MULTI_RUN_PILOT_EXPERIMENT_REPORT.md | Variance analysis |
| H | T2S_EXPERIMENT_REPORT.md | Target-to-source experiment |
| I | Interactive HTML Report | Charts and full run data |

---

## Visual Elements to Create

1. **Tiered approach diagram** — Show progression from Tier 1 → Tier 3
2. **Cost vs. Accuracy scatter plot** — Pareto frontier highlighting best value
3. **Bar chart: Tier comparison** — F0.5 scores across tiers
4. **Confusion matrix examples** — Show over-matching pattern
5. **Schema comparison** — PDP vs. CDTL difficulty
6. **Workflow diagram** — Production deployment recommendation

---

## Style Guidelines

1. **Define jargon on first use:**
   - "Precision (the percentage of AI proposals that are correct)"
   - "Recall (the percentage of real mappings that AI found)"

2. **Use concrete examples:**
   - Not: "The model achieved high recall"
   - But: "The model found 25 of 30 correct mappings (83% recall)"

3. **Avoid unnecessary hedging:**
   - Not: "Results seem to suggest that smaller models might potentially perform comparably"
   - But: "Small models match large model performance at 1/24th the cost"

4. **Connect findings to practical impact:**
   - After every result, ask: "What does this mean for someone deploying this?"

5. **Be honest about limitations:**
   - Acknowledge small sample sizes, single prompt version, etc.

---

## Estimated Length

| Section | Pages |
|---------|-------|
| Executive Summary | 1 |
| Introduction | 2-3 |
| Methods | 3-4 |
| Results | 5-6 |
| Discussion | 2-3 |
| Recommendations | 1-2 |
| Conclusion | 0.5 |
| **Total (excluding appendices)** | **15-20 pages** |

---

## Next Steps

1. Review and approve this plan
2. Gather any missing data or run additional analyses if needed
3. Create visual elements
4. Draft each section
5. Internal review
6. Revise and finalize
