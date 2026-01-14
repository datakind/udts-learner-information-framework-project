# DRAFT Sprint Two: Transform Expression Generation

**Project:** AI-Enabled Schema Mapping for LIF  
**Duration:** 3 working days | **Calendar**: Mid-February TBC  
**Owner:** Baobab Tech | Olivier Mills  
**Status:** DRAFT (contingent on Sprint 1 findings)  
**Dependency:** Requires Sprint One to establish which mapping types benefit from LLM approaches

---

## Experiment Overview

### Purpose

Sprint One evaluates whether AI can correctly *identify* mappings. Sprint Two asks: can AI generate the *executable transformation logic* that the LIF Translator consumes?

The MDR stores JSONata expressions that perform actual data transformation. Currently, these are hand-written by schema integrators. This experiment tests whether AI can generate working JSONata expressions, producing outputs that could plug directly into the LIF pipeline.

### Core Question

Given a source field, target field, and mapping type, can an LLM generate a syntactically correct and semantically accurate JSONata expression?

---

## Scope

### In Scope

| Area | Description |
| :---- | :---- |
| JSONata generation | Producing valid expressions for Transform-type mappings |
| Expression validation | Syntax checking and sample data execution |
| Output compatibility | Ensuring generated expressions match MDR's expected format |
| Error analysis | Categorizing failure modes (syntax, logic, edge cases) |

### Out of Scope

| Area | Rationale |
| :---- | :---- |
| Full pipeline integration | This is evaluation research, not production deployment |
| MDR UI integration | Would require coordination with Unicon; not in timeline |
| All mapping types | Focus on Transform; Clean Match needs no expression |

---

## Experiment Design

### Input Structure

For each Transform-type mapping from the gold dataset:

```json
{
  "source_field": "enrollment_date",
  "source_type": "VARCHAR",
  "source_sample": "2024-03-15",
  "target_field": "EnrollmentRecord.effectiveDate",
  "target_type": "ISO8601",
  "target_format": "YYYY-MM-DDTHH:mm:ssZ",
  "transformation_description": "Convert date string to ISO8601 with timezone"
}
```

### Output Structure

The model must produce:

```json
{
  "jsonata_expression": "$toMillis(source.enrollment_date) ~> $fromMillis('[Y]-[M01]-[D01]T00:00:00Z')",
  "explanation": "Converts VARCHAR date to ISO8601 format with UTC timezone",
  "assumptions": ["Input format is YYYY-MM-DD", "Default time to midnight UTC"],
  "confidence": 4
}
```

### 

### Validation Pipeline

1. **Syntax check:** Parse expression with JSONata library  
2. **Execution test:** Run against sample source data  
3. **Output validation:** Compare result to expected target format  
4. **Edge case probing:** Test with null values, malformed input, boundary cases

---

## Hypotheses

**H1: Syntax Validity**  
Larger models (Sonnet 4.5+) will produce syntactically valid JSONata expressions \>85% of the time. Smaller models will struggle with JSONata's specific syntax.

**H2: Semantic Correctness**  
Even syntactically valid expressions will fail semantic validation (correct output) in 30-50% of cases, requiring human refinement.

**H3: Explanation Quality**  
Model-provided explanations and assumptions will be valuable for human review, reducing debugging time even when expressions need fixes.

---

## Model Selection

Based on Sprint One findings, test the top 2-3 performers from the mapping accuracy experiment. Likely candidates:

| Model | Rationale |
| :---- | :---- |
| Claude Opus 4.5 | Ceiling performance benchmark |
| Gemini 3 Flash | Cost/performance sweet spot (if Sprint One confirms) |
| One OSS model | If any OSS model showed promise in Sprint One |

---

## 

## Evaluation Metrics

| Metric | Definition |
| :---- | :---- |
| Syntax validity rate | % of expressions that parse without error |
| Execution success rate | % that run without runtime error on sample data |
| Output correctness rate | % that produce expected output format |
| Full pass rate | Syntax valid AND executes AND correct output |
| Edit distance | For near-misses, how many edits to fix? |

---

## Prompt Template (v1)

```
You are a data transformation expert working with JSONata expressions for the LIF (Learner Information Framework) data pipeline.

TASK: Generate a JSONata expression to transform a source field to a target field.

SOURCE:
- Field: {source_field}
- Type: {source_type}
- Sample value: {source_sample}

TARGET:
- Field: {target_field}
- Type: {target_type}
- Expected format: {target_format}

TRANSFORMATION REQUIRED: {transformation_description}

Respond with valid JSON:
{
  "jsonata_expression": "<your expression>",
  "explanation": "<what this expression does>",
  "assumptions": ["<assumption 1>", "<assumption 2>"],
  "confidence": <1-5>
}

IMPORTANT:
- The expression must be valid JSONata syntax
- Use JSONata built-in functions where appropriate
- Handle potential null/missing values gracefully
```

---

## Implementation Plan

| Phase | Days | Activities |
| :---- | :---- | :---- |
| Setup | 0.5 | Extract Transform-type mappings from gold dataset, prepare sample data, set up JSONata validation environment |
| Generation | 1.5 | Run selected models on all Transform mappings, collect outputs |
| Validation | 1 | Execute validation pipeline, categorize failures |
| Analysis | 1 | Document patterns, recommendations for integration |

---

## Expected Outputs

| Deliverable | Format |
| :---- | :---- |
| Generated expressions with validation results | JSON/CSV |
| Failure mode taxonomy | Markdown |
| Sample of production-ready expressions | JSONata files |
| Recommendations for MDR integration | Markdown |

---

## Connection to LIF Architecture

This experiment directly addresses Benito's "Opportunity 2" from the October architecture review: auto-generated mapping suggestions in the MDR. The outputs could inform:

1. **Feasibility assessment:** Can AI-generated JSONata expressions be trusted after human review?  
2. **UI integration patterns:** What information should the MDR display alongside generated expressions?  
3. **Human-in-the-loop workflow:** What review/editing interface would schema integrators need?

---

## Open Questions

- Can you provide sample JSONata expressions currently in the MDR as reference examples?  
- What are the most common transformation patterns in existing LIF integrations?  
- Are there JSONata functions that the LIF Translator specifically supports or prohibits?

---

## Success Criteria

| Outcome | Threshold |
| :---- | :---- |
| Minimum viability | \>60% of generated expressions pass syntax validation |
| Promising signal | \>80% pass full validation pipeline |
| Strong result | \>95% pass full validation OR edit distance \<3 for failures |

If results fall below minimum viability, the recommendation may shift toward AI-assisted *scaffolding* (generating expression templates) rather than full generation.  
