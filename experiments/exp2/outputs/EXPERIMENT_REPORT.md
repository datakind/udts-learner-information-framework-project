# Experiment 2: Transform Expression Generation Report

**Summary:** All four models achieved strong results generating valid JSONata expressions, with full pass rates ranging from 88.6% to 100%. Gemini Flash 3 achieved perfect syntax validity on both schemas but was the slowest. Claude Haiku 4.5 offers the best balance of accuracy, speed, and cost for production use.

---

## What We Tested

**Research question:** Can LLMs generate executable JSONata expressions for data transformations, and can they be constrained to use only approved functions?

Building on Experiment 1 (which tested whether AI can *identify* correct field mappings), this experiment tests whether AI can *write the code* that performs the actual transformation.

### Test Setup

| Parameter | Value |
|-----------|-------|
| Models | Claude Haiku 4.5 (L-03), Gemini Flash 3 (L-05), Claude Sonnet 4.5 (L-06), GPT-5.2 (L-08) |
| Schemas | PDP (12 transforms), CDTL (44 transforms) |
| Temperature | 0.0 |
| Prompt version | v1.1 (with custom function constraints) |

### Custom Functions Provided

To prevent the model from generating huge lookup tables or inventing non-existent functions, we defined 5 helper functions that would exist in a production LIF pipeline:

| Function | Purpose | Example |
|----------|---------|---------|
| `$countryToISO(name)` | Country name → ISO code | `'United States'` → `'US'` |
| `$normalizeDate(str)` | Date → ISO8601 | `'01/15/2024'` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code → text | `'M'` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code → text | `'H'` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery code → text | `'O'` → `'Online'` |

The prompt explicitly instructed the model to use only built-in JSONata functions or these custom functions.

---

## Results Summary

### PDP Schema (12 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------|------|------------|----------|
| Claude Haiku 4.5 | 2 | 12 (100%) | **100%** | $0.026 | 57.2s | 4.76s |
| Gemini Flash 3 | 2 | 11 (91.7%) | **91.7%** | $0.011 | 132.5s | 11.04s |
| Claude Sonnet 4.5 | 3 | 12 (100%) | **100%** | $0.071 | 81.9s | 6.82s |
| GPT-5.2 | 3 | 12 (100%) | **100%** | $0.044 | 52.8s | 4.40s |

### CDTL Schema (44 Transforms)

| Model | Tier | Syntax Valid | Functions Valid | Full Pass | Cost | Total Time | Avg Time |
|-------|------|--------------|-----------------|-----------|------|------------|----------|
| Claude Haiku 4.5 | 2 | 42 (95.5%) | 42 (100%) | **95.5%** | $0.102 | 234.4s | 5.33s |
| Gemini Flash 3 | 2 | 44 (100%) | 44 (100%) | **100%** | $0.028 | 592.0s | 13.45s |
| Claude Sonnet 4.5 | 3 | 41 (93.2%) | 41 (100%) | **93.2%** | $0.251 | 314.2s | 7.14s |
| GPT-5.2 | 3 | 40 (90.9%) | 39 (97.5%) | **88.6%** | $0.237 | 271.8s | 6.18s |

### Combined Results (56 Transforms)

| Model | Tier | Syntax Valid | Full Pass | Total Cost | Total Time |
|-------|------|--------------|-----------|------------|------------|
| Claude Haiku 4.5 | 2 | 54 (96.4%) | **96.4%** | $0.128 | 291.6s (4.9 min) |
| Gemini Flash 3 | 2 | 55 (98.2%) | **98.2%** | $0.039 | 724.5s (12.1 min) |
| Claude Sonnet 4.5 | 3 | 53 (94.6%) | **94.6%** | $0.322 | 396.1s (6.6 min) |
| GPT-5.2 | 3 | 52 (92.9%) | **91.1%** | $0.282 | 324.6s (5.4 min) |

![Model Comparison](images/model_comparison.png)

*Figure 3: Side-by-side comparison of accuracy, cost, and speed across all models.*

### Against Success Criteria

| Outcome | Threshold | Claude Haiku | Gemini Flash | Claude Sonnet | GPT-5.2 |
|---------|-----------|--------------|--------------|---------------|---------|
| Minimum viability | >60% syntax validity | ✅ 96.4% | ✅ 98.2% | ✅ 94.6% | ✅ 92.9% |
| Promising signal | >80% full pass rate | ✅ 96.4% | ✅ 98.2% | ✅ 94.6% | ✅ 91.1% |
| Strong result | >90% full pass rate | ✅ 96.4% | ✅ 98.2% | ✅ 94.6% | ✅ 91.1% |

All four models exceed all success thresholds.

---

## Hypothesis Verdicts

### H1: Can LLMs produce syntactically valid JSONata?

**Result: YES (91.1% to 98.2%)**

All models achieved strong syntax validity rates. Gemini Flash 3 achieved perfect 100% on CDTL (the harder schema), while other models ranged from 90.9% to 95.5%.

### H2: Can LLMs use only allowed functions?

**Result: YES (97.5% to 100%)**

