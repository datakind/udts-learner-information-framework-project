import { NextResponse } from "next/server";
import {
  generateTransformExpression,
  generateTransformExpressions,
} from "@/lib/ai/transform";
import type { FieldMapping } from "@/lib/types";

export const maxDuration = 120;

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { mappings, single } = body as {
      mappings?: FieldMapping[];
      single?: FieldMapping;
    };

    // Single mode — regenerate one mapping's transform
    if (single) {
      const result = await generateTransformExpression(single);
      return NextResponse.json({ result });
    }

    // Bulk mode — generate transforms for all mappings that need them
    if (mappings && mappings.length > 0) {
      const results = await generateTransformExpressions(mappings);

      // Convert Map to plain object for JSON serialization
      const resultsObj: Record<string, unknown> = {};
      for (const [key, value] of results) {
        resultsObj[key] = value;
      }

      return NextResponse.json({ results: resultsObj });
    }

    return NextResponse.json(
      { error: "Provide either 'mappings' array or 'single' mapping" },
      { status: 400 }
    );
  } catch (error) {
    console.error("Transform error:", error);
    return NextResponse.json(
      { error: String(error) },
      { status: 500 }
    );
  }
}
