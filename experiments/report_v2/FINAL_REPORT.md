&nbsp;

&nbsp;

&nbsp;

**Can AI Map and Transform Education Data?**

*Findings from Experiments 1 & 2: Evaluating Agentic Components for AI-Assisted Schema Mapping and Transform Expression Generation (v2: November 2026 Model Suite)*

&nbsp;

&nbsp;

&nbsp;

&nbsp;

| | |
|:--|:--|
| **Author:** | Olivier Mills (Baobab Tech) |
| **Client:** | DataKind |
| **Date:** | November 29, 2026 |
| **Version:** | 2.0 |


# Summary for Decision-Makers

## The Challenge

When education organizations share data, they face a fundamental problem: different systems use different formats. A student record in one database might have fields labeled "student_id" and "first_name," while another system expects "Person.Identifier" and "Person.Name.firstName." Before data can flow between systems, someone must create a translation guide, matching each field in the source system to its counterpart in the destination system.

This translation process, called schema mapping, has traditionally required skilled professionals to manually examine hundreds of fields, understand their meaning, and find the correct matches. For a typical dataset with 140 fields, this work is estimated to take 8 to 16 hours of expert time and remains prone to human error.

## About This Edition

This is the second edition (v2) of this study. The first edition (v1, January 2026) evaluated the AI models available at that time. This edition repeats the same experiments, with the same data, instructions and scoring, using the AI models available in November 2026. Only the AI models changed. All AI requests in this edition were sent through a service that guarantees the AI providers do not retain the data.

> **What Changed Since the First Edition**
>
> - **Higher accuracy.** On the same tasks and scoring, the November 2026 AI systems scored higher than the January 2026 systems they replaced in 13 of 16 comparisons, equal in 2 and lower in 1.
> - **More usable options.** In the first edition, only one provider's models worked reliably on the more technical dataset; the others invented non-existent fields. In this edition, every system tested worked reliably on both datasets, and the cheapest options cost under one cent per run.
> - **Corrections to the first edition.** Re-checking the first edition found a labelling error in its main tables and several minor errors (Section 1.4). The corrected figures are higher than those printed, and no conclusion or recommendation of the first edition changes.

## Why This Matters Now: The Rise of Agentic AI

Recent advances in artificial intelligence have produced systems capable of autonomous reasoning and task execution, often called "agentic AI." These systems can read instructions, reason about problems, and take actions to accomplish goals. However, deploying agentic AI in production requires understanding which underlying components work reliably and cost-effectively.

This study evaluates two foundational capabilities that agentic AI systems need for data integration tasks:

1. **Schema Mapping:** Can AI correctly identify which data fields correspond to each other across different systems?
2. **Code Generation:** Can AI write the transformation logic needed to convert data values between formats?

These capabilities form the building blocks for more sophisticated agentic workflows in data engineering.

## What We Found

### Agentic Components Perform Well on Structured Tasks

On the simpler of the two datasets, the best AI systems were correct for 91% to 94% of the field matches they proposed and found about 76% of all real matches. Traditional automated methods were correct for 44% of their proposals. AI processes an entire dataset in a single request costing between less than one cent and 13 cents.

For code generation, three of the four AI systems tested produced valid transformation logic for all 56 test cases; the fourth succeeded in 95% of cases. The cost was less than half a cent per transformation.

### Human Oversight Remains Essential

AI does not eliminate the need for human review. On the more technical of the two datasets, the best AI system was correct for 76% of its proposals and found 58% of the real matches. The practical benefit is transforming the task from "examine every field manually" to "review and verify AI suggestions."

This finding has implications for agentic AI deployment: even capable systems benefit from human-in-the-loop validation, particularly for consequential decisions.

### Larger AI Systems Are Not Necessarily Better

The largest, most expensive AI systems did not perform meaningfully better than smaller, more economical alternatives. On the simpler dataset, a small AI system costing half a cent per run (GLM-5.3-Flash) reached 93% of the accuracy of the best system, which cost 22 times more. A mid-sized open model with 27 billion parameters (Qwen 3.8 27B) reached 98% of the best accuracy at one quarter of its cost.

Size measured in parameters did not predict accuracy either. The 27-billion-parameter Qwen model outscored a 320-billion-parameter model on both datasets. For code generation, the cheapest system (Claude Haiku 5.5) was among the three with a perfect score, at less than one tenth of the cost of the most expensive system.

This suggests that for well-defined agentic tasks, organizations should select AI components based on demonstrated performance rather than assuming that larger models are superior.

## Practical Implications

### Cost Efficiency

For a typical 140-field dataset:
- Traditional manual approach: an estimated 8-16 hours of expert time
- AI-assisted approach: between $0.004 and $0.13 in AI costs per run, plus human review time

### Recommended Approach for Agentic Data Integration

1. Use AI to generate initial field matches and transformation code
2. Have human experts review AI suggestions, focusing on low-confidence predictions
3. Verify a sample of high-confidence predictions to catch systematic errors
4. Test transformation code against sample data before production use

### Key Considerations for Agentic AI Deployment

- **Human oversight remains essential.** Agentic AI accelerates work but does not replace the need for domain expertise and validation.
- **Task characteristics matter.** Technically complex datasets produce lower accuracy than simpler ones for every system tested.
- **Cost efficiency favors appropriately-sized systems.** Premium AI services do not provide proportional benefits for well-defined tasks.
- **Results change quickly.** Between January and November 2026, the AI systems available for this task became more accurate, and the reliability problems that limited model choice in the first edition largely disappeared. Organizations should re-test periodically.

## Conclusion

The agentic AI components evaluated in this study can meaningfully assist with data integration tasks in education. The technology reduces costs and accelerates timelines while maintaining accuracy suitable for production use with appropriate human oversight.

Organizations considering agentic AI for data integration should pilot the approach with representative data, establish review procedures appropriate to their accuracy requirements, and select AI components based on demonstrated performance rather than marketing claims about capability.


# Technical Executive Summary

## The Problem

Education data systems store information in different formats. When data moves between systems (such as from the Postsecondary Data Partnership (PDP) to the Learner Information Framework (LIF)), someone must determine which fields correspond to each other. A field called `student_id` in one system might map to `Person.Identifier.identifier` in another. This "schema mapping" process is traditionally manual, time-consuming, and error-prone.

## Agentic AI Context

Agentic AI systems, those capable of autonomous reasoning and multi-step task execution, require reliable underlying components. For data integration workflows, two foundational capabilities are essential: (1) semantic understanding to identify field correspondences across schemas, and (2) code generation to produce transformation logic. This study evaluates these agentic components to determine which approaches offer the best balance of accuracy, cost, and reliability for production deployment.