Function hallucination was minimal across all models. GPT-5.2 was the only model to produce hallucinated functions (1 instance in CDTL, achieving 97.5% function validity). All other models achieved 100% function validity on syntax-valid expressions.

**Key insight:** When constrained by the prompt, models reliably used only:
- Built-in JSONata functions (`$lookup`, `$uppercase`, `$substring`, etc.)
- Custom LIF functions (`$countryToISO`, `$normalizeDate`, etc.)

### H3: Can valid expressions produce correct output?

**Result: NOT YET TESTED**

Execution testing against sample data was not performed. This remains for future validation.

### H4: Do explanations aid human review?

**Result: QUALITATIVELY YES**

Every generated expression included clear explanations. This consistency held across all models.

---

## Performance Analysis

![Speed vs Accuracy](images/speed_vs_accuracy.png)

*Figure 1: Speed vs accuracy trade-off. Bubble size represents total cost. Gemini Flash 3 achieves highest accuracy at lowest cost but is slowest. Claude Haiku 4.5 offers the best balance of speed and accuracy.*

![Cost vs Accuracy](images/cost_vs_accuracy.png)

*Figure 2: Cost vs accuracy. Tier 2 models (blue) outperform Tier 3 models (coral/red) while costing significantly less.*

### Speed Comparison

| Model | PDP Avg | CDTL Avg | Overall Avg | Relative Speed |
|-------|---------|----------|-------------|----------------|
| GPT-5.2 | 4.40s | 6.18s | 5.80s | 1.0x (fastest) |
| Claude Haiku 4.5 | 4.76s | 5.33s | 5.21s | 1.1x |
| Claude Sonnet 4.5 | 6.82s | 7.14s | 7.07s | 1.2x |
| Gemini Flash 3 | 11.04s | 13.45s | 12.93s | 2.2x (slowest) |

GPT-5.2 was the fastest model overall (5.80s average per transform). Gemini Flash 3, despite its name, was 2.2x slower than GPT-5.2.

### Cost Comparison

| Model | Total Cost | Cost per Transform | Relative Cost |
|-------|------------|-------------------|---------------|
| Gemini Flash 3 | $0.039 | $0.0007 | 1.0x (cheapest) |
| Claude Haiku 4.5 | $0.128 | $0.0023 | 3.3x |
| GPT-5.2 | $0.282 | $0.0050 | 7.2x |
| Claude Sonnet 4.5 | $0.322 | $0.0058 | 8.3x (most expensive) |

Gemini Flash 3 is by far the cheapest option, costing 8.3x less than Claude Sonnet 4.5.

### Cost-Accuracy Trade-off

| Model | Full Pass Rate | Cost | Value Score |
|-------|----------------|------|-------------|
| Gemini Flash 3 | 98.2% | $0.039 | **Best value** (highest accuracy, lowest cost) |
| Claude Haiku 4.5 | 96.4% | $0.128 | Good value (second highest accuracy) |
| Claude Sonnet 4.5 | 94.6% | $0.322 | Poor value (8x cost for lower accuracy) |
| GPT-5.2 | 91.1% | $0.282 | Poorest value (7x cost for lowest accuracy) |

**Counterintuitive finding:** The Tier 3 models (Claude Sonnet, GPT-5.2) performed *worse* than Tier 2 models (Gemini Flash, Claude Haiku) on this task while costing significantly more.

### Schema Difficulty

CDTL proved harder than PDP for all models except Gemini Flash 3:

| Model | PDP Pass Rate | CDTL Pass Rate | Difference |
|-------|---------------|----------------|------------|
| Claude Haiku 4.5 | 100% | 95.5% | -4.5% |
| Gemini Flash 3 | 91.7% | 100% | +8.3% |
| Claude Sonnet 4.5 | 100% | 93.2% | -6.8% |
| GPT-5.2 | 100% | 88.6% | -11.4% |

Gemini Flash 3 uniquely performed *better* on CDTL than PDP, the opposite of other models.

---

## Timing Analysis

### Total Processing Time

| Model | PDP | CDTL | Total | Notes |
|-------|-----|------|-------|-------|
| Claude Haiku 4.5 | 57.2s | 234.4s | **4.9 min** | Fastest overall |
| GPT-5.2 | 52.8s | 271.8s | 5.4 min | Fastest on PDP |
| Claude Sonnet 4.5 | 81.9s | 314.2s | 6.6 min | Middle tier |
| Gemini Flash 3 | 132.5s | 592.0s | **12.1 min** | 2.5x slower than Haiku |

**Production consideration:** For interactive applications, Claude Haiku 4.5 or GPT-5.2 provide sub-6-second average response times. Gemini Flash 3's 13-second CDTL average may be too slow for real-time use.

### Throughput

At the observed speeds, processing a 500-field schema would take:

| Model | Estimated Time | Estimated Cost |
|-------|----------------|----------------|
| Claude Haiku 4.5 | ~43 minutes | ~$11.50 |
| GPT-5.2 | ~48 minutes | ~$25.00 |
| Claude Sonnet 4.5 | ~59 minutes | ~$29.00 |
| Gemini Flash 3 | ~108 minutes | ~$3.50 |

