# 6. Conclusion

## Summary of Findings

This experiment compared 12 methods for automatically mapping education data schemas, from simple text matching to state-of-the-art AI language models. After 33 experiment runs across two schemas (PDP and CDTL), we reached four main conclusions:

**1. AI language models represent a genuine capability leap over traditional methods.**

The improvement from Tier 1 (text matching) to Tier 2 (small AI models) was substantial: +51% improvement in F0.5 score, +59% improvement in precision. Traditional methods found the right target 44% of the time when proposing a match; AI models achieved 71%. This is not incremental progress; it is a qualitative change in what automation can accomplish.

**2. Small AI models match large ones at a fraction of the cost.**

The smallest model we tested (GPT OSS 120b at $0.005 per run) achieved 96% of the accuracy of the largest model (GPT-5.2 at $0.12 per run). Hypothesis H2 (that returns diminish at scale) was confirmed. For schema mapping, the era of "bigger is always better" does not apply.

**3. Batch processing outperforms field-by-field approaches.**

Processing all fields in a single AI call produces better results (higher F0.5) AND costs 20-50x less than processing each field individually. This was a surprising finding with significant practical implications: the obvious approach (one field at a time) is inferior to the simpler approach (all at once).

**4. Schema characteristics determine model selection.**

Not all models work for all schemas. Technical vocabularies like CDTL cause non-Claude models to hallucinate extensively (45-53% hallucination rates). Model selection must account for schema characteristics, not just cost and accuracy benchmarks.

## Practical Impact

For a typical 141-field schema like PDP:

| Aspect | Manual Approach | AI-Assisted Approach |
|--------|-----------------|---------------------|
| Processing time | 8-16 hours | 30 seconds + 1-3 hours review |
| Cost | Expert labor | $0.005 - $0.17 |
| Accuracy | Variable (human error) | 71% precision, 83% recall |
| Scalability | Linear with fields | Near-constant per schema |

**AI does not eliminate human expertise.** It transforms the task from "search through 521 options per field" to "review low-confidence predictions and spot-check high-confidence ones." This is a significant productivity improvement, but schema mapping remains a human-in-the-loop process.

## Recommendations in Brief

**For immediate deployment:**
- Use batch mode (always)
- For PDP-like schemas: GPT OSS 120b ($0.005)
- For CDTL-like schemas: Claude Haiku ($0.05)
- Prioritize human review for low-confidence predictions

**For future research:**
- Retrieval-augmented pipeline (embeddings + LLM verification)
- Confidence threshold calibration for optimized review routing
- Validation on additional education data standards

## Final Thoughts

Schema mapping exemplifies a broader pattern in AI assistance: the technology is most valuable when it narrows options for human judgment, not when it replaces human judgment entirely. An AI that is right 71% of the time sounds impressive, but 29% errors in data mapping can cause real harm to data quality.

The winning approach is not "find the smartest AI" but "find the cheapest AI that meets quality thresholds, then invest the savings in human review." For schema mapping in January 2026, that means small models in batch mode, verified by domain experts.

The question is not whether AI can help with schema mapping (it clearly can). The question is how to deploy it responsibly, with appropriate expectations and human oversight. We hope this experiment provides a foundation for answering that question.

---

# Appendices

The following detailed reports are compiled in **APPENDICES.md** (and **APPENDICES.docx**). They are also embedded in the Interactive HTML Report.

| Appendix | Title | Description |
|----------|-------|-------------|
| **A** | Experimental Protocol | Full experimental protocol, prompt templates, configuration |
| **B** | Tier 1 Analysis | Detailed Tier 1 (embedding/NLP) analysis with examples |
| **C** | Tier 2/3 Analysis | Detailed LLM analysis, model comparisons, batch findings |
| **D** | Batch Mode Analysis | Batch vs. standard mode comparison |
| **E** | Silver Data Quality | Reference data quality, Silver vs. Gold agreement |
| **F** | Transform Detection | Transform detection analysis by model and schema |
| **G** | Variance Analysis | Variance and reproducibility analysis |
| **H** | T2S Experiment | Target-to-source direction experiment |

The Interactive HTML Report (`report.html`) provides charts and full run data.

---

*Report completed January 30, 2026*
*Experiment conducted January 17-30, 2026*
*Total experiment runs: 33*
*Total fields evaluated: 280 (141 PDP + 139 CDTL)*