## About Version 2

This report (v2, November 2026) repeats the v1 experiments (January 2026) with the models available in November 2026. Data, prompts, reference datasets, metrics and evaluation code are unchanged. Every language-model request went through Vercel AI Gateway with zero data retention enforced and one serving host pinned per model. All results use the Gold-B reference dataset unless stated otherwise. Section 1.4 corrects a reference-labelling error and minor errors in the Version 1 report; none changes a Version 1 conclusion.

## What We Tested

We evaluated **14 methods** across three tiers of sophistication:

- **Tier 1 (Traditional):** Six text-matching approaches that compare field names and descriptions: one character-matching method and five embedding models from 8 million to 7.6 billion parameters
- **Tier 2 (Small AI):** Five compact or low-cost language models that can read instructions and reason about semantics
- **Tier 3 (Large AI):** Three frontier language models with the strongest reasoning capabilities

We tested these on **two schemas** (PDP and CDTL), each containing approximately 140 source fields that needed mapping to 521 possible target fields in LIF. All results were evaluated against human-verified ground truth.

## Key Findings

1. **AI language models dramatically outperform traditional methods.** On PDP, the best AI approach (Gemini 3.1 Pro, batch mode) achieved 94% precision (correct proposals) and F0.5 = 0.90. The best traditional method (blink-8M) achieved 44% precision and F0.5 = 0.45.

2. **Small AI models match large ones at a fraction of the cost.** GLM-5.3-Flash ($0.005 per run) achieved 93% of the F0.5 of the best model (Gemini 3.1 Pro at $0.11 per run). Qwen 3.8 27B ($0.027 per run) achieved 98%. The Tier 2 to Tier 3 gain in best F0.5 was 2%, and the 95% confidence intervals of the top seven models overlap.

3. **Parameter count does not predict accuracy.** Qwen 3.8 27B (27.8 billion parameters, all active) outscored GLM-5.3-Flash (320 billion parameters, 18 billion active) on both schemas: F0.5 0.87 vs 0.83 on PDP and 0.67 vs 0.60 on CDTL. Among embedding models, the 8-million-parameter blink-8M outscored the 7.6-billion-parameter Qwen3-Embedding-8B on PDP (0.45 vs 0.30).

4. **"Batch mode" costs 93-98% less than field-by-field processing; its accuracy effect depends on the model.** Processing all fields in a single call raised F0.5 for five of eight models on PDP (up to +21% for Gemini 3.1 Pro), left one unchanged, and lowered it for two (GPT-6 Luna -9%, Gemini 3.8 Flash -27%).

5. **Schema characteristics matter.** The CDTL schema proved harder than PDP (best F0.5 of 0.71 vs. 0.90) because its vocabulary overlaps with the target schema.

6. **All eight models are usable on the technical schema.** On CDTL in batch mode, five of eight models proposed no non-existent target fields; the highest count was 5 (Qwen 3.8 27B). Model choice for CDTL is no longer restricted to one provider.

## Experiment 2: Can AI Write the Transform Code?

Building on Experiment 1, we tested whether AI can generate the actual transformation expressions (JSONata code) for mappings that require data conversion.

**Key Findings:**

1. **Three of four models achieved a 100% full pass rate.** Claude Haiku 5.5, Gemini 3.8 Flash and GPT-6.2 Sol produced syntactically valid expressions using only approved functions for all 56 transforms. Claude Sonnet 5.5 achieved 94.6%.

2. **Tier 2 models matched or exceeded Tier 3.** Both Tier 2 models scored 100%; the Tier 3 models scored 100% (GPT-6.2 Sol) and 94.6% (Claude Sonnet 5.5).

3. **Custom function constraints hold.** One expression out of 224 called a non-approved function (Claude Sonnet 5.5, `$toArray`).

4. **The cheapest model was also among the most accurate.** Claude Haiku 5.5 cost $0.024 for all 56 transforms; Gemini 3.8 Flash was the fastest at 2.0 seconds per transform.

| Use Case | Recommended Model | Cost (56 transforms) | Time | Pass Rate |
|----------|-------------------|---------------------|------|-----------|
| Batch processing | Claude Haiku 5.5 | $0.02 | 4.1 min | 100% |
| Interactive use | Gemini 3.8 Flash | $0.06 | 1.9 min | 100% |

## Bottom Line

**Experiment 1 (Schema Mapping):**

| Schema | Recommended Model | Cost per Run | Expected Accuracy |
|--------|-------------------|--------------|-------------------|
| **PDP** | GLM-5.3-Flash (batch) | $0.005 | F0.5 = 0.83 |
| **CDTL** | GPT-6 Luna (batch) | $0.004 | F0.5 = 0.67 |

**Experiment 2 (Transform Expressions):**

| Use Case | Recommended Model | Cost per Transform | Pass Rate |
|----------|-------------------|-------------------|-----------|
| **Batch** | Claude Haiku 5.5 | $0.0004 | 100% |
| **Interactive** | Gemini 3.8 Flash | $0.0010 | 100% |

**Practical impact:** For a 141-field schema, GLM-5.3-Flash processes all fields in one call for half a cent. On PDP it proposed 34 mappings, of which 29 were correct, and correctly rejected 102 fields with no valid target. For the subset requiring transforms, AI can generate valid JSONata expressions for all 56 test cases for less than a tenth of a cent each. This reduces human review from inspecting every field to verifying a short list of proposals, but does not eliminate the need for human verification.

**The key insight for agentic AI deployment:** The assumption that larger models are always better does not hold for these foundational agentic tasks. In both experiments, smaller and cheaper models matched or nearly matched the most expensive ones, and parameter count did not predict accuracy. When building agentic workflows, select component models based on empirical performance for the specific task, schema characteristics, and interactivity requirements, not on general capability benchmarks or model size.


# 1. Introduction

## 1.1 Background and Motivation

### What Is Schema Mapping?

Every database organizes information using a "schema," a blueprint that defines what fields exist and how they relate to each other. A student information system might have fields like `student_id`, `first_name`, `date_of_birth`, and `enrollment_date`. A different system storing similar information might call these fields `Person.Identifier.identifier`, `Person.Name.firstName`, `Person.birthDate`, and `Enrollment.entryDate`.

**Schema mapping** is the process of determining which fields in one system correspond to which fields in another. Some mappings are obvious: `first_name` clearly corresponds to `Person.Name.firstName`. Others require domain expertise: `delivery_method` corresponds to `Course.instructionalDelivery`, but only someone familiar with education data would recognize this relationship.

