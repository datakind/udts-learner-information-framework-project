# MDR AI Agent — Implementation Plan

## Context

The ed-schema project has completed two experiments proving that AI can reliably (1) map source schema fields to LIF target fields using batch LLM calls, and (2) generate syntactically valid JSONata transform expressions. This plan builds a standalone Next.js application that operationalizes those findings into an interactive, visual schema mapping tool with React Flow.

The agent replaces the manual "wire editor" in the LIF MDR frontend. It automates the two-step AI process (field mapping, then transform generation), presents results in a visual graph, allows human review and editing, and produces output aligned with the MDR API contract for eventual injection into the LIF core system. All MDR API interactions are mocked for now.

---

## Architecture Overview

```
mdr-ai-agent/
├── app/                          # Next.js App Router
│   ├── layout.tsx                # Root layout
│   ├── page.tsx                  # Landing / schema selector
│   ├── api/
│   │   ├── mapping/route.ts      # POST: Step 1 — batch field mapping
│   │   ├── transform/route.ts    # POST: Step 2 — transform generation
│   │   └── export/route.ts       # POST: Mock export to MDR format
│   └── mapping/
│       └── page.tsx              # Main mapping workspace (React Flow)
├── components/
│   ├── flow/                     # React Flow components
│   │   ├── MappingCanvas.tsx     # Main React Flow canvas
│   │   ├── SourceFieldNode.tsx   # Custom node: source field
│   │   ├── TargetFieldNode.tsx   # Custom node: target field
│   │   ├── MappingEdge.tsx       # Custom edge with transform badge
│   │   └── FieldDetailPanel.tsx  # Slide-out panel for editing
│   ├── SchemaSelector.tsx        # Pick source/target schemas
│   ├── MappingTable.tsx          # Tabular fallback view
│   ├── TransformEditor.tsx       # JSONata expression editor
│   └── ExportPanel.tsx           # Review & export dialog
├── scripts/
│   └── convert-source-schemas.ts # One-time: CSV → mock MDR JSON with fake IDs
├── lib/
│   ├── ai/
│   │   ├── mapping.ts            # Step 1: batch field mapping via AI SDK
│   │   └── transform.ts          # Step 2: transform generation via AI SDK
│   ├── schemas/
│   │   └── loader.ts             # Load & flatten source/target schemas from JSON
│   ├── mock/
│   │   └── mdr-api.ts            # Mock MDR API client (export/inject)
│   └── types.ts                  # Shared TypeScript types + Zod schemas
├── data/
│   ├── openapi_constrained_with_interactions.json  # Real BaseLIF target schema (copied)
│   ├── pdp_source.json                             # Generated: PDP fields with fake MDR IDs
│   └── cdtl_source.json                            # Generated: CDTL fields with fake MDR IDs
├── public/
├── package.json
├── next.config.ts
├── tailwind.config.ts
└── tsconfig.json
```

---

## Step-by-Step Implementation Plan

### Step 1: Project Scaffolding

**Scaffold Next.js + shadcn/ui project inside `mdr-ai-agent/`:**
```bash
pnpm dlx shadcn@latest create --preset "https://ui.shadcn.com/init?base=radix&style=nova&baseColor=neutral&theme=neutral&iconLibrary=lucide&font=inter&menuAccent=subtle&menuColor=default&radius=small&template=next&rtl=false" --template next
```

Then install additional dependencies:
- `pnpm add ai @ai-sdk/anthropic` — Vercel AI SDK + Anthropic provider
- `pnpm add @xyflow/react` — React Flow v12
- `pnpm add zustand` — Lightweight state management for mapping state
- (`zod` already included with shadcn)
- Copy `openapi_constrained_with_interactions.json` into `mdr-ai-agent/data/`

---

### Step 2: Type Definitions & Zod Schemas

**File: `lib/types.ts`**

Define shared types that mirror the experiment data structures and MDR API contract:

