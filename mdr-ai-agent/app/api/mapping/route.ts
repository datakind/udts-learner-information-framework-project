import { NextResponse } from "next/server";
import { loadSourceFields, loadTargetFields } from "@/lib/schemas/loader";
import { generateFieldMappings } from "@/lib/ai/mapping";
import type { FieldMapping, SourceField, TargetField } from "@/lib/types";

export const maxDuration = 120; // Allow up to 2 minutes for batch mapping

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const schema = body.sourceSchema as "pdp" | "cdtl";

    if (!schema || !["pdp", "cdtl"].includes(schema)) {
      return NextResponse.json(
        { error: "sourceSchema must be 'pdp' or 'cdtl'" },
        { status: 400 }
      );
    }

    const sourceFields = loadSourceFields(schema);
    const targetFields = loadTargetFields();

    const schemaName =
      schema === "pdp"
        ? "PDP - Postsecondary Data Partnership"
        : "CDTL - Credential Transparency Description Language";

    // Single batch AI call for all fields
    const result = await generateFieldMappings(
      sourceFields,
      targetFields,
      schemaName
    );

    // Build a lookup map for target fields by fullPath
    const targetByPath = new Map<string, TargetField>();
    for (const tf of targetFields) {
      targetByPath.set(tf.fullPath, tf);
      targetByPath.set(tf.field, tf);
    }

    // Build a lookup map for source fields
    const sourceByField = new Map<string, SourceField>();
    for (const sf of sourceFields) {
      sourceByField.set(sf.field, sf);
      sourceByField.set(sf.fullPath, sf);
    }

    // Convert AI results to FieldMapping[]
    const mappings: FieldMapping[] = result.mappings.map((m, idx) => {
      const source = sourceByField.get(m.source) ?? {
        field: m.source,
        fullPath: m.source,
        description: "",
        schema,
        entityId: 0,
        attributeId: 0,
        entityIdPath: "",
      };

      let target: TargetField | null = null;
      let targets: TargetField[] | undefined;

      if (m.type !== "NO_MATCH") {
        if (Array.isArray(m.target)) {
          // SPLIT mapping
          targets = m.target
            .map((t) => targetByPath.get(t))
            .filter((t): t is TargetField => t !== undefined);
          target = targets[0] ?? null;
        } else if (m.target !== "NO_MATCH") {
          target = targetByPath.get(m.target) ?? null;
        }
      }

      return {
        id: `mapping-${idx}`,
        source,
        target,
        targets,
        mappingType: m.type,
        requiresTransform: m.transform,
        expression: "",
        confidence: m.confidence,
        reasoning: m.reasoning,
        status: "ai-generated" as const,
      };
    });

    return NextResponse.json({ mappings });
  } catch (error) {
    console.error("Mapping error:", error);
    return NextResponse.json(
      { error: String(error) },
      { status: 500 }
    );
  }
}
