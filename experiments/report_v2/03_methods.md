# 2. Methods

## 2.1 Experimental Design

We organized our methods into three tiers representing fundamentally different approaches to schema mapping:

### Tier 1: Traditional Text-Matching Methods

These methods compare field names and descriptions using mathematical similarity measures. They do not "understand" meaning; they detect patterns in characters and words.

| ID | Method | How It Works | Cost |
|----|--------|--------------|------|
| **E-01** | Fuzzy Matching | Compares character sequences, like spell-check. "student_id" matches "studentId" because most letters are the same. | Free |
| **E-02** | Static Embeddings (blink-8M) | Converts text to numerical vectors (lists of numbers) using a fixed lookup table of 7.7 million parameters, and measures how "close" they are in mathematical space. | Free |
| **E-03** | UltraBERT-Embed-150M | A neural network with 151 million parameters trained for text similarity and retrieval. | Free |
| **E-04** | EmbeddingGemma 2 | A neural network with 740 million parameters (270 million for text) from Google. | Free |
| **E-05** | Qwen3-Embedding-0.6B | A neural network with 0.6 billion parameters from Alibaba. | Free |
| **E-06** | Qwen3-Embedding-8B | The largest model in the same family, with 7.6 billion parameters, served remotely. | $0.01 per million tokens |

All Tier 1 models are open-weights models used as released; none was trained or fine-tuned for this task. E-01 to E-05 run locally. E-06 runs through Vercel AI Gateway because its weights (16 GB) exceed the local setup; it was the largest embedding model tested.

**How embedding methods work (simplified):**

Imagine a library where books are arranged not alphabetically, but by topic. Books about cooking are near each other; books about astronomy are in a different area. Embedding methods work similarly: they place text in a mathematical "space" where similar concepts are close together.

When we embed "delivery method" and "instructional delivery," they end up near each other in this space because they share conceptual meaning, even though they share few characters.

### Tier 2: Small AI Language Models

These models can read instructions, reason about meaning, and produce structured output. They are hosted in the cloud and charge per use.

| ID | Model | Provider | Parameters | Cost per Run |
|----|-------|----------|------------|--------------|
| **L-01** | Qwen 3.8 27B | Alibaba (open weights) | 27.8B, all active (dense) | $0.027 - $1.34 |
| **L-02** | GLM-5.3-Flash | Z.ai (open weights) | 320B total, 18B active (mixture of experts) | $0.005 - $0.07 |
| **L-03** | Claude Haiku 5.5 | Anthropic | Not disclosed | $0.009 - $0.40 |
| **L-04** | GPT-6 Luna | OpenAI | Not disclosed | $0.004 - $0.22 |
| **L-05** | Gemini 3.8 Flash | Google | Not disclosed | $0.032 - $1.23 |

*Cost ranges reflect batch mode (lower) vs. standard mode (higher), across both schemas. Parameter counts are those published by the model developers; providers of closed models do not publish them, so this report does not estimate them.*

### Tier 3: Large AI Language Models

The most capable (and most expensive) models available.

| ID | Model | Provider | Cost per Run |
|----|-------|----------|--------------|
| **L-06** | Claude Sonnet 5.5 | Anthropic | $0.13 - $7.55 |
| **L-07** | Gemini 3.1 Pro | Google | $0.11 - $3.91 |
| **L-08** | GPT-6.2 Sol | OpenAI | $0.07 - $4.29 |

### Two Processing Variants

For AI models, we tested two approaches:

**Standard Mode (Field-by-Field):**
- Send each source field to the AI separately
- AI returns one mapping decision per call
- 141 API calls for PDP schema
- Higher cost, but provides detailed reasoning for each field

**Batch Mode (All at Once):**
- Send all source fields in a single API call
- AI returns all mapping decisions at once
- 1 API call for entire schema
- Much lower cost; AI sees full context

## 2.2 Data Sources

### Source Schemas

**PDP (Postsecondary Data Partnership):**
- 141 source fields
- Relatively straightforward field names (`student_id`, `first_name`, `course_begin_date`)
- 21% of fields have valid mappings; 79% should be "no match"

**CDTL (Credential Transparency Description Language):**
- 139 source fields
- Technical vocabulary (`Competency.performanceLevelType`, `CredentialOrganization.agentType`)
- 51% of fields have valid mappings; 49% should be "no match"

### Target Schema

