# AI Schema Mapping Agent — Technical Specification

## 1. Context: Where This Fits in LIF

When an organization wants to bring data from an external system (a SIS, LMS, credential platform, etc.) into LIF, the current manual process looks like this:

```
Step 1:  Org has an external data source (SIS, LMS, etc.)

Step 2:  Someone gets the source schema INTO MDR
         ┌─ Option A: Upload an OpenAPI/JSON schema file
         │             POST /datamodels/open_api_schema/upload
         │             (auto-creates entities, attributes, associations, value sets)
         │
         └─ Option B: Manual creation in MDR UI (entity by entity, attribute by attribute)

Step 3:  Target model (OrgLIF or BaseLIF) already exists in MDR

Step 4:  Someone opens the MDR "Data Mappings" tab (the wire editor)         ◄── MANUAL
         - Visually drags wires from source fields to target fields          ◄── MANUAL
         - Writes JSONata expressions for each mapping                       ◄── MANUAL
         - This creates a TransformationGroup with individual Transformations

Step 5:  Someone builds a data source adapter + configures
         information_sources_config.yml

Step 6:  System runs at query time:
         Adapter fetches source data → Translator applies the mappings → Cache stores LIF record
```

**Steps 4 is the bottleneck.** It requires a human who understands both the source schema and the LIF data model to manually match fields, then write JSONata expressions for each one. For a source schema with dozens or hundreds of fields, this is tedious and error-prone.

### What This Agent Replaces

This agent automates **Step 4** — and only Step 4:

```
                      ALREADY EXISTS / UNCHANGED
                      ══════════════════════════
Step 1:  Org has an external data source
Step 2:  SourceSchema is created in MDR (upload or manual)
Step 3:  Target model (OrgLIF/BaseLIF) exists in MDR

                      THIS AGENT REPLACES THIS
                      ════════════════════════
Step 4:  ❌ Manual wire-dragging in MDR UI          ──▶  ✅ AI agent
         ❌ Manual JSONata expression writing        ──▶  ✅ AI agent

                      ALREADY EXISTS / UNCHANGED
                      ══════════════════════════
Step 5:  Adapter + config setup
Step 6:  Runtime pipeline: Adapter → Translator → Cache
```

### Prerequisites

Both schemas must already exist in MDR before the agent runs:

- **SourceSchema** — the external system's data format, registered as a `SourceSchema` type data model in MDR (with all its entities and attributes having real MDR IDs)
- **Target model** — the organization's `OrgLIF` or the `BaseLIF`, also already in MDR

This is the same prerequisite the MDR wire editor has today. The agent is a drop-in replacement for that manual step, nothing more. Schema creation is a separate concern already solved by MDR's upload endpoint.

### What the Agent Does

1. **Extracts** source and target schemas from the MDR export API (gets field paths, descriptions, AND numeric IDs in one call)
2. **Flattens** each schema into a tabular format (field path + description + IDs)
3. **Feeds** the two tables to an AI mapper that produces field-to-field mappings with JSONata expressions
4. **Injects** the resulting mappings back into MDR via the transformation API

### What the Agent Does NOT Do

