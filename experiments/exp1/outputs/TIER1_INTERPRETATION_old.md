# Tier 1 Experiments: What We Learned

**Summary:** Traditional text-matching methods show promise on simpler schemas but struggle with real-world complexity. The best embedding approach found about 7 out of 10 correct mappings for straightforward cases, but often missed obvious connections a human would catch.

---

## What We Tested

We tested four progressively sophisticated approaches for automatically matching fields between education data schemas—essentially asking: "Can a computer figure out that `student_id` in one system means the same thing as `Person.Identifier.identifier` in another?"

| Method | How It Works | Cost |
|--------|--------------|------|
| **Fuzzy Matching** | Compares character-by-character (like spell-check) | Free |
| **Static Embedding** | Converts words to numbers, finds similar vectors | Free |
| **Sentence Transformer A** | Small AI that understands word meaning | Free |
| **Sentence Transformer B** | Larger AI, state-of-the-art quality | Free |

We tested on two datasets:
- **PDP** (harder): 29 known correct mappings buried among 500+ possible targets
- **CDTL** (easier): 66 known correct mappings with fewer distractors

---

## Results at a Glance

**How often was the computer right when it made a guess?** (Precision)

| Method | PDP (Hard) | CDTL (Easier) |
|--------|------------|---------------|
| Fuzzy Matching | 42% | 47% |
| Static Embedding | 24% | 43% |
| Sentence Transformer A | 46% | 100%* |
| Sentence Transformer B | 43% | 64% |

*At very conservative settings (only guessing when highly confident)

**How many correct mappings did it find?** (Recall)

| Method | PDP (Hard) | CDTL (Easier) |
|--------|------------|---------------|
| Fuzzy Matching | 17% | 42% |
| Static Embedding | 38% | 45% |
| Sentence Transformer A | 21% | 24% |
| Sentence Transformer B | **69%** | 48% |

**Overall reliability score** (MCC: 0 = random guessing, 1 = perfect)

| Method | PDP | CDTL |
|--------|-----|------|
| Fuzzy Matching | 0.18 | 0.52 |
| Static Embedding | 0.16 | 0.16 |
| Sentence Transformer A | 0.22 | 0.62 |
| Sentence Transformer B | **0.43** | **0.63** |

---

## What This Means

### The Good News
- **Best method found 69% of correct PDP mappings** — Sentence Transformer B achieved the highest recall, meaning it surfaced most of the real connections.
- **Zero hallucinations** — Unlike AI chatbots that sometimes make things up, these methods never invented fields that don't exist.
- **Works better on cleaner schemas** — CDTL results were notably better, suggesting the approach works when field names are more descriptive.

### The Concerning News
- **Still missed 1 in 3 mappings** — Even the best method missed 31% of correct mappings on PDP.
- **When it guessed, it was often wrong** — Precision around 40-45% means more than half of suggested mappings were incorrect.
- **Failed on obvious cases** — For example, the AI suggested `Course.Identifier.identifierType` for `student_id` instead of the correct `Person.Identifier.identifier`. It got confused by the word "identifier" appearing in multiple places.

### A Revealing Example

When matching the field `student_id`, the best method's top guesses were:
1. `Course.Identifier.identifierType` (57% confidence)
2. `Course.identifier` (55% confidence)
3. `Course.approvedByRefOrganization.identifier` (55% confidence)

The correct answer `Person.Identifier.identifier` didn't even make the top 5. The system saw "id" and "identifier" as similar text, but couldn't understand that a *student* ID belongs under *Person*, not *Course*.

---

## Key Finding: Hypothesis H1 (Partial Verdict)

**Question:** Can these embedding approaches reliably distinguish mappable from non-mappable fields?

**Threshold:** MCC > 0.5 indicates practical usefulness

**Answer:**
- **CDTL: Yes** (MCC = 0.63) — Methods work reasonably well on this cleaner schema
- **PDP: No** (MCC = 0.43) — Falls short on the more complex real-world schema

The methods learned *some* meaningful patterns (MCC > 0.3), but not reliably enough for unattended production use on complex schemas.

---

## Implications for Next Steps

1. **These methods can help, but can't replace human review** — Best used to pre-filter candidates for human experts to validate
2. **LLM experiments (Tier 2-3) are needed** — The conceptual understanding required (student → person) may require reasoning that simpler embedding models lack
3. **Schema complexity matters** — Simpler, better-documented schemas get better results; this suggests investment in schema documentation pays off
4. **A hybrid approach may work best** — Use fast embedding methods to narrow down from 500+ options to top 10, then use more expensive AI to make final decisions

---

*Report generated from experiments E-01 through E-04, run January 17, 2026*
*Full technical details: see `DESIGN.md` and individual experiment documentation*
