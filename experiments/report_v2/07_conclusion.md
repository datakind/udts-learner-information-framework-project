# 6. Conclusion

## Summary of Findings

These experiments compared methods for automatically mapping education data schemas (Experiment 1) and generating transformation expressions (Experiment 2), using the models available in November 2026. After [PENDING: final run count] experiment runs across two schemas (PDP and CDTL), we reached six main conclusions:

**1. AI language models represent a genuine capability leap over traditional methods.**

The improvement from Tier 1 (text matching) to Tier 2 (small AI models) was substantial: +93% in F0.5 score and +105% in precision on PDP. Traditional methods found the right target 44% of the time when proposing a match; the best AI model achieved 94%. This is a qualitative change in what automation can accomplish.

**2. Small AI models match large ones at a fraction of the cost.**

GLM-5.3-Flash ($0.005 per run) achieved 93% of the accuracy of the best model (Gemini 3.1 Pro at $0.11 per run), and Qwen 3.8 27B ($0.027) achieved 98%. The Tier 2 to Tier 3 gain was 2%. Hypothesis H2 (that returns diminish at scale) was confirmed.

**3. Model size does not predict accuracy.**

Among open-weights models with published sizes, Qwen 3.8 27B (27.8 billion parameters) outscored GLM-5.3-Flash (320 billion parameters) on both schemas. Among embedding models, the 7.7-million-parameter blink-8M outscored the 7.6-billion-parameter Qwen3-Embedding-8B on PDP. Size alone is not a useful selection criterion for this task.

**4. Batch processing is far cheaper; its accuracy effect depends on the model.**

Processing all fields in a single AI call costs 93-98% less than processing each field individually. Batch mode raised or held F0.5 for most models, but lowered it for Gemini 3.8 Flash on both schemas. Batch mode is the recommended default, after validating the chosen model in batch mode.

**5. AI can generate valid transform expressions at high accuracy.**

Experiment 2 demonstrated that LLMs can write executable JSONata transformation code: three of four models produced valid, constrained expressions for all 56 transforms, and the fourth reached 94.6%. Only 1 of 224 generations called a function outside the approved library.

**6. For transform generation, the cheapest model performed as well as the best.**

Claude Haiku 5.5, the cheapest model ($0.024 for 56 transforms), was one of three models with a perfect score. The most expensive model, Claude Sonnet 5.5 ($0.275), was the only one with failures. Constrained code generation does not benefit from additional model capacity.

## Practical Impact

For a typical 141-field schema like PDP:

| Aspect | Manual Approach | AI-Assisted Approach |
|--------|-----------------|---------------------|
| **Schema mapping** | | |
| Processing time | 8-16 hours (estimate) | One API call + 1-3 hours review (estimate) |
| Cost | Expert labor | $0.004 - $0.13 per run (batch mode) |
| Accuracy | Variable (human error) | 85-94% precision, 76% recall (best models) |
| Scalability | Linear with fields | Near-constant per schema |
| **Transform generation** (for ~12 fields requiring transforms) | | |
| Processing time | 2-4 hours (estimate) | About 1 minute + 15-30 min review (estimate) |
| Cost | Developer time | $0.005 - $0.06 |
| Accuracy | Variable | 100% valid syntax and functions (three of four models) |

**AI does not eliminate human expertise.** It transforms the task from "search through 521 options per field" to "review low-confidence predictions and spot-check high-confidence ones." This is a significant productivity improvement, but schema mapping remains a human-in-the-loop process.

## Recommendations in Brief

**For schema mapping (Experiment 1):**
- Use batch mode, after confirming the model performs well in batch mode
- For PDP-like schemas: GLM-5.3-Flash ($0.005), or Qwen 3.8 27B ($0.027) for higher accuracy
- For CDTL-like schemas: GPT-6 Luna ($0.004), or Gemini 3.1 Pro ($0.11) for maximum accuracy
- Prioritize human review for low-confidence predictions

**For transform generation (Experiment 2):**
- Define a custom function library for common patterns
- Use Claude Haiku 5.5 for batch ($0.0004/transform) or Gemini 3.8 Flash for interactive use ($0.0010/transform)
- Do not pay for premium models; they did not improve accuracy
- Validate expressions against sample data before production

**For future research:**
- Retrieval-augmented pipeline (embeddings + LLM verification)
- Execution testing of generated transform expressions
- A harder transform benchmark to distinguish current models
- Validation on additional education data standards

## Final Thoughts

Schema mapping and transform generation exemplify a broader pattern in AI assistance: the technology is most valuable when it narrows options for human judgment, not when it replaces human judgment entirely. An AI that is right 94% of the time on simple schemas and 76% on technical ones, and writes valid code nearly every time, still produces errors that can cause real harm to data quality.

The winning approach is not "find the smartest AI" but "find the cheapest AI that meets quality thresholds, then invest the savings in human review." For schema mapping in November 2026, that means small models in batch mode, verified by domain experts. For transform generation, it means low-cost models with constrained function vocabularies.

Bigger is not always better. In Experiment 1, Tier 3 models provided only marginal gains over Tier 2, and parameter count did not predict accuracy. In Experiment 2, the cheapest model matched the best. This challenges the assumption that frontier models are always the right choice.

The question is not whether AI can help with education data integration (it clearly can). The question is how to deploy it responsibly, with appropriate expectations and human oversight. We hope these experiments provide a foundation for answering that question.

---

# Appendices

The following detailed reports are compiled in **APPENDICES.md** (and **APPENDICES.docx**). They are also embedded in the Interactive HTML Report.

| Appendix | Title | Description |
|----------|-------|-------------|
| **A** | Experimental Protocol | Full experimental protocol, prompt templates, configuration, v2 protocol changes |
| **B** | Tier 1 Analysis | Detailed Tier 1 (embedding/NLP) analysis with examples |
| **C** | Tier 2/3 Analysis | Detailed LLM analysis, model comparisons, batch findings |
| **D** | Batch Mode Analysis | Batch vs. standard mode comparison |
| **E** | Silver Data Quality | Reference data quality, Silver vs. Gold agreement (unchanged from v1) |
| **F** | Transform Detection | Transform detection analysis by model and schema |
| **G** | Variance Analysis | Variance and reproducibility analysis |
| **H** | T2S Experiment | Target-to-source direction experiment |
| **I** | Transform Expression Generation | Experiment 2 detailed analysis, failure patterns, expression examples |

The Interactive HTML Report (`experiments/exp1/outputs/v2/report.html`) provides charts and full run data.

---

*Report completed [PENDING: date]*
*Experiments conducted November 29, 2026*
*Total experiment runs: [PENDING] ([PENDING] mapping + 8 transform)*
*Experiment 1: 280 fields evaluated (141 PDP + 139 CDTL)*
*Experiment 2: 224 transform generations (56 transforms × 4 models)*
