# 5. Recommendations

## 5.1 For Production Deployment

### Recommended Configurations

Based on our findings, we recommend the following configurations for production use:

**Experiment 1: Schema Mapping**

| Schema Type | Model | Mode | Cost | Expected F0.5 | Notes |
|-------------|-------|------|------|---------------|-------|
| **PDP-like** (simple names) | GLM-5.3-Flash | Batch | $0.005 | 0.83 | Best value |
| **PDP-like** (higher accuracy, low cost) | Qwen 3.8 27B | Batch | $0.027 | 0.87 | 98% of best accuracy |
| **PDP-like** (max accuracy) | Gemini 3.1 Pro | Batch | $0.11 | 0.90 | +7% over GLM-5.3-Flash for 22x cost |
| **CDTL-like** (technical vocabulary) | GPT-6 Luna | Batch | $0.004 | 0.67 | Ties Claude Haiku 5.5 and Claude Sonnet 5.5 |
| **CDTL-like** (max accuracy) | Gemini 3.1 Pro | Batch | $0.11 | 0.71 | Best CDTL result |
| **Any schema** (transform detection critical) | Claude Haiku 5.5 or GPT-6 Luna | Batch | $0.004-0.010 | 0.67-0.79 | 100% transform accuracy on PDP |

**Experiment 2: Transform Expression Generation**

| Use Case | Model | Cost/Transform | Pass Rate | Notes |
|----------|-------|----------------|-----------|-------|
| **Batch processing** | Claude Haiku 5.5 | $0.0004 | 100% | Cheapest; slowest at 4.3 s per transform |
| **Interactive use** | Gemini 3.8 Flash | $0.0010 | 100% | Fastest at 2.0 s per transform |
| **Alternative** | GPT-6.2 Sol | $0.0023 | 100% | 2.4 s per transform |
| **Avoid** | Claude Sonnet 5.5 | $0.0049 | 94.6% | Highest cost, only model with failures |

### Data Protection and Self-Hosting

Schema mapping sends field names and descriptions to the model, not student records. Transform generation and any later execution testing may involve sample values. Two options limit exposure:

- **Zero data retention.** All v2 runs used a gateway setting that routes requests only to providers with verified agreements not to retain prompts or outputs. This option works for every model in this study.
- **Self-hosting.** Two of the recommended models are open-weights: Qwen 3.8 27B (Apache 2.0 licence, 27.8B parameters) and GLM-5.3-Flash (MIT licence, 320B total parameters). They can run on infrastructure the organization controls, so no data leaves it. Qwen 3.8 27B is small enough for a single server with one high-memory GPU. GLM-5.3-Flash needs multi-GPU hardware. The tested embedding models (Tier 1) are also open-weights and ran locally in this study, except Qwen3-Embedding-8B. This study measured these models through hosted providers; accuracy on self-hosted deployments should be confirmed, particularly with quantized weights.

### Recommended Workflow

![Recommended Schema Mapping Workflow](images/workflow_diagram.png)

*Figure 9: The recommended human-in-the-loop workflow for AI-assisted schema mapping.*

### Implementation Checklist

**Before deployment:**

- [ ] Identify schema characteristics (simple vs. technical vocabulary)
- [ ] Select appropriate model based on schema type
- [ ] Test on a sample of fields to verify model works for your specific schema
- [ ] Establish human review process and assign reviewers

**During processing:**

- [ ] Use batch mode (all fields in single call), after confirming the chosen model performs at least as well in batch mode as field by field
- [ ] If data must not be retained by AI providers, route requests through a gateway or contract that enforces zero data retention
- [ ] Set temperature to 0.0 for reproducibility
- [ ] Capture full AI output for audit trail
- [ ] Log costs and performance metrics

**After initial processing:**

- [ ] Identify low-confidence predictions (confidence < 4)
- [ ] Re-run low-confidence mappings with focused prompting (provide only top candidate targets, request detailed reasoning)
- [ ] If confidence remains low after retry, flag for mandatory human review

**Human review:**

- [ ] Sort remaining predictions by confidence score (low to high)
- [ ] Human reviewer verifies all low-confidence mappings
- [ ] Human reviewer spot-checks sample of high-confidence mappings
- [ ] Human reviewer spot-checks sample of "no match" predictions
- [ ] Human reviewer searches for potentially missed mappings among low-confidence "no match" results
- [ ] Document any corrections for future reference

**Transform expression generation (after mapping complete):**

- [ ] Define custom function library for common transformation patterns
- [ ] Include explicit function constraints in prompt
- [ ] Add prompt guidance for quoting field names with special characters (no v2 model failed on these, but earlier models did)
- [ ] Validate syntax of all generated expressions
- [ ] Check for function hallucinations (calls to undefined functions)
- [ ] Test expressions against sample data before production use
- [ ] Human review of complex expressions (nested logic, multiple conditionals)

## 5.2 For Future Research

### High-Priority Investigations

**1. Retrieval-Augmented Pipeline**

Instead of providing all 521 target fields to the LLM, first use embeddings to retrieve the top 10 candidates, then ask the LLM to select among them (or "none of the above").

*Rationale:* This combines the broad coverage of embedding methods with the semantic precision of LLMs. It may reduce false positives by giving the LLM an explicit "none" option with a manageable candidate set.