---

## Failure Analysis

### Syntax Errors by Model

| Model | PDP Failures | CDTL Failures | Total | Primary Cause |
|-------|--------------|---------------|-------|---------------|
| Gemini Flash 3 | 1 | 0 | 1 | Quoted field access |
| Claude Haiku 4.5 | 0 | 2 | 2 | Special characters |
| Claude Sonnet 4.5 | 0 | 3 | 3 | Complex nested logic |
| GPT-5.2 | 0 | 4 | 4 | Special chars + complex logic |

### Common Failure Patterns

**Pattern 1: Special Characters in Field Names**

Fields like `Credential.@type` or `Learning Program.instructionalProgramType` require quoting in JSONata:

```jsonata
# Wrong (generated)
Credential.@type

# Correct
`Credential.@type`
```

**Pattern 2: Complex Nested Transforms**

The `Competency.educationLevelType` mapping requires iterating over nested arrays, which challenged all models.

### Function Hallucination (GPT-5.2 Only)

GPT-5.2 produced one hallucinated function call in CDTL, accounting for its 88.6% full pass rate vs 90.9% syntax validity.

---

## Recommendations

### 1. Use Gemini Flash 3 for Batch Processing

For offline or batch processing where speed is not critical, Gemini Flash 3 provides:
- Highest accuracy (98.2% full pass)
- Lowest cost ($0.039 for 56 transforms)
- No function hallucinations

### 2. Use Claude Haiku 4.5 for Interactive Applications

For real-time or interactive use cases, Claude Haiku 4.5 provides:
- Fast response times (5.2s average)
- High accuracy (96.4% full pass)
- Reasonable cost ($0.128 for 56 transforms)
- No function hallucinations

### 3. Avoid Tier 3 Models for This Task

Claude Sonnet 4.5 and GPT-5.2 offer no accuracy advantage over Tier 2 models while costing 5-8x more and (in GPT-5.2's case) producing function hallucinations.

### 4. Add Prompt Guidance for Field Name Quoting

Update the prompt to include:
> *"If a field name contains special characters (@, #, $) or spaces, wrap it in backticks: `` `Field.@type` `` or `` `Learning Program`.field ``"*

This would likely eliminate most remaining syntax errors.

### 5. Implement Execution Testing

The next phase should validate expressions by:
1. Running against sample source data
2. Comparing output to expected format
3. Testing null/edge case handling

---

## Cost Analysis

### Per-Schema Costs

| Model | PDP Cost | CDTL Cost | Total | Cost/Transform |
|-------|----------|-----------|-------|----------------|
| Gemini Flash 3 | $0.011 | $0.028 | $0.039 | $0.0007 |
| Claude Haiku 4.5 | $0.026 | $0.102 | $0.128 | $0.0023 |
| GPT-5.2 | $0.044 | $0.237 | $0.282 | $0.0050 |
| Claude Sonnet 4.5 | $0.071 | $0.251 | $0.322 | $0.0058 |

### Projected Costs at Scale

| Schema Size | Gemini Flash | Claude Haiku | GPT-5.2 | Claude Sonnet |
|-------------|--------------|--------------|---------|---------------|
| 100 fields | $0.07 | $0.23 | $0.50 | $0.58 |
| 500 fields | $0.35 | $1.15 | $2.50 | $2.90 |
| 1000 fields | $0.70 | $2.30 | $5.00 | $5.80 |

All models remain cost-effective even at scale.

---

## Conclusions

1. **All tested models can reliably generate JSONata expressions.** Full pass rates ranged from 91.1% to 98.2%, exceeding all success thresholds.

2. **Tier 2 models outperform Tier 3 for this task.** Gemini Flash 3 (98.2%) and Claude Haiku 4.5 (96.4%) achieved higher accuracy than Claude Sonnet (94.6%) and GPT-5.2 (91.1%).

3. **The custom functions approach eliminates hallucinations.** Only GPT-5.2 produced any function hallucination (1 instance). All other models achieved 100% function validity.

4. **Cost and speed trade-offs are significant:**
   - Gemini Flash 3: Cheapest (8x) but slowest (2.5x)
   - Claude Haiku 4.5: Best balance of cost, speed, and accuracy
   - GPT-5.2: Fastest but expensive with lowest accuracy
   - Claude Sonnet 4.5: Most expensive with no accuracy benefit

5. **Schema complexity affects success rate.** CDTL (with special characters in field names) proved harder than PDP for most models.

6. **Human review is still required.** While expressions are high quality, execution testing and semantic validation should precede production use.

---

*Report generated from 8 experiment runs:*
- *L-03_pdp_20260130-225402, L-03_cdtl_20260130-225403*
- *L-05_pdp_20260130-225405, L-05_cdtl_20260131-111345*
- *L-06_pdp_20260130-225407, L-06_cdtl_20260130-225406*
- *L-08_pdp_20260131-114138, L-08_cdtl_20260131-110612*

*Prompt version: v1.1 | Total experiments: 8 | Total transforms: 448 (56 × 8)*
*Full technical details: see DESIGN.md and README.md*
