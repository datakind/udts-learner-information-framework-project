# Technical Executive Summary

## The Problem

Education data systems store information in different formats. When data moves between systems (such as from the Postsecondary Data Partnership (PDP) to the Learner Information Framework (LIF)), someone must determine which fields correspond to each other. A field called `student_id` in one system might map to `Person.Identifier.identifier` in another. This "schema mapping" process is traditionally manual, time-consuming, and error-prone.

## Agentic AI Context

Agentic AI systems, those capable of autonomous reasoning and multi-step task execution, require reliable underlying components. For data integration workflows, two foundational capabilities are essential: (1) semantic understanding to identify field correspondences across schemas, and (2) code generation to produce transformation logic. This study rigorously evaluates these agentic components to determine which approaches offer the best balance of accuracy, cost, and reliability for production deployment.

## What We Tested

We evaluated **12 methods** across three tiers of sophistication:

- **Tier 1 (Traditional):** Four text-matching approaches that compare field names and descriptions without understanding meaning
- **Tier 2 (Small AI):** Five compact language models that can read instructions and reason about semantics
- **Tier 3 (Large AI):** Three frontier language models with the strongest reasoning capabilities

We tested these on **two schemas** (PDP and CDTL), each containing approximately 140 source fields that needed mapping to 521 possible target fields in LIF. All results were evaluated against human-verified ground truth.

## Key Findings

1. **AI language models dramatically outperform traditional methods.** The best AI approach achieved 71% precision (correct proposals) compared to 44% for the best traditional method, a 61% relative improvement.

2. **Small AI models match large ones at a fraction of the cost.** The smallest model we tested (GPT OSS 120b at $0.005 per run) achieved 96% of the accuracy of the most expensive model (GPT-5.2 at $0.12 per run). The 24x cost difference yielded only a 4% accuracy gain.

3. **"Batch mode" outperforms field-by-field processing.** Processing all fields in a single AI call produces better results AND costs 20-50x less than processing each field individually.

4. **Schema characteristics matter significantly.** The CDTL schema proved harder than PDP (F0.5 of 0.62 vs. 0.74) because its vocabulary overlaps with the target schema, confusing the AI.

5. **Non-Claude AI models fail on technical schemas.** For CDTL, models from providers other than Anthropic hallucinated extensively, inventing target fields that do not exist. Only Claude Haiku and Claude Sonnet reliably work for CDTL.

## Experiment 2: Can AI Write the Transform Code?

Building on Experiment 1, we tested whether AI can generate the actual transformation expressions (JSONata code) for mappings that require data conversion.

**Key Findings:**

1. **All models achieved strong results.** Full pass rates ranged from 91% to 98%, exceeding all success thresholds.

2. **Tier 2 models outperformed Tier 3.** In a reversal of expectations, Gemini Flash 3 (98.2%) and Claude Haiku (96.4%) achieved higher accuracy than Claude Sonnet (94.6%) and GPT-5.2 (91.1%).

3. **Custom function constraints eliminate hallucinations.** When instructed to use only approved functions, models achieved near-perfect compliance (100% for all models except one GPT-5.2 instance).

4. **Speed and cost trade-offs are significant.** Gemini Flash is 8x cheaper but 2.5x slower than Claude Haiku. For interactive applications, Claude Haiku offers the best balance.

| Use Case | Recommended Model | Cost (56 transforms) | Time | Pass Rate |
|----------|-------------------|---------------------|------|-----------|
| Batch processing | Gemini Flash 3 | $0.04 | 12 min | 98.2% |
| Interactive use | Claude Haiku 4.5 | $0.13 | 5 min | 96.4% |

## Bottom Line

**Experiment 1 (Schema Mapping):**

| Schema | Recommended Model | Cost per Run | Expected Accuracy |
|--------|-------------------|--------------|-------------------|
| **PDP** | GPT OSS 120b (batch) | $0.005 | F0.5 = 0.71 |
| **CDTL** | Claude Haiku (batch) | $0.05 | F0.5 = 0.62 |

**Experiment 2 (Transform Expressions):**

| Use Case | Recommended Model | Cost per Transform | Pass Rate |
|----------|-------------------|-------------------|-----------|
| **Batch** | Gemini Flash 3 | $0.0007 | 98.2% |
| **Interactive** | Claude Haiku 4.5 | $0.0023 | 96.4% |

**Practical impact:** For a 141-field schema, AI can process all fields in under a minute for less than a nickel, correctly identifying approximately 25 of 30 real mappings and correctly rejecting approximately 100 of 110 non-mappings. For the subset requiring transforms, AI can generate valid JSONata expressions at 96-98% accuracy for less than a penny each. This reduces human review time from an estimated 8+ hours to 1-2 hours, but does not eliminate the need for human verification.

**The key insight for agentic AI deployment:** The assumption that larger models are always better does not hold for these foundational agentic tasks. In both experiments, smaller models matched or exceeded larger ones at a fraction of the cost. When building agentic workflows, select component models based on empirical performance for the specific task, schema characteristics, and interactivity requirements, not on general capability benchmarks or marketing claims about model size.
