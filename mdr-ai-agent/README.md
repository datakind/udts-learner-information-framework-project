# MDR AI Mapping Agent

Standalone prototype of the AI-powered wire editor for the LIF Metadata Registry (MDR). This application automates schema field mapping and JSONata transform generation between source data models (PDP, CDTL) and the Learner Information Framework (LIF).

Built as a proof-of-concept for the [DataKind](https://www.datakind.org/) ed-schema project. The LIF core team can port this directly into their platform; all outputs match the real MDR API contract.

## Context: Where This Fits

The LIF data pipeline has six steps to onboard a new data source:

| Step | Description | Who |
|------|-------------|-----|
| 1 | Org decides to pull data from their SIS, LMS, or other system | Org |
| 2 | Someone defines a SourceSchema in MDR (entities + attributes) | Data engineer |
| **3** | **Someone draws the wires (source field to target field) in the MDR UI** | **This agent** |
| **4** | **Someone writes/tweaks JSONata transform expressions** | **This agent** |
| 5 | Someone creates an adapter and configures information_sources_config.yml | Developer |
| 6 | System runs: Adapter, Translator (uses the mappings), Cache | Automated |

**This agent replaces steps 3 and 4** with an AI-driven workflow: batch field mapping via a single LLM call, followed by per-field JSONata generation for fields requiring transformation.

## How It Works

### Two-Step AI Process

**Step 1: Batch Field Mapping.** All source fields (141 for PDP, 139 for CDTL) are sent to Claude Haiku 4.5 in a single API call alongside all ~210 LIF target fields. The model returns structured JSON with a mapping for every source field: the best-matching LIF target, mapping type (CLEAN_MATCH, SPLIT, or NO_MATCH), whether a transform is needed, confidence score, and reasoning.

This approach was validated in [Experiment 1](../experiments/exp1/outputs/final/FINAL_REPORT.md), which found that batch mapping outperforms field-by-field at 20-50x lower cost, with small models matching large ones at 96% accuracy.

**Step 2: Transform Generation.** For each mapping where the AI flagged `transform: true`, a separate call to Claude Haiku 4.5 generates a JSONata expression. These calls run in parallel. The model is constrained to a known set of built-in JSONata functions plus five custom LIF pipeline functions ($countryToISO, $normalizeDate, $genderToText, $ethnicityToText, $deliveryMethodToText).

This approach was validated in [Experiment 2](../experiments/exp2/outputs/EXPERIMENT_REPORT.md), which achieved a 96.4% full pass rate (syntax valid, no hallucinated functions).

### Human-in-the-Loop Review

After each AI step, the user reviews results in an interactive workspace:

- **Graph view** (React Flow): source fields on the left, LIF targets on the right, edges between matched pairs. Color-coded by status (yellow = AI-generated, green = approved, red = rejected). Dagre auto-layout.
- **Table view**: sortable, filterable list of all mappings with inline approve/reject.
- **Detail panel**: slide-out panel for any mapping showing full source/target info, AI reasoning, transform expression editor, and approve/reject/reset actions with keyboard shortcuts.
- **Find bar**: fuzzy search across source and target field names (Cmd+F). Dims non-matching nodes in graph view, filters rows in table view.

### Mock MDR Integration

This prototype uses **static schema files and mock API responses** rather than a live MDR instance. The output payload matches the real MDR API contract (`TransformationDTO[]`), so the integration path is:

1. Replace static schema files with live MDR API calls (`GET /import_export/export/{model_id}`)
2. Resolve dot-notation paths to EntityIdPath via entity/attribute endpoints
3. POST transformation groups back to MDR with real authentication (`POST /transformation_groups/add_transformation/{group_id}`)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Next.js 16 (App Router) |
| UI | shadcn/ui + Tailwind CSS v4 + Radix primitives |
| Visualization | React Flow v12 (@xyflow/react) + dagre layout |
| State | Zustand |
| AI | Vercel AI SDK v6 + Anthropic Claude Haiku 4.5 |
| Observability | Langfuse (optional, via env vars) |
| Language | TypeScript 5, React 19 |

## Getting Started

### Prerequisites

- Node.js 20+
- pnpm
- Anthropic API key

### Install

```bash
cd mdr-ai-agent
pnpm install
```

### Environment

Create a `.env.local` file:

```bash
# Required
ANTHROPIC_API_KEY=sk-ant-...

# Optional — Langfuse tracing
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

### Run

```bash
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000).