### Why This Matters for Education Data

The Learner Information Framework (LIF) is emerging as a common standard for representing education data. Organizations using other schemas (such as the Postsecondary Data Partnership (PDP) schema or the Credential Transparency Description Language (CDTL)) need to map their data to LIF to participate in broader data-sharing initiatives.

Currently, this mapping is performed manually by domain experts who examine each source field, search through hundreds of possible target fields, and determine the best match. This process is:

- **Time-consuming:** A schema with 140 fields might require 8-16 hours of expert time
- **Error-prone:** Humans miss mappings, especially when tired or unfamiliar with edge cases
- **Expensive:** Domain experts are scarce and their time is valuable
- **Non-scalable:** Each new schema requires starting from scratch

### The Promise of AI Assistance

Recent advances in artificial intelligence, particularly large language models (LLMs) like GPT and Claude, suggest these tools might assist with schema mapping. Unlike simple text matching, LLMs can:

- Understand that "delivery method" and "instructional delivery" refer to the same concept
- Recognize that `student_id` relates to `Person.Identifier` because students are people
- Determine when a source field has no valid target and should be marked "no match"

However, AI assistance comes with questions: How accurate is it? How expensive? Do larger, more sophisticated models perform meaningfully better than smaller, cheaper ones? This experiment sought to answer these questions rigorously.

### Why This Experiment Was Designed Differently

Typical attempts to evaluate AI for schema mapping suffer from **confounded variables**. Multiple factors changed between runs (prompts, models, preprocessing steps), making it impossible to attribute improvements to specific changes. Was the improvement from the new model, or from the revised prompt, or from fixing a bug in preprocessing?

This experiment enforced strict **variable isolation**:
- When comparing models, prompts remained identical
- When comparing prompting strategies, models remained fixed
- All parameters (temperature, token limits, prompt versions) were frozen before execution
- Every run was logged with complete inputs and outputs for reproducibility

### Version 2 of This Study

This report is the second version (v2) of the study. Version 1 was completed in January 2026. Version 2 repeats every experiment of version 1 with the models available in November 2026: the same source and target schemas, reference datasets, prompts, metrics and evaluation code. The model is the only intended independent variable. Section 2.4 lists the configuration differences that the new models required. A separate document records the differences between the v1 and v2 results.

## 1.2 Research Questions

We designed these experiments around six hypotheses, stated here in plain language:

**Experiment 1: Schema Mapping**

| ID | Question | Plain Language Interpretation |
|----|----------|-------------------------------|
| **H1** | Can traditional text-matching methods achieve reliable accuracy? | Do we even need AI, or can simpler methods work? |
| **H2** | Do larger AI models produce better results than smaller ones? | Is it worth paying 10-50x more for a "better" model? |
| **H3** | Can AI detect when data transformation is required? | Beyond finding pairs, can AI identify when values need conversion? |
| **H4** | Does mapping-type classification improve with model size? | Can AI distinguish direct matches from splits and merges? |

**Experiment 2: Transform Expression Generation**

| ID | Question | Plain Language Interpretation |
|----|----------|-------------------------------|
| **H5** | Can LLMs produce syntactically valid JSONata expressions? | Can AI write executable transformation code? |
| **H6** | Can LLMs be constrained to use only approved functions? | Can we prevent AI from inventing non-existent functions? |

**Success thresholds** were defined before running experiments:
- H1: Traditional methods achieve MCC > 0.5 (a statistical measure indicating reliable classification)
- H2: Improvement from Tier 2→3 is smaller than Tier 1→2 (diminishing returns)
- H3: Transform detection accuracy differs significantly across tiers
- H4: Type classification accuracy increases with model tier
- H5: Syntax validity rate > 60% (minimum viability), > 90% (strong result)
- H6: Function hallucination rate < 10% (acceptable), < 1% (strong result)

## 1.3 Scope and Limitations

### What We Tested

**Experiment 1 (Schema Mapping):**
- **Source schemas:** PDP (141 fields) and CDTL (139 fields)
- **Target schema:** LIF (521 fields)
- **Methods:** 6 traditional text-matching methods, 8 AI language models
- **Variants:** Standard (field-by-field) and batch (all fields at once) processing, plus target-to-source direction for two models (Appendix H)
- **Total experiment runs:** 56 completed runs with full evaluation (16 batch, 26 standard-mode LLM runs including the multi-run pilot, 12 Tier 1 runs, 2 target-to-source runs)

**Experiment 2 (Transform Expression Generation):**
- **Transform mappings:** 56 total (12 PDP, 44 CDTL)
- **Models:** 4 AI language models (Claude Haiku 5.5, Gemini 3.8 Flash, Claude Sonnet 5.5, GPT-6.2 Sol)
- **Custom function library:** 5 helper functions for common transformations
- **Total experiment runs:** 8 (4 models × 2 schemas)

### What We Did Not Test

- Mapping in the reverse direction (LIF to PDP/CDTL)
- Other education data schemas beyond PDP and CDTL
- Production deployment with real-time human-in-the-loop workflows
- Prompt optimization beyond our frozen prompts (v1.0 for mapping, v1.2 for transforms)
- Fine-tuning models specifically for schema mapping
- Execution testing of generated transform expressions against sample data
- Semantic validation of transform outputs (correct values, not just valid syntax)

### Known Limitations

1. **Limited ground truth:** Our Gold-B reference dataset contains 38 verified PDP mappings and 99 verified CDTL mappings. While carefully constructed, larger test sets would provide higher statistical confidence.

2. **Single prompt version:** We froze our prompt before experimentation. Different prompting strategies might yield different results; this is an avenue for future research.

3. **Two schemas only:** PDP and CDTL have distinct characteristics. Results may not generalize to all education data schemas.

4. **Snapshot in time:** AI model capabilities and costs change rapidly. Results represent November 2026 conditions.

5. **Reference data quality:** Some "correct" answers in our ground truth may themselves be debatable. Appendix E discusses this in detail.

## 1.4 Erratum to Version 1

Preparing this report, we re-checked every Version 1 result against its stored run data. The re-check found one labelling error in the Version 1 results tables and several minor errors. None of them changes a Version 1 conclusion or recommendation.

### Reference Dataset Labelling

Version 1 states that Gold-B is its primary reference, and its main results tables (sections 3.1 to 3.3) are labelled "Gold-B." The values in those tables were computed against the original, smaller Gold reference (29 PDP mappings instead of 38). Against Gold-B, every Version 1 language model scores higher than printed, so the Version 1 accuracy figures were conservative. The model rankings, the size of the tier differences and the recommendations are unchanged.

