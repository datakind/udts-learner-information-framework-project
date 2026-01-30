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
│   ├── reference/   # Reference files for evaluation (gold_eval.json, lif_fields.json)
│   ├── processed/   # Clean JSON outputs from lib/convert_schemas.py
│   └── silver/      # AI-generated mappings (intermediate quality)
├── lib/             # Shared utilities (not experiment-specific)
│   ├── ai.py        # LLM wrapper with Langfuse tracing
│   └── convert_schemas.py  # Schema conversion utilities
├── scripts/         # Standalone utility scripts
│   └── md2docx.py   # Markdown to DOCX with table borders
├── synthetic/       # Synthetic data generation scripts and outputs
├── scraps/          # Working documents - discussions, meeting notes, drafts
├── docs/            # Finalized documentation - locked/approved content
├── experiments/     # Experiment code, outputs, and documentation
│   └── [exp-name]/  # Each experiment gets its own folder with:
│       ├── code/    # Implementation
│       ├── outputs/ # Results, logs, artifacts
│       └── DESIGN.md # Experiment design spec
└── CLAUDE.md        # This file
```

## Development Setup

This project uses **uv** for Python package management.

```bash
# Install dependencies
uv sync

# Add a new dependency
uv add <package>

# Add a dev dependency
uv add --dev <package>

# Run a script
uv run python script.py

# Run tests
uv run pytest
```

### Environment Variables

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Required for LLM experiments:
- `ANTHROPIC_API_KEY` - Claude models
- `GOOGLE_API_KEY` - Gemini models
- `GROQ_API_KEY` - Groq inference (OSS models)

Optional for observability:
- `LANGFUSE_SECRET_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_HOST` - LLM tracing

### Using lib/ai.py

Unified LLM interface with automatic provider detection, prompt caching, and Langfuse tracing:

```python
from lib.ai import generate_text, TraceMetadata, flush_traces

# Basic usage (provider auto-detected from model name)
result = generate_text("What is 2+2?", model="claude-haiku")
print(result.text, result.cost_usd)

# With prompt caching (Anthropic only, system must be >1024 tokens)
result = generate_text(
    prompt="Map this field to LIF schema",
    model="claude-opus",
    system=large_system_prompt,  # >1024 tokens
    cache_system=True,  # Enable caching
)
print(f"Cached tokens: {result.usage.cached_tokens}")

# With tracing for experiments
result = generate_text(
    prompt="Map field X to LIF",
    model="claude-sonnet",
    cache_system=True,
    trace=TraceMetadata(
        name="schema-mapping",
        session_id="run-001",
        tags=["exp1", "silver"],
        metadata={"source": "pdp", "run": 1}
    )
)

