# Experiment 2: Transform Expression Generation Report (v2)

**Summary:** Three of the four v2 models (Claude Haiku 5.5, Gemini 3.8 Flash and GPT-6.2 Sol) achieved a 100% full pass rate on all 56 transforms. Claude Sonnet 5.5 achieved 94.6%, with 2 syntax errors and 1 expression containing a non-approved function. Gemini 3.8 Flash was the fastest model (2.0s per transform). Claude Haiku 5.5 was the cheapest model ($0.024 for 56 transforms) and the slowest (4.3s per transform).

---

## What We Tested

**Research question:** Can LLMs generate executable JSONata expressions for data transformations, and can they be constrained to use only approved functions?

Experiment 1 tested whether AI can *identify* correct field mappings. This experiment tests whether AI can *write the code* that performs the transformation.

This report covers the November 2026 run. Prompts, data, the custom function library and validation are unchanged from the January 2026 study. All 8 runs used prompt v1.2.

### Test Setup

| Parameter | Value |
|-----------|-------|
| Models | Claude Haiku 5.5 (L-03), Gemini 3.8 Flash (L-05), Claude Sonnet 5.5 (L-06), GPT-6.2 Sol (L-08) |
| Access | Vercel AI Gateway, zero data retention, pinned host |
| Schemas | PDP (12 transforms), CDTL (44 transforms) |
| Temperature | 0.0 for Gemini 3.8 Flash; provider default for Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol (these models reject the temperature parameter) |
| Reasoning effort | low |
| Prompt version | v1.2 (with custom function constraints) |

### Custom Functions Provided

To prevent the model from generating large lookup tables or inventing non-existent functions, the prompt defines 5 helper functions that would exist in a production LIF pipeline:

| Function | Purpose | Example |
|----------|---------|---------|
| `$countryToISO(name)` | Country name → ISO code | `'United States'` → `'US'` |
| `$normalizeDate(str)` | Date → ISO8601 | `'01/15/2024'` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code → text | `'M'` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code → text | `'H'` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery code → text | `'O'` → `'Online'` |

The prompt instructed the model to use only built-in JSONata functions or these custom functions.

---

## Results Summary

### PDP Schema (12 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------|------|------------|----------|
| Claude Haiku 5.5 | 2 | 12 (100%) | **100%** | $0.004 | 35.0s | 2.92s |
| Gemini 3.8 Flash | 2 | 12 (100%) | **100%** | $0.012 | 25.0s | 2.09s |
| Claude Sonnet 5.5 | 3 | 10 (83.3%) | **83.3%** | $0.057 | 35.4s | 2.95s |
| GPT-6.2 Sol | 3 | 12 (100%) | **100%** | $0.031 | 31.4s | 2.62s |

### CDTL Schema (44 Transforms)

| Model | Tier | Syntax Valid | Functions Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------------|-----------|------|------------|----------|
| Claude Haiku 5.5 | 2 | 44 (100%) | 44 (100%) | **100%** | $0.020 | 208.5s | 4.74s |
| Gemini 3.8 Flash | 2 | 44 (100%) | 44 (100%) | **100%** | $0.043 | 87.5s | 1.99s |
| Claude Sonnet 5.5 | 3 | 44 (100%) | 43 (97.7%) | **97.7%** | $0.218 | 130.3s | 2.96s |
| GPT-6.2 Sol | 3 | 44 (100%) | 44 (100%) | **100%** | $0.100 | 100.7s | 2.29s |

### Combined Results (56 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Total Cost | Total Time |
|-------|------|--------------|-----------|------------|------------|
| Claude Haiku 5.5 | 2 | 56 (100%) | **100%** | $0.024 | 243.5s (4.1 min) |
| Gemini 3.8 Flash | 2 | 56 (100%) | **100%** | $0.055 | 112.5s (1.9 min) |
| Claude Sonnet 5.5 | 3 | 54 (96.4%) | **94.6%** | $0.275 | 165.7s (2.8 min) |
| GPT-6.2 Sol | 3 | 56 (100%) | **100%** | $0.131 | 132.1s (2.2 min) |

