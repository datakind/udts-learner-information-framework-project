import { generateText, Output } from "ai";
import { anthropic } from "@ai-sdk/anthropic";
import { MappingResultSchema, type MappingResult } from "@/lib/types";
import type { SourceField, TargetField } from "@/lib/types";
import {
  formatTargetFieldsForPrompt,
  formatSourceFieldsForPrompt,
} from "@/lib/schemas/loader";
import { getLangfuse } from "./langfuse";

// ---------------------------------------------------------------------------
// System prompt — adapted from exp1 batch mapping prompts (frozen, proven)
// ---------------------------------------------------------------------------

const BATCH_MAPPING_SYSTEM_PROMPT = `You are a data schema mapping expert. Map source fields to target schema fields with precision.`;

// ---------------------------------------------------------------------------
// Build the batch mapping user prompt
// ---------------------------------------------------------------------------

function buildBatchMappingPrompt(
  sourceFields: SourceField[],
  targetFields: TargetField[],
  schemaName: string
): string {
  const targetList = formatTargetFieldsForPrompt(targetFields);
  const sourceList = formatSourceFieldsForPrompt(sourceFields);
  const fieldCount = sourceFields.length;

  return `Map ALL source fields to the target schema in a single response.

SOURCE SCHEMA: ${schemaName}
TARGET SCHEMA: Learner Information Framework (LIF)

TARGET SCHEMA FIELDS:
${targetList}

SOURCE FIELDS TO MAP (${fieldCount} fields):
${sourceList}

For EACH source field, identify the best matching target field(s).

Respond with JSON containing all ${fieldCount} mappings:
{
  "mappings": [
    {"source": "<field_name>", "target": "<LIF.Path.field>", "type": "<CLEAN_MATCH|SPLIT|NO_MATCH>", "transform": <true|false>, "confidence": <1-5>, "reasoning": "<brief explanation>"},
    ...
  ]
}

Rules:
- target: Use exact field name from TARGET SCHEMA FIELDS, or "NO_MATCH"
- For SPLIT mappings (one source to multiple targets): target should be an array ["field1", "field2"]
- type: CLEAN_MATCH (1:1 mapping), SPLIT (1:many), NO_MATCH (no valid target)
- transform: true if data transformation needed (format conversion, enum mapping, etc.)
- confidence: 1 (very low) to 5 (very high)
- reasoning: Brief explanation of why this mapping was chosen
- Include ALL ${fieldCount} source fields in output - do not skip any
- Output ONLY valid JSON, no additional text`;
}

// ---------------------------------------------------------------------------
// Generate field mappings (Step 1 — single batch API call)
// ---------------------------------------------------------------------------

export async function generateFieldMappings(
  sourceFields: SourceField[],
  targetFields: TargetField[],
  schemaName: string
): Promise<MappingResult> {
  const langfuse = getLangfuse();
  const trace = langfuse?.trace({
    name: "batch-field-mapping",
    metadata: { schema: schemaName, sourceFieldCount: sourceFields.length },
    tags: ["mdr-agent", "mapping"],
  });
  const generation = trace?.generation({
    name: "generate-mappings",
    model: "claude-haiku-4-5",
    input: { sourceFieldCount: sourceFields.length, targetFieldCount: targetFields.length },
  });

  const { output, usage } = await generateText({
    model: anthropic("claude-haiku-4-5"),
    system: BATCH_MAPPING_SYSTEM_PROMPT,
    prompt: buildBatchMappingPrompt(sourceFields, targetFields, schemaName),
    temperature: 0,
    maxOutputTokens: 16000,
    output: Output.object({ schema: MappingResultSchema }),
  });

  generation?.end({
    output: output ? { mappingCount: output.mappings.length } : null,
    usage: {
      input: usage.inputTokens ?? 0,
      output: usage.outputTokens ?? 0,
      total: usage.totalTokens ?? 0,
    },
  });
  await langfuse?.flushAsync();

  if (!output) {
    throw new Error("AI mapping failed: no structured output returned");
  }

  return output;
}
