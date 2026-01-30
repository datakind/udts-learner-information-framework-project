# Can AI Map Education Data Schemas?

## Findings from Experiment 1: Comparing Traditional and AI Approaches to Automating PDP-to-LIF Field Mapping

**Author:** Olivier Mills (Baobab Tech)
**Client:** DataKind
**Date:** January 30, 2026
**Version:** 1.0

---

# Executive Summary

## The Problem

Education data systems store information in different formats. When data moves between systems (such as from the Postsecondary Data Partnership (PDP) to the Learner Information Framework (LIF)), someone must determine which fields correspond to each other. A field called `student_id` in one system might map to `Person.Identifier.identifier` in another. This "schema mapping" process is traditionally manual, time-consuming, and error-prone.

We tested whether artificial intelligence can assist with this task and, if so, which AI approach offers the best balance of accuracy and cost.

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

## Bottom Line

| Schema | Recommended Model | Cost per Run | Expected Accuracy |
|--------|-------------------|--------------|-------------------|
| **PDP** | GPT OSS 120b (batch) | $0.005 | F0.5 = 0.71 |
| **CDTL** | Claude Haiku (batch) | $0.05 | F0.5 = 0.62 |

**Practical impact:** For a 141-field schema, AI can process all fields in under a minute for less than a nickel, correctly identifying approximately 25 of 30 real mappings and correctly rejecting approximately 100 of 110 non-mappings. This reduces human review time from an estimated 8+ hours to 1-2 hours, but does not eliminate the need for human verification.

**The key insight:** The era of "bigger AI is always better" does not apply to schema mapping. Choose your model based on schema characteristics and cost constraints, not on marketing claims about model size.
