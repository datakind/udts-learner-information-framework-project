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
- **Methods:** 4 traditional text-matching methods, 8 AI language models
- **Variants:** Standard (field-by-field) and batch (all fields at once) processing
- **Total experiment runs:** 33 completed runs with full evaluation

**Experiment 2 (Transform Expression Generation):**
- **Transform mappings:** 56 total (12 PDP, 44 CDTL)
- **Models:** 4 AI language models (Claude Haiku, Gemini Flash, Claude Sonnet, GPT-5.2)
- **Custom function library:** 5 helper functions for common transformations
- **Total experiment runs:** 8 (4 models × 2 schemas)

### What We Did Not Test

- Mapping in the reverse direction (LIF to PDP/CDTL)
- Other education data schemas beyond PDP and CDTL
- Production deployment with real-time human-in-the-loop workflows
- Prompt optimization beyond our frozen prompts (v1.0 for mapping, v1.1 for transforms)
- Fine-tuning models specifically for schema mapping
- Execution testing of generated transform expressions against sample data
- Semantic validation of transform outputs (correct values, not just valid syntax)

### Known Limitations

1. **Limited ground truth:** Our Gold-B reference dataset contains 38 verified PDP mappings and 99 verified CDTL mappings. While carefully constructed, larger test sets would provide higher statistical confidence.

2. **Single prompt version:** We froze our prompt before experimentation. Different prompting strategies might yield different results; this is an avenue for future research.

3. **Two schemas only:** PDP and CDTL have distinct characteristics. Results may not generalize to all education data schemas.

4. **Snapshot in time:** AI model capabilities and costs change rapidly. Results represent January 2026 conditions.

5. **Reference data quality:** Some "correct" answers in our ground truth may themselves be debatable. Appendix E discusses this in detail.
