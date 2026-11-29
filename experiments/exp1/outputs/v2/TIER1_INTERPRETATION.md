# Tier 1 Experiments: Interpretation Report

**Summary:** No Tier 1 method reached practical reliability on either schema. The smallest embedding model, blink-8M (8M parameters), produced the best PDP result (F0.5 0.45, MCC 0.37). The two Qwen3 models reached 80% and 100% precision on PDP, but only by proposing 5 and 3 mappings respectively. Fuzzy matching was the only method that mapped `student_id` correctly.

All metrics in this appendix are computed against the Gold-B reference.

---

## What We Tested

Six approaches for automatically matching fields between education data schemas, all run zero-shot without training:

| ID | Method | How It Works |
|----|--------|--------------|
| E-01 | **Fuzzy Matching** (RapidFuzz) | Compares character sequences of field names and descriptions |
| E-02 | **Static Embedding** (minishlab/blink-8M) | Looks up precomputed token vectors and averages them (8M parameters) |
| E-03 | **UltraBERT-Embed-150M** (dmis-lab) | Transformer encoder embedding model (151M parameters) |
| E-04 | **EmbeddingGemma 2** (google/embeddinggemma-2) | Transformer embedding model (740M parameters in total, 270M text backbone) |
| E-05 | **Qwen3-Embedding-0.6B** (Qwen) | Decoder-based embedding model (0.6B parameters) |
| E-06 | **Qwen3-Embedding-8B** (Qwen) | Decoder-based embedding model (8B parameters), served through Vercel AI Gateway with zero data retention |

E-01 to E-05 ran locally. Each embedding model used its documented query and document prompts. Each method was evaluated at every threshold from 0.30 to 0.95 in steps of 0.05; the tables report the threshold with the highest F0.5 for each method.

**Test datasets (Gold-B):**
- **PDP**: 38 verified mappings among 141 source fields (27% of fields have a match)
- **CDTL**: 99 verified mappings among 139 source fields (71% of fields have a match)
- **Candidate targets**: 521 LIF fields for both schemas

---

## Results Summary

**Best performance at optimal threshold for each model (PDP, Gold-B):**

| Model | Schema | Threshold | Precision | Recall | F0.5 | MCC | TP | FP | FN |
|-------|--------|-----------|-----------|--------|------|-----|----|----|-----|
| blink-8M (E-02) | **pdp** | 0.55 | 44.2% | **50.0%** | **0.452** | **0.371** | 19 | 24 | 11 |
| UltraBERT-Embed-150M (E-03) | pdp | 0.50 | 52.9% | 23.7% | 0.425 | 0.241 | 9 | 8 | 26 |
| Qwen3-Embedding-0.6B (E-05) | pdp | 0.70 | 80.0% | 10.5% | 0.345 | 0.234 | 4 | 1 | 33 |
| Qwen3-Embedding-8B (E-06) | pdp | 0.70 | **100.0%** | 7.9% | 0.300 | 0.243 | 3 | 0 | 35 |
| Fuzzy Matching (E-01) | pdp | 0.95 | 41.7% | 13.2% | 0.291 | 0.132 | 5 | 7 | 28 |
| EmbeddingGemma 2 (E-04) | pdp | 0.80 | 30.4% | 18.4% | 0.269 | 0.099 | 7 | 16 | 23 |

**Best performance at optimal threshold for each model (CDTL, Gold-B):**

| Model | Schema | Threshold | Precision | Recall | F0.5 | MCC | TP | FP | FN |
|-------|--------|-----------|-----------|--------|------|-----|----|----|-----|
| UltraBERT-Embed-150M (E-03) | **cdtl** | 0.70 | 77.8% | 28.3% | **0.576** | 0.120 | 28 | 8 | 67 |
| EmbeddingGemma 2 (E-04) | cdtl | 0.90 | **84.2%** | 16.2% | 0.457 | **0.130** | 16 | 3 | 80 |
| Qwen3-Embedding-8B (E-06) | cdtl | 0.70 | 49.3% | **33.3%** | 0.450 | -0.091 | 33 | 34 | 42 |
| Qwen3-Embedding-0.6B (E-05) | cdtl | 0.75 | 64.3% | 18.2% | 0.427 | -0.012 | 18 | 10 | 73 |
| Fuzzy Matching (E-01) | cdtl | 0.95 | 47.5% | 29.3% | 0.423 | -0.192 | 29 | 32 | 52 |
| blink-8M (E-02) | cdtl | 0.75 | 46.8% | 29.3% | 0.418 | -0.129 | 29 | 33 | 46 |

Recall is computed over all Gold-B mappings (38 for PDP, 99 for CDTL). FN counts mappable fields for which the method proposed no target. A proposal of a wrong target for a mappable field counts as FP, so TP + FN is less than the number of Gold-B mappings.

