# Experiment 2: Transform Expression Generation Report

**Summary:** Claude Haiku achieved 94.6% success rate generating valid JSONata expressions across 56 transform mappings. Zero hallucinated functions were detected when the model was constrained to a predefined function library. The custom functions approach proved highly effective at producing simple, maintainable expressions.

---

## What We Tested

**Research question:** Can LLMs generate executable JSONata expressions for data transformations, and can they be constrained to use only approved functions?

Building on Experiment 1 (which tested whether AI can *identify* correct field mappings), this experiment tests whether AI can *write the code* that performs the actual transformation.

### Test Setup

| Parameter | Value |
|-----------|-------|
| Model | Claude Haiku 4.5 (L-03) |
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

| Schema | Total | Syntax Valid | Functions Valid | Full Pass | Cost |
|--------|-------|--------------|-----------------|-----------|------|
| PDP | 12 | 12 (100%) | 12 (100%) | **100%** | $0.025 |
| CDTL | 44 | 41 (93.2%) | 41 (100%) | **93.2%** | $0.102 |
| **Combined** | **56** | **53 (94.6%)** | **53 (100%)** | **94.6%** | **$0.127** |

### Against Success Criteria

| Outcome | Threshold | Result |
|---------|-----------|--------|
| Minimum viability | >60% syntax validity | **94.6%** ✅ |
| Promising signal | >80% full pass rate | **94.6%** ✅ |
| Strong result | >90% full pass rate | **94.6%** ✅ |

---

## Hypothesis Verdicts

### H1: Can LLMs produce syntactically valid JSONata?

**Result: YES (94.6%)**

53 of 56 expressions parsed without error. The 3 failures were due to edge cases in field naming (see Failure Analysis below), not fundamental limitations.

### H2: Can LLMs use only allowed functions?

**Result: YES (100%)**

Zero hallucinated functions detected across all 56 transforms. When constrained by the prompt, the model reliably used only:
- Built-in JSONata functions (`$lookup`, `$uppercase`, `$substring`, etc.)
- Custom LIF functions (`$countryToISO`, `$normalizeDate`, etc.)

This is a significant improvement over the unconstrained baseline (v1.0 prompt), which produced expressions like `$countryNameToCode()` that do not exist.

### H3: Can valid expressions produce correct output?

**Result: NOT YET TESTED**

Execution testing against sample data was not performed in this run. This remains for future validation.

### H4: Do explanations aid human review?

**Result: QUALITATIVELY YES**

Every generated expression included a clear explanation. Examples:

> *"This expression checks if the 'country' field has a value. If it does, it converts the country name to its ISO 3166-1 alpha-2 code using the $countryToISO() function."*

> *"This expression maps PDP degree type codes to standardized LIF credential level values. It creates a lookup table with all valid PDP codes as keys..."*

These explanations would help human reviewers understand and verify the logic.

---

## Expression Quality Analysis

### Pattern 1: Simple Custom Function Calls

For transforms with matching custom functions, the model produced minimal expressions:

| Source Field | Expression | Lines |
|--------------|------------|-------|
| `country` | `country ? $countryToISO(country) : null` | 1 |
| `gender` | `$genderToText(gender)` | 1 |
| `ethnicity` | `$ethnicityToText(ethnicity)` | 1 |
| `delivery_method` | `$deliveryMethodToText(delivery_method)` | 1 |

**Observation:** The custom functions approach produces highly readable, maintainable code.

### Pattern 2: Date Normalization

For date fields, the model correctly combined substring extraction with the custom function:

```jsonata
$normalizeDate($substring(date_of_birth, 0, 4) & '-' &
               $substring(date_of_birth, 4, 2) & '-' &
               $substring(date_of_birth, 6, 2))
```

**Observation:** The model understood the YYYYMMDD format from the field description and constructed appropriate parsing logic.

### Pattern 3: Enum Mapping with $lookup

For complex enumerations without a custom function, the model used built-in `$lookup`:

```jsonata
$lookup({
  'C1': 'Certificate',
  'C2': 'Certificate',
  'A': 'Associate',
  'B': 'Bachelor',
  'M': 'Master',
  'D': 'Doctorate'
}, degree_type_sought) ?? 'Unknown'
```

**Observation:** The model correctly inferred common degree type codes and their mappings.

### Pattern 4: Boolean Detection

For the race field mapping to `americanIndianOrAlaskan`:

```jsonata
race in ['1', 'American Indian', 'American Indian or Alaska Native', 'AI'] ? true : false
```

**Observation:** The model understood the semantic intent (detect a specific race category) and produced appropriate boolean logic.

---

## Failure Analysis

Three expressions failed syntax validation (all in CDTL):

### Failure 1: `@` Symbol in Field Name

**Field:** `Credential.@type` → `Credential.level`