```typescript
// Source field (PDP/CDTL)
interface SourceField {
  field: string;          // e.g. "student_id"
  fullPath: string;       // e.g. "student_id" (flat) or "Credential.name" (hierarchical)
  description: string;
  schema: string;         // "pdp" | "cdtl"
}

// Target field (LIF)
interface TargetField {
  field: string;          // e.g. "firstName"
  fullPath: string;       // e.g. "Person.Name.firstName"
  description: string;
  dataType: string;
  id: number;             // MDR attribute ID (from OpenAPI file)
}

// AI mapping result (Step 1 output)
// Zod schema for structured AI SDK output
const MappingResultSchema = z.object({
  mappings: z.array(z.object({
    source: z.string(),
    target: z.string(),      // LIF path or "NO_MATCH"
    type: z.enum(["CLEAN_MATCH", "SPLIT", "MERGE", "NO_MATCH"]),
    transform: z.boolean(),
    confidence: z.number().min(1).max(5),
    reasoning: z.string(),
  }))
});

// AI transform result (Step 2 output)
const TransformResultSchema = z.object({
  jsonata_expression: z.string(),
  explanation: z.string(),
  assumptions: z.array(z.string()),
  confidence: z.number().min(1).max(5),
});

// Full mapping (combines Step 1 + Step 2 + human edits)
interface FieldMapping {
  id: string;
  source: SourceField;
  target: TargetField | null;
  mappingType: "CLEAN_MATCH" | "SPLIT" | "MERGE" | "NO_MATCH";
  requiresTransform: boolean;
  expression: string;         // JSONata expression
  confidence: number;
  reasoning: string;
  status: "ai-generated" | "human-edited" | "human-approved" | "rejected";
}

// MDR export format (for mock inject)
interface TransformationDTO { ... }  // Mirrors API contract
```

---

### Step 3: Source Schema Conversion Script

**File: `scripts/convert-source-schemas.ts`** (Node.js script, run once)

Takes the flat CSVs from the parent project and generates mock MDR-compatible JSON files with fake entity/attribute IDs, stored in `mdr-ai-agent/data/`.

**Input:**
- `../data/schemas/pdp_schema_20260108.csv` (141 fields, flat: field, description)
- `../data/schemas/cdtl_schema_20260108.csv` (139 fields, hierarchical: schema, full_path, description)

**Output:**
- `data/pdp_source.json` — PDP fields with fake MDR IDs
- `data/cdtl_source.json` — CDTL fields with fake MDR IDs

**What it generates:**
```json
{
  "dataModelId": 26,
  "dataModelName": "PDP - Postsecondary Data Partnership",
  "dataModelType": "SourceSchema",
  "fields": [
    {
      "field": "student_id",
      "fullPath": "student_id",
      "description": "Unique identifier for students",
      "dataType": "string",
      "entityId": 1001,          // fake, auto-incremented
      "attributeId": 2001,       // fake, auto-incremented
      "entityIdPath": "26,1001,-2001"  // constructed from above
    },
    ...
  ]
}
```

**Logic:**
- For PDP (flat): All fields belong to a single entity (e.g. entityId=1001). Each field gets a unique attributeId starting from 2001.
- For CDTL (hierarchical): Group by top-level schema (e.g. `Credential`, `Course`, `Competency`). Each schema group gets a unique entityId. Attributes get unique IDs within their entity.
- EntityIdPath format: `"{dataModelId},{entityId},-{attributeId}"` (matching MDR contract)

This script is run once to prepare the data. The output JSON files live alongside the LIF target data.

---

### Step 4: Schema Loader & Mock Data

**File: `lib/schemas/loader.ts`** — Loads all schemas:
- **Target:** Parses the real BaseLIF OpenAPI JSON (`data/openapi_constrained_with_interactions.json`) into flat `TargetField[]`
  - Walk `components.schemas` recursively
  - At each node with an `Id` field, extract `UniqueName` (dot-path), `Description`, `DataType`, `Id`
  - Return flat array of ~210 target fields
- **Source:** Loads pre-converted JSON files (`data/pdp_source.json`, `data/cdtl_source.json`) into `SourceField[]`