**LIF (Learner Information Framework):**
- 521 target fields organized hierarchically
- Examples: `Person.Name.firstName`, `Course.instructionalDelivery`, `Credential.level`

### The Needle-in-Haystack Challenge

For each source field, the method must either:
1. Select the correct target from 521 options, OR
2. Correctly determine that no valid target exists

This is inherently difficult. Even for fields with valid mappings, the correct answer is 1 in 521 (0.2%). Random guessing would achieve near-zero accuracy.

### Ground Truth Construction

We used three reference datasets:

**Gold (Original):**
- Manual mappings from human expert review
- PDP: 29 verified mappings; CDTL: 66 verified mappings
- 100% human-verified but limited coverage

**Silver (AI-Generated):**
- Generated by Claude Opus 4.5 (the most capable model, not used in experiments)
- PDP: 31 mappings; CDTL: 102 mappings
- 30% human-verified

**Gold-B (Enhanced):**
- Gold plus human expert corrections and additions from Silver verification
- PDP: 38 verified mappings (12 transforms); CDTL: 99 verified mappings (44 transforms)
- Our primary reference for final evaluation

**Why we needed Silver:**

The original Gold dataset was small (29-66 mappings) because manual verification is time-consuming. We used AI to propose additional mappings, then had a human expert verify a sample. Where Silver agreed with Gold (95.7% for PDP, 61.2% for CDTL), we gained confidence. Where they disagreed, the human expert adjudicated to create Gold-B.

## 2.3 Evaluation Metrics

We report several metrics, each capturing a different aspect of performance. Here we explain what they mean in plain language.

### Primary Metrics

**Precision: "When the AI proposes a mapping, how often is it correct?"**

$$\text{Precision} = \frac{\text{Correct proposals}}{\text{Total proposals}}$$

A precision of 70% means: of every 10 mappings the AI proposes, 7 are correct and 3 are wrong.

*Why precision matters:* Wrong mappings that look plausible can slip through human review and cause data errors downstream. We want to minimize these false positives.

**Recall: "Of all the real mappings that exist, how many did the AI find?"**

$$\text{Recall} = \frac{\text{Mappings found}}{\text{Total real mappings}}$$

A recall of 80% means: if there are 30 real mappings, the AI found 24 and missed 6.

*Why recall matters:* Missed mappings mean data doesn't transfer correctly between systems. However, missed mappings are usually obvious (a field with no mapping gets flagged for human review), so they're less dangerous than wrong mappings.

**F0.5: "A combined score that weights precision more heavily than recall."**

$$F_{0.5} = 1.25 \times \frac{\text{Precision} \times \text{Recall}}{0.25 \times \text{Precision} + \text{Recall}}$$

*Why F0.5:* Standard F1 weights precision and recall equally. Since we believe wrong mappings (precision failures) are more costly than missed mappings (recall failures), we use F0.5 which weights precision twice as heavily.

**Hallucination Rate: "How often does the AI invent fields that don't exist?"**

$$\text{Hallucination Rate} = \frac{\text{Predictions with non-existent targets}}{\text{Total predictions}}$$

A hallucination rate of 5% means: 5 of every 100 predictions reference a target field that isn't in the LIF schema at all. This indicates the AI is "making things up" rather than selecting from valid options.

### Understanding the Numbers in Context

Consider a method evaluated on PDP (30 real mappings among 141 fields):

| Scenario | Precision | Recall | F0.5 | Interpretation |
|----------|-----------|--------|------|----------------|
| Perfect | 100% | 100% | 1.00 | Every proposal correct, every mapping found |
| Our best result | 94% | 76% | 0.90 | Good but not perfect; needs human review |
| Conservative model | 90% | 40% | 0.73 | Rarely wrong, but misses many mappings |
| Aggressive model | 40% | 95% | 0.46 | Finds most mappings, but many wrong proposals |
| Random guessing | ~6% | ~20% | 0.08 | Baseline for comparison |

### Why We Report MCC

**Matthews Correlation Coefficient (MCC):** A single number from -1 to +1 that captures overall classification quality, accounting for class imbalance.

- MCC = +1: Perfect predictions
- MCC = 0: No better than random guessing
- MCC = -1: Perfectly wrong

*Why MCC matters for this task:* PDP has only 21% positive mappings (30/141). A method that always predicts "no match" would achieve 79% accuracy but 0% recall and MCC near 0. MCC correctly identifies such degenerate strategies.

