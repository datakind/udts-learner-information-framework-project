import { NextResponse } from "next/server";
import { mockBulkExport } from "@/lib/mock/mdr-api";
import type { FieldMapping } from "@/lib/types";

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { mappings } = body as { mappings: FieldMapping[] };

    if (!mappings || !Array.isArray(mappings)) {
      return NextResponse.json(
        { error: "Provide a 'mappings' array" },
        { status: 400 }
      );
    }

    const exportResult = mockBulkExport(mappings);

    return NextResponse.json(exportResult);
  } catch (error) {
    console.error("Export error:", error);
    return NextResponse.json(
      { error: String(error) },
      { status: 500 }
    );
  }
}
