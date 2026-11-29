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
