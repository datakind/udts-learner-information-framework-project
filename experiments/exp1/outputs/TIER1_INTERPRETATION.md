# Tier 1 Experiments: Interpretation Report

**Summary:** Traditional text-matching methods show promise but each has blind spots. The semantic models found more mappings but also proposed more wrong ones. Surprisingly, simple fuzzy matching sometimes outperformed AI embeddings on straightforward field names.

---

## What We Tested

Four progressively sophisticated approaches for automatically matching fields between education data schemas:

| ID | Method | How It Works |
|----|--------|--------------|
| E-01 | **Fuzzy Matching** | Compares character-by-character (like spell-check) |
| E-02 | **Static Embedding** | Converts text to numbers, finds similar vectors |
| E-03 | **Sentence Transformer A** | Small neural network (22M parameters) |
| E-04 | **Sentence Transformer B** | Large neural network (335M parameters, state-of-art) |

**Test datasets:**
- **PDP** (harder): 29 verified mappings among 500+ possible targets (only 21% have matches)
- **CDTL** (easier): 66 verified mappings with fewer distractors (47% have matches)

---

## Results Summary

**Best performance at optimal threshold for each model:**

| Model | Schema | Precision | Recall | F0.5 | MCC | TP | FP | FN |
|-------|--------|-----------|--------|------|-----|----|----|-----|
| Sentence Transformer B | **pdp** | 43.5% | **69.0%** | 0.469 | **0.430** | 20 | 26 | 7 |
| Sentence Transformer A | pdp | 46.2% | 20.7% | 0.370 | 0.219 | 6 | 7 | 21 |
| Fuzzy Matching | pdp | 41.7% | 17.2% | 0.325 | 0.183 | 5 | 7 | 21 |
| Static Embedding | pdp | 23.9% | 37.9% | 0.258 | 0.159 | 11 | 35 | 11 |

**What these numbers mean:**
- **Precision (43.5%)**: When E-04 proposed a mapping, it was correct less than half the time
- **Recall (69%)**: E-04 found 20 of 29 correct mappings, the best of any method
- **MCC (0.43)**: Moderate reliability; better than random (0) but short of practical usefulness (0.5+)
- **FP=26**: Model incorrectly proposed 26 mappings for fields that should have no match

---

## Revealing Examples from Actual Predictions

### Case 1: `student_id` → Should map to `Person.Identifier.identifier`

| Model | Prediction | Score | Result |
|-------|------------|-------|--------|
| Fuzzy Matching | `Person.Identifier.identifier` | 0.955 | ✅ CORRECT |
| Static Embedding | `Assessment.awardedByRefOrganization.identifier` | 0.643 | ❌ Wrong |
| Sentence Transformer A | *(below threshold)* | 0.572 | ❌ Missed |
| Sentence Transformer B | *(below threshold)* | 0.686 | ❌ Missed |

**Insight:** The "dumb" fuzzy matcher succeeded because "student_id" and "Person.Identifier.identifier" share character patterns. The semantic models got confused by dozens of other fields containing "identifier" and couldn't decide which was correct.

### Case 2: `delivery_method` → Should map to `Course.instructionalDelivery`

| Model | Prediction | Score | Result |
|-------|------------|-------|--------|
| Fuzzy Matching | *(below threshold)* | 0.803 | ❌ Missed |
| Static Embedding | `Course.courseInstructionMethod` | 0.599 | ❌ Wrong |
| Sentence Transformer A | `Course.instructionalDelivery` | 0.741 | ✅ CORRECT |
| Sentence Transformer B | `Course.instructionalDelivery` | 0.745 | ✅ CORRECT |

**Insight:** Here the semantic models understood that "delivery" relates to "instructional delivery" even though the words don't match character-by-character. Fuzzy matching failed because the strings look different.

### Case 3: High-confidence false positives

The models confidently proposed these wrong mappings:

| Field | Model Predicted | Score | Gold Truth |
|-------|-----------------|-------|------------|
| `time_to_credential` | `Credential.Requirements.minimumDuration` | 0.782 | **NO MATCH** |
| `course_type` | `Course.courseLevelType` | 0.780 | **NO MATCH** |
| `semester_session_gpa` | `Course.courseGPAApplicability` | 0.777 | **NO MATCH** |
| `overall_gpa` | `Course.courseGPAApplicability` | 0.768 | **NO MATCH** |

