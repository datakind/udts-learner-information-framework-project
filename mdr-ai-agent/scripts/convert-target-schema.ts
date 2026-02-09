/**
 * Convert the OpenAPI-based LIF schema to a DataModelExportDTO-shaped JSON file.
 *
 * This simulates what `GET /import_export/export/{model_id}` would return from
 * the real MDR API, giving us entities, attributes, and their associations.
 *
 * Usage: npx tsx scripts/convert-target-schema.ts
 *
 * Input:
 *   data/openapi_constrained_with_interactions.json
 *
 * Output:
 *   data/lif_target_export.json
 */

import { readFileSync, writeFileSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = join(__dirname, "..");
const DATA_DIR = join(PROJECT_ROOT, "data");

// ---------------------------------------------------------------------------
// Types for the DataModelExportDTO output
// ---------------------------------------------------------------------------

interface ExportEntity {
  Id: number;
  Name: string;
  UniqueName: string;
  Description: string;
  DataModelId: number;
  Required: string;
  Array: string;
  Extension: boolean;
}

interface ExportAttribute {
  Id: number;
  Name: string;
  UniqueName: string;
  Description: string;
  DataType: string;
  DataModelId: number;
}

interface ExportEntityAssociation {
  Id: number;
  ParentEntityId: number;
  ChildEntityId: number;
}

interface ExportEntityAttributeAssociation {
  Id: number;
  EntityId: number;
  AttributeId: number;
}

interface DataModelExportDTO {
  BaseDataModel: {
    DataModel: { Id: number; Name: string; Type: string };
    Entities: ExportEntity[];
    Attributes: ExportAttribute[];
    EntityAssociation: ExportEntityAssociation[];
    EntityAttributeAssociation: ExportEntityAttributeAssociation[];
    ValueSets: never[];
    Transformations: {
      SourceTransformations: never[];
      TargetTransformations: never[];
    };
    DataModelConstraints: never[];
  };
  ExtendedDataModel: null;
}

// ---------------------------------------------------------------------------
// OpenAPI node types
// ---------------------------------------------------------------------------

interface OpenAPIAttribute {
  Id: number;
  Name: string;
  UniqueName: string;
  Description: string | null;
  DataType: string;
  DataModelId: number;
  [key: string]: unknown;
}

interface OpenAPISchemaNode {
  type?: string;
  properties?: Record<string, OpenAPISchemaNode | OpenAPIAttribute>;
  [key: string]: unknown;
}

function isAttribute(node: unknown): node is OpenAPIAttribute {
  return (
    typeof node === "object" &&
    node !== null &&
    "Id" in node &&
    typeof (node as Record<string, unknown>).Id === "number" &&
    "UniqueName" in node &&
    "DataType" in node
  );
}

// ---------------------------------------------------------------------------
// Walk the OpenAPI tree and extract entities + attributes
// ---------------------------------------------------------------------------

const DATA_MODEL_ID = 1;

let entityIdCounter = 5001;
let entityAssocIdCounter = 1;
let entityAttrAssocIdCounter = 1;

// Map entity unique name -> entity ID (for dedup across schemas)
const entityMap = new Map<string, number>();

const entities: ExportEntity[] = [];
const attributes: ExportAttribute[] = [];
const entityAssociations: ExportEntityAssociation[] = [];
const entityAttrAssociations: ExportEntityAttributeAssociation[] = [];

// Track seen attribute IDs to deduplicate (some appear in multiple paths)
const seenAttributeIds = new Set<number>();

// Brief descriptions for known LIF entities
const ENTITY_DESCRIPTIONS: Record<string, string> = {
  Person: "Root person entity representing a learner",
  CourseLearningExperience: "A course-based learning experience for a person",
  CredentialAward: "A credential awarded to a person",
  EmploymentLearningExperience: "An employment-based learning experience for a person",
  Name: "Person name information",
  Proficiency: "A measured or assessed proficiency for a person",
  Contact: "Contact information for a person",
  Identifier: "An identifier for a person across systems",
  EmploymentPreferences: "Employment preferences for a person",
  Narrative: "Narrative or biographical text about a person",
  PositionPreferences: "Position preferences for a person",
  Interactions: "Interaction records for a person",
  Address: "Physical or mailing address",
  Email: "Email address information",
  Telephone: "Telephone number information",
  RefCourse: "Reference to a course entity",
  RefCredentialAward: "Reference to a credential award",
  RefCourseLearningExperience: "Reference to a course learning experience",
  RefProficiency: "Reference to a proficiency record",
  RefEmploymentLearningExperience: "Reference to an employment learning experience",
  RefAssessment: "Reference to an assessment",
  Identity: "Identity information for a credential award",
  InstanceOfRefCredential: "Reference to the credential type for an award",
  Credential: "A credential definition (degree, certificate, etc.)",
  Course: "A course definition",
  RemunerationPackage: "A compensation or benefits package",
  Assessment: "An assessment or evaluation definition",
  Position: "A job or employment position definition",
  OrganizationCode: "An organization code or identifier",
  OperationalStatus: "An operational status record",
  Program: "An academic or training program definition",
  Relocation: "Relocation preferences",
  RemoteWork: "Remote work preferences",
  Travel: "Travel preferences",
  assertedByRefPerson: "Reference to the person who asserted a proficiency",
  RefPosition: "Reference to a position entity",
  Texts: "Text content associated with an entity",
  offeredByRefRemunerationPackage: "Reference to a remuneration package offered with a position",
  Requirements: "Requirements for a credential or program",
  Criteria: "Criteria for an assessment",
  Image: "Image or media associated with a credential",
  CredentialAlignments: "Alignment of a credential to standards or frameworks",
  Accreditation: "Accreditation information for a credential",
  alignedRefProgram: "Reference to an aligned program",
  Ranges: "Range values for a remuneration package",
  MinimumAmount: "Minimum amount in a remuneration range",
};

function getOrCreateEntity(name: string, uniqueName: string): number {
  if (entityMap.has(uniqueName)) return entityMap.get(uniqueName)!;
  const id = entityIdCounter++;
  entityMap.set(uniqueName, id);
  entities.push({
    Id: id,
    Name: name,
    UniqueName: uniqueName,
    Description: ENTITY_DESCRIPTIONS[name] || "",
    DataModelId: DATA_MODEL_ID,
    Required: "No",
    Array: "Yes",
    Extension: false,
  });
  return id;
}

function walkSchema(
  node: OpenAPISchemaNode,
  entityName: string,
  entityUniqueName: string,
  parentEntityId: number | null
): void {
  if (!node.properties) return;

  // Create entity for this level
  const entityId = getOrCreateEntity(entityName, entityUniqueName);

  // Create parent-child association if there is a parent
  if (parentEntityId !== null) {
    // Check if this association already exists
    const exists = entityAssociations.some(
      (ea) =>
        ea.ParentEntityId === parentEntityId && ea.ChildEntityId === entityId
    );
    if (!exists) {
      entityAssociations.push({
        Id: entityAssocIdCounter++,
        ParentEntityId: parentEntityId,
        ChildEntityId: entityId,
      });
    }
  }

  for (const [key, value] of Object.entries(node.properties)) {
    if (isAttribute(value)) {
      // This is a leaf attribute
      if (!seenAttributeIds.has(value.Id)) {
        seenAttributeIds.add(value.Id);
        attributes.push({
          Id: value.Id,
          Name: value.Name,
          UniqueName: value.UniqueName,
          Description: value.Description || "",
          DataType: value.DataType || "string",
          DataModelId: DATA_MODEL_ID,
        });
      }

      // Create entity-attribute association
      const eaaExists = entityAttrAssociations.some(
        (eaa) => eaa.EntityId === entityId && eaa.AttributeId === value.Id
      );
      if (!eaaExists) {
        entityAttrAssociations.push({
          Id: entityAttrAssocIdCounter++,
          EntityId: entityId,
          AttributeId: value.Id,
        });
      }
    } else if (
      typeof value === "object" &&
      value !== null &&
      "properties" in value
    ) {
      // This is a nested entity — recurse
      walkSchema(value as OpenAPISchemaNode, key, key, entityId);
    }
  }
}

// ---------------------------------------------------------------------------
// Main
// ---------------------------------------------------------------------------

const filePath = join(DATA_DIR, "openapi_constrained_with_interactions.json");
const raw = JSON.parse(readFileSync(filePath, "utf-8"));
const schemas = raw.components?.schemas;

if (!schemas) {
  throw new Error("No components.schemas in OpenAPI file");
}

// Walk each top-level schema (Person, Credential, Course, etc.)
for (const [name, schema] of Object.entries(schemas)) {
  walkSchema(schema as OpenAPISchemaNode, name, name, null);
}

// Build output
const output: DataModelExportDTO = {
  BaseDataModel: {
    DataModel: { Id: DATA_MODEL_ID, Name: "BaseLIF", Type: "BaseLIF" },
    Entities: entities,
    Attributes: attributes,
    EntityAssociation: entityAssociations,
    EntityAttributeAssociation: entityAttrAssociations,
    ValueSets: [],
    Transformations: {
      SourceTransformations: [],
      TargetTransformations: [],
    },
    DataModelConstraints: [],
  },
  ExtendedDataModel: null,
};

const outPath = join(DATA_DIR, "lif_target_export.json");
writeFileSync(outPath, JSON.stringify(output, null, 2));

console.log(`Entities: ${entities.length}`);
console.log(`Attributes: ${attributes.length}`);
console.log(`Entity associations: ${entityAssociations.length}`);
console.log(`Entity-attribute associations: ${entityAttrAssociations.length}`);
console.log(`Output: ${outPath}`);
