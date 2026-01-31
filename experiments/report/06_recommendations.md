# 5. Recommendations

## 5.1 For Production Deployment

### Recommended Configurations

Based on our findings, we recommend the following configurations for production use:

**Experiment 1: Schema Mapping**

| Schema Type | Model | Mode | Cost | Expected F0.5 | Notes |
|-------------|-------|------|------|---------------|-------|
| **PDP-like** (simple names) | GPT OSS 120b | Batch | $0.005 | 0.71 | Best value |
| **PDP-like** (max accuracy) | GPT-5.2 | Batch | $0.12 | 0.74 | +4% accuracy for 24x cost |
| **CDTL-like** (technical vocabulary) | Claude Haiku 4.5 | Batch | $0.05 | 0.62 | Only reliable option |
| **Any schema** (transform detection critical) | Claude Haiku/Sonnet | Batch | $0.05-0.17 | 0.59-0.62 | GPT-5.2 has batch transform bug |

**Experiment 2: Transform Expression Generation**

| Use Case | Model | Cost/Transform | Pass Rate | Notes |
|----------|-------|----------------|-----------|-------|
| **Batch processing** | Gemini Flash 3 | $0.0007 | 98.2% | Cheapest, but 2.5x slower |
| **Interactive use** | Claude Haiku 4.5 | $0.0023 | 96.4% | Best speed/accuracy balance |
| **Avoid** | Claude Sonnet, GPT-5.2 | $0.005-0.006 | 91-95% | Higher cost, lower accuracy |

### Recommended Workflow

![Recommended Schema Mapping Workflow](images/workflow_diagram.png)

*Figure 6: The recommended human-in-the-loop workflow for AI-assisted schema mapping.*

### Implementation Checklist

**Before deployment:**

- [ ] Identify schema characteristics (simple vs. technical vocabulary)
- [ ] Select appropriate model based on schema type
- [ ] Test on a sample of fields to verify model works for your specific schema
- [ ] Establish human review process and assign reviewers

**During processing:**

- [ ] Use batch mode (all fields in single call)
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
- [ ] Add prompt guidance for quoting field names with special characters
- [ ] Validate syntax of all generated expressions
- [ ] Check for function hallucinations (calls to undefined functions)
- [ ] Test expressions against sample data before production use
- [ ] Human review of complex expressions (nested logic, multiple conditionals)

## 5.2 For Future Research

### High-Priority Investigations

**1. Retrieval-Augmented Pipeline**

Instead of providing all 521 target fields to the LLM, first use embeddings to retrieve the top 10 candidates, then ask the LLM to select among them (or "none of the above").

*Rationale:* This combines the broad coverage of embedding methods with the semantic precision of LLMs. It may reduce false positives by giving the LLM an explicit "none" option with a manageable candidate set.

*Expected outcome:* Precision improvement from ~70% to ~85%+ while maintaining recall.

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

**7. Field Name Quoting Prompt Enhancement**

Test whether adding explicit guidance for quoting field names with special characters (`@`, spaces) improves CDTL syntax validity from 93-96% to 99%+.

**8. Few-Shot Examples**

Test whether providing 2-3 example transforms in the prompt improves handling of complex nested transformations.

### Lower-Priority Investigations

**9. Fine-Tuning**

Train a model specifically on schema mapping examples. This would require a larger labeled dataset but might improve accuracy.

**10. Ensemble Methods**

Require agreement across multiple models before proposing a mapping. This might improve precision at the cost of recall and increased expense.

**11. Active Learning**

Develop a system that identifies the most informative examples for human labeling, building ground truth more efficiently.

## 5.3 What Won't Help

Based on our findings, we recommend **against** the following approaches:

### Using Larger Models

**Don't do this:** "Let's use GPT-5.2 (or Opus) everywhere because it's the best model."

**Why it won't help:** Larger models provide only marginal improvement (+4%) at dramatically higher cost (24x). The over-matching problem persists regardless of model size. Save money with smaller models; invest in human review instead.

### Using Standard (Field-by-Field) Mode

**Don't do this:** "Let's process one field at a time for more detailed reasoning."

**Why it won't help:** Standard mode costs 20-50x more and produces equal or worse results. The AI loses cross-field context and consistency. Batch mode is strictly superior.

### Using Non-Claude Models for Technical Schemas

**Don't do this:** "GPT OSS 120b is cheapest, so let's use it for CDTL."

**Why it won't help:** GPT OSS 120b hallucinates 53% of the time on CDTL, inventing target fields that don't exist. The cost savings are meaningless if the output is unusable. Pay the $0.05 for Claude Haiku.

### Relying on Precision Alone

**Don't do this:** "Our precision is 71%, so 71% of mappings will be correct."

**Why it won't help:** Precision measures proposals, not the final mapping. A 71% precision model that makes 35 proposals will have ~25 correct and ~10 wrong. The 10 wrong ones still require human identification and correction.

### Eliminating Human Review

**Don't do this:** "The AI is pretty accurate, so let's just use its output directly."

**Why it won't help:** Even our best model is wrong 29% of the time when proposing a mapping. Wrong mappings cause data to flow to incorrect destinations, potentially corrupting downstream systems. Human review is not optional; it is essential.

### Using Tier 3 Models for Transform Generation

**Don't do this:** "Claude Sonnet is our best model, so use it for generating transforms too."

**Why it won't help:** Tier 3 models perform worse than Tier 2 on transform generation (91-95% vs 96-98%) while costing 5-8x more. Use Gemini Flash 3 for batch processing or Claude Haiku 4.5 for interactive use.

### Skipping Execution Testing

**Don't do this:** "The expressions have valid syntax, so they must work correctly."

**Why it won't help:** Syntax validity does not guarantee semantic correctness. An expression like `$lookup({'M': 'Male'}, gender)` is syntactically valid but will fail if the data contains 'MALE' instead of 'M'. Execution testing against sample data is required before production use.