**Insight:** These fields genuinely have no LIF equivalent, but the models found "close enough" targets and proposed them anyway. This over-matching behavior creates work for human reviewers who must reject plausible-looking but incorrect suggestions.

---

## Fields All Models Got Right vs. Wrong

**Consistently successful** (all 4 models correct):
- `course_begin_date` → `Course.courseBeginDate`
- `course_end_date` → `Course.courseEndDate`
- `course_number` → `Course.courseNumber`
- `course_description` → `Course.description`
- `first_name`, `last_name`, `middle_name`, `suffix`

**Pattern:** Direct lexical matches where field names are nearly identical.

**Consistently failed** (all models wrong when they predicted):
- `course_type`, `course_cip`, `grade`, `city`, `state`
- Most fields where gold says "NO_MATCH"

**Pattern:** Models over-match on plausible-sounding but incorrect targets.

---

## Hypothesis H1 Verdict

**Question:** Can embedding methods reliably distinguish mappable from non-mappable fields?
**Success threshold:** MCC > 0.5

| Schema | Best MCC | Verdict |
|--------|----------|---------|
| CDTL | 0.63 | ✅ **Passes** |
| PDP | 0.43 | ❌ **Fails** |

**Interpretation:** On the cleaner CDTL schema, Tier 1 methods achieve practical usefulness. On the more complex PDP schema with many distractors, they fall short. The methods *learn* some patterns (MCC > 0.3) but can't reliably distinguish good from bad matches when the schema is messy.

---

## Key Takeaways

1. **No single method dominates.** Fuzzy matching wins on simple cases; semantic models win on conceptual matches.

2. **Over-matching is the main failure mode.** Models propose plausible-looking mappings for fields that should not be mapped at all (26 false positives for E-04).

3. **Schema quality matters enormously.** CDTL results (MCC 0.63) far exceed PDP (MCC 0.43) using identical methods.

4. **The 0.7 threshold worked best.** However, this means the model needs to be 70% confident before making a prediction, and it is still wrong 57% of the time.

5. **These methods can narrow the search, not solve it.** They are best used to suggest top 5-10 candidates for human review, not to make final decisions.

---

## Observation: The Absolute Threshold Problem

Analyzing the top-5 candidate lists revealed a potential improvement to our evaluation approach. Currently we use absolute thresholds: if `top_score > 0.7`, propose a match. But this misses important signal.

**The issue:** Embedding models always rank *something* highest. A score of 0.78 is meaningless in isolation; what matters is whether there is a clear winner.

**Evidence from the data:**

| Field | Top Score | Margin (1st - 2nd) | Top-5 Pattern | Outcome |
|-------|-----------|-------------------|---------------|---------|
| `course_begin_date` | 0.832 | **0.074** | Clear winner, rest drop off | ✅ Correct |
| `student_id` | 0.686 | **0.000** | All 5 candidates scored identically | ❌ Missed |
| `course_type` | 0.780 | 0.004 | 5 "courseXXXType" fields clustered | ❌ Wrong |
| `time_to_credential` | 0.782 | 0.015 | 3 duration fields clustered | ❌ Wrong |

The `student_id` case is striking: Sentence Transformer B gave the *exact same score* (0.686) to five different "identifier" fields. It could not distinguish between them; the model was essentially guessing. A margin-based threshold would have flagged this as "uncertain" rather than allowing a wrong prediction.

**Future consideration:** Rather than just `top_score > T`, a margin-aware approach (`top_score > T AND margin > M`) could reduce false positives by catching cases where the model finds a semantic neighborhood but no clear winner. This is documented in detail in `MARGIN_THRESHOLD.md` for potential future implementation.

---

## Implications for Tier 2/3 Experiments

- **LLMs may help with the "NO_MATCH" problem.** They can reason about whether a conceptual match truly exists.
- **Need to test if LLMs can handle `student_id` → `Person.Identifier.identifier`.** This requires understanding that students are people, not just matching on "identifier."
- **Watch for the same over-matching pattern.** LLMs may also propose plausible-but-wrong mappings.

---

*Report generated from experiments E-01 through E-04, run January 17, 2026*
*Data source: SQLite database with 564 predictions across 8 runs*
*Full technical details: see `DESIGN.md` and `code/docs/`*