**File: `lib/mock/mdr-api.ts`** — Mock MDR API endpoints:
- `mockExportDataModel(modelId)` → returns `DataModelExportDTO` shape (reads from JSON files)
- `mockCreateTransformationGroup(...)` → returns mock group with ID
- `mockBulkAddTransformations(groupId, transforms)` → returns mock response
- `mockResolveEntityIdPath(dotPath, dataModelId)` → looks up IDs from loaded source/target data

---

### Step 5: AI Mapping Service (Step 1 — Batch Field Mapping)

**File: `lib/ai/mapping.ts`**

Uses Vercel AI SDK `generateText` with `Output.object()` and the Anthropic provider.

```typescript
import { generateText, Output } from "ai";
import { anthropic } from "@ai-sdk/anthropic";

export async function generateFieldMappings(
  sourceFields: SourceField[],
  targetFields: TargetField[],
): Promise<MappingResult> {
  const { output } = await generateText({
    model: anthropic("claude-haiku-4-5"),   // Best cost/accuracy for mapping
    system: BATCH_MAPPING_SYSTEM_PROMPT,     // From exp1 prompts
    prompt: buildBatchMappingPrompt(sourceFields, targetFields),
    temperature: 0,
    output: Output.object({ schema: MappingResultSchema }),
  });
  return output;
}
```

**Prompt design:** Adapted from experiment 1 batch prompts (frozen, proven prompts). The system prompt instructs the model to map ALL source fields to LIF targets in a single call, returning structured JSON with mapping type, confidence, and reasoning.

**Model choice:** Claude Haiku 4.5 (`claude-haiku-4-5`) — best balance of accuracy (96.4%), cost ($0.05), and reliability on both PDP and CDTL schemas.

---

### Step 6: AI Transform Service (Step 2 — JSONata Generation)

**File: `lib/ai/transform.ts`**

For each mapping where `transform: true`, generates a JSONata expression:

```typescript
export async function generateTransformExpression(
  mapping: FieldMapping,
): Promise<TransformResult> {
  const { output } = await generateText({
    model: anthropic("claude-haiku-4-5"),   // Best balance for interactive use
    system: TRANSFORM_SYSTEM_PROMPT,         // From exp2 prompts (includes allowed functions)
    prompt: buildTransformPrompt(mapping),
    temperature: 0,
    output: Output.object({ schema: TransformResultSchema }),
  });
  return output;
}
```

**Prompt design:** Adapted from experiment 2 prompts. Includes the constrained function list ($countryToISO, $normalizeDate, $genderToText, etc.) to prevent hallucinated functions.

**Model choice:** Claude Haiku 4.5 — 96.4% full pass rate, 5.2s average response time (suitable for interactive use).

---

### Step 7: API Routes

**File: `app/api/mapping/route.ts`** — POST handler (Step 1 only):
1. Receives `{ sourceSchema: "pdp" | "cdtl" }`
2. Loads ALL source fields (141 PDP or 139 CDTL) and LIF target fields (~210)
3. Calls `generateFieldMappings()` — single batch API call
4. Returns `FieldMapping[]` array (no transforms yet)

**File: `app/api/transform/route.ts`** — POST handler (Step 2, triggered separately):
- **Bulk mode:** Receives `FieldMapping[]` where `requiresTransform: true`
- Calls `generateTransformExpression()` for each (parallel with Promise.all)
- Returns updated mappings with JSONata expressions
- **Single mode:** Receives a single `FieldMapping` for regeneration

**File: `app/api/export/route.ts`** — POST handler:
- Receives final `FieldMapping[]`
- Converts to MDR `TransformationDTO[]` format using mock EntityIdPath resolution
- Returns the payload shaped for `POST /transformation_groups/add_transformation/{group_id}`

---

### Step 8: Zustand State Store

**File: `lib/store.ts`**

