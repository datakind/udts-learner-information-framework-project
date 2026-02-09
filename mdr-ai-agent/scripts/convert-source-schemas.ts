/**
 * Convert source schema CSVs to mock MDR-compatible JSON with fake IDs.
 *
 * Usage: npx tsx scripts/convert-source-schemas.ts
 *
 * Input:
 *   ../data/schemas/pdp_schema_20260108.csv
 *   ../data/schemas/cdtl_schema_20260108.csv
 *
 * Output:
 *   data/pdp_source.json
 *   data/cdtl_source.json
 */

import { readFileSync, writeFileSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";
import { parse } from "csv-parse/sync";

const __dirname = dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = join(__dirname, "..");
const PARENT_DATA = join(PROJECT_ROOT, "..", "data", "schemas");
const OUTPUT_DIR = join(PROJECT_ROOT, "data");

interface SourceField {
  field: string;
  fullPath: string;
  description: string;
  schema: string;
  dataType: string;
  entityId: number;
  attributeId: number;
  entityIdPath: string;
}

// ---------------------------------------------------------------------------
// PDP — flat schema, all fields in one entity
// ---------------------------------------------------------------------------

function convertPDP() {
  const csvPath = join(PARENT_DATA, "pdp_schema_20260108.csv");
  const raw = readFileSync(csvPath, "utf-8");
  const records: Array<Record<string, string>> = parse(raw, {
    columns: true,
    skip_empty_lines: true,
    trim: true,
  });

  const dataModelId = 26;
  const entityId = 1001;
  let attributeId = 2001;

  const fields: SourceField[] = records.map((row) => {
    const attrId = attributeId++;
    return {
      field: row.ColumnPDP,
      fullPath: row.ColumnPDP,
      description: row.DescriptionPDP || "",
      schema: "pdp",
      dataType: "string",
      entityId,
      attributeId: attrId,
      entityIdPath: `${entityId},-${attrId}`,
    };
  });

  const output = {
    dataModelId,
    dataModelName: "PDP - Postsecondary Data Partnership",
    dataModelType: "SourceSchema",
    fields,
  };

  const outPath = join(OUTPUT_DIR, "pdp_source.json");
  writeFileSync(outPath, JSON.stringify(output, null, 2));
  console.log(`PDP: ${fields.length} fields -> ${outPath}`);
}

// ---------------------------------------------------------------------------
// CDTL — hierarchical schema, grouped by top-level entity
// ---------------------------------------------------------------------------

function convertCDTL() {
  const csvPath = join(PARENT_DATA, "cdtl_schema_20260108.csv");
  const raw = readFileSync(csvPath, "utf-8");
  const records: Array<Record<string, string>> = parse(raw, {
    columns: true,
    skip_empty_lines: true,
    trim: true,
  });

  const dataModelId = 27;

  // Group by top-level schema to assign entity IDs
  const schemaGroups = new Map<string, Array<Record<string, string>>>();
  for (const row of records) {
    const group = row.SchemaCDTL || "Unknown";
    if (!schemaGroups.has(group)) schemaGroups.set(group, []);
    schemaGroups.get(group)!.push(row);
  }

  let entityIdCounter = 3001;
  let attributeIdCounter = 4001;

  const fields: SourceField[] = [];

  for (const [, groupRecords] of schemaGroups) {
    const entityId = entityIdCounter++;
    for (const row of groupRecords) {
      const attrId = attributeIdCounter++;
      fields.push({
        field: row.PropertyCDTL || row.NameCDTL,
        fullPath: row.FullPathCDTL || row.UniqueNameCDTL,
        description: row.DescriptionCDTL || "",
        schema: "cdtl",
        dataType: row.DataTypeCDTL || "string",
        entityId,
        attributeId: attrId,
        entityIdPath: `${entityId},-${attrId}`,
      });
    }
  }

  const output = {
    dataModelId,
    dataModelName: "CDTL - Credential Transparency Description Language",
    dataModelType: "SourceSchema",
    fields,
  };

  const outPath = join(OUTPUT_DIR, "cdtl_source.json");
  writeFileSync(outPath, JSON.stringify(output, null, 2));
  console.log(`CDTL: ${fields.length} fields -> ${outPath}`);
}

// ---------------------------------------------------------------------------
// Run
// ---------------------------------------------------------------------------

convertPDP();
convertCDTL();
console.log("Done.");