![Model Comparison](images/model_comparison.png)

*Figure 3: Side-by-side comparison of accuracy, cost and speed across the four v2 models.*

### Against Success Criteria

| Outcome | Threshold | Claude Haiku | Gemini Flash | Claude Sonnet | GPT-6.2 Sol |
|---------|-----------|--------------|--------------|---------------|-------------|
| Minimum viability | >60% syntax validity | ✅ 100% | ✅ 100% | ✅ 96.4% | ✅ 100% |
| Promising signal | >80% full pass rate | ✅ 100% | ✅ 100% | ✅ 94.6% | ✅ 100% |
| Strong result | >90% full pass rate | ✅ 100% | ✅ 100% | ✅ 94.6% | ✅ 100% |

All four models exceed all success thresholds.

---

## Hypothesis Verdicts

### H1: Can LLMs produce syntactically valid JSONata?

**Result: YES (96.4% to 100%)**

Three models produced valid syntax for all 56 transforms. Claude Sonnet 5.5 produced 2 syntax errors, both on PDP date fields; its CDTL syntax validity was 100%.

### H2: Can LLMs use only allowed functions?

**Result: YES (97.7% to 100% on CDTL; 100% on PDP)**

One expression out of 222 syntax-valid expressions across all runs called a non-approved function. Claude Sonnet 5.5 produced it on CDTL; the expression called `$toArray` 5 times. Claude Sonnet 5.5 therefore reached 53 of 54 syntax-valid expressions (98.1%) with only approved functions. The other three models achieved 100% function validity.

When constrained by the prompt, the models used:
- Built-in JSONata functions (`$lookup`, `$substring`, `$string`, `$exists`, etc.)
- Custom LIF functions (`$countryToISO`, `$genderToText`, `$ethnicityToText`, `$deliveryMethodToText`)

All four models called the custom functions on the same number of transforms: `$countryToISO` on 2, `$genderToText` on 1, `$ethnicityToText` on 1 and `$deliveryMethodToText` on 3. No model called `$normalizeDate`; the PDP date fields were converted with `$substring` concatenation instead.

### H3: Can valid expressions produce correct output?

**Result: NOT YET TESTED**

Execution testing against sample data was not performed in v2. This remains for future validation.

### H4: Do explanations aid human review?

**Result: QUALITATIVELY YES, with one exception**

All 224 predictions include an explanation. Claude Sonnet 5.5 returned the explanation text `placeholder` with a confidence value of 1 (on a 1 to 5 scale) for its 2 PDP expressions that failed syntax validation. The low confidence value coincided with the invalid output in both cases.

---

## Performance Analysis

![Speed vs Accuracy](images/speed_vs_accuracy.png)

*Figure 1: Speed vs accuracy trade-off. Bubble size represents total cost. Gemini 3.8 Flash and GPT-6.2 Sol achieve 100% full pass at the shortest average times. Claude Haiku 5.5 achieves 100% full pass at the longest average time.*

![Cost vs Accuracy](images/cost_vs_accuracy.png)

*Figure 2: Cost vs accuracy. Both Tier 2 models and one Tier 3 model (GPT-6.2 Sol) reach 100% full pass. Claude Sonnet 5.5 has the highest cost and the lowest full pass rate.*

### Speed Comparison

| Model | PDP Avg | CDTL Avg | Overall Avg | Relative Speed |
|-------|---------|----------|-------------|----------------|
| Gemini 3.8 Flash | 2.09s | 1.99s | 2.01s | 1.0x (fastest) |
| GPT-6.2 Sol | 2.62s | 2.29s | 2.36s | 1.2x |
| Claude Sonnet 5.5 | 2.95s | 2.96s | 2.96s | 1.5x |
| Claude Haiku 5.5 | 2.92s | 4.74s | 4.35s | 2.2x (slowest) |