### Regenerate Source Data (optional)

The source schema JSON files (`data/pdp_source.json`, `data/cdtl_source.json`) are already committed. To regenerate from the parent project's CSV files:

```bash
npx tsx scripts/convert-source-schemas.ts
```

## Project Structure

```
mdr-ai-agent/
├── app/
│   ├── page.tsx                    # Landing page (schema selector)
│   ├── layout.tsx                  # Root layout
│   ├── mapping/page.tsx            # Main mapping workspace
│   └── api/
│       ├── schemas/route.ts        # GET: load schema metadata + fields
│       ├── mapping/route.ts        # POST: Step 1 — batch AI field mapping
│       ├── transform/route.ts      # POST: Step 2 — JSONata generation
│       └── export/route.ts         # POST: mock MDR export
├── components/
│   ├── flow/
│   │   ├── MappingCanvas.tsx       # React Flow canvas with dagre layout
│   │   ├── SourceFieldNode.tsx     # Custom node: source field
│   │   ├── TargetFieldNode.tsx     # Custom node: LIF target field
│   │   ├── MappingEdge.tsx         # Custom edge with transform badge
│   │   └── FieldDetailPanel.tsx    # Slide-out detail + keyboard shortcuts
│   ├── SchemaSelector.tsx          # PDP/CDTL card selector
│   ├── MappingTable.tsx            # Sortable table view
│   ├── TransformEditor.tsx         # JSONata expression editor
│   ├── ExportPanel.tsx             # Export stats + JSON preview
│   └── FindBar.tsx                 # Fuzzy search (Cmd+F)
├── lib/
│   ├── ai/
│   │   ├── mapping.ts              # Batch field mapping (AI SDK + Anthropic)
│   │   ├── transform.ts            # JSONata generation (parallel)
│   │   └── langfuse.ts             # Langfuse tracing singleton
│   ├── schemas/
│   │   └── loader.ts               # Load OpenAPI target + source JSON schemas
│   ├── mock/
│   │   └── mdr-api.ts              # Mock MDR API (TransformationDTO export)
│   ├── store.ts                    # Zustand state management
│   └── types.ts                    # TypeScript interfaces + Zod schemas
├── scripts/
│   └── convert-source-schemas.ts   # CSV → mock MDR JSON with fake IDs
├── data/
│   ├── openapi_constrained_with_interactions.json  # Real BaseLIF target schema
│   ├── pdp_source.json             # PDP fields (141) with fake MDR IDs
│   └── cdtl_source.json            # CDTL fields (139) with fake MDR IDs
└── package.json
```

## Keyboard Shortcuts

When the detail panel is open:

| Shortcut | Action |
|----------|--------|
| `A` | Approve mapping |
| `R` | Reject mapping |
| `U` | Reset to AI Generated (undo approve/reject) |
| `Esc` | Close detail panel |
| `Cmd+F` / `Ctrl+F` | Focus find bar |

## Reference Documents

These documents were used to design and build this agent:

| Document | Description |
|----------|-------------|
| [ai-mapping-agent-spec.md](ai-mapping-agent-spec.md) | Technical specification: three-phase flow, flattening algorithm, output format |
| [ai-mapping-agent-api-contract.md](ai-mapping-agent-api-contract.md) | Full MDR API reference: authentication, endpoints, DTOs, EntityIdPath format |
| [mdr-ai-agent-context.md](mdr-ai-agent-context.md) | Integration context: how the agent talks to MDR, the two-phase extract/inject flow |
| [lif-core-codebase-summary.md](lif-core-codebase-summary.md) | LIF core system architecture: adapters, translator, schema parser, MDR frontend |
| [PLAN.md](PLAN.md) | Implementation plan used to build this prototype |

## Experiment Results

The AI approach used here was validated in two controlled experiments:

- **[Experiment 1: Schema Mapping](../experiments/exp1/outputs/final/FINAL_REPORT.md)** — AI outperforms traditional NLP/embedding methods by +51% F0.5. Batch mode is 20-50x cheaper than field-by-field. Claude Haiku 4.5 achieves 96% accuracy at $0.05 per schema.
- **[Experiment 2: Transform Generation](../experiments/exp2/outputs/EXPERIMENT_REPORT.md)** — All models achieved >90% full pass rate. Claude Haiku 4.5 offers the best balance of speed (5.2s avg), cost ($0.13), and accuracy (96.4%).
