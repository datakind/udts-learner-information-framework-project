import { generateText, Output } from "ai";
import { anthropic } from "@ai-sdk/anthropic";
import { TransformResultSchema, type TransformResult } from "@/lib/types";
import type { FieldMapping } from "@/lib/types";
import { getLangfuse } from "./langfuse";

// ---------------------------------------------------------------------------
// System prompt — adapted from exp2 prompts (frozen, proven)
// ---------------------------------------------------------------------------

const TRANSFORM_SYSTEM_PROMPT = `You are a data transformation expert working with JSONata expressions for the LIF (Learner Information Framework) data pipeline.

JSONata is a lightweight query and transformation language for JSON data.

## Built-in Functions You May Use

- $string(), $number(), $boolean() - type conversion
- $substring(), $trim(), $uppercase(), $lowercase() - string manipulation
- $now(), $toMillis(), $fromMillis() - date/time handling
- $sum(), $average(), $count() - aggregation
- $map(), $filter(), $reduce() - array operations
- $lookup(obj, key) - dictionary lookup
- $join(), $split() - string operations

## Custom Functions Available in LIF Pipeline

- $countryToISO(name) - Convert country name to ISO 3166-1 alpha-2 code
- $normalizeDate(dateStr) - Normalize date string to ISO8601 format (YYYY-MM-DD)
- $genderToText(code) - Convert gender code (M/F/X/U) to full text
- $ethnicityToText(code) - Convert ethnicity code to text
- $deliveryMethodToText(code) - Convert delivery method code to text

## Important Rules

1. ONLY use built-in JSONata functions listed above OR the custom LIF functions
2. Do NOT invent or assume other custom functions exist
3. Handle null/missing values gracefully using ? : or ?? operators
4. Keep expressions simple and readable`;

// ---------------------------------------------------------------------------
// Build transform user prompt
// ---------------------------------------------------------------------------

function buildTransformPrompt(mapping: FieldMapping): string {
  const sourceName = mapping.source.fullPath;
  const sourceDesc = mapping.source.description;
  const targetName = mapping.target?.fullPath ?? "unknown";
  const targetDesc = mapping.target?.description ?? "unknown";

  return `Generate a JSONata expression to transform a source field to a target field.

## Source Field
- **Name:** ${sourceName}
- **Description:** ${sourceDesc}

## Target Field
- **Name:** ${targetName}
- **Description:** ${targetDesc}

## Transformation Required
The source field "${sourceName}" needs to be transformed to match the target field "${targetName}". Generate a JSONata expression that performs this mapping.

## Response Format

Respond ONLY with valid JSON:
{
  "jsonata_expression": "<your expression>",
  "explanation": "<brief description, max 20 words>",
  "assumptions": ["<short assumption, max 15 words each>"],
  "confidence": <1-5>
}

**Keep it concise:** Explanation max 20 words. Assumptions max 3, only if needed, max 15 words each.

## Rules
- Use ONLY built-in JSONata functions or the custom LIF functions provided
- Do NOT invent custom functions
- Handle null/missing values gracefully
- Access source data via the field name directly (e.g., \`country\`, \`date_of_birth\`)`;
}

// ---------------------------------------------------------------------------
// Generate transform expression (Step 2 — per mapping)
// ---------------------------------------------------------------------------

export async function generateTransformExpression(
  mapping: FieldMapping,
  parentTrace?: { id: string }
): Promise<TransformResult> {
  const langfuse = getLangfuse();
  const generation = parentTrace
    ? langfuse?.trace({ id: parentTrace.id })?.generation({
        name: "generate-transform",
        model: "claude-haiku-4-5",
        input: { source: mapping.source.fullPath, target: mapping.target?.fullPath },
      })
    : langfuse?.trace({
        name: "transform-expression",
        metadata: { source: mapping.source.fullPath, target: mapping.target?.fullPath },
        tags: ["mdr-agent", "transform"],
      })?.generation({
        name: "generate-transform",
        model: "claude-haiku-4-5",
        input: { source: mapping.source.fullPath, target: mapping.target?.fullPath },
      });

  const { output, usage } = await generateText({
    model: anthropic("claude-haiku-4-5"),
    system: TRANSFORM_SYSTEM_PROMPT,
    prompt: buildTransformPrompt(mapping),
    temperature: 0,
    maxOutputTokens: 2000,
    output: Output.object({ schema: TransformResultSchema }),
  });

  generation?.end({
    output: output ?? null,
    usage: {
      input: usage.inputTokens ?? 0,
      output: usage.outputTokens ?? 0,
      total: usage.totalTokens ?? 0,
    },
  });

  if (!output) {
    throw new Error("AI transform generation failed: no structured output returned");
  }

  return output;
}

// ---------------------------------------------------------------------------
// Bulk transform generation (parallel)
// ---------------------------------------------------------------------------

export async function generateTransformExpressions(
  mappings: FieldMapping[]
): Promise<Map<string, TransformResult>> {
  const langfuse = getLangfuse();
  const trace = langfuse?.trace({
    name: "bulk-transform-generation",
    metadata: { count: mappings.length },
    tags: ["mdr-agent", "transform", "bulk"],
  });

  const results = new Map<string, TransformResult>();

  const promises = mappings.map(async (mapping) => {
    const result = await generateTransformExpression(
      mapping,
      trace ? { id: trace.id } : undefined
    );
    results.set(mapping.id, result);
  });

  await Promise.all(promises);
  await langfuse?.flushAsync();
  return results;
}