# Always flush at end of scripts
flush_traces()
```

**Model shortcuts:** `claude-opus`, `claude-sonnet`, `claude-haiku`, `gemini-pro`, `gemini-flash`, `gpt-oss`, `llama-maverick`, `gpt-5-mini`, `gpt-5.2`

**Reasoning models:** GPT-5 series, GPT-OSS, and Gemini 3 are reasoning models. The `reasoning_effort` parameter (default `"low"`) controls how much internal reasoning they perform. Values: `"low"`, `"medium"`, `"high"`. Note: GPT-5 models don't support temperature (always 1.0 internally).

**Prompt caching:** Use `cache_system=True` to cache the system prompt. First call creates cache, subsequent calls read from cache (10x cheaper). Requires Anthropic models and system prompt >1024 tokens. See [Anthropic caching docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching).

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

## Experiments

### Experiment 1: Schema Mapping (Complete)

Evaluated whether AI can identify correct field mappings (PDP/CDTL to LIF). Key findings:
- AI dramatically outperforms traditional methods (+51% F0.5)
- Small models match large ones at fraction of cost (96% accuracy at 24x less cost)
- Batch mode outperforms field-by-field and costs 20-50x less
- Claude models required for technical schemas (CDTL)

See `experiments/exp1/outputs/final/FINAL_REPORT.md` for complete results.

### Experiment 2: Transform Expression Generation (In Progress)

Tests whether LLMs can generate syntactically correct JSONata expressions for data transformations. Uses Gold-B transforms (12 PDP + 44 CDTL = 56 total).

```bash
# Run exp2 experiments
uv run python -m experiments.exp2.code.run_experiment --model L-06 --schema pdp
uv run python -m experiments.exp2.code.run_experiment --model L-03 --schema cdtl
uv run python -m experiments.exp2.code.run_experiment --list
```

**Exp2 Models:**
| ID | Model | Rationale |
|----|-------|-----------|
| L-03 | Claude Haiku 4.5 | Reliable for CDTL, cost-effective |
| L-06 | Claude Sonnet 4.5 | Strong transform detection |
| L-08 | GPT-5.2 | Best overall accuracy for PDP |

**Exp2 Metrics:** Syntax validity rate, execution success rate, full pass rate

## Model Tiers

| Tier | Approach | Examples |
|------|----------|----------|
| Tier 1 | Embedding/NLP | Fuzzy matching, sentence transformers, static embeddings |
| Tier 2 | Small LLM | Claude Haiku 4.5, Gemini Flash 3, GPT OSS 120b |
| Tier 3 | Large LLM | Claude Sonnet 4.5, Gemini Pro 3, GPT-5.2 |

**Model IDs for `--llm` and `--embedding` flags:**

| ID | Model | Tier |
|----|-------|------|
| E-01 | RapidFuzz (fuzzy matching) | 1 |
| E-02 | potion-retrieval-32M (static) | 1 |
| E-03 | all-MiniLM-L6-v2 | 1 |
| E-04 | bge-large-en-v1.5 | 1 |
| L-01 | GPT OSS 120b | 2 |
| L-02 | Llama 4 Maverick | 2 |
| L-03 | Claude Haiku 4.5 | 2 |
| L-04 | GPT-5-mini | 2 |
| L-05 | Gemini Flash 3 | 2 |
| L-06 | Claude Sonnet 4.5 | 3 |
| L-07 | Gemini Pro 3 | 3 |
| L-08 | GPT-5.2 | 3 |

## Key Metrics

- **Primary:** Precision, Recall, F0.5 (precision-weighted), Hallucination Rate
- **Secondary:** Accuracy, F1, Type Classification Accuracy, Transform Flag Accuracy
- **Cost:** Cost per correct mapping, Accuracy-Cost Ratio

## Experiment Variants

LLM experiments support different mapping strategies:

| Variant | Flag | Description | Run ID Pattern |
|---------|------|-------------|----------------|
| `standard` | (default) | Field-by-field mapping | `L-03_pdp_...` |
| `batch` | `--batch` | All fields in one API call | `L-03_batch_pdp_...` |
| `t2s` | `--target-to-source` | Inverted direction | `L-03_t2s_pdp_...` |

Filter runs by variant:
```bash
uv run python -m experiments.exp1.code.run_experiment --list --variant batch
uv run python -m experiments.exp1.code.run_experiment --compare --variant batch
```

## Experiment Database

Experiment runs are tracked in a SQLite database at `experiments/exp1/outputs/experiment.db`. The database stores:
- **runs**: Run metadata (model, schema, timestamp, status, variant)
- **metrics**: Evaluation metrics with `reference_id` (precision, recall, F0.5, MCC, etc.)
- **tier2_metrics**: Type classification and transform detection metrics
- **costs**: LLM costs (tokens, USD)
- **predictions**: Individual field predictions (raw data, metrics computed at evaluation time)

Predictions are stored separately from metrics, allowing re-evaluation against different reference datasets (gold or silver).

Detailed predictions are also saved as JSON files in `experiments/exp1/outputs/runs/`.

```python
from experiments.exp1.code.tracker import ExperimentTracker

tracker = ExperimentTracker()

# List recent runs
tracker.list_runs(20)

# Get run details
tracker.get_run("L-01_pdp_20260121-123456")

# Delete a run (removes from DB and JSON)
tracker.delete_run("L-01_pdp_20260121-123456")

# Compare runs (filtered by tier, schema, etc.)
tracker.compare_runs(tier=2, source_schema="pdp")