**What these numbers mean (E-02 on PDP):**
- **Precision (44.2%)**: When E-02 proposed a mapping, it was correct in 19 of 43 proposals
- **Recall (50.0%)**: E-02 found 19 of 38 correct mappings, the highest recall of any method at its optimal threshold
- **MCC (0.37)**: Better than random (0) and short of the 0.5 threshold for practical usefulness
- **FP=24**: 16 proposals were for fields with no Gold-B match; 8 proposed a wrong target for a mappable field

---

## Examples from Actual Predictions

Each prediction below is the top-ranked candidate of the stated method. The result is determined at that method's optimal PDP threshold.

### Case 1: `student_id` → Should map to `Person.Identifier.identifier`

| Model | Top Candidate | Score | Result |
|-------|---------------|-------|--------|
| Fuzzy Matching (E-01) | `Person.Identifier.identifier` | 0.955 | Correct |
| blink-8M (E-02) | `Program.offeredByRefOrganization.identifier` | 0.627 | Wrong |
| UltraBERT-Embed-150M (E-03) | `Course.identifier` *(below threshold)* | 0.483 | Missed |
| EmbeddingGemma 2 (E-04) | `Course.Identifier.identifierType` *(below threshold)* | 0.770 | Missed |
| Qwen3-Embedding-0.6B (E-05) | `Course.Identifier.identifierType` *(below threshold)* | 0.568 | Missed |
| Qwen3-Embedding-8B (E-06) | `Course.Identifier.identifierType` *(below threshold)* | 0.602 | Missed |

**Insight:** Fuzzy matching succeeded because "student_id" and "Person.Identifier.identifier" share character patterns. Its margin was 0.005 over the second candidate, `Course.Identifier.identifier` (0.950). E-04, E-05 and E-06 all ranked a Course identifier field first and did not associate "student" with Person. E-02 gave the same score (0.627) to three different identifier fields.

### Case 2: `delivery_method` → Should map to `Course.instructionalDelivery`

| Model | Top Candidate | Score | Result |
|-------|---------------|-------|--------|
| Fuzzy Matching (E-01) | `Course.assessmentReportingMethod` *(below threshold)* | 0.803 | Missed |
| blink-8M (E-02) | `Course.instructionalDelivery` | 0.565 | Correct |
| UltraBERT-Embed-150M (E-03) | `Course.instructionalDelivery` | 0.511 | Correct |
| EmbeddingGemma 2 (E-04) | `Course.instructionalDelivery` *(below threshold)* | 0.791 | Missed |
| Qwen3-Embedding-0.6B (E-05) | `Course.instructionalDelivery` *(below threshold)* | 0.674 | Missed |
| Qwen3-Embedding-8B (E-06) | `Course.instructionalDelivery` *(below threshold)* | 0.674 | Missed |

**Insight:** All five embedding models ranked the correct target first. E-04, E-05 and E-06 scored it below their optimal thresholds (0.80, 0.70 and 0.70), so the correct ranking produced no proposal. Fuzzy matching ranked a lexically similar but wrong target first because the correct target shares few characters with the source name.

### Case 3: High-confidence false positives

The methods proposed these targets for PDP fields that have no Gold-B match:

| Field | Model Predicted | Score | Gold Truth |
|-------|-----------------|-------|------------|
| `section_id` | `Person.Identifier.identifier` (E-01) | 0.958 | **NO MATCH** |
| `number_of_credits_earned` | `Course.courseCreditValue` (E-04) | 0.816 | **NO MATCH** |
| `academic_year` | `Course.courseEndDate` (E-04) | 0.815 | **NO MATCH** |
| `time_to_credential` | `Credential.Requirements.minimumDuration` (E-04) | 0.801 | **NO MATCH** |
| `semester_session_gpa` | `Course.courseGPAApplicability` (E-02) | 0.706 | **NO MATCH** |

**Insight:** These fields have no LIF equivalent in Gold-B, but the methods found nearby targets and proposed them. Over-matching on no-match fields occurred for E-01 (2 fields), E-02 (16), E-03 (5) and E-04 (8). E-05 and E-06 proposed no target for any PDP no-match field at their optimal thresholds. They avoided over-matching by proposing 5 or fewer mappings in total.

---

## Fields All Models Got Right vs. Wrong

**Consistently successful on PDP** (all 6 methods correct):
- `course_begin_date` → `Course.courseBeginDate`
- `course_end_date` → `Course.courseEndDate`

**Correct for 4 of 6 methods on PDP:**
- `course_number` → `Course.courseNumber`
- `credential_engine_identifier` → `Course.ctid`

**Consistently successful on CDTL** (all 6 methods correct): 7 fields, including `AssessmentProfile.alternateName`, `AssessmentProfile.dateEffective`, `AssessmentProfile.description` and `Course.subjectWebpage`.

**Pattern:** Direct lexical matches where field names are nearly identical. The person name fields (`first_name`, `last_name`, `middle_name`, `suffix`) were mapped correctly only by E-02 in all four cases.

**Consistently failed on PDP:**
- 14 of 38 mappable fields were not found by any method
- 6 of these received only wrong proposals: `course_cip`, `course_type`, `institution_id`, `institution_id_type`, `current_state`, `student_email`
- 79 of 103 no-match fields were rejected by all 6 methods; `time_to_credential`, `number_of_credits_earned` and `grade_effective_date` each drew a false positive from 3 methods

