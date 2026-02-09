import { NextResponse } from "next/server";
import { mockUploadToMDR } from "@/lib/mock/mdr-api";
import type { FieldMapping } from "@/lib/types";

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { mappings, sourceSchema } = body as {
      mappings: FieldMapping[];
      sourceSchema: "pdp" | "cdtl";
    };

    if (!mappings || !Array.isArray(mappings)) {
      return NextResponse.json(
        { error: "Provide a 'mappings' array" },
        { status: 400 }
      );
    }

    if (!sourceSchema || !["pdp", "cdtl"].includes(sourceSchema)) {
      return NextResponse.json(
        { error: "Provide a valid 'sourceSchema' ('pdp' or 'cdtl')" },
        { status: 400 }
      );
    }

    const result = mockUploadToMDR(mappings, sourceSchema);

    return NextResponse.json(result);
  } catch (error) {
    console.error("Upload error:", error);
    return NextResponse.json(
      { error: String(error) },
      { status: 500 }
    );
  }
}