**Generated:**
```jsonata
Credential.@type ? ($uppercase(Credential.@type) = 'BACHELOR' ? ...
```

**Error:** `The symbol @ cannot be used as a unary operator`

**Root cause:** JSONata interprets `@` as a special operator. The field name should be quoted: `` `Credential.@type` ``

### Failure 2: Malformed Nested Function

**Field:** `Competency.educationLevelType` → `CompetencyFramework.Competency.level`

**Error:** `Expected }, got ;`

**Root cause:** The model attempted a complex `$map` with inline function that had syntax errors. This is a genuinely complex transform.

### Failure 3: Space in Field Name

**Field:** `Learning Program.instructionalProgramType` → `Program.instructionalProgramUse`

**Generated:**
```jsonata
Learning Program.instructionalProgramType
```

**Error:** `Syntax error: Program`

**Root cause:** The space in "Learning Program" breaks JSONata parsing. Should be quoted: `` `Learning Program`.instructionalProgramType ``

### Failure Pattern Summary

| Failure Type | Count | Fixable? |
|--------------|-------|----------|
| Special characters in field names | 2 | Yes, with quoting |
| Complex nested logic | 1 | Needs manual review |

**Recommendation:** Add prompt guidance for quoting field names with special characters or spaces.

---

## Comparison: With vs Without Custom Functions

In an earlier test run (v1.0 prompt, no custom function constraints):

| Metric | v1.0 (No constraints) | v1.1 (Custom functions) |
|--------|----------------------|-------------------------|
| Syntax validity | 100% | 94.6% |
| Hallucinated functions | YES (`$countryNameToCode`) | NO |
| Expression complexity | High (200+ line lookup tables) | Low (1-5 lines) |
| Token usage | ~3000/expression | ~200/expression |
| Cost per transform | ~$0.003 | ~$0.002 |
| Maintainability | Poor | Good |

**Key insight:** The custom functions approach trades a small amount of syntax validity (due to edge cases) for dramatically improved expression quality and zero hallucinations.

---

## Cost Analysis

| Schema | Transforms | Total Cost | Cost per Transform |
|--------|------------|------------|-------------------|
| PDP | 12 | $0.025 | $0.0021 |
| CDTL | 44 | $0.102 | $0.0023 |
| **Total** | **56** | **$0.127** | **$0.0023** |

At $0.002 per transform, generating expressions for a 500-field schema would cost approximately $1.00.

---

## Custom Function Usage Statistics

| Function | Times Used | Schema |
|----------|------------|--------|
| `$countryToISO` | 2 | PDP |
| `$normalizeDate` | 4 | PDP |
| `$genderToText` | 1 | PDP |
| `$ethnicityToText` | 1 | PDP |
| `$deliveryMethodToText` | 7 | PDP + CDTL |
| `$lookup` (built-in) | 8 | PDP + CDTL |
| `$uppercase` (built-in) | 12 | PDP + CDTL |
| `$substring` (built-in) | 6 | PDP |

**Observation:** `$deliveryMethodToText` was the most-used custom function, appearing in both schemas. This suggests delivery/instruction method mapping is a common transform pattern.

---

## Recommendations

### 1. Expand Custom Function Library

Based on usage patterns, consider adding:
- `$credentialLevelToText(code)` - for degree/credential type mapping
- `$courseLevelToText(code)` - for course level characteristic mapping
- `$raceCodeToBoolean(code, target)` - for race category detection

### 2. Add Prompt Guidance for Field Name Quoting

Update the prompt to include:
> *"If a field name contains special characters (@, #, $) or spaces, wrap it in backticks: `` `Field.@type` `` or `` `Learning Program`.field ``"*

### 3. Consider Few-Shot Examples

Adding 2-3 example transforms to the prompt may help with edge cases like the complex `educationLevelType` mapping.

### 4. Implement Execution Testing

The next phase should validate expressions by:
1. Running against sample source data
2. Comparing output to expected format
3. Testing null/edge case handling

---

## Conclusions

1. **LLMs can reliably generate JSONata expressions** when properly constrained. 94.6% of expressions were syntactically valid and used only approved functions.

2. **The custom functions approach works.** Zero hallucinated functions were detected, and expressions were simpler and more maintainable than unconstrained generation.

3. **Schema complexity affects success rate.** PDP (simpler field names) achieved 100%; CDTL (complex field names with special characters) achieved 93.2%.

4. **The approach is cost-effective.** At $0.002 per transform, AI-generated expressions are economically viable even for large schemas.

5. **Human review is still required.** While the expressions are high quality, execution testing and semantic validation should precede production use.

---

*Report generated from experiment runs L-03_pdp_20260130-212436 and L-03_cdtl_20260130-213247*
*Model: Claude Haiku 4.5 | Prompt version: v1.1 | Total cost: $0.127*
*Full technical details: see DESIGN.md and README.md*
