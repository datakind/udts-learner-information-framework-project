# Ed-Schema: AI-Enabled Schema Mapping for LIF

## Project Overview

This project explores AI-assisted schema mapping between the Postsecondary Data Partnership (PDP) schema and the Learner Information Framework (LIF). We're comparing traditional NLP/embedding approaches against LLMs of varying sizes to determine minimum viable model complexity for reliable schema mapping.

**Owner:** Olivier Mills (Baobab Tech)
**Client:** DataKind

## Directory Structure

```
ed-schema/
├── data/            # Source data
│   ├── schemas/     # Raw CSV: PDP, LIF, CDTL schema definitions
│   ├── gold/        # Raw CSV: Human-verified mapping ground truth
│   └── processed/   # Clean JSON outputs from lib/convert_schemas.py
├── lib/             # Shared utilities (not experiment-specific)
├── scraps/          # Working documents - discussions, meeting notes, drafts
├── docs/            # Finalized documentation - locked/approved content
├── experiments/     # Experiment code, outputs, and documentation
│   └── [exp-name]/  # Each experiment gets its own folder with:
│       ├── code/    # Implementation
│       ├── outputs/ # Results, logs, artifacts
│       └── DESIGN.md # Experiment design spec
└── CLAUDE.md        # This file
```

### /scraps
Working area for in-progress documentation:
- Meeting notes and discussion summaries
- Draft proposals and design documents
- Brainstorming and rough ideas
- Anything not yet finalized

### /docs
Locked documentation that has been reviewed and approved:
- Final experiment reports
- Approved specifications
- Reference materials
- Anything considered "source of truth"

### /experiments
Each experiment is self-contained with its own folder:
- **code/**: Scripts, notebooks, and implementation
- **outputs/**: Generated data, results, logs
- **README.md**: Comprehensive documentation including purpose, methodology, results, and conclusions

## Current Sprint

**Sprint 1:** Schema Mapping Experiment (Target: January 21, 2026)

Core questions:
1. Can traditional embedding approaches achieve acceptable accuracy on field pairing?
2. At what model tier do we observe diminishing returns?
3. Can models reliably classify mapping types (clean match, split, merge, no match)?
4. Does transform detection correlate with model capability?

## Model Tiers

| Tier | Approach | Examples |
|------|----------|----------|
| Tier 1 | Embedding/NLP | Fuzzy matching, sentence transformers, static embeddings |
| Tier 2 | Small LLM | Claude Haiku 4.5, Gemini Flash 3, GPT OSS 120b |
| Tier 3 | Large LLM | Claude Sonnet 4.5, Claude Opus 4.5, Gemini Pro 3 |

## Key Metrics

- **Primary:** Precision, Recall, F0.5 (precision-weighted), Hallucination Rate
- **Secondary:** Accuracy, F1, Type Classification Accuracy, Transform Flag Accuracy
- **Cost:** Cost per correct mapping, Accuracy-Cost Ratio

## Conventions

- Temperature: 0.0 for all LLM runs
- All prompts versioned and frozen before execution
- Full input/output logs tracked per run
- Gold dataset: Tara's manual mappings (PDP: 141 fields → 635 LIF targets)
- Silver dataset: AI-generated type classifications (30% human-verified)
- **LLM API Documentation:**
  - Anthropic Claude: https://platform.claude.com/docs/en/api/openai-sdk
  - Google Gemini 3: https://ai.google.dev/gemini-api/docs/gemini-3
  - Groq: https://console.groq.com/docs/openai
  - OpenAI: https://platform.openai.com/docs/api-reference