*Table E1: Version 1 PDP batch results as printed (labelled Gold-B) and as computed against Gold-B.*

| Model | Printed Precision | Printed F0.5 | Gold-B Precision | Gold-B F0.5 | Gold-B MCC |
|-------|-------------------|--------------|------------------|-------------|------------|
| GPT-5.2 | 71% | 0.74 | 86% | 0.84 | 0.83 |
| GPT OSS 120b | 70% | 0.71 | 85% | 0.82 | 0.78 |
| Claude Sonnet 4.5 | 61% | 0.63 | 74% | 0.74 | 0.76 |
| Llama 4 Maverick | 60% | 0.62 | 74% | 0.73 | 0.73 |
| Claude Haiku 4.5 | 56% | 0.59 | 67% | 0.69 | 0.77 |

*Table E2: Version 1 summary figures as printed and against Gold-B (PDP).*

| Figure | Printed | Gold-B |
|--------|---------|--------|
| Best Tier 1 method (Sentence Transformer B): F0.5 / MCC | 0.47 / 0.43 | 0.52 / 0.45 |
| Best Tier 2 F0.5 (GPT OSS 120b) | 0.71 | 0.82 |
| Best Tier 3 F0.5 (GPT-5.2) | 0.74 | 0.84 |
| Tier 1 to Tier 2 gain in F0.5 | +51% | +59% |
| Tier 2 to Tier 3 gain in F0.5 | +4% | +2% |
| GPT OSS 120b as a share of the best F0.5 | 96% | 98% |

Hypothesis H1 still fails (best MCC 0.45 against a threshold of 0.50), and hypothesis H2 is still confirmed. CDTL values are affected less (for example, Claude Haiku 4.5 batch F0.5 is 0.62 on both references), and the CDTL recommendation is unchanged.

### Minor Corrections

1. **Batch vs. standard table (Version 1 section 3.3).** The Claude Sonnet row (standard F0.5 0.52, $6.63) is from the CDTL schema, not PDP. The two PDP runs scored 0.55 and 0.56 at $6.71 each (Gold reference). Batch mode remains better and cheaper for this model.
2. **Multi-run pilot (Version 1 section 3.6).** Llama 4 Maverick was run six times, not four. Across all six runs, the F0.5 coefficient of variation is 4.0% (printed: 4.7%), below the 5% reproducibility threshold.
3. **Maximum tokens (Version 1 section 2.4).** Standard-mode runs used a limit of 2,000 tokens, not 500.
4. **Experiment 2 prompt version.** Five of the eight Experiment 2 runs used prompt v1.1 as stated; three used v1.2.
5. **Experiment 2 generation count.** The study generated 224 expressions (56 transforms across 4 models), not 448.

All Version 2 results in this report use Gold-B as stated.


# 2. Methods

## 2.1 Experimental Design

We organized our methods into three tiers representing fundamentally different approaches to schema mapping:

### Tier 1: Traditional Text-Matching Methods

These methods compare field names and descriptions using mathematical similarity measures. They do not "understand" meaning; they detect patterns in characters and words.

| ID | Method | How It Works | Cost |
|----|--------|--------------|------|
| **E-01** | Fuzzy Matching | Compares character sequences, like spell-check. "student_id" matches "studentId" because most letters are the same. | Free |
| **E-02** | Static Embeddings (blink-8M) | Converts text to numerical vectors (lists of numbers) using a fixed lookup table of 7.7 million parameters, and measures how "close" they are in mathematical space. | Free |
| **E-03** | UltraBERT-Embed-150M | A neural network with 151 million parameters trained for text similarity and retrieval. | Free |
| **E-04** | EmbeddingGemma 2 | A neural network with 740 million parameters (270 million for text) from Google. | Free |
| **E-05** | Qwen3-Embedding-0.6B | A neural network with 0.6 billion parameters from Alibaba. | Free |
| **E-06** | Qwen3-Embedding-8B | The largest model in the same family, with 7.6 billion parameters, served remotely. | $0.01 per million tokens |

All Tier 1 models are open-weights models used as released; none was trained or fine-tuned for this task. E-01 to E-05 run locally. E-06 runs through Vercel AI Gateway because its weights (16 GB) exceed the local setup; it was the largest embedding model tested.

**How embedding methods work (simplified):**

Imagine a library where books are arranged not alphabetically, but by topic. Books about cooking are near each other; books about astronomy are in a different area. Embedding methods work similarly: they place text in a mathematical "space" where similar concepts are close together.

When we embed "delivery method" and "instructional delivery," they end up near each other in this space because they share conceptual meaning, even though they share few characters.

### Tier 2: Small AI Language Models

These models can read instructions, reason about meaning, and produce structured output. They are hosted in the cloud and charge per use.

| ID | Model | Provider | Parameters | Cost per Run |
|----|-------|----------|------------|--------------|
| **L-01** | Qwen 3.8 27B | Alibaba (open weights) | 27.8B, all active (dense) | $0.027 - $1.34 |
| **L-02** | GLM-5.3-Flash | Z.ai (open weights) | 320B total, 18B active (mixture of experts) | $0.005 - $0.07 |
| **L-03** | Claude Haiku 5.5 | Anthropic | Not disclosed | $0.009 - $0.40 |
| **L-04** | GPT-6 Luna | OpenAI | Not disclosed | $0.004 - $0.22 |
| **L-05** | Gemini 3.8 Flash | Google | Not disclosed | $0.032 - $1.23 |

*Cost ranges reflect batch mode (lower) vs. standard mode (higher), across both schemas. Parameter counts are those published by the model developers; providers of closed models do not publish them, so this report does not estimate them.*

### Tier 3: Large AI Language Models

The most capable (and most expensive) models available.

| ID | Model | Provider | Cost per Run |
|----|-------|----------|--------------|
| **L-06** | Claude Sonnet 5.5 | Anthropic | $0.13 - $7.55 |
| **L-07** | Gemini 3.1 Pro | Google | $0.11 - $3.91 |
| **L-08** | GPT-6.2 Sol | OpenAI | $0.07 - $4.29 |

### Two Processing Variants

For AI models, we tested two approaches:

**Standard Mode (Field-by-Field):**
- Send each source field to the AI separately
- AI returns one mapping decision per call
- 141 API calls for PDP schema
- Higher cost, but provides detailed reasoning for each field

**Batch Mode (All at Once):**
- Send all source fields in a single API call
- AI returns all mapping decisions at once
- 1 API call for entire schema
- Much lower cost; AI sees full context

## 2.2 Data Sources

### Source Schemas