- Modify lif-core source code
- Create or import SourceSchemas (that's a separate step, already handled by MDR)
- Manage adapters or orchestration config
- Handle value set mappings (enum-to-enum) — future scope
- Run the translator or any runtime data pipeline

---

## 2. Architecture

```
┌──────────────────────────────────────────────────┐
│              AI Schema Mapping Agent              │
│                                                   │
│  ┌───────────┐  ┌───────────┐  ┌──────────────┐ │
│  │  Extract   │  │  AI Map   │  │   Inject     │ │
│  │  (MDR API) │─▶│  (LLM)    │─▶│  (MDR API)   │ │
│  └───────────┘  └───────────┘  └──────────────┘ │
│                                                   │
│  Input:  source_model_id, target_model_id         │
│  Output: TransformationGroup + Transformations    │
└───────────────────────┬──────────────────────────┘
                        │ HTTP
                        ▼
              ┌──────────────────┐
              │    MDR API       │
              │  (FastAPI)       │
              │  /import_export/ │
              │  /transformation │
              │   _groups/       │
              └──────────────────┘
```

---

## 3. Phase 1 — Extract Schemas from MDR

### 3.1 API Endpoint

```
GET {MDR_BASE_URL}/import_export/export/{data_model_id}
```

**Auth:** `Authorization: Bearer {jwt_token}` or `X-API-Key: {api_key}`

### 3.2 Response Shape: `DataModelExportDTO`

The export returns a `DataModelExportDTO` with this structure:

```json
{
  "BaseDataModel": {                        // Always present
    "DataModel": {
      "Id": 17,
      "Name": "Org1 LIF",
      "Type": "OrgLIF",                     // or "BaseLIF", "SourceSchema", "PartnerLIF"
      "DataModelVersion": "1.0",
      "Description": "...",
      ...
    },
    "Entities": [                           // List of EntityDTO
      {
        "Id": 5,                            // <-- ENTITY ID (needed for EntityIdPath)
        "Name": "Contact",
        "UniqueName": "Contact",
        "Description": "Contact information for the person",
        "DataModelId": 17,
        "Required": "Yes",
        "Array": "Yes",
        ...
      }
    ],
    "Attributes": [                         // List of AttributeDTO
      {
        "Id": 42,                           // <-- ATTRIBUTE ID (needed for EntityIdPath)
        "Name": "addressCity",
        "UniqueName": "addressCity",
        "Description": "City of residence",
        "DataModelId": 17,
        "DataType": "string",
        "Required": "No",
        "Array": "No",
        ...
      }
    ],
    "EntityAssociation": [                  // Parent-child entity relationships
      {
        "Id": 10,
        "ParentEntityId": 1,                // Person (Id=1)
        "ChildEntityId": 5,                 // Contact (Id=5)
        "Relationship": null,
        "Placement": "Embedded",
        ...
      }
    ],
    "EntityAttributeAssociation": [         // Which attributes belong to which entities
      {
        "Id": 200,
        "EntityId": 5,                      // Contact entity
        "AttributeId": 42,                  // addressCity attribute
        ...
      }
    ],
    "ValueSets": [...],                     // Enum definitions (future use)
    "Transformations": {                    // Existing transformations (read-only reference)
      "SourceTransformations": [...],
      "TargetTransformations": [...]
    },
    "DataModelConstraints": [...]
  },
  "ExtendedDataModel": null                 // Present if OrgLIF/PartnerLIF (contains the org-specific extensions)
}
```

> **Note on OrgLIF exports:** When exporting an OrgLIF, `BaseDataModel` contains the BaseLIF model, and `ExtendedDataModel` contains the org-specific extensions. When exporting a SourceSchema or BaseLIF, `BaseDataModel` contains the model itself, and `ExtendedDataModel` is `null`.

### 3.3 Flattening to Agent Input Format

The agent processes the export to produce a flat table per schema. **This is the critical step** — it reconstructs dot-notation paths AND preserves the numeric IDs needed later for injection.

#### Algorithm

```
INPUT:  SingleDataModelExportDTO (Entities, Attributes, EntityAssociation, EntityAttributeAssociation)
OUTPUT: List of rows, one per leaf attribute

1. Build entity lookup:    entity_id  -> EntityDTO
2. Build attribute lookup: attribute_id -> AttributeDTO
3. Build parent map:       child_entity_id -> parent_entity_id  (from EntityAssociation)
4. Build entity-attribute map: entity_id -> [attribute_id, ...]  (from EntityAttributeAssociation)

5. For each (entity_id, attribute_id) pair in EntityAttributeAssociation:
   a. Walk UP the parent map from entity_id to root, collecting entity IDs
   b. Reverse to get top-down chain: [1, 5] (Person → Contact)
   c. Build dot-notation path from entity names + attribute name: "Person.Contact.addressCity"
   d. Build EntityIdPath: "{root_entity_id},{...},{owning_entity_id},-{attribute_id}"
      Example: "1,5,-42"
   e. Emit row
```

#### Output Table Format (per schema)

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `field_path` | string | Dot-notation path from root | `Person.Contact.addressCity` |
| `description` | string | Attribute description from MDR | `City of residence` |
| `data_type` | string | Attribute data type | `string` |
| `entity_id` | int | MDR entity ID | `5` |
| `attribute_id` | int | MDR attribute ID | `42` |
| `entity_id_path` | string | Comma-separated entity chain + negated attr ID | `1,5,-42` |
| `data_model_id` | int | MDR data model ID | `17` |
| `required` | string | Required flag | `Yes` / `No` |
| `array` | string | Array flag | `Yes` / `No` |

#### Mock Source Schema Example

For a hypothetical SIS data source (`SourceSchema`, ID=26):

```csv
field_path,description,data_type,entity_id,attribute_id,entity_id_path,data_model_id,required,array
user.firstName,First or given name of the user,string,101,501,101,-501,26,No,No
user.lastName,Last or family name of the user,string,101,502,101,-502,26,No,No
user.email,Primary email address,string,101,503,101,-503,26,No,No
user.details.address.city,City of the user's primary address,string,103,510,101,102,103,-510,26,No,No
user.details.address.state,State or province code,string,103,511,101,102,103,-511,26,No,No
user.details.address.zip,Postal / ZIP code,string,103,512,101,102,103,-512,26,No,No
user.enrollment.courseName,Name of enrolled course,string,105,520,101,105,-520,26,No,No
user.enrollment.startDate,Course enrollment start date,string,105,521,101,105,-521,26,No,No
```

#### Mock Target Schema Example

For an OrgLIF model (ID=17):

```csv
field_path,description,data_type,entity_id,attribute_id,entity_id_path,data_model_id,required,array
Person.Name.firstName,First or given name,string,2,42,1,2,-42,17,Yes,No
Person.Name.lastName,Last or family name,string,2,43,1,2,-43,17,Yes,No
Person.Contact.emailAddress,Primary email contact,string,5,50,1,5,-50,17,No,No
Person.Contact.addressCity,City of residence,string,5,51,1,5,-51,17,No,No
Person.Contact.addressState,State or province,string,5,52,1,5,-52,17,No,No
Person.Contact.postalCode,Postal or ZIP code,string,5,53,1,5,-53,17,No,No
Person.Enrollment.courseName,Name of the course,string,8,60,1,8,-60,17,No,No
Person.Enrollment.courseStartDate,Start date of enrollment,string,8,61,1,8,-61,17,No,No
```

---

## 4. Phase 2 — AI Mapping

### 4.1 Agent Input

The AI mapper receives two tables (source and target) in the format described above. It only needs `field_path` and `description` columns for its reasoning. The other columns are carried through for Phase 3.

### 4.2 Agent Output

The AI mapper produces a mapping table:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `source_field_path` | string | Source dot-notation path | `user.firstName` |
| `target_field_path` | string | Target dot-notation path | `Person.Name.firstName` |
| `expression` | string | JSONata expression | `user.firstName` |
| `source_entity_id_path` | string | Source EntityIdPath | `101,-501` |
| `target_entity_id_path` | string | Target EntityIdPath | `1,2,-42` |
| `confidence` | float | Mapping confidence score | `0.95` |
| `notes` | string | AI reasoning for the mapping | `Direct name field match` |

#### Mock AI Output Example

```csv
source_field_path,target_field_path,expression,source_entity_id_path,target_entity_id_path,confidence,notes
user.firstName,Person.Name.firstName,user.firstName,"101,-501","1,2,-42",0.98,Direct match - first name
user.lastName,Person.Name.lastName,user.lastName,"101,-502","1,2,-43",0.98,Direct match - last name
user.email,Person.Contact.emailAddress,user.email,"101,-503","1,5,-50",0.95,Email field match
user.details.address.city,Person.Contact.addressCity,user.details.address.city,"101,102,103,-510","1,5,-51",0.97,City address field
user.details.address.state,Person.Contact.addressState,user.details.address.state,"101,102,103,-511","1,5,-52",0.97,State address field
user.details.address.zip,Person.Contact.postalCode,user.details.address.zip,"101,102,103,-512","1,5,-53",0.96,ZIP/postal code match
user.enrollment.courseName,Person.Enrollment.courseName,user.enrollment.courseName,"101,105,-520","1,8,-60",0.94,Course name match
user.enrollment.startDate,Person.Enrollment.courseStartDate,user.enrollment.startDate,"101,105,-521","1,8,-61",0.90,Start date - field name differs slightly
```

---

## 5. Phase 3 — Inject Mappings into MDR

### 5.1 Step 1: Create Transformation Group

```
POST {MDR_BASE_URL}/transformation_groups/
Content-Type: application/json
Authorization: Bearer {jwt_token}
```

**Request body** — `CreateTransformationGroupDTO`:

```json
{
  "SourceDataModelId": 26,
  "TargetDataModelId": 17,
  "GroupVersion": "1.0",
  "Name": "AI-Generated: SIS to Org1 LIF",
  "Description": "Auto-generated field mappings by AI Mapping Agent",
  "Contributor": "AI Mapping Agent",
  "ContributorOrganization": "LIF AI Tools"
}
```

**Response** — `TransformationGroupDTO`:

```json
{
  "Id": 99,
  "SourceDataModelId": 26,
  "TargetDataModelId": 17,
  "SourceDataModelName": "SIS Source Schema",
  "TargetDataModelName": "Org1 LIF",
  "Name": "AI-Generated: SIS to Org1 LIF",
  "GroupVersion": "1.0",
  "Description": "Auto-generated field mappings by AI Mapping Agent",
  "Contributor": "AI Mapping Agent",
  "ContributorOrganization": "LIF AI Tools",
  ...
}
```

### 5.2 Step 2: Bulk-Add Transformations

```
POST {MDR_BASE_URL}/transformation_groups/add_transformation/{group_id}
Content-Type: application/json
Authorization: Bearer {jwt_token}
```

**Request body** — `List[CreateTransformationWithTransformationGroupDTO]`:

```json
[
  {
    "Name": "Map user.firstName -> Person.Name.firstName",
    "Expression": "user.firstName",
    "ExpressionLanguage": "JSONata",
    "Notes": "AI confidence: 0.98 — Direct match - first name",
    "Contributor": "AI Mapping Agent",
    "SourceAttributes": [
      {
        "AttributeType": "Source",
        "EntityIdPath": "101,-501"
      }
    ],
    "TargetAttribute": {
      "AttributeType": "Target",
      "EntityIdPath": "1,2,-42"
    }
  },
  {
    "Name": "Map user.lastName -> Person.Name.lastName",
    "Expression": "user.lastName",
    "ExpressionLanguage": "JSONata",
    "Notes": "AI confidence: 0.98 — Direct match - last name",
    "Contributor": "AI Mapping Agent",
    "SourceAttributes": [
      {
        "AttributeType": "Source",
        "EntityIdPath": "101,-502"
      }
    ],
    "TargetAttribute": {
      "AttributeType": "Target",
      "EntityIdPath": "1,2,-43"
    }
  },
  {
    "Name": "Map user.email -> Person.Contact.emailAddress",
    "Expression": "user.email",
    "ExpressionLanguage": "JSONata",
    "Notes": "AI confidence: 0.95 — Email field match",
    "Contributor": "AI Mapping Agent",
    "SourceAttributes": [
      {
        "AttributeType": "Source",
        "EntityIdPath": "101,-503"
      }
    ],
    "TargetAttribute": {
      "AttributeType": "Target",
      "EntityIdPath": "1,5,-50"
    }
  }
]
```

**Response** — `TransformationGroupDTO` (the updated group):

```json
{
  "Id": 99,
  "SourceDataModelId": 26,
  "TargetDataModelId": 17,
  "Name": "AI-Generated: SIS to Org1 LIF",
  "GroupVersion": "1.0",
  ...
}
```

### 5.3 Full MDR API Reference (Relevant Endpoints)

All endpoints are prefixed with the MDR API base URL.

| Method | Path | Purpose | DTO |
|--------|------|---------|-----|
| `GET` | `/import_export/export/{id}` | Export a data model with all entities, attributes, associations | Returns `DataModelExportDTO` |
| `GET` | `/datamodels/?type={type}` | List data models by type | Returns paginated `DataModelDTO` list |
| `POST` | `/transformation_groups/` | Create a transformation group | `CreateTransformationGroupDTO` |
| `POST` | `/transformation_groups/add_transformation/{group_id}` | Bulk-add transformations to a group | `List[CreateTransformationWithTransformationGroupDTO]` |
| `GET` | `/transformation_groups/exists/by-triplet?sourceId=X&targetId=Y&version=Z` | Check if group already exists | Returns `{ exists: bool, id?: int }` |
| `GET` | `/transformation_groups/{group_id}` | Get all transformations in a group | Returns paginated transformations |
| `DELETE` | `/transformation_groups/{group_id}` | Soft-delete a group | - |
| `POST` | `/login` | Get JWT tokens | `LoginRequest` → `LoginResponse` |

---

## 6. EntityIdPath Format — Detailed Reference

The `EntityIdPath` is the critical link between dot-notation field paths and MDR's internal ID system.

### Format

```
{entity_id_chain},-{attribute_id}
```

- **Positive numbers** = entity IDs (the full ancestor chain from root entity to the owning entity)
- **Negative number** = attribute ID (always the last element, the leaf)
- **Comma-separated**, no spaces
- **No data model ID** in the path; the data model context comes from the TransformationGroup's `SourceDataModelId` / `TargetDataModelId`

### Examples

| Dot Path | EntityIdPath | Breakdown |
|----------|-------------|-----------|
| `Person.Name.firstName` | `1,2,-42` | Person(1) → Name(2) → firstName(-42) |
| `Person.Contact.emailAddress` | `1,5,-50` | Person(1) → Contact(5) → emailAddress(-50) |
| `Person.Contact.Address.addressCity` | `1,5,10,-99` | Person(1) → Contact(5) → Address(10) → addressCity(-99) |
| `student_id` (flat source) | `1001,-2001` | rootEntity(1001) → student_id(-2001) |

### Construction from Export Data

Given the export response:

1. **EntityAttributeAssociation** tells you: attribute 42 belongs to entity 2
2. **EntityAssociation** tells you: entity 2 (Name) is a child of entity 1 (Person)
3. **No further parent** for entity 1 → it's the root
4. **Result**: entity chain=[1, 2], attribute=42 → `"1,2,-42"`

### Depth

For shallow schemas (like many SourceSchemas), paths may be shorter:
- `"1001,-2001"` — rootEntity → attribute (no intermediate nesting)

For deep LIF hierarchies, paths can be longer:
- `"1,5,10,-99"` — Person → Contact → Address → addressCity

---

## 7. Authentication

The agent needs to authenticate with the MDR API. Two options:

### Option A: API Key (recommended for service-to-service)

```
X-API-Key: {predefined_api_key}
```

API keys are configured in the MDR settings. The agent would use a dedicated service key.

### Option B: JWT Token

```
POST {MDR_BASE_URL}/login
Content-Type: application/json

{
  "username": "agent@example.edu",
  "password": "..."
}
```

Response provides `access_token` (30 min) and `refresh_token` (7 days).

---

## 8. Agent Execution Flow — Summary

```
STEP 1: AUTHENTICATE
  POST /login  (or use X-API-Key header)
  → jwt_token

STEP 2: EXPORT SOURCE SCHEMA
  GET /import_export/export/{source_model_id}
  → DataModelExportDTO (source)

STEP 3: EXPORT TARGET SCHEMA
  GET /import_export/export/{target_model_id}
  → DataModelExportDTO (target)

STEP 4: FLATTEN BOTH SCHEMAS
  For each export:
    Parse Entities, Attributes, EntityAssociation, EntityAttributeAssociation
    Build dot-notation paths + carry EntityIdPath + IDs
    Output: flat table (field_path, description, data_type, entity_id, attribute_id, entity_id_path, ...)

STEP 5: AI MAPPING
  Feed source table + target table to LLM
  Output: list of (source_path, target_path, jsonata_expression, source_entity_id_path, target_entity_id_path)

STEP 6: CHECK FOR EXISTING GROUP
  GET /transformation_groups/exists/by-triplet?sourceId={source_id}&targetId={target_id}&version=1.0
  → If exists, decide: skip / delete and recreate / version bump

STEP 7: CREATE TRANSFORMATION GROUP
  POST /transformation_groups/
  Body: { SourceDataModelId, TargetDataModelId, GroupVersion, Name, ... }
  → group_id

STEP 8: BULK-ADD TRANSFORMATIONS
  POST /transformation_groups/add_transformation/{group_id}
  Body: list of transformations with EntityIdPath references
  → Done

STEP 9: VERIFY
  GET /transformation_groups/{group_id}?pagination=false
  → Confirm all transformations were created
```

---

## 9. Data Model Reference (Verified from Source Code)

### EntityDTO (from `components/lif/mdr_dto/entity_dto.py`)

```
Id:                     int | None
Name:                   str              ← Entity display name
UniqueName:             str              ← Canonical identifier
Description:            str | None       ← Used by AI for matching
DataModelId:            int              ← Parent data model
Required:               str | None       ← "Yes" / "No"
Array:                  str | None       ← "Yes" / "No"
Extension:              bool             ← Is this an org extension?
Tags:                   str | None
```

### AttributeDTO (from `components/lif/mdr_dto/attribute_dto.py`)

```
Id:                     int | None
Name:                   str              ← Attribute display name
UniqueName:             str              ← Canonical identifier
Description:            str | None       ← Used by AI for matching
DataModelId:            int              ← Parent data model
DataType:               str | None       ← "string", "integer", "boolean", "date", etc.
ValueSetId:             int | None       ← If enum, references a ValueSet
Required:               str | None       ← "Yes" / "No"
Array:                  str | None       ← "Yes" / "No"
Extension:              bool
Example:                str | None       ← Example value
```

### EntityAssociationDTO (from `components/lif/mdr_dto/entity_association_dto.py`)

```
Id:                     int
ParentEntityId:         int              ← Parent entity in hierarchy
ChildEntityId:          int              ← Child entity in hierarchy
Relationship:           str | None       ← Semantic relationship
Placement:              str | None       ← "Embedded" or "Reference"
```

### EntityAttributeAssociationDTO (from `components/lif/mdr_dto/entity_attribute_association_dto.py`)

```
Id:                     int
EntityId:               int              ← Which entity owns this attribute
AttributeId:            int              ← Which attribute
```

### CreateTransformationWithTransformationGroupDTO (from `components/lif/mdr_dto/transformation_dto.py`)

This is the DTO used for the bulk-add endpoint:

```
Name:                   str | None
Expression:             str              ← REQUIRED — JSONata expression
ExpressionLanguage:     ExpressionLanguageType | None    ← defaults to JSONata
Notes:                  str | None
Alignment:              str | None
Contributor:            str | None
ContributorOrganization: str | None
SourceAttributes:       List[CreateTransformationAttributeDTO]    ← REQUIRED
TargetAttribute:        CreateTransformationAttributeDTO          ← REQUIRED
```

### CreateTransformationAttributeDTO (from `components/lif/mdr_dto/transformation_dto.py`)

```
AttributeId:            int | None       ← No longer used (optional legacy)
EntityId:               int | None       ← Optional
AttributeType:          str              ← REQUIRED — "Source" or "Target"
Notes:                  str | None
EntityIdPath:           str | None       ← The portable ID path (e.g. "1,5,-42")
```

---

## 10. Edge Cases and Considerations

### Multi-source attributes

A single target field can map from **multiple** source fields. The `SourceAttributes` field is a **list**. Example: concatenating first + last name into a display name would have two source attributes.

### OrgLIF exports include BaseLIF

When the target is an OrgLIF, the export will have both `BaseDataModel` (BaseLIF) and `ExtendedDataModel` (org extensions). The agent should:
1. Merge entities/attributes from both into a single table
2. Use the correct `DataModelId` in EntityIdPaths (BaseLIF entities use the BaseLIF model ID, extension entities use the OrgLIF model ID)

### Existing transformation groups

Before creating a new group, check:
```
GET /transformation_groups/exists/by-triplet?sourceId={s}&targetId={t}&version={v}
```
If one exists, either bump the version or delete the old one.

### Expression language

The `ExpressionLanguage` field defaults to `JSONata` if omitted. Other option is `LIF_Pseudo_Code` but JSONata is what the Translator actually executes at runtime.

### Soft deletes

MDR uses soft deletes. Deleted entities/attributes still exist in the database with `Deleted: true`. The export endpoint filters these out, so the agent doesn't need to worry about them.

---

## 11. File References (lif-core source)

| File | What it contains |
|------|-----------------|
| `components/lif/mdr_dto/import_export_dto.py` | Export/import DTO definitions |
| `components/lif/mdr_dto/transformation_dto.py` | All transformation-related DTOs |
| `components/lif/mdr_dto/entity_dto.py` | Entity DTO |
| `components/lif/mdr_dto/attribute_dto.py` | Attribute DTO |
| `components/lif/mdr_dto/entity_association_dto.py` | Entity hierarchy relationships |
| `components/lif/mdr_dto/entity_attribute_association_dto.py` | Entity-to-attribute links |
| `components/lif/mdr_services/import_export_service.py` | Export service implementation |
| `components/lif/mdr_services/transformation_service.py` | Transformation CRUD logic |
| `bases/lif/mdr_restapi/transformation_endpoint.py` | Transformation API routes |
| `bases/lif/mdr_restapi/import_export_endpoints.py` | Export API routes |
| `bases/lif/mdr_restapi/core.py` | Router mounting (prefix paths) |