Gemini 3.8 Flash was the fastest model overall (2.01s average per transform). Claude Haiku 5.5 was 2.2x slower than Gemini 3.8 Flash. The Claude Haiku 5.5 CDTL run had the longest single response in v2 (11.2s).

### Cost Comparison

| Model | Total Cost | Cost per Transform | Relative Cost |
|-------|------------|-------------------|---------------|
| Claude Haiku 5.5 | $0.024 | $0.0004 | 1.0x (cheapest) |
| Gemini 3.8 Flash | $0.055 | $0.0010 | 2.3x |
| GPT-6.2 Sol | $0.131 | $0.0023 | 5.4x |
| Claude Sonnet 5.5 | $0.275 | $0.0049 | 11.4x (most expensive) |

Claude Haiku 5.5 was the cheapest option. Claude Sonnet 5.5 cost 11.4x more than Claude Haiku 5.5.

### Cost-Accuracy Trade-off

| Model | Full Pass Rate | Cost | Value Score |
|-------|----------------|------|-------------|
| Claude Haiku 5.5 | 100% | $0.024 | **Best value** (100% full pass, lowest cost) |
| Gemini 3.8 Flash | 100% | $0.055 | Second (100% full pass, 2.3x cost, fastest) |
| GPT-6.2 Sol | 100% | $0.131 | Third (100% full pass, 5.4x cost) |
| Claude Sonnet 5.5 | 94.6% | $0.275 | Lowest (11.4x cost, lowest full pass rate) |

**Tier finding:** Model tier did not separate accuracy. Both Tier 2 models and one of the two Tier 3 models (GPT-6.2 Sol) reached 100%; Claude Sonnet 5.5 (Tier 3) reached 94.6%. With three of four models at 100%, the 56-transform benchmark no longer discriminates between those three models.

### Schema Difficulty

CDTL was not harder than PDP for any v2 model:

| Model | PDP Pass Rate | CDTL Pass Rate | Difference |
|-------|---------------|----------------|------------|
| Claude Haiku 5.5 | 100% | 100% | +0.0% |
| Gemini 3.8 Flash | 100% | 100% | +0.0% |
| Claude Sonnet 5.5 | 83.3% | 97.7% | +14.4% |
| GPT-6.2 Sol | 100% | 100% | +0.0% |

Claude Sonnet 5.5 was the only model with different pass rates across schemas, and it scored higher on CDTL than on PDP.

---

## Timing Analysis

### Total Processing Time

| Model | PDP | CDTL | Total | Notes |
|-------|-----|------|-------|-------|
| Gemini 3.8 Flash | 25.0s | 87.5s | **1.9 min** | Fastest overall and on each schema |
| GPT-6.2 Sol | 31.4s | 100.7s | 2.2 min | Second fastest |
| Claude Sonnet 5.5 | 35.4s | 130.3s | 2.8 min | Third |
| Claude Haiku 5.5 | 35.0s | 208.5s | **4.1 min** | 2.2x slower than Gemini 3.8 Flash |

**Production consideration:** All four models averaged under 5 seconds per transform. Gemini 3.8 Flash, GPT-6.2 Sol and Claude Sonnet 5.5 averaged under 3 seconds. Claude Haiku 5.5 averaged 4.74s on CDTL.

### Throughput

At the observed average time and cost per transform, processing a 500-field schema would take (linear extrapolation):

| Model | Estimated Time | Estimated Cost |
|-------|----------------|----------------|
| Gemini 3.8 Flash | ~17 minutes | ~$0.49 |
| GPT-6.2 Sol | ~20 minutes | ~$1.17 |
| Claude Sonnet 5.5 | ~25 minutes | ~$2.45 |
| Claude Haiku 5.5 | ~36 minutes | ~$0.21 |

---

## Failure Analysis

### Syntax Errors by Model

