import { readFileSync } from "fs";
import { join } from "path";
import type { SourceField, SourceSchemaFile, TargetField } from "@/lib/types";

const DATA_DIR = join(process.cwd(), "data");

// ---------------------------------------------------------------------------
// Target schema — load from DataModelExportDTO-format JSON
// ---------------------------------------------------------------------------

interface ExportEntity {
  Id: number;
  Name: string;
  UniqueName: string;
  DataModelId: number;
}

interface ExportEntityAssociation {
  ParentEntityId: number;
  ChildEntityId: number;
}

interface ExportEntityAttributeAssociation {
  EntityId: number;
  AttributeId: number;
}

interface ExportAttribute {
  Id: number;
  Name: string;
  UniqueName: string;
  Description: string;
  DataType: string;
  DataModelId: number;
}

interface DataModelExportDTO {
  BaseDataModel: {
    DataModel: { Id: number; Name: string; Type: string };
    Entities: ExportEntity[];
    Attributes: ExportAttribute[];
    EntityAssociation: ExportEntityAssociation[];
    EntityAttributeAssociation: ExportEntityAttributeAssociation[];
  };
}

/**
 * Build the full ancestor entity chain for an entity, walking up the
 * parent-child tree to the root. Returns entity IDs from root to leaf.
 */
function buildEntityChain(
  entityId: number,
  childToParent: Map<number, number>
): number[] {
  const chain: number[] = [entityId];
  let current = entityId;
  while (childToParent.has(current)) {
    current = childToParent.get(current)!;
    chain.unshift(current);
  }
  return chain;
}

let _targetFieldsCache: TargetField[] | null = null;

export function loadTargetFields(): TargetField[] {
  if (_targetFieldsCache) return _targetFieldsCache;

  const filePath = join(DATA_DIR, "lif_target_export.json");
  const raw: DataModelExportDTO = JSON.parse(readFileSync(filePath, "utf-8"));
  const model = raw.BaseDataModel;

  // Build child -> parent map from EntityAssociation
  const childToParent = new Map<number, number>();
  for (const assoc of model.EntityAssociation) {
    childToParent.set(assoc.ChildEntityId, assoc.ParentEntityId);
  }

  // Build attribute -> entity associations (multiple per attribute possible)
  const attrToEntities = new Map<number, number[]>();
  for (const assoc of model.EntityAttributeAssociation) {
    if (!attrToEntities.has(assoc.AttributeId)) {
      attrToEntities.set(assoc.AttributeId, []);
    }
    attrToEntities.get(assoc.AttributeId)!.push(assoc.EntityId);
  }

  // Build entity ID -> entity name lookup
  const entityById = new Map<number, ExportEntity>();
  for (const entity of model.Entities) {
    entityById.set(entity.Id, entity);
  }

  // Convert attributes to TargetField[]
  const fields: TargetField[] = [];
  const seenIds = new Set<number>();

  for (const attr of model.Attributes) {
    if (seenIds.has(attr.Id)) continue;
    seenIds.add(attr.Id);

    const entityIds = attrToEntities.get(attr.Id);
    if (!entityIds || entityIds.length === 0) continue;

    // Pick the entity whose name matches the penultimate segment of the
    // attribute's UniqueName (e.g., "Course" from "Course.identifier",
    // "Address" from "Common.Contact.Address.addressCity").
    const pathParts = attr.UniqueName.split(".");
    const parentEntityName = pathParts.length >= 2 ? pathParts[pathParts.length - 2] : null;

    let owningEntityId = entityIds[0];
    if (parentEntityName) {
      const match = entityIds.find(
        (eid) => entityById.get(eid)?.Name === parentEntityName
      );
      if (match !== undefined) owningEntityId = match;
    }

    const entityChain = buildEntityChain(owningEntityId, childToParent);
    const entityIdPath = [...entityChain, -attr.Id].join(",");

    fields.push({
      field: attr.Name,
      fullPath: attr.UniqueName,
      description: attr.Description || "",
      dataType: attr.DataType || "string",
      id: attr.Id,
      entityId: owningEntityId,
      entityIdPath,
    });
  }

  _targetFieldsCache = fields;
  return _targetFieldsCache;
}

// ---------------------------------------------------------------------------
// Source schemas — load pre-converted JSON files
// ---------------------------------------------------------------------------

let _sourceFieldsCache: Record<string, SourceField[]> = {};

export function loadSourceFields(schema: "pdp" | "cdtl"): SourceField[] {
  if (_sourceFieldsCache[schema]) return _sourceFieldsCache[schema];

  const filePath = join(DATA_DIR, `${schema}_source.json`);
  const raw: SourceSchemaFile = JSON.parse(readFileSync(filePath, "utf-8"));

  _sourceFieldsCache[schema] = raw.fields;
  return raw.fields;
}

export function loadSourceSchemaFile(
  schema: "pdp" | "cdtl"
): SourceSchemaFile {
  const filePath = join(DATA_DIR, `${schema}_source.json`);
  return JSON.parse(readFileSync(filePath, "utf-8"));
}

// ---------------------------------------------------------------------------
// Utility — format fields for prompt context
// ---------------------------------------------------------------------------

export function formatTargetFieldsForPrompt(fields: TargetField[]): string {
  return fields
    .map((f) => `- ${f.fullPath}: ${f.description} (${f.dataType})`)
    .join("\n");
}

export function formatSourceFieldsForPrompt(fields: SourceField[]): string {
  return fields
    .map((f) => `- ${f.fullPath}: ${f.description}`)
    .join("\n");
}
