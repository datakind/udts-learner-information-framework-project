# Similarity Margin: A Better Signal for Match Confidence

## The Problem with Absolute Thresholds

Our current approach uses absolute similarity thresholds: if `top_score > 0.7`, propose a match. But this fails when the model finds a "close enough" target even though no correct match exists.

**The core issue:** Embedding models will always rank *something* highest. A score of 0.78 means nothing in isolation—it only matters relative to the alternatives.

## Evidence from Our Data

### Case 1: `student_id` — Zero Margin (Model is Guessing)

```
Field: student_id
Gold: Person.Identifier.identifier

Top-5 candidates (E-04):
  1. Course.accreditedByRefOrganization.identifier: 0.686
  2. Course.identifier: 0.686
  3. Course.approvedByRefOrganization.identifier: 0.686
  4. Course.Identifier.issuedByRefOrganization.identifier: 0.686
  5. Course.Identifier.identifier: 0.686

Margin (1st - 2nd): 0.000
```

**Interpretation:** All five candidates have *identical* scores. The model literally cannot distinguish between them—it's guessing. The correct answer (`Person.Identifier.identifier`) isn't even in the top 5. A margin of 0.000 is a strong signal that the model is uncertain.

### Case 2: `time_to_credential` — Small Margin, Wrong Answer (NO_MATCH)

```
Field: time_to_credential
Gold: NO_MATCH (field has no LIF equivalent)

Top-5 candidates (E-04):
  1. Credential.Requirements.minimumDuration: 0.782
  2. Credential.Requirements.estimatedDuration: 0.767
  3. Credential.Requirements.maximumDuration: 0.757
  4. Program.normalTimeCompletion: 0.739
  5. Credential.Accreditation.accreditationAwardDate: 0.726

Margin: 0.015
```

**Interpretation:** The top score (0.782) exceeds our 0.7 threshold, so the model proposes a match. But the margin is tiny—three duration-related fields are clustered within 0.025 of each other. This "cluster at the top" pattern suggests the model found a semantic neighborhood but no clear winner. The correct answer is NO_MATCH.

### Case 3: `course_type` — Tiny Margin, Wrong Answer (NO_MATCH)

```
Field: course_type
Gold: NO_MATCH

Top-5 candidates (E-04):
  1. Course.courseLevelType: 0.780
  2. Course.courseInstructionSiteType: 0.776
  3. Course.courseCreditLevelType: 0.766
  4. Course.courseCreditBasisType: 0.755
  5. Course.courseHonorsType: 0.751

Margin: 0.004
```

**Interpretation:** Five different "courseXXXType" fields, all scoring within 0.03 of each other. The model sees they're all type-related but can't pick a winner. Margin of 0.004 correctly signals uncertainty.

### Case 4: `course_begin_date` — Large Margin, Correct Answer

```
Field: course_begin_date
Gold: Course.courseBeginDate ✓

Top-5 candidates (E-04):
  1. Course.courseBeginDate: 0.832
  2. Course.courseEndDate: 0.757
  3. CompetencyFramework.validStartDateStatus: 0.666
  4. Credential.Accreditation.seekingAccreditationDate: 0.649
  5. CompetencyFramework.validStartDate: 0.640

Margin: 0.074
```

**Interpretation:** Clear separation—the top candidate is 0.074 ahead of second place, and the rest drop off sharply. This large margin correctly indicates high confidence. The prediction is correct.

## The Pattern

| Field | Top Score | Margin | Outcome |
|-------|-----------|--------|---------|
| `course_begin_date` | 0.832 | **0.074** | ✅ Correct |
| `delivery_method` | 0.745 | 0.015 | ✅ Correct |
| `time_to_credential` | 0.782 | 0.015 | ❌ Wrong (NO_MATCH) |
| `course_type` | 0.780 | 0.004 | ❌ Wrong (NO_MATCH) |
| `student_id` | 0.686 | **0.000** | ❌ Missed |

**Observation:** Large margin (0.07+) correlates with correctness. Tiny margin (< 0.02) often indicates either wrong answer or genuine uncertainty.

## Proposed Approach: Margin-Aware Thresholding

Instead of: `if top_score > T: propose match`

Use: `if top_score > T AND margin > M: propose match`

Where:
- `T` = absolute threshold (e.g., 0.7)
- `M` = minimum margin threshold (e.g., 0.03 or 0.05)
- `margin` = `score[1st] - score[2nd]`

### Decision Logic

```
if top_score < T:
    return NO_MATCH  # Not confident enough
elif margin < M:
    return UNCERTAIN  # Confident but unclear winner
else:
    return top_candidate  # Confident with clear winner
```

The `UNCERTAIN` category is valuable—it flags cases for human review rather than making a bad guess.

## Best Practices from Literature

This is a well-known problem in information retrieval and metric learning:

1. **Relative confidence** matters more than absolute scores for ranking tasks
2. **Score distribution analysis** - if top-k candidates are clustered, the model is uncertain
3. **Calibration** - raw similarity scores are not probabilities; margin provides better signal

Common approaches:
- **Margin-based thresholds** (what we're proposing)
- **Score gap ratio**: `margin / top_score` normalizes for scale
- **Top-k variance**: low variance among top candidates = uncertainty
- **Softmax temperature**: convert scores to pseudo-probabilities

## Implementation Recommendation

### 1. Track margin in predictions

Add to the prediction output:
```json
{
  "source_field": "student_id",
  "predicted_target": null,
  "similarity_score": 0.686,
  "similarity_margin": 0.000,  // NEW
  "top_5_candidates": [...]
}
```

### 2. Add margin to evaluation

Store in SQLite `predictions` table:
```sql
ALTER TABLE predictions ADD COLUMN similarity_margin REAL;
```

### 3. Test margin thresholds

Run analysis: for each margin threshold M ∈ {0.01, 0.02, 0.03, 0.05, 0.07, 0.10}:
- Filter predictions to margin ≥ M
- Recalculate precision, recall, F0.5
- Find optimal (T, M) combination

### 4. Report three-way outcomes

Instead of binary (match/no-match), report:
- **MATCH**: top_score > T AND margin > M
- **NO_MATCH**: top_score < T
- **UNCERTAIN**: top_score > T BUT margin < M

This gives human reviewers a prioritized queue: review UNCERTAIN cases, trust MATCH cases, ignore NO_MATCH cases.

## Expected Impact

Based on our data:
- Setting margin threshold M = 0.03 would have filtered out `course_type` (margin 0.004) and `student_id` (margin 0.000)
- This would reduce false positives while preserving correct matches like `course_begin_date` (margin 0.074)
- Trade-off: we might lose `delivery_method` (margin 0.015, but correct) unless we tune carefully

## Next Steps

1. **Immediate**: Add `similarity_margin` to prediction tracking (low effort)
2. **Analysis**: Re-run evaluation with margin filtering to quantify improvement
3. **Visualization**: Scatter plot of margin vs correctness to find optimal threshold
4. **Decision**: Choose (T, M) pair that maximizes F0.5 on validation set

---

*Document created: January 17, 2026*
*Based on analysis of E-01 through E-04 experimental runs*