| Model | PDP Failures | CDTL Failures | Total | Primary Cause |
|-------|--------------|---------------|-------|---------------|
| Claude Haiku 5.5 | 0 | 0 | 0 | None |
| Gemini 3.8 Flash | 0 | 0 | 0 | None |
| Claude Sonnet 5.5 | 2 | 0 | 2 | Non-JSONata `as` binding syntax |
| GPT-6.2 Sol | 0 | 0 | 0 | None |

### Common Failure Patterns

**Pattern 1: Non-JSONata Variable Binding**

Both Claude Sonnet 5.5 syntax errors occurred on PDP date fields (`course_end_date` → `Course.courseEndDate`, `date_of_birth` → `Person.Birth.birthDate`). Both expressions bind a variable with an `as $d` clause, which is not JSONata syntax; JSONata binds variables with `:=`. The expressions are also incomplete: neither produces a formatted date.

```jsonata
# Generated by Claude Sonnet 5.5 (course_end_date); validator error: "Expected ), got as"
course_end_date ? (($string(course_end_date) ~> $trim()) as $d | $length($d) = 8) : null

# Generated by Claude Sonnet 5.5 (date_of_birth); validator error: "Syntax error: as"
date_of_birth ? ($string(date_of_birth) ~> $trim()) as $d ? null : null : null
```

The other three models produced valid expressions for the same fields. GPT-6.2 Sol used `:=` binding:

```jsonata
# Generated by GPT-6.2 Sol (course_end_date)
($d := $string(course_end_date ?? ''); $d = '' ? null : $substring($d, 0, 4) & '-' & $substring($d, 4, 2) & '-' & $substring($d, 6, 2))
```

**Pattern 2: Special Characters in Field Names**

Special characters in field names produced no failures in v2. All four models wrapped CDTL fields such as `@type`, `ceterms:sensoryCapabilityType` and `Learning Program` in backticks. The number of CDTL expressions containing backtick-quoted names was 13 (Claude Haiku 5.5), 10 (Gemini 3.8 Flash), 14 (Claude Sonnet 5.5) and 13 (GPT-6.2 Sol). Example:

```jsonata
# Generated by GPT-6.2 Sol (Credential.level)
$lookup({"Certificate":"Certificate","AssociateDegree":"Associate","BachelorDegree":"Bachelor","MasterDegree":"Master","DoctoralDegree":"Doctorate"}, Credential.`@type` ?? "") ?? null
```

### Function Hallucination (Claude Sonnet 5.5 Only)

Claude Sonnet 5.5 produced one expression with a non-approved function on CDTL (`AccreditedBy, ApprovedBy, recognizedBy, regulatedBy` → `Credential.Accreditation.accreditedBy`). This expression accounts for its 97.7% CDTL full pass rate with 100% syntax validity.

```jsonata
# Generated by Claude Sonnet 5.5; validator error: "Hallucinated functions: $toArray" (5 calls)
$exists(AccreditedBy) and $count($toArray(AccreditedBy)) > 0 ? $toArray(AccreditedBy)[0] : ($exists(ApprovedBy) ? $toArray(ApprovedBy)[0] : ($exists(recognizedBy) ? $toArray(recognizedBy)[0] : ($exists(regulatedBy) ? $toArray(regulatedBy)[0] : null)))
```

`$toArray` is not a JSONata built-in function and is not in the custom function library.

---

## Recommendations

### 1. Use Gemini 3.8 Flash for Interactive Applications

For real-time or interactive use cases, Gemini 3.8 Flash provides:
- 100% full pass rate on 56 transforms
- The shortest response times (2.01s average)
- Low cost ($0.055 for 56 transforms)
- No function hallucinations

### 2. Use Claude Haiku 5.5 for Batch Processing

For offline or batch processing where speed is not critical, Claude Haiku 5.5 provides:
- 100% full pass rate on 56 transforms
- The lowest cost ($0.024 for 56 transforms)
- No function hallucinations

