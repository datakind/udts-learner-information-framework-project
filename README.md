# LIF Schema AI-Powered Schema Mapping

Exploring AI-assisted schema mapping between education data standards (PDP, CDTL) and the Learner Information Framework (LIF). Comparing traditional NLP/embedding approaches against LLMs to determine minimum viable model complexity for reliable schema mapping.

**Owner:** Olivier Mills (Baobab Tech)
**Client:** DataKind

## Project Structure

```
ed-schema/
├── experiments/          # Main work area
│   └── exp1/             # Schema Mapping Baseline
│       ├── DESIGN.md     # Experiment design & methodology
│       ├── code/         # Implementation scripts
│       └── outputs/      # Results and artifacts
├── data/
│   ├── schemas/          # Raw PDP, LIF, CDTL schema CSVs
│   ├── gold/             # Human-verified mapping ground truth
│   ├── reference/        # Evaluation JSONs (gold_eval, lif_fields)
│   └── silver/           # AI-generated intermediate mappings
├── docs/                 # Finalized reports
│   └── Sprint1.md        # Sprint 1 overview & findings
├── lib/                  # Shared utilities
│   └── ai.py             # LLM wrapper with tracing
└── scraps/               # Working notes & drafts
```

## Key Documents

- **[Sprint 1 Design](docs/Sprint1.md)** - High-level experiment design
- **[Experiment 1 Design](experiments/exp1/DESIGN.md)** - Schema mapping baseline methodology
- **[Tier 1 Results Report](experiments/exp1/outputs/report.html)** - Visual report with graphs and charts
- **[Tier 1 Interpretation](experiments/exp1/outputs/TIER1_INTERPRETATION.md)** - Analysis and findings

## Setup

```bash
uv sync                    # Install dependencies
cp .env.example .env       # Configure API keys
```

## Running Experiments

```bash
# Run Tier 1 (embedding) experiments
uv run python -m experiments.exp1.code.run_experiment --tier 1 --all-schemas

# Compare results across tiers
uv run python -m experiments.exp1.code.run_experiment --compare

# List recent runs
uv run python -m experiments.exp1.code.run_experiment --list
```
