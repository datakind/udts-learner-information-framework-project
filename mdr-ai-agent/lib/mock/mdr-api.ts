import type {
  FieldMapping,
  CreateTransformationDTO,
  TransformationGroupDTO,
} from "@/lib/types";

// ---------------------------------------------------------------------------
// Mock MDR API client
// ---------------------------------------------------------------------------

let groupIdCounter = 1000;

export function mockCreateTransformationGroup(
  name: string,
  description: string,
  sourceDataModelId: number,
  targetDataModelId: number
): TransformationGroupDTO {
  return {
    Id: groupIdCounter++,
    Name: name,
    Description: description,
    SourceDataModelId: sourceDataModelId,
    TargetDataModelId: targetDataModelId,
    GroupVersion: "1.0.0",
    Transformations: [],
  };
}

export function convertMappingToTransformationDTO(
  mapping: FieldMapping
): CreateTransformationDTO | null {
  if (!mapping.target || mapping.mappingType === "NO_MATCH") return null;

  const expression =
    mapping.expression || `$.\`${mapping.source.fullPath}\``;

  return {
    Name: `Map ${mapping.source.fullPath} -> ${mapping.target.fullPath}`,
    Expression: expression,
    ExpressionLanguage: "JSONata",
    Notes: `AI confidence: ${mapping.confidence}/5. ${mapping.reasoning}`,
    SourceAttributes: [
      {
        AttributeType: "Source",
        EntityIdPath: mapping.source.entityIdPath,
      },
    ],
    TargetAttribute: {
      AttributeType: "Target",
      EntityIdPath: mapping.target.entityIdPath ?? "",
    },
  };
}

export function mockBulkExport(
  mappings: FieldMapping[],
  sourceDataModelId?: number,
  targetDataModelId?: number
): {
  group: TransformationGroupDTO;
  transformations: CreateTransformationDTO[];
  stats: { total: number; exported: number; skipped: number };
} {
  const srcId = sourceDataModelId ?? 26;
  const tgtId = targetDataModelId ?? 1;

  const group = mockCreateTransformationGroup(
    `AI Mapping Export - ${new Date().toISOString().slice(0, 10)}`,
    "Auto-generated field mappings from MDR AI Mapping Agent",
    srcId,
    tgtId
  );

  const transformations: CreateTransformationDTO[] = [];
  let skipped = 0;

  for (const mapping of mappings) {
    const dto = convertMappingToTransformationDTO(mapping);
    if (dto) {
      transformations.push(dto);
    } else {
      skipped++;
    }
  }

  group.Transformations = transformations;

  return {
    group,
    transformations,
    stats: {
      total: mappings.length,
      exported: transformations.length,
      skipped,
    },
  };
}

// ---------------------------------------------------------------------------
// Mock upload — simulates POST /transformation_groups flow
// ---------------------------------------------------------------------------

export interface MockUploadResponse {
  success: boolean;
  groupId: number;
  sourceDataModelId: number;
  targetDataModelId: number;
  transformationCount: number;
  validationErrors: string[];
}

export function mockUploadToMDR(
  mappings: FieldMapping[],
  sourceSchema: "pdp" | "cdtl"
): MockUploadResponse {
  const sourceDataModelId = sourceSchema === "pdp" ? 26 : 27;
  const targetDataModelId = 1; // BaseLIF

  // Step 1: Create transformation group
  const { group, stats } = mockBulkExport(
    mappings,
    sourceDataModelId,
    targetDataModelId
  );

  // Step 2: Validate transformations
  const validationErrors: string[] = [];
  for (const t of group.Transformations) {
    if (!t.SourceAttributes[0]?.EntityIdPath) {
      validationErrors.push(
        `${t.Name}: missing source EntityIdPath`
      );
    }
    if (!t.TargetAttribute.EntityIdPath) {
      validationErrors.push(
        `${t.Name}: missing target EntityIdPath`
      );
    }
  }

  return {
    success: validationErrors.length === 0,
    groupId: group.Id,
    sourceDataModelId,
    targetDataModelId,
    transformationCount: stats.exported,
    validationErrors,
  };
}