GPT-6.2 Sol also reached 100% full pass at 2.36s average and $0.131 for 56 transforms.

### 3. Do Not Use Claude Sonnet 5.5 for This Task

Claude Sonnet 5.5 had the lowest full pass rate (94.6%) and the highest cost (11.4x Claude Haiku 5.5). It was the only v2 model with syntax errors or function hallucinations.

### 4. Field Name Quoting Guidance Is No Longer Required

The v1.2 system prompt contains no guidance on quoting field names with special characters, and no model produced a quoting error. Quoting guidance is not needed for these models.

### 5. Implement Execution Testing and Harder Test Cases

Three of four models reached 100% on syntax and function validity. Further discrimination between models requires:
1. Running expressions against sample source data
2. Comparing output to expected format
3. Testing null and edge case handling
4. Adding transforms beyond the 56 Gold-B mappings

---

## Cost Analysis

### Per-Schema Costs

| Model | PDP Cost | CDTL Cost | Total | Cost/Transform |
|-------|----------|-----------|-------|----------------|
| Claude Haiku 5.5 | $0.004 | $0.020 | $0.024 | $0.0004 |
| Gemini 3.8 Flash | $0.012 | $0.043 | $0.055 | $0.0010 |
| GPT-6.2 Sol | $0.031 | $0.100 | $0.131 | $0.0023 |
| Claude Sonnet 5.5 | $0.057 | $0.218 | $0.275 | $0.0049 |

### Projected Costs at Scale

Linear extrapolation from the observed cost per transform:

| Schema Size | Claude Haiku | Gemini Flash | GPT-6.2 Sol | Claude Sonnet |
|-------------|--------------|--------------|-------------|---------------|
| 100 fields | $0.04 | $0.10 | $0.23 | $0.49 |
| 500 fields | $0.21 | $0.49 | $1.17 | $2.45 |
| 1000 fields | $0.43 | $0.99 | $2.34 | $4.90 |

The projected cost for 1000 fields is under $5 for every model.

---

## Conclusions

1. **All tested models generate valid JSONata expressions.** Full pass rates ranged from 94.6% to 100%, exceeding all success thresholds.

2. **Tier did not predict accuracy.** Claude Haiku 5.5 (Tier 2), Gemini 3.8 Flash (Tier 2) and GPT-6.2 Sol (Tier 3) reached 100%. Claude Sonnet 5.5 (Tier 3) reached 94.6%.

3. **The custom functions approach limits hallucinations.** One expression out of 222 syntax-valid expressions (Claude Sonnet 5.5) called a non-approved function. The other three models achieved 100% function validity.

4. **Cost and speed trade-offs:**
   - Claude Haiku 5.5: cheapest ($0.024) and slowest (4.35s average)
   - Gemini 3.8 Flash: fastest (2.01s average) at 2.3x the cost of Claude Haiku 5.5
   - GPT-6.2 Sol: 100% full pass at 5.4x the cost of Claude Haiku 5.5
   - Claude Sonnet 5.5: most expensive (11.4x) with the lowest full pass rate

5. **Schema complexity no longer affects success rate.** No model scored lower on CDTL than on PDP. All models quoted special-character field names correctly.

6. **The benchmark is saturated for three models.** Execution testing and harder transforms are needed to separate them.

7. **Human review is still required.** Execution testing and semantic validation should precede production use.

---

*Report generated from 8 experiment runs:*
- *L-03_pdp_20261129-125405, L-03_cdtl_20261129-131536*
- *L-05_pdp_20261129-131536, L-05_cdtl_20261129-131537*
- *L-06_pdp_20261129-131535, L-06_cdtl_20261129-131537*
- *L-08_pdp_20261129-131535, L-08_cdtl_20261129-131537*

*Prompt version: v1.2 | Total experiments: 8 | Total transform generations: 224 (56 transforms × 4 models)*
*Full technical details: see DESIGN.md and README.md*