**Pattern:** Methods over-match on plausible but incorrect targets, or score the correct target below threshold.

---

## Hypothesis H1 Verdict

**Question:** Can embedding methods reliably distinguish mappable from non-mappable fields?
**Success threshold:** MCC > 0.5

| Schema | Best MCC | Verdict |
|--------|----------|---------|
| CDTL | 0.13 (E-04) | **Fails** |
| PDP | 0.37 (E-02) | **Fails** |

Best MCC is reported at each method's F0.5-optimal threshold. Across the full threshold grid, the highest MCC was 0.37 on PDP (E-02, threshold 0.55) and 0.16 on CDTL (E-06, threshold 0.85).

**Interpretation:** Tier 1 methods fall short of practical usefulness on both schemas. On CDTL, four of six methods have negative MCC at their optimal thresholds. CDTL has 40 no-match fields among 139, and most CDTL false positives are wrong targets for mappable fields (for example, 24 of 34 for E-06). On PDP, the best MCC (0.37) shows that the methods capture some signal but do not separate correct from incorrect matches reliably.

---

## Takeaways

1. **No single method dominates.** Fuzzy matching succeeds on lexically similar names (`student_id`); embedding models succeed on conceptual matches (`delivery_method`).

2. **Model size does not predict Tier 1 performance.** The 8M-parameter blink-8M had the best PDP F0.5 (0.45) and MCC (0.37); the 8B-parameter Qwen3-Embedding-8B had the lowest PDP recall (7.9%).

3. **Over-matching is the main failure mode for E-01 to E-04.** E-02 made 24 false positives on PDP, 16 of them on fields with no Gold-B match.

4. **High precision came only with very low recall.** E-06 reached 100% precision on PDP with 3 of 38 mappings found; E-04 reached 84.2% precision on CDTL with 16 of 99 found.

5. **No common threshold works across methods.** Optimal thresholds ranged from 0.50 (E-03, PDP) to 0.95 (E-01, both schemas). At its optimal threshold, the best PDP method (E-02) was wrong in 24 of 43 proposals.

6. **These methods can narrow the search, not solve it.** They are best used to suggest top 5 to 10 candidates for human review, not to make final decisions.

---

## Observation: The Absolute Threshold Problem

The top-5 candidate lists show a limitation of the absolute threshold rule: if `top_score > T`, propose a match.

**The issue:** Embedding models always rank *something* highest. A score in isolation does not show whether there is a clear winner over the second candidate.

**Evidence from the data (E-02, PDP):**

| Field | Top Score | Margin (1st - 2nd) | Top-5 Pattern | Outcome |
|-------|-----------|-------------------|---------------|---------|
| `course_begin_date` | 0.576 | **0.052** | Correct target first, `Course.courseEndDate` second | Correct |
| `student_id` | 0.627 | **0.000** | Three identifier fields tied at 0.627 | Wrong |
| `time_to_credential` | 0.677 | 0.011 | `Credential.name` and `Credential.abbreviation` clustered | Wrong |
| `course_type` | 0.847 | 0.097 | `Course.resultType` clearly ahead of other type fields | Wrong |

The `student_id` case shows a tie: E-02 gave the same score to `Program.offeredByRefOrganization.identifier`, `Program.demonstratesRefCompetency.identifier` and `Program.identifier`. A margin rule would have flagged this case as uncertain. The `course_type` case shows the limit of a margin rule: the wrong target led by 0.097.

For every method with false positives, the median margin of its false positives was smaller than that of its true positives, on both schemas. For E-02 on PDP, the median margin was 0.107 for true positives and 0.059 for false positives. All 7 E-01 false positives on PDP had a margin below 0.01; 2 of its 5 true positives (including `student_id`) also had a margin below 0.01.

**Future consideration:** A margin-aware rule (`top_score > T AND margin > M`) could reduce false positives where the model finds a semantic neighborhood but no clear winner. It would also remove some correct proposals. The approach is documented in `MARGIN_THRESHOLD.md`.

---

## Implications for Tier 2/3 Experiments

- **LLMs can address the NO_MATCH problem.** In batch mode on PDP, all 8 LLMs returned NO_MATCH for `academic_year` and `semester_session_gpa`, and 6 of 8 did so for `time_to_credential` and `number_of_credits_earned`.
- **LLMs resolve `student_id` → `Person.Identifier.identifier`.** All 8 batch-mode LLMs mapped it correctly, which requires associating students with persons rather than matching on "identifier."
- **Over-matching remains a risk.** 3 of 8 batch-mode LLMs proposed a target for the no-match field `section_id`.

---

*Report generated from experiments E-01 through E-06, run November 29, 2026*
*Data source: SQLite database (`experiments/exp1/outputs/v2/experiment.db`) with 1,680 predictions across 12 runs; reference: Gold-B*
*Full technical details: see `DESIGN.md` and `code/docs/`*