**PDP (Postsecondary Data Partnership):**
- 141 source fields
- Relatively straightforward field names (`student_id`, `first_name`, `course_begin_date`)
- 21% of fields have valid mappings; 79% should be "no match"

**CDTL (Credential Transparency Description Language):**
- 139 source fields
- Technical vocabulary (`Competency.performanceLevelType`, `CredentialOrganization.agentType`)
- 51% of fields have valid mappings; 49% should be "no match"

### Target Schema

**LIF (Learner Information Framework):**
- 521 target fields organized hierarchically
- Examples: `Person.Name.firstName`, `Course.instructionalDelivery`, `Credential.level`

### The Needle-in-Haystack Challenge

For each source field, the method must either:
1. Select the correct target from 521 options, OR
2. Correctly determine that no valid target exists

This is inherently difficult. Even for fields with valid mappings, the correct answer is 1 in 521 (0.2%). Random guessing would achieve near-zero accuracy.

### Ground Truth Construction

We used three reference datasets:

**Gold (Original):**
- Manual mappings from human expert review
- PDP: 29 verified mappings; CDTL: 66 verified mappings
- 100% human-verified but limited coverage

**Silver (AI-Generated):**
- Generated by Claude Opus 4.5 (the most capable model, not used in experiments)
- PDP: 31 mappings; CDTL: 102 mappings
- 30% human-verified

**Gold-B (Enhanced):**
- Gold plus human expert corrections and additions from Silver verification
- PDP: 38 verified mappings (12 transforms); CDTL: 99 verified mappings (44 transforms)
- Our primary reference for final evaluation

**Why we needed Silver:**

The original Gold dataset was small (29-66 mappings) because manual verification is time-consuming. We used AI to propose additional mappings, then had a human expert verify a sample. Where Silver agreed with Gold (95.7% for PDP, 61.2% for CDTL), we gained confidence. Where they disagreed, the human expert adjudicated to create Gold-B.

## 2.3 Evaluation Metrics

We report several metrics, each capturing a different aspect of performance. Here we explain what they mean in plain language.

### Primary Metrics

**Precision: "When the AI proposes a mapping, how often is it correct?"**

$$\text{Precision} = \frac{\text{Correct proposals}}{\text{Total proposals}}$$

A precision of 70% means: of every 10 mappings the AI proposes, 7 are correct and 3 are wrong.

*Why precision matters:* Wrong mappings that look plausible can slip through human review and cause data errors downstream. We want to minimize these false positives.

**Recall: "Of all the real mappings that exist, how many did the AI find?"**

$$\text{Recall} = \frac{\text{Mappings found}}{\text{Total real mappings}}$$

A recall of 80% means: if there are 30 real mappings, the AI found 24 and missed 6.

*Why recall matters:* Missed mappings mean data doesn't transfer correctly between systems. However, missed mappings are usually obvious (a field with no mapping gets flagged for human review), so they're less dangerous than wrong mappings.

**F0.5: "A combined score that weights precision more heavily than recall."**

$$F_{0.5} = 1.25 \times \frac{\text{Precision} \times \text{Recall}}{0.25 \times \text{Precision} + \text{Recall}}$$

*Why F0.5:* Standard F1 weights precision and recall equally. Since we believe wrong mappings (precision failures) are more costly than missed mappings (recall failures), we use F0.5 which weights precision twice as heavily.

**Hallucination Rate: "How often does the AI invent fields that don't exist?"**

$$\text{Hallucination Rate} = \frac{\text{Predictions with non-existent targets}}{\text{Total predictions}}$$

A hallucination rate of 5% means: 5 of every 100 predictions reference a target field that isn't in the LIF schema at all. This indicates the AI is "making things up" rather than selecting from valid options.

### Understanding the Numbers in Context

Consider a method evaluated on PDP (30 real mappings among 141 fields):

| Scenario | Precision | Recall | F0.5 | Interpretation |
|----------|-----------|--------|------|----------------|
| Perfect | 100% | 100% | 1.00 | Every proposal correct, every mapping found |
| Our best result | 94% | 76% | 0.90 | Good but not perfect; needs human review |
| Conservative model | 90% | 40% | 0.73 | Rarely wrong, but misses many mappings |
| Aggressive model | 40% | 95% | 0.46 | Finds most mappings, but many wrong proposals |
| Random guessing | ~6% | ~20% | 0.08 | Baseline for comparison |

### Why We Report MCC

**Matthews Correlation Coefficient (MCC):** A single number from -1 to +1 that captures overall classification quality, accounting for class imbalance.

- MCC = +1: Perfect predictions
- MCC = 0: No better than random guessing
- MCC = -1: Perfectly wrong

*Why MCC matters for this task:* PDP has only 21% positive mappings (30/141). A method that always predicts "no match" would achieve 79% accuracy but 0% recall and MCC near 0. MCC correctly identifies such degenerate strategies.

**Our threshold:** MCC > 0.5 indicates practically useful performance; MCC > 0.3 indicates the method is learning meaningful patterns.

## 2.4 Experimental Protocol

### AI Model Configuration

All AI runs used identical settings:
- **Temperature:** 0.0 (no randomness; deterministic outputs). Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol do not accept this setting and ran at their provider default.
- **Maximum tokens:** 2,000 in standard mode and 16,000 in batch mode
- **Prompt version:** v1.0 (frozen before execution; unchanged from v1)
- **Reasoning effort:** "low" for all eight models (minimal internal reasoning to reduce cost and variability)

### Provider Route and Data Retention

Every language-model request was sent through Vercel AI Gateway. Each request enforced zero data retention, so it could only be served by a provider with a verified agreement not to retain prompts or outputs. Each model was pinned to a single serving host (for example, Anthropic for Claude models and Google Vertex for Gemini models), so all runs of a model used the same infrastructure. Run costs are the costs the Gateway reported for each request.

### Prompt Design

The prompt instructed the AI to:
1. Examine the source field and its description
2. Search the provided list of 521 LIF target fields
3. Either propose a match or indicate "no match"
4. Classify the mapping type (CLEAN_MATCH, SPLIT, MERGE, or NO_MATCH)
5. Indicate if data transformation would be required
6. Provide brief reasoning

The complete prompt is documented in Appendix A.

### Threshold Selection for Tier 1

Embedding methods produce similarity scores (e.g., 0.78). We tested multiple thresholds:
- If score > threshold: propose the match
- If score ≤ threshold: predict "no match"

We tested thresholds from 0.30 to 0.95 in steps of 0.05 and report results at the optimal threshold for each method. The grid starts lower than 0.5 because the best-match scores of several v2 embedding models fall between 0.35 and 0.55.