**Our threshold:** MCC > 0.5 indicates practically useful performance; MCC > 0.3 indicates the method is learning meaningful patterns.

## 2.4 Experimental Protocol

### AI Model Configuration

All AI runs used identical settings:
- **Temperature:** 0.0 (no randomness; deterministic outputs). Claude Haiku 5.5, Claude Sonnet 5.5 and GPT-6.2 Sol do not accept this setting and ran at their provider default.
- **Maximum tokens:** 2,000 in standard mode and 16,000 in batch mode
- **Prompt version:** v1.0 (frozen before execution; unchanged from v1)
- **Reasoning effort:** "low" for all eight models (minimal internal reasoning to reduce cost and variability)

### Provider Route and Data Retention

Every language-model request was sent through Vercel AI Gateway. Each request enforced zero data retention, so it could only be served by a provider with a verified agreement not to retain prompts or outputs. Each model was pinned to a single serving host (for example, Anthropic for Claude models and Google Vertex for Gemini models), so all runs of a model used the same infrastructure. Run costs are the costs the Gateway reported for each request.

### Prompt Design

The prompt instructed the AI to:
1. Examine the source field and its description
2. Search the provided list of 521 LIF target fields
3. Either propose a match or indicate "no match"
4. Classify the mapping type (CLEAN_MATCH, SPLIT, MERGE, or NO_MATCH)
5. Indicate if data transformation would be required
6. Provide brief reasoning

The complete prompt is documented in Appendix A.

### Threshold Selection for Tier 1

Embedding methods produce similarity scores (e.g., 0.78). We tested multiple thresholds:
- If score > threshold: propose the match
- If score ≤ threshold: predict "no match"

We tested thresholds from 0.30 to 0.95 in steps of 0.05 and report results at the optimal threshold for each method. The grid starts lower than 0.5 because the best-match scores of several v2 embedding models fall between 0.35 and 0.55.

Models that define separate "query" and "document" instructions (E-03 to E-06) encoded source fields as queries and LIF fields as documents, following each model's documented usage.

### Run Tracking

Every run was logged to a SQLite database with:
- Model identifier and configuration
- Complete input/output for each prediction
- Token counts and costs
- Evaluation metrics against all reference datasets

Detailed predictions were also saved as JSON files for manual inspection.

*Full technical protocol: see Appendix A*

## 2.5 Experiment 2: Transform Expression Generation

### Objective

Experiment 1 identified which fields require data transformation. Experiment 2 tested whether AI can generate the actual transformation code (JSONata expressions) for those mappings.

### Test Data

We used the 56 mappings from Gold-B that were flagged as requiring transforms:
- **PDP:** 12 transforms (e.g., date format conversion, country code lookup)
- **CDTL:** 44 transforms (e.g., credential level mapping, delivery method translation)

### Models Tested

| ID | Model | Tier | Rationale |
|----|-------|------|-----------|
| L-03 | Claude Haiku 5.5 | 2 | Same slot as v1 (Claude, Tier 2) |
| L-05 | Gemini 3.8 Flash | 2 | Same slot as v1 (Gemini, Tier 2) |
| L-06 | Claude Sonnet 5.5 | 3 | Same slot as v1 (Claude, Tier 3) |
| L-08 | GPT-6.2 Sol | 3 | Same slot as v1 (OpenAI, Tier 3) |

The four models occupy the same slots as in v1, so the selection does not reflect v2 Experiment 1 results. Prompt version v1.2 was used for all eight runs.

### Custom Function Library

To prevent models from generating huge lookup tables or inventing non-existent functions, we defined 5 helper functions representing common transformation patterns:

| Function | Purpose | Example |
|----------|---------|---------|
| `$countryToISO(name)` | Country name → ISO code | `'United States'` → `'US'` |
| `$normalizeDate(str)` | Date string → ISO8601 | `'01/15/2024'` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code → text | `'M'` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code → text | `'H'` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery code → text | `'O'` → `'Online'` |

The prompt explicitly instructed models to use only built-in JSONata functions or these custom functions.

### Validation Pipeline

Each generated expression was validated in two stages:

1. **Syntax Validation:** Parse the expression using the JSONata library. Expressions that fail parsing are marked as syntax errors.

2. **Function Validation:** Extract all function calls and verify each is either a built-in JSONata function or one of the 5 approved custom functions. Expressions calling unknown functions are marked as hallucinations.

**Full pass** requires both syntax validity and function validity.

*Full technical protocol: see Appendix I*