```typescript
interface MappingStore {
  // Data
  sourceSchema: "pdp" | "cdtl" | null;
  sourceFields: SourceField[];
  targetFields: TargetField[];
  mappings: FieldMapping[];

  // UI state
  selectedMapping: string | null;     // mapping ID
  view: "flow" | "table";
  step: "select" | "mapping" | "review-mappings" | "transforms" | "review-transforms" | "export";
  isProcessing: boolean;
  progress: { current: number; total: number; phase: string };

  // Actions
  setSourceSchema: (schema: "pdp" | "cdtl") => void;
  runAIMapping: () => Promise<void>;          // Step 1: batch field mapping
  runAITransforms: () => Promise<void>;       // Step 2: generate transforms (user-triggered)
  updateMapping: (id: string, updates: Partial<FieldMapping>) => void;
  approveMapping: (id: string) => void;
  rejectMapping: (id: string) => void;
  regenerateTransform: (id: string) => Promise<void>;
  exportToMDR: () => Promise<TransformationDTO[]>;
}
```

---

### Step 9: React Flow Mapping Canvas

**File: `components/flow/MappingCanvas.tsx`** — Main canvas component:
- Source fields as a column of custom nodes on the left
- Target fields as a column of custom nodes on the right
- Edges connecting matched pairs, colored by confidence/status
- Auto-layout using dagre (hierarchical left-to-right)
- Unmatched source fields (NO_MATCH) shown greyed out at bottom-left
- Unmatched target fields shown greyed out at bottom-right

**File: `components/flow/SourceFieldNode.tsx`** — Custom node:
- Shows field name, description truncated
- Color-coded border by status (green=approved, yellow=AI-generated, red=rejected)
- Click to select and open detail panel

**File: `components/flow/TargetFieldNode.tsx`** — Custom node:
- Shows LIF path, description, data type
- Grouped visually by top-level entity (Person, Course, Credential, etc.)

**File: `components/flow/MappingEdge.tsx`** — Custom edge:
- Solid line for CLEAN_MATCH, dashed for SPLIT/MERGE
- Badge showing transform icon when `requiresTransform: true`
- Color intensity based on confidence (1-5)
- Click edge to open transform editor

**File: `components/flow/FieldDetailPanel.tsx`** — Slide-out panel:
- Shows full field details (source + target)
- Mapping type selector (CLEAN_MATCH / SPLIT / MERGE / NO_MATCH)
- Target field dropdown (to change the mapping manually)
- Transform expression editor (when applicable)
- Approve / Reject / Regenerate buttons
- AI reasoning display

---

### Step 10: Transform Editor Component

**File: `components/TransformEditor.tsx`**
- Code editor textarea for JSONata expressions
- "Regenerate" button to call AI again
- Shows AI explanation and assumptions
- Manual edit mode — user can type their own expression
- Status indicator: AI-generated vs human-edited

---

### Step 11: Schema Selector & Landing Page

**File: `app/page.tsx`** — Landing page:
- Title: "MDR AI Mapping Agent"
- Schema selector: Choose PDP or CDTL as source (both supported)
- Target is always BaseLIF (loaded from OpenAPI file)
- Shows field count for selected schema (PDP: 141, CDTL: 139) and target (LIF: ~210)
- "Start Mapping" button → navigates to `/mapping`

**File: `components/SchemaSelector.tsx`**:
- Card selection for source schema (PDP vs CDTL)
- Shows field count and schema description
- Preview of sample fields

---

### Step 12: Main Mapping Workspace Page

**File: `app/mapping/page.tsx`** — The main workspace:

**Layout:**
```
┌─────────────────────────────────────────────────────┐
│  Header: Schema info | Progress | View toggle       │
├─────────────────────────────────────────────────────┤
│                                                     │
│  React Flow Canvas (or Table view)                  │
│                                                     │
│  [Source Fields]  ──edges──>  [Target Fields]       │
│                                                     │
├─────────────────────────────────────────────────────┤
│  Footer: Stats | Export button                      │
└─────────────────────────────────────────────────────┘
```

**Workflow (two explicit steps):**
1. Page loads → shows "Run AI Mapping" button
2. **Step 1 — Mapping:** User clicks → single batch API call to `/api/mapping` → progress indicator
3. Results populate the canvas with nodes and edges (transforms not yet generated)
4. User reviews mappings: click nodes/edges to inspect, approve/reject, change target
5. **Step 2 — Transforms:** User clicks "Generate Transforms" → API call to `/api/transform` for all `requiresTransform: true` mappings → JSONata expressions appear on edges
6. User reviews transforms: click edges to inspect/edit expressions, regenerate individual ones
7. When satisfied → "Export to MDR" button → shows mock payload