Models that define separate "query" and "document" instructions (E-03 to E-06) encoded source fields as queries and LIF fields as documents, following each model's documented usage.

### Run Tracking

Every run was logged to a SQLite database with:
- Model identifier and configuration
- Complete input/output for each prediction
- Token counts and costs
- Evaluation metrics against all reference datasets

Detailed predictions were also saved as JSON files for manual inspection.

*Full technical protocol: see Appendix A*

## 2.5 Experiment 2: Transform Expression Generation

### Objective

Experiment 1 identified which fields require data transformation. Experiment 2 tested whether AI can generate the actual transformation code (JSONata expressions) for those mappings.

### Test Data

We used the 56 mappings from Gold-B that were flagged as requiring transforms:
- **PDP:** 12 transforms (e.g., date format conversion, country code lookup)
- **CDTL:** 44 transforms (e.g., credential level mapping, delivery method translation)

### Models Tested

| ID | Model | Tier | Rationale |
|----|-------|------|-----------|
| L-03 | Claude Haiku 5.5 | 2 | Same slot as v1 (Claude, Tier 2) |
| L-05 | Gemini 3.8 Flash | 2 | Same slot as v1 (Gemini, Tier 2) |
| L-06 | Claude Sonnet 5.5 | 3 | Same slot as v1 (Claude, Tier 3) |
| L-08 | GPT-6.2 Sol | 3 | Same slot as v1 (OpenAI, Tier 3) |

The four models occupy the same slots as in v1, so the selection does not reflect v2 Experiment 1 results. Prompt version v1.2 was used for all eight runs.

### Custom Function Library

To prevent models from generating huge lookup tables or inventing non-existent functions, we defined 5 helper functions representing common transformation patterns:

| Function | Purpose | Example |
|----------|---------|---------|
| `$countryToISO(name)` | Country name → ISO code | `'United States'` → `'US'` |
| `$normalizeDate(str)` | Date string → ISO8601 | `'01/15/2024'` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code → text | `'M'` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code → text | `'H'` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery code → text | `'O'` → `'Online'` |

The prompt explicitly instructed models to use only built-in JSONata functions or these custom functions.

### Validation Pipeline

Each generated expression was validated in two stages:

1. **Syntax Validation:** Parse the expression using the JSONata library. Expressions that fail parsing are marked as syntax errors.

2. **Function Validation:** Extract all function calls and verify each is either a built-in JSONata function or one of the 5 approved custom functions. Expressions calling unknown functions are marked as hallucinations.

**Full pass** requires both syntax validity and function validity.

*Full technical protocol: see Appendix I*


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


# 5. Recommendations

## 5.1 For Production Deployment

### Recommended Configurations

Based on our findings, we recommend the following configurations for production use:

**Experiment 1: Schema Mapping**

| Schema Type | Model | Mode | Cost | Expected F0.5 | Notes |
|-------------|-------|------|------|---------------|-------|
| **PDP-like** (simple names) | GLM-5.3-Flash | Batch | $0.005 | 0.83 | Best value |
| **PDP-like** (higher accuracy, low cost) | Qwen 3.8 27B | Batch | $0.027 | 0.87 | 98% of best accuracy |
| **PDP-like** (max accuracy) | Gemini 3.1 Pro | Batch | $0.11 | 0.90 | +7% over GLM-5.3-Flash for 22x cost |
| **CDTL-like** (technical vocabulary) | GPT-6 Luna | Batch | $0.004 | 0.67 | Ties Claude Haiku 5.5 and Claude Sonnet 5.5 |
| **CDTL-like** (max accuracy) | Gemini 3.1 Pro | Batch | $0.11 | 0.71 | Best CDTL result |
| **Any schema** (transform detection critical) | Claude Haiku 5.5 or GPT-6 Luna | Batch | $0.004-0.010 | 0.67-0.79 | 100% transform accuracy on PDP |

**Experiment 2: Transform Expression Generation**

| Use Case | Model | Cost/Transform | Pass Rate | Notes |
|----------|-------|----------------|-----------|-------|
| **Batch processing** | Claude Haiku 5.5 | $0.0004 | 100% | Cheapest; slowest at 4.3 s per transform |
| **Interactive use** | Gemini 3.8 Flash | $0.0010 | 100% | Fastest at 2.0 s per transform |
| **Alternative** | GPT-6.2 Sol | $0.0023 | 100% | 2.4 s per transform |
| **Avoid** | Claude Sonnet 5.5 | $0.0049 | 94.6% | Highest cost, only model with failures |

### Data Protection and Self-Hosting

Schema mapping sends field names and descriptions to the model, not student records. Transform generation and any later execution testing may involve sample values. Two options limit exposure:

- **Zero data retention.** All v2 runs used a gateway setting that routes requests only to providers with verified agreements not to retain prompts or outputs. This option works for every model in this study.
- **Self-hosting.** Two of the recommended models are open-weights: Qwen 3.8 27B (Apache 2.0 licence, 27.8B parameters) and GLM-5.3-Flash (MIT licence, 320B total parameters). They can run on infrastructure the organization controls, so no data leaves it. Qwen 3.8 27B is small enough for a single server with one high-memory GPU. GLM-5.3-Flash needs multi-GPU hardware. The tested embedding models (Tier 1) are also open-weights and ran locally in this study, except Qwen3-Embedding-8B. This study measured these models through hosted providers; accuracy on self-hosted deployments should be confirmed, particularly with quantized weights.

### Recommended Workflow

![Recommended Schema Mapping Workflow](images/workflow_diagram.png)

*Figure 9: The recommended human-in-the-loop workflow for AI-assisted schema mapping.*

### Implementation Checklist

**Before deployment:**

- [ ] Identify schema characteristics (simple vs. technical vocabulary)
- [ ] Select appropriate model based on schema type
- [ ] Test on a sample of fields to verify model works for your specific schema
- [ ] Establish human review process and assign reviewers

**During processing:**

- [ ] Use batch mode (all fields in single call), after confirming the chosen model performs at least as well in batch mode as field by field
- [ ] If data must not be retained by AI providers, route requests through a gateway or contract that enforces zero data retention
- [ ] Set temperature to 0.0 for reproducibility
- [ ] Capture full AI output for audit trail
- [ ] Log costs and performance metrics

**After initial processing:**

- [ ] Identify low-confidence predictions (confidence < 4)
- [ ] Re-run low-confidence mappings with focused prompting (provide only top candidate targets, request detailed reasoning)
- [ ] If confidence remains low after retry, flag for mandatory human review

