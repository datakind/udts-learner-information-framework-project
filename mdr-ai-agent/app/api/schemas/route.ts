import { NextResponse } from "next/server";
import { loadSourceFields, loadTargetFields } from "@/lib/schemas/loader";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const schema = searchParams.get("schema") as "pdp" | "cdtl" | null;

  try {
    const targetFields = loadTargetFields();

    if (schema) {
      const sourceFields = loadSourceFields(schema);
      return NextResponse.json({
        source: {
          schema,
          fieldCount: sourceFields.length,
          fields: sourceFields,
        },
        target: {
          schema: "lif",
          fieldCount: targetFields.length,
          fields: targetFields,
        },
      });
    }

    // No schema selected — return counts only
    const pdpFields = loadSourceFields("pdp");
    const cdtlFields = loadSourceFields("cdtl");

    return NextResponse.json({
      schemas: {
        pdp: { fieldCount: pdpFields.length },
        cdtl: { fieldCount: cdtlFields.length },
        lif: { fieldCount: targetFields.length },
      },
    });
  } catch (error) {
    return NextResponse.json(
      { error: String(error) },
      { status: 500 }
    );
  }
}