*Expected outcome:* Precision improvement on technical schemas such as CDTL (currently 76% for the best model) while maintaining recall.

**2. Multi-Pass Refinement Pipeline**

Develop a systematic multi-step approach where low-confidence predictions trigger a second LLM call with enhanced context: narrowed candidate list, explicit comparison of top options, and chain-of-thought reasoning.

*Rationale:* Low confidence often indicates genuine ambiguity between similar targets. A focused follow-up call that presents only the top 3-5 candidates and asks the model to explicitly compare them may resolve uncertainty more effectively than immediate escalation to human review.

*Expected outcome:* Reduction in low-confidence predictions requiring human review; improved accuracy on borderline cases.

**3. Confidence Threshold Calibration**

Systematically evaluate the relationship between AI-reported confidence scores and prediction accuracy to identify optimal thresholds for retry logic and human review routing.

*Rationale:* The current implementation captures confidence scores (1-5 scale) for each prediction. Calibration analysis could determine the optimal threshold below which predictions require a refinement pass versus those that can proceed directly to human review.

**4. Prompt Optimization**

Test alternative prompting strategies:
- Few-shot examples of correct mappings
- Chain-of-thought reasoning
- Structured comparison of top candidates

*Rationale:* We used a single frozen prompt. Systematic prompt engineering might improve results.

**5. Cross-Schema Validation**

Test on additional education data schemas to verify generalizability:
- Common Education Data Standards (CEDS)
- Ed-Fi data standard
- SIF (Schools Interoperability Framework)

### Experiment 2 Follow-Up

**6. Execution Testing**

Validate generated expressions by running them against sample source data and comparing output to expected values. This is the critical next step for production readiness.

**7. Harder Transform Benchmark**

Three of four models reached 100% on the 56 transforms. A larger or harder set (nested arrays, multi-field merges, value-level semantics) is needed to distinguish current models.

**8. Few-Shot Examples**

Test whether providing 2-3 example transforms in the prompt improves handling of complex nested transformations.

### Lower-Priority Investigations

**9. Fine-Tuning**

Train a model specifically on schema mapping examples. This would require a larger labeled dataset but might improve accuracy.

**10. Ensemble Methods**

Require agreement across multiple models before proposing a mapping. This might improve precision at the cost of recall and increased expense.

**11. Active Learning**

Develop a system that identifies the most informative examples for human labeling, building ground truth more efficiently.

## 5.3 What Will Not Help

Based on our findings, we recommend **against** the following approaches:

### Using Larger Models

**Do not do this:** "Let us use the most expensive frontier model everywhere because it is the best model."

**Why it will not help:** The best Tier 3 model improved F0.5 by 2% over the best Tier 2 model on PDP at 4x its cost, and by 7% over GLM-5.3-Flash at 22x its cost. Parameter count did not predict accuracy. The over-matching problem persists regardless of model size. Save money with smaller models; invest in human review instead.

### Using Standard (Field-by-Field) Mode

**Do not do this:** "Let us process one field at a time for more detailed reasoning."

**Why it will not help:** Standard mode costs 14-59x more. It produced higher F0.5 for only two of eight models on PDP (GPT-6 Luna, Gemini 3.8 Flash), and those two are better replaced by another model in batch mode than run in standard mode.

### Using Gemini 3.8 Flash in Batch Mode

**Do not do this:** "Gemini 3.8 Flash is a fast, low-cost model, so use it for batch mapping."

**Why it will not help:** In batch mode on PDP, Gemini 3.8 Flash proposed 61 mappings, 31 of them wrong (49% precision). Three cheaper models (GPT-6 Luna, GLM-5.3-Flash, Claude Haiku 5.5) scored higher.

### Relying on Precision Alone

**Do not do this:** "Our precision is 85%, so 85% of mappings will be correct."

**Why it will not help:** Precision measures proposals, not the final mapping. GLM-5.3-Flash made 34 proposals on PDP: 29 correct and 5 wrong, and it missed 9 real mappings. The wrong and missed ones still require human identification and correction.

### Eliminating Human Review

**Do not do this:** "The AI is accurate, so let us use its output directly."

**Why it will not help:** Even the best model is wrong 6% of the time on PDP and 24% of the time on CDTL when proposing a mapping. Wrong mappings cause data to flow to incorrect destinations, potentially corrupting downstream systems. Human review is not optional; it is essential.

### Using the Most Expensive Model for Transform Generation

**Do not do this:** "Claude Sonnet is a premium model, so use it for generating transforms too."

**Why it will not help:** Claude Sonnet 5.5 was the most expensive model in Experiment 2 ($0.275 for 56 transforms) and the only one with failures (94.6% pass rate). Claude Haiku 5.5 scored 100% at $0.024. Use Claude Haiku 5.5 for batch processing or Gemini 3.8 Flash for interactive use.

### Skipping Execution Testing

**Do not do this:** "The expressions have valid syntax, so they must work correctly."

**Why it will not help:** Syntax validity does not guarantee semantic correctness. An expression like `$lookup({'M': 'Male'}, gender)` is syntactically valid but will fail if the data contains 'MALE' instead of 'M'. Execution testing against sample data is required before production use.