**Human review:**

- [ ] Sort remaining predictions by confidence score (low to high)
- [ ] Human reviewer verifies all low-confidence mappings
- [ ] Human reviewer spot-checks sample of high-confidence mappings
- [ ] Human reviewer spot-checks sample of "no match" predictions
- [ ] Human reviewer searches for potentially missed mappings among low-confidence "no match" results
- [ ] Document any corrections for future reference

**Transform expression generation (after mapping complete):**

- [ ] Define custom function library for common transformation patterns
- [ ] Include explicit function constraints in prompt
- [ ] Add prompt guidance for quoting field names with special characters (no v2 model failed on these, but earlier models did)
- [ ] Validate syntax of all generated expressions
- [ ] Check for function hallucinations (calls to undefined functions)
- [ ] Test expressions against sample data before production use
- [ ] Human review of complex expressions (nested logic, multiple conditionals)

## 5.2 For Future Research

### High-Priority Investigations

**1. Retrieval-Augmented Pipeline**

Instead of providing all 521 target fields to the LLM, first use embeddings to retrieve the top 10 candidates, then ask the LLM to select among them (or "none of the above").

*Rationale:* This combines the broad coverage of embedding methods with the semantic precision of LLMs. It may reduce false positives by giving the LLM an explicit "none" option with a manageable candidate set.

*Expected outcome:* Precision improvement on technical schemas such as CDTL (currently 76% for the best model) while maintaining recall.

**2. Multi-Pass Refinement Pipeline**

Develop a systematic multi-step approach where low-confidence predictions trigger a second LLM call with enhanced context: narrowed candidate list, explicit comparison of top options, and chain-of-thought reasoning.

*Rationale:* Low confidence often indicates genuine ambiguity between similar targets. A focused follow-up call that presents only the top 3-5 candidates and asks the model to explicitly compare them may resolve uncertainty more effectively than immediate escalation to human review.

*Expected outcome:* Reduction in low-confidence predictions requiring human review; improved accuracy on borderline cases.

**3. Confidence Threshold Calibration**

Systematically evaluate the relationship between AI-reported confidence scores and prediction accuracy to identify optimal thresholds for retry logic and human review routing.

*Rationale:* The current implementation captures confidence scores (1-5 scale) for each prediction. Calibration analysis could determine the optimal threshold below which predictions require a refinement pass versus those that can proceed directly to human review.

**4. Prompt Optimization**

Test alternative prompting strategies:
- Few-shot examples of correct mappings
- Chain-of-thought reasoning
- Structured comparison of top candidates

*Rationale:* We used a single frozen prompt. Systematic prompt engineering might improve results.

**5. Cross-Schema Validation**

Test on additional education data schemas to verify generalizability:
- Common Education Data Standards (CEDS)
- Ed-Fi data standard
- SIF (Schools Interoperability Framework)

### Experiment 2 Follow-Up

**6. Execution Testing**

Validate generated expressions by running them against sample source data and comparing output to expected values. This is the critical next step for production readiness.

**7. Harder Transform Benchmark**

Three of four models reached 100% on the 56 transforms. A larger or harder set (nested arrays, multi-field merges, value-level semantics) is needed to distinguish current models.

**8. Few-Shot Examples**

Test whether providing 2-3 example transforms in the prompt improves handling of complex nested transformations.

### Lower-Priority Investigations

**9. Fine-Tuning**

Train a model specifically on schema mapping examples. This would require a larger labeled dataset but might improve accuracy.

**10. Ensemble Methods**

Require agreement across multiple models before proposing a mapping. This might improve precision at the cost of recall and increased expense.

**11. Active Learning**

Develop a system that identifies the most informative examples for human labeling, building ground truth more efficiently.

## 5.3 What Will Not Help

Based on our findings, we recommend **against** the following approaches:

### Using Larger Models

**Do not do this:** "Let us use the most expensive frontier model everywhere because it is the best model."

**Why it will not help:** The best Tier 3 model improved F0.5 by 2% over the best Tier 2 model on PDP at 4x its cost, and by 7% over GLM-5.3-Flash at 22x its cost. Parameter count did not predict accuracy. The over-matching problem persists regardless of model size. Save money with smaller models; invest in human review instead.

### Using Standard (Field-by-Field) Mode

**Do not do this:** "Let us process one field at a time for more detailed reasoning."

**Why it will not help:** Standard mode costs 14-59x more. It produced higher F0.5 for only two of eight models on PDP (GPT-6 Luna, Gemini 3.8 Flash), and those two are better replaced by another model in batch mode than run in standard mode.

### Using Gemini 3.8 Flash in Batch Mode

**Do not do this:** "Gemini 3.8 Flash is a fast, low-cost model, so use it for batch mapping."

**Why it will not help:** In batch mode on PDP, Gemini 3.8 Flash proposed 61 mappings, 31 of them wrong (49% precision). Three cheaper models (GPT-6 Luna, GLM-5.3-Flash, Claude Haiku 5.5) scored higher.

### Relying on Precision Alone

**Do not do this:** "Our precision is 85%, so 85% of mappings will be correct."

**Why it will not help:** Precision measures proposals, not the final mapping. GLM-5.3-Flash made 34 proposals on PDP: 29 correct and 5 wrong, and it missed 9 real mappings. The wrong and missed ones still require human identification and correction.

### Eliminating Human Review

**Do not do this:** "The AI is accurate, so let us use its output directly."

**Why it will not help:** Even the best model is wrong 6% of the time on PDP and 24% of the time on CDTL when proposing a mapping. Wrong mappings cause data to flow to incorrect destinations, potentially corrupting downstream systems. Human review is not optional; it is essential.

### Using the Most Expensive Model for Transform Generation

**Do not do this:** "Claude Sonnet is a premium model, so use it for generating transforms too."

**Why it will not help:** Claude Sonnet 5.5 was the most expensive model in Experiment 2 ($0.275 for 56 transforms) and the only one with failures (94.6% pass rate). Claude Haiku 5.5 scored 100% at $0.024. Use Claude Haiku 5.5 for batch processing or Gemini 3.8 Flash for interactive use.

### Skipping Execution Testing

**Do not do this:** "The expressions have valid syntax, so they must work correctly."

**Why it will not help:** Syntax validity does not guarantee semantic correctness. An expression like `$lookup({'M': 'Male'}, gender)` is syntactically valid but will fail if the data contains 'MALE' instead of 'M'. Execution testing against sample data is required before production use.


# 6. Conclusion

## Summary of Findings

