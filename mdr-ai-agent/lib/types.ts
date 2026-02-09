import { z } from "zod";

// ---------------------------------------------------------------------------
// Source field (PDP / CDTL)
// ---------------------------------------------------------------------------
export interface SourceField {
  field: string; // e.g. "student_id"
  fullPath: string; // e.g. "student_id" or "Credential.name"
  description: string;
  schema: "pdp" | "cdtl";
  dataType?: string;
  entityId: number;
  attributeId: number;
  entityIdPath: string; // "{entityId},-{attributeId}"
}

// ---------------------------------------------------------------------------
// Target field (LIF)
// ---------------------------------------------------------------------------
export interface TargetField {
  field: string; // e.g. "firstName"
  fullPath: string; // e.g. "Person.Name.firstName"
  description: string;
  dataType: string;
  id: number; // MDR attribute ID from OpenAPI
  entityId: number; // owning (direct parent) entity ID
  entityIdPath: string; // full entity chain: "{e1},{e2},...,-{attrId}"
}

// ---------------------------------------------------------------------------
// AI mapping result — Step 1 (batch field mapping)
// ---------------------------------------------------------------------------
export const MappingResultSchema = z.object({
  mappings: z.array(
    z.object({
      source: z.string(),
      target: z.union([z.string(), z.array(z.string())]),
      type: z.enum(["CLEAN_MATCH", "SPLIT", "MERGE", "NO_MATCH"]),
      transform: z.boolean(),
      confidence: z.number().describe("1 to 5"),
      reasoning: z.string(),
    })
  ),
});

export type MappingResult = z.infer<typeof MappingResultSchema>;

// ---------------------------------------------------------------------------
// AI transform result — Step 2 (JSONata generation)
// ---------------------------------------------------------------------------
export const TransformResultSchema = z.object({
  jsonata_expression: z.string(),
  explanation: z.string(),
  assumptions: z.array(z.string()),
  confidence: z.number().describe("1 to 5"),
});

export type TransformResult = z.infer<typeof TransformResultSchema>;

// ---------------------------------------------------------------------------
// Mapping type enum
// ---------------------------------------------------------------------------
export type MappingType = "CLEAN_MATCH" | "SPLIT" | "MERGE" | "NO_MATCH";

// ---------------------------------------------------------------------------
// Full mapping (combines Step 1 + Step 2 + human edits)
// ---------------------------------------------------------------------------
export type MappingStatus =
  | "ai-generated"
  | "human-edited"
  | "human-approved"
  | "rejected";

export interface FieldMapping {
  id: string;
  source: SourceField;
  target: TargetField | null;
  targets?: TargetField[]; // for SPLIT mappings (multiple targets)
  mappingType: MappingType;
  requiresTransform: boolean;
  expression: string; // JSONata expression (empty string if none)
  confidence: number;
  reasoning: string;
  status: MappingStatus;
  transformExplanation?: string;
  transformAssumptions?: string[];
}

// ---------------------------------------------------------------------------
// Source schema data file format
// ---------------------------------------------------------------------------
export interface SourceSchemaFile {
  dataModelId: number;
  dataModelName: string;
  dataModelType: "SourceSchema";
  fields: SourceField[];
}

// ---------------------------------------------------------------------------
// MDR export format — TransformationDTO
// ---------------------------------------------------------------------------
export interface CreateTransformationAttributeDTO {
  AttributeType: "Source" | "Target";
  EntityIdPath: string;
}

export interface CreateTransformationDTO {
  Name: string;
  Expression: string;
  ExpressionLanguage: "JSONata";
  Notes: string;
  SourceAttributes: CreateTransformationAttributeDTO[];
  TargetAttribute: CreateTransformationAttributeDTO;
}

export interface TransformationGroupDTO {
  Id: number;
  Name: string;
  Description: string;
  SourceDataModelId: number;
  TargetDataModelId: number;
  GroupVersion: string;
  Transformations: CreateTransformationDTO[];
}

// ---------------------------------------------------------------------------
// Workflow step
// ---------------------------------------------------------------------------
export type WorkflowStep =
  | "select"
  | "mapping"
  | "review-mappings"
  | "transforms"
  | "review-transforms"
  | "export";
