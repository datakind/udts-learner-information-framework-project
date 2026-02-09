# AI Mapping Agent — MDR API Contract

Complete API reference for the AI Schema Mapping Agent. Covers every endpoint the agent calls, every field in every request/response, and full mock examples you can use for offline testing.

**Base URL:** `{MDR_BASE_URL}` (e.g. `http://localhost:8000`)

---

## Table of Contents

1. [Authentication](#1-authentication)
2. [List Data Models](#2-list-data-models)
3. [Export Data Model (THE INPUT)](#3-export-data-model)
4. [Check If Transformation Group Exists](#4-check-if-transformation-group-exists)
5. [Create Transformation Group](#5-create-transformation-group)
6. [Bulk-Add Transformations (THE OUTPUT)](#6-bulk-add-transformations)
7. [Verify Results](#7-verify-results)
8. [Using the Real BaseLIF Schema File as Target](#8-using-the-real-baselif-schema-file-as-target)
9. [Complete Mock Dataset](#9-complete-mock-dataset)

---

## 1. Authentication

### POST /login

Get JWT tokens for subsequent API calls.

**Request:**
```http
POST {MDR_BASE_URL}/login
Content-Type: application/json
```

```json
{
  "username": "atsatrian_lifdemo@stateu.edu",
  "password": "liffy4life!"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Login successful",
  "user": {
    "username": "atsatrian_lifdemo@stateu.edu",
    "firstname": "Alan",
    "lastname": "Tsatrian",
    "identifier": "100001",
    "identifier_type": "SCHOOL_ASSIGNED_NUMBER",
    "identifier_type_enum": "SCHOOL_ASSIGNED_NUMBER"
  },
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Token usage:** All subsequent requests include:
```
Authorization: Bearer {access_token}
```

**Alternative:** Use an API key header instead (no login needed):
```
X-API-Key: {predefined_service_key}
```

### POST /refresh-token

Refresh an expired access token.

**Request:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Token lifetimes:** Access = 30 minutes, Refresh = 7 days.

---

## 2. List Data Models

### GET /datamodels/

List all data models. Use this to discover source and target model IDs.

**Request:**
```http
GET {MDR_BASE_URL}/datamodels/?pagination=false
Authorization: Bearer {token}
```

**Query params:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `size` | int | 10 | Items per page |
| `pagination` | bool | true | Set `false` to get all results |
| `level_of_access` | string | null | Filter: `Public`, `Private`, `Internal`, `Restricted` |
| `state` | string | null | Filter: `Draft`, `Work_In_Progress`, `Published`, `Active`, `Inactive` |

**Response (200):**
```json
{
  "total": 4,
  "data": [
    {
      "Id": 1,
      "Name": "LIF Base Model",
      "Description": "Foundation LIF data model",
      "UseConsiderations": null,
      "Type": "BaseLIF",
      "BaseDataModelId": null,
      "Notes": null,
      "DataModelVersion": "1.0",
      "CreationDate": "2024-06-15T00:00:00Z",
      "ActivationDate": "2024-06-15T00:00:00Z",
      "DeprecationDate": null,
      "Contributor": "LIF Steward",
      "ContributorOrganization": "LIF Foundation",
      "State": "Published",
      "Tags": null,
      "Deleted": false
    },
    {
      "Id": 17,
      "Name": "Org1 LIF",
      "Description": "State University org-specific LIF model",
      "UseConsiderations": null,
      "Type": "OrgLIF",
      "BaseDataModelId": 1,
      "Notes": null,
      "DataModelVersion": "1.0",
      "CreationDate": "2024-07-01T00:00:00Z",
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": "Admin",
      "ContributorOrganization": "State University",
      "State": "Active",
      "Tags": null,
      "Deleted": false
    },
    {
      "Id": 26,
      "Name": "ACME SIS",
      "Description": "ACME Student Information System source schema",
      "UseConsiderations": null,
      "Type": "SourceSchema",
      "BaseDataModelId": null,
      "Notes": null,
      "DataModelVersion": "1.0",
      "CreationDate": "2024-08-10T00:00:00Z",
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": "Admin",
      "ContributorOrganization": "State University",
      "State": "Draft",
      "Tags": null,
      "Deleted": false
    }
  ]
}
```

### DataModelDTO — All Fields

| Field | Type | Nullable | Description |
|-------|------|----------|-------------|
| `Id` | int | yes | Unique MDR identifier |
| `Name` | string | no | Display name |
| `Description` | string | yes | Human-readable description |
| `UseConsiderations` | string | yes | Usage notes |
| `Type` | enum | no | `BaseLIF`, `OrgLIF`, `SourceSchema`, `PartnerLIF` |
| `BaseDataModelId` | int | yes | ID of parent BaseLIF (for OrgLIF/PartnerLIF) |
| `Notes` | string | yes | Internal notes |
| `DataModelVersion` | string | yes | Version string (e.g. "1.0") |
| `CreationDate` | datetime | yes | ISO 8601 |
| `ActivationDate` | datetime | yes | ISO 8601 |
| `DeprecationDate` | datetime | yes | ISO 8601 |
| `Contributor` | string | yes | Who created this |
| `ContributorOrganization` | string | yes | Org that created this |
| `State` | enum | yes | `Draft`, `Work_In_Progress`, `Published`, `Active`, `Inactive` |
| `Tags` | string | yes | Comma-separated tags |
| `Deleted` | bool | yes | Soft-delete flag (default false) |

---

## 3. Export Data Model

### GET /import_export/export/{data_model_id}

**This is the primary input to the agent.** Returns the complete data model with all entities, attributes, associations, value sets, and existing transformations.

**Request:**
```http
GET {MDR_BASE_URL}/import_export/export/26
Authorization: Bearer {token}
```

**Response (200) — `DataModelExportDTO`:**

```json
{
  "BaseDataModel": {
    "DataModel": { <DataModelDTO> },
    "Entities": [ <EntityDTO>, ... ],
    "Attributes": [ <AttributeDTO>, ... ],
    "ValueSets": [ <ValueSetExportDTO>, ... ],
    "Transformations": {
      "SourceTransformations": [ <TransformationDTO>, ... ],
      "TargetTransformations": [ <TransformationDTO>, ... ]
    },
    "EntityAssociation": [ <EntityAssociationDTO>, ... ],
    "EntityAttributeAssociation": [ <EntityAttributeAssociationDTO>, ... ],
    "DataModelConstraints": [ <DataModelConstraintsDTO>, ... ]
  },
  "ExtendedDataModel": null
}
```

**Important behavior by model type:**

| Exported Model Type | `BaseDataModel` contains | `ExtendedDataModel` contains |
|---------------------|--------------------------|------------------------------|
| `SourceSchema` | The source schema itself | `null` |
| `BaseLIF` | The base LIF model itself | `null` |
| `OrgLIF` | The parent BaseLIF model | The org-specific extensions |
| `PartnerLIF` | The parent BaseLIF model | The partner extensions |

### EntityDTO — All Fields

| Field | Type | Nullable | Description | Agent uses? |
|-------|------|----------|-------------|-------------|
| `Id` | int | yes | **Entity ID** — needed for EntityIdPath | **YES** |
| `Name` | string | no | Display name (e.g. "Contact") | **YES** |
| `UniqueName` | string | no | Canonical name (e.g. "Contact") | YES |
| `Description` | string | yes | Entity description | YES (for AI context) |
| `UseConsiderations` | string | yes | Usage notes | no |
| `Required` | string | yes | "Yes" or "No" | optional |
| `Array` | string | yes | "Yes" or "No" | optional |
| `SourceModel` | string | yes | Source model reference | no |
| `DataModelId` | int | no | Parent data model ID | **YES** |
| `Notes` | string | yes | Internal notes | no |
| `CreationDate` | datetime | yes | ISO 8601 | no |
| `ActivationDate` | datetime | yes | ISO 8601 | no |
| `DeprecationDate` | datetime | yes | ISO 8601 | no |
| `Contributor` | string | yes | Creator | no |
| `ContributorOrganization` | string | yes | Creator org | no |
| `Extension` | bool | no | Is org extension? (default false) | optional |
| `ExtensionNotes` | string | yes | Extension notes | no |
| `Tags` | string | yes | Comma-separated tags | no |
| `Common` | bool | yes | Common entity flag | no |

### AttributeDTO — All Fields

| Field | Type | Nullable | Description | Agent uses? |
|-------|------|----------|-------------|-------------|
| `Id` | int | yes | **Attribute ID** — needed for EntityIdPath | **YES** |
| `Name` | string | no | Display name (e.g. "addressCity") | **YES** |
| `UniqueName` | string | no | Canonical name (e.g. "addressCity") | YES |
| `Description` | string | yes | Attribute description | **YES** (AI input) |
| `UseConsiderations` | string | yes | Usage notes | no |
| `DataModelId` | int | no | Parent data model ID | **YES** |
| `DataType` | string | yes | "string", "integer", "boolean", "date", etc. | YES |
| `ValueSetId` | int | yes | Links to a ValueSet (for enums) | optional |
| `Required` | string | yes | "Yes" or "No" | optional |
| `Array` | string | yes | "Yes" or "No" | optional |
| `SourceModel` | string | yes | Source model reference | no |
| `Notes` | string | yes | Internal notes | no |
| `CreationDate` | datetime | yes | ISO 8601 | no |
| `ActivationDate` | datetime | yes | ISO 8601 | no |
| `DeprecationDate` | datetime | yes | ISO 8601 | no |
| `Contributor` | string | yes | Creator | no |
| `ContributorOrganization` | string | yes | Creator org | no |
| `Extension` | bool | no | Is org extension? (default false) | no |
| `ExtensionNotes` | string | yes | Extension notes | no |
| `Example` | string | yes | Example value | optional |
| `Common` | bool | yes | Common attribute flag | no |

### EntityAssociationDTO — All Fields

Defines parent-child entity relationships (the hierarchy tree).

| Field | Type | Nullable | Description | Agent uses? |
|-------|------|----------|-------------|-------------|
| `Id` | int | no | Association ID | no |
| `ParentEntityId` | int | no | **Parent entity ID** | **YES** |
| `ChildEntityId` | int | no | **Child entity ID** | **YES** |
| `Relationship` | string | yes | Semantic relationship | no |
| `Placement` | string | yes | "Embedded" or "Reference" | no |
| `Notes` | string | yes | Notes | no |
| `CreationDate` | datetime | yes | ISO 8601 | no |
| `ActivationDate` | datetime | yes | ISO 8601 | no |
| `DeprecationDate` | datetime | yes | ISO 8601 | no |
| `Contributor` | string | yes | Creator | no |
| `ContributorOrganization` | string | yes | Creator org | no |
| `Extension` | bool | no | Is org extension? | no |
| `ExtensionNotes` | string | yes | Extension notes | no |
| `ExtendedByDataModelId` | int | yes | Which OrgLIF added this | no |

### EntityAttributeAssociationDTO — All Fields

Links attributes to entities (which attribute belongs to which entity).

| Field | Type | Nullable | Description | Agent uses? |
|-------|------|----------|-------------|-------------|
| `Id` | int | no | Association ID | no |
| `EntityId` | int | no | **Entity that owns this attribute** | **YES** |
| `AttributeId` | int | no | **The attribute** | **YES** |
| `Notes` | string | yes | Notes | no |
| `CreationDate` | datetime | yes | ISO 8601 | no |
| `ActivationDate` | datetime | yes | ISO 8601 | no |
| `DeprecationDate` | datetime | yes | ISO 8601 | no |
| `Contributor` | string | yes | Creator | no |
| `ContributorOrganization` | string | yes | Creator org | no |
| `ExtendedByDataModelId` | int | yes | Which OrgLIF added this | no |

### ValueSetExportDTO

Contains a value set and all its values. (Future use for enum mapping.)

```json
{
  "ValueSet": {
    "Id": 10,
    "Name": "GenderType",
    "Description": "Gender enumeration",
    "UseConsiderations": null,
    "DataModelId": 17,
    "Notes": null,
    "CreationDate": null,
    "ActivationDate": null,
    "DeprecationDate": null,
    "Contributor": "Admin",
    "ContributorOrganization": "State University",
    "Extension": false,
    "ExtensionNotes": null
  },
  "Values": [
    {
      "Id": 100,
      "ValueSetId": 10,
      "DataModelId": 17,
      "Description": "Male gender",
      "UseConsiderations": null,
      "Value": "Male",
      "ValueName": "Male",
      "OriginalValueId": null,
      "Source": null,
      "Notes": null,
      "CreationDate": null,
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": "Admin",
      "ContributorOrganization": "State University",
      "Extension": false,
      "ExtensionNotes": null
    }
  ]
}
```

### TransformationListDTO

Existing transformations (read-only reference in export — your agent creates new ones).

```json
{
  "SourceTransformations": [],
  "TargetTransformations": []
}
```

### DataModelConstraintsDTO — All Fields

| Field | Type | Nullable | Description |
|-------|------|----------|-------------|
| `Id` | int | yes | Constraint ID |
| `Name` | string | yes | Constraint name |
| `Description` | string | yes | Description |
| `ForDataModelId` | int | no | Which data model |
| `ElementType` | enum | no | `Attribute`, `Entity`, `ValueSet`, `ValueSetValues`, `TransformationsGroup`, `Transformations` |
| `ElementId` | int | no | ID of constrained element |
| `ElementName` | string | yes | Name of constrained element |
| `ConstraintType` | string | yes | Type of constraint |
| `Notes` | string | yes | Notes |
| `CreationDate` | datetime | yes | ISO 8601 |
| `ActivationDate` | datetime | yes | ISO 8601 |
| `DeprecationDate` | datetime | yes | ISO 8601 |
| `Contributor` | string | yes | Creator |
| `ContributorOrganization` | string | yes | Creator org |
| `Deleted` | bool | yes | Soft-delete flag |

---

## 4. Check If Transformation Group Exists

### GET /transformation_groups/exists/by-triplet

Before creating a new group, check if one already exists for the same source+target+version.

**Request:**
```http
GET {MDR_BASE_URL}/transformation_groups/exists/by-triplet?sourceId=26&targetId=17&version=1.0
Authorization: Bearer {token}
```

**Query params:**

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| `sourceId` | int | yes | Source data model ID |
| `targetId` | int | yes | Target data model ID |
| `version` | string | yes | Group version string |
| `include_deleted` | bool | no | Include soft-deleted groups (default true) |

**Response (200) — group does NOT exist:**
```json
{
  "exists": false
}
```

**Response (200) — group EXISTS:**
```json
{
  "exists": true,
  "id": 99,
  "deleted": false
}
```

---

## 5. Create Transformation Group

### POST /transformation_groups/

Create the container for your mappings.

**Request:**
```http
POST {MDR_BASE_URL}/transformation_groups/
Content-Type: application/json
Authorization: Bearer {token}
```

**Request body — `CreateTransformationGroupDTO`:**
```json
{
  "SourceDataModelId": 26,
  "TargetDataModelId": 17,
  "GroupVersion": "1.0",
  "Name": "AI-Generated: ACME SIS to Org1 LIF",
  "Description": "Auto-generated field mappings by AI Mapping Agent",
  "Notes": null,
  "CreationDate": null,
  "ActivationDate": null,
  "DeprecationDate": null,
  "Contributor": "AI Mapping Agent",
  "ContributorOrganization": "LIF AI Tools",
  "Tags": null
}
```

**All fields:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `SourceDataModelId` | int | **yes** | MDR ID of source schema |
| `TargetDataModelId` | int | **yes** | MDR ID of target model |
| `GroupVersion` | string | **yes** | Version string (e.g. "1.0") |
| `Name` | string | no | Display name |
| `Description` | string | no | Description |
| `Notes` | string | no | Internal notes |
| `CreationDate` | datetime | no | ISO 8601 (auto-set if null) |
| `ActivationDate` | datetime | no | ISO 8601 |
| `DeprecationDate` | datetime | no | ISO 8601 |
| `Contributor` | string | no | Who created this |
| `ContributorOrganization` | string | no | Org that created this |
| `Tags` | string | no | Comma-separated tags |

**Response (201) — `TransformationGroupDTO`:**
```json
{
  "Id": 99,
  "SourceDataModelId": 26,
  "TargetDataModelId": 17,
  "SourceDataModelName": "ACME SIS",
  "TargetDataModelName": "Org1 LIF",
  "Name": "AI-Generated: ACME SIS to Org1 LIF",
  "GroupVersion": "1.0",
  "Description": "Auto-generated field mappings by AI Mapping Agent",
  "Notes": null,
  "CreationDate": "2025-01-15T10:30:00Z",
  "ActivationDate": null,
  "DeprecationDate": null,
  "Contributor": "AI Mapping Agent",
  "ContributorOrganization": "LIF AI Tools",
  "Tags": null
}
```

**Save `Id` from the response — you need it for the next call.**

---

## 6. Bulk-Add Transformations

### POST /transformation_groups/add_transformation/{transformation_group_id}

**This is the primary output of the agent.** Sends all field mappings in a single call.

**Request:**
```http
POST {MDR_BASE_URL}/transformation_groups/add_transformation/99
Content-Type: application/json
Authorization: Bearer {token}
```

**Request body — `List[CreateTransformationWithTransformationGroupDTO]`:**

```json
[
  {
    "Name": "Map user.firstName -> Person.Name.firstName",
    "Expression": "user.firstName",
    "ExpressionLanguage": "JSONata",
    "Notes": "AI confidence: 0.98 — Direct first name match",
    "Alignment": null,
    "CreationDate": null,
    "ActivationDate": null,
    "DeprecationDate": null,
    "Contributor": "AI Mapping Agent",
    "ContributorOrganization": "LIF AI Tools",
    "SourceAttributes": [
      {
        "AttributeId": null,
        "EntityId": null,
        "AttributeType": "Source",
        "Notes": null,
        "CreationDate": null,
        "ActivationDate": null,
        "DeprecationDate": null,
        "Contributor": null,
        "ContributorOrganization": null,
        "EntityIdPath": "101,-501"
      }
    ],
    "TargetAttribute": {
      "AttributeId": null,
      "EntityId": null,
      "AttributeType": "Target",
      "Notes": null,
      "CreationDate": null,
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": null,
      "ContributorOrganization": null,
      "EntityIdPath": "1,2,-42"
    }
  },
  {
    "Name": "Map user.lastName -> Person.Name.lastName",
    "Expression": "user.lastName",
    "ExpressionLanguage": "JSONata",
    "Notes": "AI confidence: 0.98 — Direct last name match",
    "Alignment": null,
    "Contributor": "AI Mapping Agent",
    "ContributorOrganization": "LIF AI Tools",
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
    "ContributorOrganization": "LIF AI Tools",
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

### CreateTransformationWithTransformationGroupDTO — All Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `Name` | string | no | Mapping display name |
| `Expression` | string | **yes** | **JSONata expression** |
| `ExpressionLanguage` | enum | no | `JSONata` (default) or `LIF_Pseudo_Code` |
| `Notes` | string | no | Internal notes (good place for AI confidence) |
| `Alignment` | string | no | Alignment notes |
| `CreationDate` | datetime | no | ISO 8601 |
| `ActivationDate` | datetime | no | ISO 8601 |
| `DeprecationDate` | datetime | no | ISO 8601 |
| `Contributor` | string | no | Who created this |
| `ContributorOrganization` | string | no | Org that created this |
| `SourceAttributes` | list | **yes** | **List of source attribute references** (usually 1, can be many) |
| `TargetAttribute` | object | **yes** | **Single target attribute reference** |

### CreateTransformationAttributeDTO — All Fields

Used inside both `SourceAttributes` (list) and `TargetAttribute` (single).

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `AttributeId` | int | no | Legacy field — no longer used, pass `null` |
| `EntityId` | int | no | Optional direct entity reference |
| `AttributeType` | string | **yes** | **Must be `"Source"` or `"Target"`** |
| `Notes` | string | no | Notes |
| `CreationDate` | datetime | no | ISO 8601 |
| `ActivationDate` | datetime | no | ISO 8601 |
| `DeprecationDate` | datetime | no | ISO 8601 |
| `Contributor` | string | no | Creator |
| `ContributorOrganization` | string | no | Creator org |
| `EntityIdPath` | string | no | **Portable ID path** (e.g. `"101,-501"`) |

**Minimal valid `SourceAttributes` entry:**
```json
{
  "AttributeType": "Source",
  "EntityIdPath": "101,-501"
}
```

**Minimal valid `TargetAttribute`:**
```json
{
  "AttributeType": "Target",
  "EntityIdPath": "1,2,-42"
}
```

### Response (201) — `TransformationGroupDTO`

Returns the updated transformation group (same shape as create response):

```json
{
  "Id": 99,
  "SourceDataModelId": 26,
  "TargetDataModelId": 17,
  "SourceDataModelName": "ACME SIS",
  "TargetDataModelName": "Org1 LIF",
  "Name": "AI-Generated: ACME SIS to Org1 LIF",
  "GroupVersion": "1.0",
  "Description": "Auto-generated field mappings by AI Mapping Agent",
  "Notes": null,
  "CreationDate": "2025-01-15T10:30:00Z",
  "ActivationDate": null,
  "DeprecationDate": null,
  "Contributor": "AI Mapping Agent",
  "ContributorOrganization": "LIF AI Tools",
  "Tags": null
}
```

---

## 7. Verify Results

### GET /transformation_groups/{transformation_group_id}

Retrieve all transformations in the group to confirm they were created.

**Request:**
```http
GET {MDR_BASE_URL}/transformation_groups/99?pagination=false
Authorization: Bearer {token}
```

**Query params:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `size` | int | 10 | Items per page |
| `pagination` | bool | true | Set `false` to get all |

**Response (200):**
```json
{
  "total": 3,
  "data": [
    {
      "Id": 201,
      "TransformationGroupId": 99,
      "Name": "Map user.firstName -> Person.Name.firstName",
      "Expression": "user.firstName",
      "ExpressionLanguage": "JSONata",
      "Notes": "AI confidence: 0.98 — Direct first name match",
      "Alignment": null,
      "CreationDate": "2025-01-15T10:30:01Z",
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": "AI Mapping Agent",
      "ContributorOrganization": "LIF AI Tools",
      "SourceAttributes": [
        {
          "AttributeId": 501,
          "EntityId": null,
          "AttributeName": "firstName",
          "AttributeType": "Source",
          "Notes": null,
          "CreationDate": null,
          "ActivationDate": null,
          "DeprecationDate": null,
          "Contributor": null,
          "ContributorOrganization": null,
          "EntityIdPath": "101,-501"
        }
      ],
      "TargetAttribute": {
        "AttributeId": 42,
        "EntityId": null,
        "AttributeName": "firstName",
        "AttributeType": "Target",
        "Notes": null,
        "CreationDate": null,
        "ActivationDate": null,
        "DeprecationDate": null,
        "Contributor": null,
        "ContributorOrganization": null,
        "EntityIdPath": "1,2,-42"
      }
    },
    {
      "Id": 202,
      "TransformationGroupId": 99,
      "Name": "Map user.lastName -> Person.Name.lastName",
      "Expression": "user.lastName",
      "ExpressionLanguage": "JSONata",
      "Notes": "AI confidence: 0.98 — Direct last name match",
      "Alignment": null,
      "CreationDate": "2025-01-15T10:30:01Z",
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": "AI Mapping Agent",
      "ContributorOrganization": "LIF AI Tools",
      "SourceAttributes": [
        {
          "AttributeId": 502,
          "EntityId": null,
          "AttributeName": "lastName",
          "AttributeType": "Source",
          "Notes": null,
          "CreationDate": null,
          "ActivationDate": null,
          "DeprecationDate": null,
          "Contributor": null,
          "ContributorOrganization": null,
          "EntityIdPath": "101,-502"
        }
      ],
      "TargetAttribute": {
        "AttributeId": 43,
        "EntityId": null,
        "AttributeName": "lastName",
        "AttributeType": "Target",
        "Notes": null,
        "CreationDate": null,
        "ActivationDate": null,
        "DeprecationDate": null,
        "Contributor": null,
        "ContributorOrganization": null,
        "EntityIdPath": "1,2,-43"
      }
    },
    {
      "Id": 203,
      "TransformationGroupId": 99,
      "Name": "Map user.email -> Person.Contact.emailAddress",
      "Expression": "user.email",
      "ExpressionLanguage": "JSONata",
      "Notes": "AI confidence: 0.95 — Email field match",
      "Alignment": null,
      "CreationDate": "2025-01-15T10:30:01Z",
      "ActivationDate": null,
      "DeprecationDate": null,
      "Contributor": "AI Mapping Agent",
      "ContributorOrganization": "LIF AI Tools",
      "SourceAttributes": [
        {
          "AttributeId": 503,
          "EntityId": null,
          "AttributeName": "email",
          "AttributeType": "Source",
          "Notes": null,
          "CreationDate": null,
          "ActivationDate": null,
          "DeprecationDate": null,
          "Contributor": null,
          "ContributorOrganization": null,
          "EntityIdPath": "101,-503"
        }
      ],
      "TargetAttribute": {
        "AttributeId": 50,
        "EntityId": null,
        "AttributeName": "emailAddress",
        "AttributeType": "Target",
        "Notes": null,
        "CreationDate": null,
        "ActivationDate": null,
        "DeprecationDate": null,
        "Contributor": null,
        "ContributorOrganization": null,
        "EntityIdPath": "1,5,-50"
      }
    }
  ]
}
```

### TransformationDTO — All Fields (Response Only)

| Field | Type | Nullable | Description |
|-------|------|----------|-------------|
| `Id` | int | yes | Transformation ID (assigned by MDR) |
| `TransformationGroupId` | int | yes | Parent group ID |
| `Name` | string | yes | Display name |
| `Expression` | string | yes | JSONata expression |
| `ExpressionLanguage` | enum | yes | `JSONata` or `LIF_Pseudo_Code` |
| `Notes` | string | yes | Notes |
| `Alignment` | string | yes | Alignment notes |
| `CreationDate` | datetime | yes | ISO 8601 |
| `ActivationDate` | datetime | yes | ISO 8601 |
| `DeprecationDate` | datetime | yes | ISO 8601 |
| `Contributor` | string | yes | Creator |
| `ContributorOrganization` | string | yes | Creator org |
| `SourceAttributes` | list | yes | List of `TransformationAttributeDTO` |
| `TargetAttribute` | object | yes | Single `TransformationAttributeDTO` |

### TransformationAttributeDTO — All Fields (Response Only)

| Field | Type | Nullable | Description |
|-------|------|----------|-------------|
| `AttributeId` | int | no | MDR attribute ID (resolved from EntityIdPath) |
| `EntityId` | int | yes | MDR entity ID |
| `AttributeName` | string | yes | Attribute name (populated by service) |
| `AttributeType` | string | no | `"Source"` or `"Target"` |
| `Notes` | string | yes | Notes |
| `CreationDate` | datetime | yes | ISO 8601 |
| `ActivationDate` | datetime | yes | ISO 8601 |
| `DeprecationDate` | datetime | yes | ISO 8601 |
| `Contributor` | string | yes | Creator |
| `ContributorOrganization` | string | yes | Creator org |
| `EntityIdPath` | string | yes | Portable ID path |

---

## 8. Using the Real BaseLIF Schema File as Target

Instead of fabricated mock data for the target, you can use the **actual BaseLIF OpenAPI schema** shipped with lif-core. Copy this file into your project:

```
openapi_constrained_with_interactions.json
```

**Source location in lif-core:** `components/lif/mdr_client/resources/openapi_constrained_with_interactions.json`

This is the real schema used in production — 8,639 lines, 210 leaf attributes under Person, with real MDR IDs.

### File Format

This is NOT the same shape as the MDR export API response (`DataModelExportDTO`). It's an OpenAPI 3.0.0 document where entities are nested objects and attributes are leaf properties with embedded metadata. But it contains **all the same information** — you just parse it differently.

**Structure:**
```json
{
  "openapi": "3.0.0",
  "info": { "title": "Machine-Readable Schema for StateU LIF", "version": "1.0" },
  "components": {
    "schemas": {
      "Person": {
        "type": "array",
        "properties": {
          "Name": {
            "type": "array",
            "properties": {
              "firstName": {
                "Id": 470,
                "Name": "firstName",
                "UniqueName": "Person.Name.firstName",
                "Description": "The full legal first name ...",
                "DataModelId": 1,
                "DataType": "string",
                ...
              }
            }
          },
          "Contact": { ... },
          "CredentialAward": { ... },
          ...
        }
      },
      "Credential": { ... },
      "Course": { ... },
      ...
    }
  }
}
```

### How to Flatten This File Into the Agent's Target Table

Each leaf attribute already has `Id`, `Name`, `UniqueName`, `Description`, `DataModelId`, and `DataType` embedded directly. The `UniqueName` field IS the dot-notation path (e.g., `Person.Name.firstName`).

**Algorithm:**

```
1. Load the JSON file
2. Walk components.schemas recursively
3. At each node:
   - If the node has an "Id" field → it's a leaf attribute
     - field_path   = node["UniqueName"]           (e.g., "Person.Name.firstName")
     - description  = node["Description"]
     - data_type    = node["DataType"]
     - attribute_id = node["Id"]                    (e.g., 470)
     - data_model_id = node["DataModelId"]          (e.g., 1)
   - If the node has "properties" but no "Id" → it's an entity, recurse into it

4. For EntityIdPath, you need the parent entity's ID.
   The entity itself does NOT have an "Id" field in this format — entities are just
   nested object keys. But the attribute's UniqueName gives you the path, and the
   DataModelId is always 1 (BaseLIF).
```

**The entity ID problem:** This OpenAPI file has attribute IDs but NOT entity IDs (entities are just nested JSON keys, not rows with IDs). To build a complete EntityIdPath you would need entity IDs from the MDR database.

**Current solution:** The agent uses a pre-generated `data/lif_target_export.json` file in `DataModelExportDTO` format (generated by `scripts/convert-target-schema.ts` from this OpenAPI file). That file provides mock entity IDs, entity associations, and entity-attribute associations, enabling full EntityIdPath construction. When going live, the real export API returns the same structure with real IDs.

The OpenAPI file remains useful as a reference for the full attribute catalog with descriptions:

| Column | Source in OpenAPI file | Example |
|--------|----------------------|---------|
| `field_path` | `UniqueName` | `Person.Name.firstName` |
| `description` | `Description` | `The full legal first name...` |
| `data_type` | `DataType` | `string` |
| `attribute_id` | `Id` | `1284` |
| `data_model_id` | `DataModelId` | `1` |

### Real Attribute Sample (first 20 from the file)

These are actual attributes from the file with real MDR IDs:

| UniqueName (field_path) | Id | DataType | Description |
|-------------------------|----|----------|-------------|
| Person.Name.firstName | 1284 | string | The full legal first name... |
| Person.Name.lastName | 1285 | string | The full legal last name... |
| Person.Name.identifier | 1937 | string | Primary key identifier for Name entity |
| Person.Contact.Address.addressCity | 1309 | string | City of primary address |
| Person.Contact.Address.addressState | 1310 | string | State or province |
| Person.Contact.Address.addressPostalCode | 1311 | string | Postal code |
| Person.Contact.Address.addressStreet | 1307 | string | Street address |
| Person.Contact.Email.emailAddress | 1288 | string | Email address |
| Person.Contact.Email.emailAddressType | 1289 | string | Type of email address |
| Person.Contact.Telephone.telephoneNumber | 1340 | string | Telephone number |
| Person.Identifier.identifier | 1290 | string | Person identifier value |
| Person.Identifier.identifierType | 1291 | string | Type of identifier |
| Person.CourseLearningExperience.identifier | 556 | string | Primary key identifier... |
| Person.CourseLearningExperience.startDate | 561 | string | Date enrollment status began... |
| Person.CourseLearningExperience.endDate | 562 | string | Date enrollment status ended... |
| Person.CourseLearningExperience.name | 1921 | string | Course name |
| Person.CredentialAward.identifier | 833 | string | Primary key identifier... |
| Person.CredentialAward.awardIssueDate | 836 | string | Date the credential was awarded |
| Person.CredentialAward.selfAsserted | 857 | boolean | If True, credential is self-asserted |
| Person.EmploymentLearningExperience.identifier | 1132 | string | Primary key identifier... |
| Person.EmploymentLearningExperience.name | 1133 | string | Name of the position |

**Total: 210 leaf attributes across 9 top-level schemas (Person, Credential, Course, RemunerationPackage, Assessment, Position, OrganizationCode, OperationalStatus, Program). Person alone has 11 sub-entities.**

### Top-Level Entity Structure

```
Person
├── CourseLearningExperience  (13 attrs/children, includes RefCourse, RefCredentialAward refs)
├── CredentialAward           (24 attrs/children, includes Identity, InstanceOfRefCredential)
├── EmploymentLearningExperience (13 attrs/children)
├── Name                      (6 attrs)
├── Proficiency               (7 attrs/children)
├── Contact                   (10 attrs/children, includes Address, Email, Telephone)
├── Identifier                (6 attrs)
├── EmploymentPreferences     (3 attrs)
├── Narrative                 (6 attrs)
├── PositionPreferences       (11 attrs/children)
└── Interactions              (15 attrs)

Credential                    (standalone root entity)
Course                        (standalone root entity)
RemunerationPackage           (standalone root entity)
Assessment                    (standalone root entity)
Position                      (standalone root entity)
OrganizationCode              (standalone root entity)
OperationalStatus             (standalone root entity)
Program                       (standalone root entity)
```

---

## 9. Complete Mock Dataset

A self-consistent mock dataset you can use for offline development and testing. Uses fabricated IDs for the source schema, while the target can use real IDs from the OpenAPI file above.

### Mock Source Schema (ACME SIS, ID=26)

**DataModel:**
```json
{
  "Id": 26,
  "Name": "ACME SIS",
  "Type": "SourceSchema",
  "DataModelVersion": "1.0",
  "Description": "ACME Student Information System"
}
```

**Entities:**
```json
[
  { "Id": 101, "Name": "user",    "UniqueName": "user",    "Description": "User record",              "DataModelId": 26 },
  { "Id": 102, "Name": "details", "UniqueName": "details", "Description": "User detail information",  "DataModelId": 26 },
  { "Id": 103, "Name": "address", "UniqueName": "address", "Description": "User address",             "DataModelId": 26 },
  { "Id": 104, "Name": "enrollment", "UniqueName": "enrollment", "Description": "Course enrollment", "DataModelId": 26 }
]
```

**Attributes:**
```json
[
  { "Id": 501, "Name": "firstName",  "UniqueName": "firstName",  "Description": "First or given name",        "DataType": "string", "DataModelId": 26 },
  { "Id": 502, "Name": "lastName",   "UniqueName": "lastName",   "Description": "Last or family name",        "DataType": "string", "DataModelId": 26 },
  { "Id": 503, "Name": "email",      "UniqueName": "email",      "Description": "Primary email address",      "DataType": "string", "DataModelId": 26 },
  { "Id": 510, "Name": "city",       "UniqueName": "city",       "Description": "City of primary address",    "DataType": "string", "DataModelId": 26 },
  { "Id": 511, "Name": "state",      "UniqueName": "state",      "Description": "State or province code",     "DataType": "string", "DataModelId": 26 },
  { "Id": 512, "Name": "zip",        "UniqueName": "zip",        "Description": "Postal / ZIP code",          "DataType": "string", "DataModelId": 26 },
  { "Id": 520, "Name": "courseName", "UniqueName": "courseName", "Description": "Name of enrolled course",    "DataType": "string", "DataModelId": 26 },
  { "Id": 521, "Name": "startDate",  "UniqueName": "startDate",  "Description": "Course start date",          "DataType": "string", "DataModelId": 26 }
]
```

**EntityAssociation (hierarchy):**
```json
[
  { "Id": 1, "ParentEntityId": 101, "ChildEntityId": 102, "Placement": "Embedded" },
  { "Id": 2, "ParentEntityId": 102, "ChildEntityId": 103, "Placement": "Embedded" },
  { "Id": 3, "ParentEntityId": 101, "ChildEntityId": 104, "Placement": "Embedded" }
]
```

This gives the hierarchy:
```
user (101)
├── details (102)
│   └── address (103)
└── enrollment (104)
```

**EntityAttributeAssociation (which attr belongs where):**
```json
[
  { "Id": 1, "EntityId": 101, "AttributeId": 501 },
  { "Id": 2, "EntityId": 101, "AttributeId": 502 },
  { "Id": 3, "EntityId": 101, "AttributeId": 503 },
  { "Id": 4, "EntityId": 103, "AttributeId": 510 },
  { "Id": 5, "EntityId": 103, "AttributeId": 511 },
  { "Id": 6, "EntityId": 103, "AttributeId": 512 },
  { "Id": 7, "EntityId": 104, "AttributeId": 520 },
  { "Id": 8, "EntityId": 104, "AttributeId": 521 }
]
```

**Resulting flat table (what the agent builds):**

| field_path | description | data_type | entity_id | attribute_id | entity_id_path |
|------------|-------------|-----------|-----------|-------------|----------------|
| user.firstName | First or given name | string | 101 | 501 | 101,-501 |
| user.lastName | Last or family name | string | 101 | 502 | 101,-502 |
| user.email | Primary email address | string | 101 | 503 | 101,-503 |
| user.details.address.city | City of primary address | string | 103 | 510 | 101,102,103,-510 |
| user.details.address.state | State or province code | string | 103 | 511 | 101,102,103,-511 |
| user.details.address.zip | Postal / ZIP code | string | 103 | 512 | 101,102,103,-512 |
| user.enrollment.courseName | Name of enrolled course | string | 104 | 520 | 101,104,-520 |
| user.enrollment.startDate | Course start date | string | 104 | 521 | 101,104,-521 |

---

### Mock Target Model (Org1 LIF, ID=17)

**DataModel:**
```json
{
  "Id": 17,
  "Name": "Org1 LIF",
  "Type": "OrgLIF",
  "BaseDataModelId": 1,
  "DataModelVersion": "1.0",
  "Description": "State University org LIF model"
}
```

**Entities:**
```json
[
  { "Id": 1, "Name": "Person",     "UniqueName": "Person",     "Description": "Root person entity",     "DataModelId": 17 },
  { "Id": 2, "Name": "Name",       "UniqueName": "Name",       "Description": "Person name",            "DataModelId": 17 },
  { "Id": 5, "Name": "Contact",    "UniqueName": "Contact",    "Description": "Contact information",    "DataModelId": 17 },
  { "Id": 8, "Name": "Enrollment", "UniqueName": "Enrollment", "Description": "Course enrollment",      "DataModelId": 17 }
]
```

**Attributes:**
```json
[
  { "Id": 42, "Name": "firstName",       "UniqueName": "firstName",       "Description": "First or given name",       "DataType": "string", "DataModelId": 17 },
  { "Id": 43, "Name": "lastName",        "UniqueName": "lastName",        "Description": "Last or family name",       "DataType": "string", "DataModelId": 17 },
  { "Id": 50, "Name": "emailAddress",    "UniqueName": "emailAddress",    "Description": "Primary email contact",     "DataType": "string", "DataModelId": 17 },
  { "Id": 51, "Name": "addressCity",     "UniqueName": "addressCity",     "Description": "City of residence",         "DataType": "string", "DataModelId": 17 },
  { "Id": 52, "Name": "addressState",    "UniqueName": "addressState",    "Description": "State or province",         "DataType": "string", "DataModelId": 17 },
  { "Id": 53, "Name": "postalCode",      "UniqueName": "postalCode",      "Description": "Postal or ZIP code",        "DataType": "string", "DataModelId": 17 },
  { "Id": 60, "Name": "courseName",      "UniqueName": "courseName",      "Description": "Name of the course",        "DataType": "string", "DataModelId": 17 },
  { "Id": 61, "Name": "courseStartDate", "UniqueName": "courseStartDate", "Description": "Start date of enrollment",  "DataType": "string", "DataModelId": 17 }
]
```

**EntityAssociation (hierarchy):**
```json
[
  { "Id": 10, "ParentEntityId": 1, "ChildEntityId": 2, "Placement": "Embedded" },
  { "Id": 11, "ParentEntityId": 1, "ChildEntityId": 5, "Placement": "Embedded" },
  { "Id": 12, "ParentEntityId": 1, "ChildEntityId": 8, "Placement": "Embedded" }
]
```

Hierarchy:
```
Person (1)
├── Name (2)
├── Contact (5)
└── Enrollment (8)
```

**EntityAttributeAssociation:**
```json
[
  { "Id": 20, "EntityId": 2, "AttributeId": 42 },
  { "Id": 21, "EntityId": 2, "AttributeId": 43 },
  { "Id": 22, "EntityId": 5, "AttributeId": 50 },
  { "Id": 23, "EntityId": 5, "AttributeId": 51 },
  { "Id": 24, "EntityId": 5, "AttributeId": 52 },
  { "Id": 25, "EntityId": 5, "AttributeId": 53 },
  { "Id": 26, "EntityId": 8, "AttributeId": 60 },
  { "Id": 27, "EntityId": 8, "AttributeId": 61 }
]
```

**Resulting flat table:**

| field_path | description | data_type | entity_id | attribute_id | entity_id_path |
|------------|-------------|-----------|-----------|-------------|----------------|
| Person.Name.firstName | First or given name | string | 2 | 42 | 1,2,-42 |
| Person.Name.lastName | Last or family name | string | 2 | 43 | 1,2,-43 |
| Person.Contact.emailAddress | Primary email contact | string | 5 | 50 | 1,5,-50 |
| Person.Contact.addressCity | City of residence | string | 5 | 51 | 1,5,-51 |
| Person.Contact.addressState | State or province | string | 5 | 52 | 1,5,-52 |
| Person.Contact.postalCode | Postal or ZIP code | string | 5 | 53 | 1,5,-53 |
| Person.Enrollment.courseName | Name of the course | string | 8 | 60 | 1,8,-60 |
| Person.Enrollment.courseStartDate | Start date of enrollment | string | 8 | 61 | 1,8,-61 |

---

### Mock AI Mapping Output

The expected output from the AI mapper, ready for injection:

| source_field_path | target_field_path | expression | source_entity_id_path | target_entity_id_path | confidence |
|-------------------|-------------------|------------|----------------------|----------------------|------------|
| user.firstName | Person.Name.firstName | user.firstName | 101,-501 | 1,2,-42 | 0.98 |
| user.lastName | Person.Name.lastName | user.lastName | 101,-502 | 1,2,-43 | 0.98 |
| user.email | Person.Contact.emailAddress | user.email | 101,-503 | 1,5,-50 | 0.95 |
| user.details.address.city | Person.Contact.addressCity | user.details.address.city | 101,102,103,-510 | 1,5,-51 | 0.97 |
| user.details.address.state | Person.Contact.addressState | user.details.address.state | 101,102,103,-511 | 1,5,-52 | 0.97 |
| user.details.address.zip | Person.Contact.postalCode | user.details.address.zip | 101,102,103,-512 | 1,5,-53 | 0.96 |
| user.enrollment.courseName | Person.Enrollment.courseName | user.enrollment.courseName | 101,104,-520 | 1,8,-60 | 0.94 |
| user.enrollment.startDate | Person.Enrollment.courseStartDate | user.enrollment.startDate | 101,104,-521 | 1,8,-61 | 0.90 |

---

### EntityIdPath Construction Reference

**Format:** `{entity_id_chain},-{attribute_id}`

- Positive numbers = entity IDs (full ancestor chain from root to owning entity)
- Negative number = attribute ID (always last, the leaf)
- **No data model ID** in the path; data model context comes from the TransformationGroup's `SourceDataModelId` / `TargetDataModelId`

**How to build it from export data:**

```
Given: attribute_id=510, entity_id=103 (address)

1. EntityAttributeAssociation says: attribute 510 belongs to entity 103
2. EntityAssociation says: entity 103 (address) is child of entity 102 (details)
3. EntityAssociation says: entity 102 (details) is child of entity 101 (user)
4. No further parent for entity 101 → it's the root

Entity chain (root to leaf): 101 → 102 → 103

Result: "101,102,103,-510"
```

**Note:** The EntityIdPath includes the **full entity ancestor chain** from root to the owning entity, followed by the negated attribute ID. For shallow schemas (e.g., flat SourceSchemas), the path may be just `{rootEntity},-{attrId}`.