These experiments compared methods for automatically mapping education data schemas (Experiment 1) and generating transformation expressions (Experiment 2), using the models available in November 2026. After 64 experiment runs across two schemas (PDP and CDTL), we reached six main conclusions:

**1. AI language models represent a genuine capability leap over traditional methods.**

The improvement from Tier 1 (text matching) to Tier 2 (small AI models) was substantial: +93% in F0.5 score and +105% in precision on PDP. Traditional methods found the right target 44% of the time when proposing a match; the best AI model achieved 94%. This is a qualitative change in what automation can accomplish.

**2. Small AI models match large ones at a fraction of the cost.**

GLM-5.3-Flash ($0.005 per run) achieved 93% of the accuracy of the best model (Gemini 3.1 Pro at $0.11 per run), and Qwen 3.8 27B ($0.027) achieved 98%. The Tier 2 to Tier 3 gain was 2%. Hypothesis H2 (that returns diminish at scale) was confirmed.

**3. Model size does not predict accuracy.**

Among open-weights models with published sizes, Qwen 3.8 27B (27.8 billion parameters) outscored GLM-5.3-Flash (320 billion parameters) on both schemas. Among embedding models, the 7.7-million-parameter blink-8M outscored the 7.6-billion-parameter Qwen3-Embedding-8B on PDP. Size alone is not a useful selection criterion for this task.

**4. Batch processing is far cheaper; its accuracy effect depends on the model.**

Processing all fields in a single AI call costs 93-98% less than processing each field individually. Batch mode raised or held F0.5 for most models, but lowered it for Gemini 3.8 Flash on both schemas. Batch mode is the recommended default, after validating the chosen model in batch mode.

**5. AI can generate valid transform expressions at high accuracy.**

Experiment 2 demonstrated that LLMs can write executable JSONata transformation code: three of four models produced valid, constrained expressions for all 56 transforms, and the fourth reached 94.6%. Only 1 of 224 generations called a function outside the approved library.

**6. For transform generation, the cheapest model performed as well as the best.**

Claude Haiku 5.5, the cheapest model ($0.024 for 56 transforms), was one of three models with a perfect score. The most expensive model, Claude Sonnet 5.5 ($0.275), was the only one with failures. Constrained code generation does not benefit from additional model capacity.

## Practical Impact

For a typical 141-field schema like PDP:

| Aspect | Manual Approach | AI-Assisted Approach |
|--------|-----------------|---------------------|
| **Schema mapping** | | |
| Processing time | 8-16 hours (estimate) | One API call + 1-3 hours review (estimate) |
| Cost | Expert labor | $0.004 - $0.13 per run (batch mode) |
| Accuracy | Variable (human error) | 85-94% precision, 76% recall (best models) |
| Scalability | Linear with fields | Near-constant per schema |
| **Transform generation** (for ~12 fields requiring transforms) | | |
| Processing time | 2-4 hours (estimate) | About 1 minute + 15-30 min review (estimate) |
| Cost | Developer time | $0.005 - $0.06 |
| Accuracy | Variable | 100% valid syntax and functions (three of four models) |

**AI does not eliminate human expertise.** It transforms the task from "search through 521 options per field" to "review low-confidence predictions and spot-check high-confidence ones." This is a significant productivity improvement, but schema mapping remains a human-in-the-loop process.

## Recommendations in Brief

**For schema mapping (Experiment 1):**
- Use batch mode, after confirming the model performs well in batch mode
- For PDP-like schemas: GLM-5.3-Flash ($0.005), or Qwen 3.8 27B ($0.027) for higher accuracy
- For CDTL-like schemas: GPT-6 Luna ($0.004), or Gemini 3.1 Pro ($0.11) for maximum accuracy
- Prioritize human review for low-confidence predictions

**For transform generation (Experiment 2):**
- Define a custom function library for common patterns
- Use Claude Haiku 5.5 for batch ($0.0004/transform) or Gemini 3.8 Flash for interactive use ($0.0010/transform)
- Do not pay for premium models; they did not improve accuracy
- Validate expressions against sample data before production

**For future research:**
- Retrieval-augmented pipeline (embeddings + LLM verification)
- Execution testing of generated transform expressions
- A harder transform benchmark to distinguish current models
- Validation on additional education data standards

## Final Thoughts

Schema mapping and transform generation exemplify a broader pattern in AI assistance: the technology is most valuable when it narrows options for human judgment, not when it replaces human judgment entirely. An AI that is right 94% of the time on simple schemas and 76% on technical ones, and writes valid code nearly every time, still produces errors that can cause real harm to data quality.

The winning approach is not "find the smartest AI" but "find the cheapest AI that meets quality thresholds, then invest the savings in human review." For schema mapping in November 2026, that means small models in batch mode, verified by domain experts. For transform generation, it means low-cost models with constrained function vocabularies.

Bigger is not always better. In Experiment 1, Tier 3 models provided only marginal gains over Tier 2, and parameter count did not predict accuracy. In Experiment 2, the cheapest model matched the best. This challenges the assumption that frontier models are always the right choice.

The question is not whether AI can help with education data integration (it clearly can). The question is how to deploy it responsibly, with appropriate expectations and human oversight. We hope these experiments provide a foundation for answering that question.

---

# Appendices

The following detailed reports are compiled in **APPENDICES.md** (and **APPENDICES.docx**). They are also embedded in the Interactive HTML Report.

| Appendix | Title | Description |
|----------|-------|-------------|
| **A** | Experimental Protocol | Full experimental protocol, prompt templates, configuration, v2 protocol changes |
| **B** | Tier 1 Analysis | Detailed Tier 1 (embedding/NLP) analysis with examples |
| **C** | Tier 2/3 Analysis | Detailed LLM analysis, model comparisons, batch findings |
| **D** | Batch Mode Analysis | Batch vs. standard mode comparison |
| **E** | Silver Data Quality | Reference data quality, Silver vs. Gold agreement (unchanged from v1) |
| **F** | Transform Detection | Transform detection analysis by model and schema |
| **G** | Variance Analysis | Variance and reproducibility analysis |
| **H** | T2S Experiment | Target-to-source direction experiment |
| **I** | Transform Expression Generation | Experiment 2 detailed analysis, failure patterns, expression examples |

The Interactive HTML Report (`experiments/exp1/outputs/v2/report.html`) provides charts and full run data.

---

*Report completed November 29, 2026*
*Experiments conducted November 29, 2026*
*Total experiment runs: 64 (56 mapping + 8 transform)*
*Experiment 1: 280 fields evaluated (141 PDP + 139 CDTL)*
*Experiment 2: 224 transform generations (56 transforms × 4 models)*


