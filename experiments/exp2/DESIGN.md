# Experiment 2: Transform Expression Generation

## Objective

Test whether LLMs can generate syntactically correct and semantically accurate JSONata expressions for data transformations. Building on Experiment 1's findings about mapping identification, this experiment evaluates the next step in the pipeline: generating executable transformation logic.

## Background

Experiment 1 demonstrated that AI can reliably identify field mappings (71% precision, 83% recall). However, identification is only half the problem. The LIF pipeline requires **executable JSONata expressions** that perform actual data transformations.

Currently, these expressions are hand-written by schema integrators. If AI can generate working expressions (or close approximations), it could further reduce manual effort.

## Research Questions

| ID | Question | What We're Really Asking |
|----|----------|--------------------------|
| **H1** | Can LLMs produce syntactically valid JSONata? | Will the output parse without errors? |
| **H2** | Can LLMs use only allowed functions? | Do they hallucinate non-existent functions? |
| **H3** | Can valid expressions produce correct output? | Even if syntax is valid, does the logic work? |
| **H4** | Do explanations/assumptions aid human review? | Is partial success still valuable? |

## Custom Functions Approach

To prevent LLMs from generating huge lookup tables or inventing non-existent functions, we:

1. **Define a set of custom helper functions** in JavaScript that would exist in a production LIF pipeline
2. **Constrain the prompt** to only use built-in JSONata functions OR these custom functions
3. **Validate for function hallucination** by checking all `$functionName()` calls against an allowed list

This approach:
- Produces simpler, more maintainable expressions
- Allows detection of hallucinated functions
- Mirrors how a production pipeline would actually work

### Custom Functions Available

| Function | Description | Example |
|----------|-------------|---------|
| `$countryToISO(name)` | Country name to ISO 3166-1 alpha-2 | `$countryToISO('United States')` → `'US'` |
| `$normalizeDate(str)` | Normalize date to ISO8601 | `$normalizeDate('01/15/2024')` → `'2024-01-15'` |
| `$genderToText(code)` | Gender code to text | `$genderToText('M')` → `'Male'` |
| `$ethnicityToText(code)` | Ethnicity code to text | `$ethnicityToText('H')` → `'Hispanic or Latino'` |
| `$deliveryMethodToText(code)` | Delivery method code to text | `$deliveryMethodToText('O')` → `'Online'` |

See `functions/custom_functions.js` for implementation and `functions/manifest.json` for the prompt-injectable list.

## Data Source: Gold-B Transforms

From Experiment 1's Gold-B reference dataset:

| Schema | Fields Requiring Transform | Categories |
|--------|---------------------------|------------|
| PDP | 12 | Date conversion, country codes, enum mappings, race parsing |
| CDTL | 44 | Enum mappings, object parsing, narrative extraction |

**Total: 56 transform mappings** to test.

**Reference files:**
- `data/reference/pdp_goldb_eval.json`
- `data/reference/cdtl_goldb_eval.json`

## Model Selection

Based on Experiment 1 findings:

| ID | Model | Tier | Rationale |
|----|-------|------|-----------|
| L-03 | Claude Haiku 4.5 | 2 | Reliable for CDTL, cost-effective |
| L-05 | Gemini Flash 3 | 2 | Fast, low-cost alternative |
| L-06 | Claude Sonnet 4.5 | 3 | Strong transform detection (99% accuracy) |
| L-08 | GPT-5.2 | 3 | Best overall accuracy for PDP |

**Configuration:**
- Temperature: 0.0
- Max tokens: 2000
- Reasoning effort: "low" (for GPT-5.2)

## Prompt Structure

Prompts are stored as markdown files in `prompts/` with placeholders for dynamic content.

**Files:**
- `prompts/system_v1.1.md` - System prompt with `{custom_functions}` placeholder
- `prompts/user_v1.1.md` - User prompt template with field placeholders

**Key constraints in prompt:**
1. ONLY use built-in JSONata functions OR custom LIF functions
2. Do NOT invent or assume other custom functions exist
3. Handle null/missing values gracefully
4. Keep expressions simple and readable

## Validation Pipeline