# Get predictions for re-evaluation
tracker.get_predictions_for_evaluation("L-01_pdp_20260121-123456")

# Get metrics by reference dataset
tracker.get_metrics_by_reference("gold")
tracker.get_metrics_by_reference("silver")

# Export summary to CSV
tracker.export_summary_csv()
```

## Useful Commands

```bash
# Convert markdown to DOCX (handles LaTeX math, light grey table borders)
uv run python scripts/md2docx.py docs/Sprint1.md
uv run python scripts/md2docx.py path/to/any.md  # works with any markdown file

# Run experiments by tier (--schema is required for run commands)
uv run python -m experiments.exp1.code.run_experiment --tier 1 --schema cdtl
uv run python -m experiments.exp1.code.run_experiment --tier 2 --schema pdp
uv run python -m experiments.exp1.code.run_experiment --tier 3 --schema pdp

# Run a specific model (field-by-field, default)
uv run python -m experiments.exp1.code.run_experiment --llm L-01 --schema cdtl    # GPT OSS 120b
uv run python -m experiments.exp1.code.run_experiment --embedding E-03 --schema pdp  # MiniLM

# Run batch experiment (all fields in one API call - much cheaper)
uv run python -m experiments.exp1.code.run_experiment --llm L-03 --batch --schema pdp
uv run python -m experiments.exp1.code.run_experiment --llm L-06 --batch --schema cdtl

# Compare experiment results
uv run python -m experiments.exp1.code.run_experiment --compare
uv run python -m experiments.exp1.code.run_experiment --compare --variant batch  # batch runs only

# List recent runs
uv run python -m experiments.exp1.code.run_experiment --list
uv run python -m experiments.exp1.code.run_experiment --list --variant batch  # batch runs only

# Re-evaluate runs against different reference datasets (evaluates both schemas by default)
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference gold --force
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver --schema pdp  # single schema

# Compare gold vs silver evaluation metrics (compares both schemas by default)
uv run python -m experiments.exp1.code.run_experiment --compare-refs

# Generate/regenerate the HTML report (combines all runs + documentation)
uv run python -m experiments.exp1.code.visualize
```

### HTML Report Generation

The interactive HTML report at `experiments/exp1/outputs/report.html` is generated by `experiments/exp1/code/visualize/html.py`. It:

1. Loads all run data from the SQLite database and JSON files
2. Loads markdown documentation from multiple sources:
   - `docs/Sprint1.md` - Sprint plan
   - `experiments/exp1/DESIGN.md` - Experiment design
   - `experiments/exp1/code/README.md` - Code docs
   - `experiments/exp1/code/docs/*.md` - Method-specific docs
   - `experiments/exp1/outputs/*_REPORT.md` - Experiment reports (T2S, Multi-Run, etc.)
3. Embeds everything into a single self-contained HTML file with Plotly.js charts

**To add a new experiment report:**
1. Write markdown file to `experiments/exp1/outputs/` (e.g., `MY_EXPERIMENT_REPORT.md`)
2. Add loading code to `load_documentation()` in `html.py`
3. Add entry to `experimentDocs` array in the JS template
4. Regenerate with `--report`

## Writing Style for Reports and Documentation

All reports, documentation, and written outputs should follow scientific and professional writing standards:

**Tone and Style:**
- Use formal, objective language appropriate for technical and scientific audiences
- Avoid colloquial expressions, exclamations, and informal punctuation
- Do not use em-dashes (—) for informal asides; instead use:
  - Commas for light pauses
  - Semicolons to join related independent clauses
  - Colons to introduce explanations or lists
  - Parentheses for supplementary information
  - Separate sentences when appropriate
- Avoid contractions in formal reports (use "do not" instead of "don't")
- Present findings objectively without editorializing

**Structure:**
- Use clear section headings and logical organization
- Lead with key findings and conclusions
- Support claims with data and specific evidence
- Include methodology details sufficient for reproducibility
- Reference appendices for detailed technical content

**Tables and Figures:**
- Number figures and tables sequentially
- Provide descriptive captions
- Ensure all data visualizations are clearly labeled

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