---

### Step 13: Table View & Export

**File: `components/MappingTable.tsx`** — Tabular view:
- Sortable/filterable table of all mappings
- Columns: Source, Target, Type, Transform, Confidence, Status, Actions
- Inline editing for target field and expression
- Bulk approve/reject

**File: `components/ExportPanel.tsx`** — Export dialog:
- Shows the complete `TransformationDTO[]` payload
- Formatted JSON preview
- Stats: X mappings, Y transforms, Z approved
- "Export" button (mock — shows success message)
- Download as JSON option

---

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| LLM Provider | Anthropic Claude Haiku 4.5 | Best cost/accuracy balance per experiments; reliable on both PDP and CDTL |
| AI SDK | Vercel AI SDK (`ai` + `@ai-sdk/anthropic`) | Structured output via `Output.object()`, built-in streaming, Next.js native |
| Mapping approach | Single batch call (all fields) | 20-50x cheaper, better accuracy per exp1 findings. 1 API call for 141 fields |
| Transform approach | Per-field calls (parallel) | Each transform is independent; allows individual regeneration. Triggered as explicit Step 2 after user reviews mappings |
| Source schemas | Both PDP (141) + CDTL (139) | User selects which to map. Source JSON files with fake MDR IDs prepared by user via conversion script |
| State management | Zustand | Lightweight, no boilerplate, works with React 19 |
| Visualization | React Flow (@xyflow/react) | Interactive graph with custom nodes/edges, good for mapping visualization |
| UI Components | shadcn/ui (Nova style, Radix primitives) | Pre-built accessible components (buttons, dialogs, tables, dropdowns), Tailwind CSS |
| Package manager | pnpm | Consistent with shadcn scaffolding |
| Mock strategy | Mock MDR API client | Aligned with real API contract shapes; easy swap to real HTTP calls later |

---

## Critical Files to Reference During Implementation

| Purpose | File |
|---------|------|
| API contract & mock data shapes | `mdr-ai-agent/ai-mapping-agent-api-contract.md` |
| Agent spec (3-phase flow) | `mdr-ai-agent/ai-mapping-agent-spec.md` |
| Integration context | `mdr-ai-agent/mdr-ai-agent-context.md` |
| Real BaseLIF schema | `mdr-ai-agent/openapi_constrained_with_interactions.json` |
| Batch mapping prompts | `experiments/exp1/code/config.py` (BATCH_SYSTEM_PROMPT, BATCH_USER_PROMPT) |
| Transform generation prompts | `experiments/exp2/prompts/system_v1.2.md`, `experiments/exp2/prompts/user_v1.2.md` |
| Experiment findings | `experiments/report/` (all .md files) |
| PDP source schema | `data/schemas/pdp_schema_20260108.csv` |
| LIF target schema | `data/processed/lif_schema.json` |

---

## Verification Plan

1. **Scaffolding:** `cd mdr-ai-agent && pnpm dev` → app loads at localhost:3000
2. **Source conversion:** `npx tsx scripts/convert-source-schemas.ts` → generates `data/pdp_source.json` (141 fields) and `data/cdtl_source.json` (139 fields) with fake MDR IDs
3. **Schema loading:** Landing page shows PDP (141) / CDTL (139) fields and LIF (~210 fields) counts
4. **AI mapping (Step 1):** Click "Run AI Mapping" → single batch API call → returns structured mappings
5. **React Flow:** Canvas renders source nodes left, target nodes right, edges between matched pairs
6. **Human review of mappings:** Click nodes/edges → detail panel opens → can edit target, approve/reject
7. **AI transforms (Step 2):** Click "Generate Transforms" → API calls for fields needing transforms → JSONata expressions appear
8. **Human review of transforms:** Click edges with transforms → edit expressions, regenerate individual ones
9. **Export:** Click "Export" → shows mock `TransformationDTO[]` JSON matching MDR contract
10. **Table view:** Toggle to table → sortable/filterable list of all mappings