```
┌─────────────────────────────────────────────┐
│ 1. Syntax check (jsonata-python parse)      │
├─────────────────────────────────────────────┤
│ 2. Function whitelist check                 │
│    - Extract all $functionName() calls      │
│    - Verify against ALLOWED_FUNCTIONS       │
│    - Flag hallucinated functions            │
├─────────────────────────────────────────────┤
│ 3. Execution test (future)                  │
│    - Run against sample data                │
├─────────────────────────────────────────────┤
│ 4. Output validation (future)               │
│    - Compare to expected format             │
└─────────────────────────────────────────────┘
```

## Evaluation Metrics

| Metric | Definition |
|--------|------------|
| Syntax validity rate | % of expressions that parse without error |
| Functions validity rate | % with no hallucinated functions (out of syntax-valid) |
| Full pass rate | Syntax valid AND functions valid |
| Execution success rate | % that run without runtime error (future) |
| Output correctness rate | % that produce expected output (future) |
| Avg time (seconds) | Average generation time per transform |
| Total time (seconds) | Total generation time for all transforms |

## Success Criteria

| Outcome | Threshold |
|---------|-----------|
| Minimum viability | >60% syntax validity |
| Promising signal | >80% full pass rate (syntax + functions) |
| Strong result | >90% full pass rate |

## Final Results (Experiment Complete)

All four models exceeded all success thresholds. Full pass rates ranged from 91.1% to 98.2%.

| Model | Full Pass Rate | Cost | Avg Time | Recommendation |
|-------|----------------|------|----------|----------------|
| Gemini Flash 3 | **98.2%** | $0.039 | 12.9s | Best for batch processing |
| Claude Haiku 4.5 | 96.4% | $0.128 | 5.2s | Best for interactive use |
| Claude Sonnet 4.5 | 94.6% | $0.322 | 7.1s | Not recommended (higher cost, lower accuracy) |
| GPT-5.2 | 91.1% | $0.282 | 5.8s | Not recommended (only model with hallucinations) |

**Key findings:**
- Tier 2 models outperformed Tier 3 models on this task
- Custom function constraints eliminated nearly all hallucinations (only GPT-5.2 had 1 instance)
- Most failures were due to special characters in field names (fixable with prompt updates)

See `outputs/EXPERIMENT_REPORT.md` for complete analysis.

## File Structure

```
experiments/exp2/
├── DESIGN.md                    # This file
├── README.md                    # Implementation guide
├── functions/
│   ├── custom_functions.js     # JavaScript implementations
│   └── manifest.json           # Function descriptions for prompts
├── prompts/
│   ├── system_v1.1.md          # System prompt template
│   └── user_v1.1.md            # User prompt template
├── code/
│   ├── __init__.py
│   ├── config.py               # Paths, models, prompt loading, allowed functions
│   ├── data_loader.py          # Load Gold-B transforms
│   ├── generator.py            # LLM JSONata generation (with timing)
│   ├── validator.py            # Syntax + function hallucination check
│   ├── evaluator.py            # Compute metrics (including timing)
│   ├── tracker.py              # SQLite experiment tracking
│   └── run_experiment.py       # CLI entry point
└── outputs/
    ├── experiment.db           # SQLite database
    └── runs/                   # JSON files per run
```

## CLI Usage

```bash
# Run experiment on specific model and schema
uv run python -m experiments.exp2.code.run_experiment --model L-03 --schema pdp

# Test on limited transforms
uv run python -m experiments.exp2.code.run_experiment --model L-03 --schema pdp --limit 1

# Run on all schemas (creates separate runs for PDP and CDTL)
uv run python -m experiments.exp2.code.run_experiment --model L-06 --schema all

# List runs
uv run python -m experiments.exp2.code.run_experiment --list

# Show run details
uv run python -m experiments.exp2.code.run_experiment --run-id <run_id>

# Delete a run
uv run python -m experiments.exp2.code.run_experiment --delete <run_id>
```

## Connection to LIF Architecture

This experiment directly addresses "Opportunity 2" from the LIF architecture review: auto-generated mapping suggestions in the MDR. The outputs inform:

1. **Feasibility assessment:** Can AI-generated JSONata be trusted after human review?
2. **Custom function library:** What helper functions should the LIF pipeline provide?
3. **Hallucination detection:** How reliably do LLMs stay within allowed functions?
4. **Human-in-the-loop workflow:** What review/editing interface would integrators need?

## Open Questions

- What JSONata functions does the LIF Translator specifically support/prohibit?
- Can we obtain sample JSONata expressions from existing MDR integrations as few-shot examples?
- Should we expand the custom function library based on common transform patterns?
