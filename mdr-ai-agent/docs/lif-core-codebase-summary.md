  ---
  LIF Core - Complete Codebase Analysis

  What Is LIF?

  LIF (Learner Information Framework) is a modular platform for aggregating
  learner information from heterogeneous data sources into a single, unified,
  person-centric data record. Think of it as a data integration hub for
  educational institutions — it pulls student data from SIS systems, LMS
  platforms, credential authorities, and other sources, normalizes everything
  into one hierarchical JSON record per learner, and exposes it through
  GraphQL/REST APIs.

  Current state: Release 1 (v0.1.0), foundational but functional. Apache 2.0
  licensed.

  ---
  Architecture at a Glance

                      ┌─────────────┐     ┌──────────────┐
                      │  MDR Frontend│     │ Advisor Chat │
                      │  (React UI)  │     │  (React UI)  │
                      └──────┬───────┘     └──────┬───────┘
                             │                     │
                      ┌──────▼───────┐     ┌──────▼───────┐
                      │   MDR API    │     │  Advisor API │
                      │  (FastAPI)   │     │ (LangChain)  │
                      └──────┬───────┘     └──────┬───────┘
                             │                     │
      ┌──────────────────────┼─────────────────────┼────────────────┐
      │                      │                     │                │
  ┌───▼────┐  ┌──────────────▼──┐  ┌───────────┐  │  ┌─────────────▼──┐
  │GraphQL │  │ Query Planner   │  │  Query     │  │  │ Semantic Search│
  │  API   │──▶ (orchestrates)  │──▶  Cache     │  │  │  MCP Server    │
  └────────┘  └────────┬────────┘  │ (MongoDB)  │  │  └────────────────┘
                       │           └─────────────┘  │
                ┌──────▼────────┐                   │
                │ Orchestrator  │                   │
                │   (Dagster)   │                   │
                └──────┬────────┘                   │
             ┌─────────┼──────────┐                 │
       ┌─────▼──┐  ┌───▼────┐  ┌─▼──────────┐      │
       │Adapter │  │Adapter │  │ Adapter    │      │
       │(LIF)   │  │(REST)  │  │ (custom)   │      │
       └────────┘  └───┬────┘  └────────────┘      │
                       │                            │
                ┌──────▼────────┐                   │
                │  Translator   │◄──────────────────┘
                │  (JSONata)    │    (fetches schemas/mappings)
                └───────────────┘

  ---
  The Monorepo: Polylith Architecture

  This is a Python Polylith monorepo — a structured way to organize code into
  reusable building blocks:
  Layer: Components
  Path: components/lif/
  Purpose: Reusable business logic modules
  Count: 34+
  ────────────────────────────────────────
  Layer: Bases
  Path: bases/lif/
  Purpose: API entry points wrapping components
  Count: 13
  ────────────────────────────────────────
  Layer: Projects
  Path: projects/
  Purpose: Deployable Docker services
  Count: 20+
  ────────────────────────────────────────
  Layer: Frontends
  Path: frontends/
  Purpose: React UIs
  Count: 2
  Namespace: Everything lives under lif.* (e.g., lif.query_planner_service,
  lif.mdr_services).

  Tech stack: Python 3.13, FastAPI, Dagster, LangChain/LangGraph, MongoDB,
  PostgreSQL (via SQLAlchemy/SQLModel), Strawberry GraphQL, JSONata, MCP,
  Sentence Transformers.

  ---
  The 9 Core Services

  1. MDR API (Metadata Repository)

  The brain of the system. Stores all data model definitions, entity/attribute
  schemas, transformation rules, and value set mappings.

  - Path: bases/lif/mdr_restapi/ + components/lif/mdr_services/
  - DB: PostgreSQL (async via SQLAlchemy)
  - Auth: JWT + API Keys (dual auth)
  - Endpoints: CRUD for data models, entities, attributes, value sets,
  transformations, import/export

  2. Query Planner

  The coordinator. Receives queries, checks cache, plans which sources to hit,
  submits jobs to the orchestrator, and processes results.

  - Path: components/lif/query_planner_service/
  - Key config: information_sources_config.yml defines available data sources
  - Supports: Sync queries (with polling) and async queries

  3. Query Cache

  The persistence layer. MongoDB-backed cache that stores and retrieves LIF
  records, handles fragment merging.

  - Path: components/lif/query_cache_service/
  - DB: MongoDB
  - Uses: Composer component to merge fragments into complete records

  4. Orchestrator

  The job manager. Submits data collection jobs to Dagster and tracks their
  status.

  - Path: components/lif/orchestrator_service/ +
  components/lif/orchestrator_clients/
  - Pluggable: Factory pattern supports Dagster (built-in), could support
  Airflow

  5. Translator

  The schema transformer. Converts data from source format to LIF format using
  JSONata expressions defined in MDR.

  - Path: components/lif/translator/
  - Flow: Fetches schemas + mappings from MDR → validates input → applies
  JSONata → validates output

  6. GraphQL API

  The query interface. Dynamically generates a GraphQL schema from MDR at
  startup.

  - Path: bases/lif/api_graphql/
  - Framework: Strawberry GraphQL

  7. Advisor API

  The AI layer. LangChain-based agent for natural language querying of learner
  data.

  - Path: bases/lif/advisor_restapi/ + components/lif/langchain_agent/
  - LLM: OpenAI GPT-4 family
  - Pattern: LangGraph ReAct agent with MCP tool access

  8. Identity Mapper

  Cross-system identity resolution. Maps learner IDs across different source
  systems.

  - Path: bases/lif/identity_mapper_restapi/
  - Status: Implemented but incomplete (not used in demo)

  9. Semantic Search MCP Server

  AI tool access. Exposes LIF data querying as MCP tools for AI assistants
  (Claude, Cursor, etc.).

  - Path: bases/lif/semantic_search_mcp_server/
  - Uses: Sentence Transformers for embeddings, FastMCP for protocol

  ---
  The Data Model

  Core Concept: Person-Centric Hierarchy

  Everything revolves around a Person as the root entity. All data hangs off
  this root in a tree structure:

  Person (root)
  ├── Identifier (SSN, student ID, etc.)
  ├── Name
  ├── Contact
  ├── Enrollment
  │   ├── Course
  │   │   └── Grade
  │   └── Program
  ├── CredentialAward
  │   └── Credential
  ├── EmploymentLearningExperience
  └── ... (extensible)

  Four Data Model Types
  Type: BaseLIF
  Purpose: Foundation model maintained by LIF steward. One per system.
  ────────────────────────────────────────
  Type: OrgLIF
  Purpose: Organization-specific model derived from BaseLIF. Can
    extend/constrain.
  ────────────────────────────────────────
  Type: SourceSchema
  Purpose: External data source's native schema (e.g., your SIS's JSON format).
  ────────────────────────────────────────
  Type: PartnerLIF
  Purpose: Subset of an org's model declared as shareable with partners.
  Key Design Principles

  - No-loss capture: All source data preserved, including history via
  dateEffective/dateEnd
  - Primitive types: Mostly strings for maximum flexibility (a date can be
  "2024-01-15" or just "2024")
  - Data lineage: Every entity tracks informationSourceId,
  informationSourceOrganization, informationSourceSystem
  - Versionless: Uses activation/deprecation dates instead of traditional
  versioning

  MDR SQL Models (the schema of schemas)

  The MDR stores everything in PostgreSQL via SQLModel:

  DataModel ──1:N──▶ Entity ──M:N──▶ Attribute
      │                 │
      │           EntityAssociation (parent-child)
      │
      ├──1:N──▶ ValueSet ──1:N──▶ ValueSetValue
      │
      └──1:N──▶ TransformationGroup ──1:N──▶ Transformation
                                                │
                                          TransformationAttribute
                                                │
                                          ValueSetValueMapping

  ---
  Data Import: The Schema-to-Schema Pipeline

  This is the part most relevant to your AI agent work. Here's how external data
   gets into LIF:

  Step-by-Step Import Process

  Step 1: Define the Source Schema in MDR

  Create a SourceSchema data model that describes the external system's data
  format. Each attribute gets a dot-path UniqueName (e.g.,
  user.details.address.city).

  Step 2: Create/Configure an Adapter

  Adapters are pluggable Python classes that know how to fetch data from a
  specific source:

  class LIFDataSourceAdapter:  # Abstract base
      adapter_id: str
      adapter_type: LIFAdapterType  # LIF_TO_LIF, STANDALONE, 
  PIPELINE_INTEGRATED, AI_WRITE

      def run(self) -> OrchestratorJobQueryPlanPartResults:
          # Fetch data from source system
          ...

  Built-in adapters:
  - lif-to-lif — connects to other LIF systems via GraphQL
  - example-data-source-rest-api-to-lif — REST API with API key auth

  Step 3: Create Transformation Mappings in MDR

  This is where schema-to-schema mapping lives. The MDR UI provides a visual
  "wires" interface:

  Source Schema                    Target (OrgLIF)
  ─────────────                    ───────────────
  user.firstName    ─────────▶    Person.Name.firstName
  user.lastName     ─────────▶    Person.Name.lastName
  user.email        ─────────▶    Person.Contact.emailAddress
  user.state        ─── map ──▶   Person.Contact.addressState
                     (ValueSetValueMapping: "NorthDakota" → "ND")

  Each mapping becomes a Transformation with:
  - Expression: JSONata expression (e.g., user.details.address.state)
  - EntityIdPath: Portable path like 1,5,-42 (entity ancestor chain, negated attribute ID; no data model ID)
  - TransformationAttribute: Links source and target attributes

  Step 4: Configure in information_sources_config.yml

  information_sources:
    - information_source_id: "org1-sis"
      adapter_id: "example-data-source-rest-api-to-lif"
      ttl_hours: 24
      lif_fragment_paths:
        - "Person.Enrollment"
        - "Person.CredentialAward"
      translation:
        source_schema_id: "26"    # MDR ID of SourceSchema
        target_schema_id: "17"    # MDR ID of OrgLIF

  Step 5: Runtime Execution Flow

  Query comes in for Person ID "12345"
      │
      ▼
  Query Planner checks cache → miss
      │
      ▼
  Creates LIFQueryPlan from config
      │  (matches requested fragment paths to available sources)
      ▼
  Submits to Orchestrator → Dagster
      │
      ▼
  Dagster creates dynamic pipeline per source:
      │
      ├─▶ run_lif_adapter() → fetches raw data from source
      │       │
      │       ▼
      ├─▶ run_translation() → POST to Translator service
      │       │                  │
      │       │            Translator fetches from MDR:
      │       │            - Source schema
      │       │            - Target schema
      │       │            - JSONata mappings
      │       │                  │
      │       │            Applies JSONata expressions
      │       │                  │
      │       ▼                  ▼
      │   LIF Fragments (e.g., Person.Enrollment data in LIF format)
      │
      ▼
  Results POSTed back to Query Planner → saved to Cache via Composer

  The Translator in Detail

  The Translator (components/lif/translator/core.py) does the actual schema
  conversion:

  1. Fetch source and target schemas from MDR
  2. Fetch transformation group (the mapping rules) from MDR
  3. Validate input data against source schema
  4. Apply JSONata expressions to transform each attribute
  5. Merge fragments using deep merge
  6. Validate output against target schema
  7. Return transformed LIF fragment

  JSONata example:
  // Source: { "user": { "details": { "address": { "state": "NorthDakota" } } }
  }
  // Expression:
  { "person": [{ "contact": [{ "address": [{ "addressState":
  user.details.address.state }] }] }] }

  Import/Export Service

  The MDR also supports bulk import/export of entire data models:

  POST /import/   → Accepts ImportDataModelDTO with entities, attributes, value
  sets, associations
  GET  /export/   → Returns complete DataModelExportDTO with everything portable
  POST /clone/    → Duplicates a data model

  Export format uses portable names (not database IDs), making models
  transferable between MDR instances.

  ---
  The Two Frontends

  MDR Frontend (React + Radix UI + Vite)

  The main management UI at frontends/mdr-frontend/:

  - Data Models tab: Browse/create/edit BaseLIF, OrgLIF, SourceSchema,
  PartnerLIF
  - LIF Model tab: Read-only view of the base LIF model
  - Extensions tab: Manage org-specific extensions
  - Data Mappings tab: Visual wire editor for source-to-target attribute
  mappings with JSONata expression editor
  - Search tab: Global keyword search across all metadata

  Key features for your schema-to-schema work:
  - Schema upload: Upload OpenAPI/JSON schema files to auto-create SourceSchema
  models
  - Visual mapping editor: Drag wires between source and target attributes
  - Expression editor: Write/test JSONata expressions with live preview and
  function snippets
  - Bulk transformations: Edit multiple mappings at once
  - Sample data generator: Uses faker.js to create test data

  Advisor Chat (React + Tailwind)

  Simple chat interface at frontends/lif_advisor_app/ for natural language
  querying of learner data via the LangChain agent.

  ---
  Authentication

  - Users: JWT (HS256, 30min access tokens, 7-day refresh tokens)
  - Services: API Keys via X-API-Key header (predefined keys for GraphQL,
  Semantic Search, Translator)
  - MDR Auth: Dual — accepts either JWT or API Key
  - Public routes: Configurable allowlist for unauthenticated access

  ---
  Key Architecture Decisions (from ADRs)
  Decision: Don't automate base LIF updates
  Rationale: Requires human judgment about model changes
  ────────────────────────────────────────
  Decision: Query Planner owns query translation
  Rationale: Translator only transforms data, not queries
  ────────────────────────────────────────
  Decision: No reverse translation (LIF→source)
  Rationale: Too complex, use cases undefined
  ────────────────────────────────────────
  Decision: Components call MDR directly
  Rationale: Avoids inefficient data passing through Query Planner
  ---
  What Matters for Your Schema-to-Schema AI Agent

  The key touchpoints for building an AI-powered schema mapper:

  1. components/lif/mdr_services/transformation_service.py (~1490 lines) — The
  core transformation CRUD logic, EntityIdPath validation, attribute mapping
  2. components/lif/translator/core.py — Runtime JSONata execution engine
  3. components/lif/mdr_services/schema_generation_service.py — Generates JSON
  Schema from MDR models (useful for understanding target structure)
  4. components/lif/openapi_schema_parser/core.py — Parses OpenAPI schemas into
  leaf attributes (useful for understanding source structure)
  5. components/lif/mdr_services/import_export_service.py — Bulk import of data
  models (how you'd programmatically create SourceSchemas)
  6. components/lif/mdr_dto/transformation_dto.py — The exact DTO shapes for
  creating transformations via API
  7. components/lif/langchain_agent/core.py — Existing LLM integration pattern
  (LangGraph ReAct agent with MCP tools)
  8. components/lif/semantic_search_service/core.py — Existing embedding-based
  semantic search over schema fields

  The current system requires manual mapping creation (via the MDR UI wire
  editor). An AI agent could automate this by:
  - Ingesting a source schema (OpenAPI, JSON Schema, CSV headers, etc.)
  - Creating the SourceSchema model in MDR via API
  - Using LLM reasoning to match source attributes to LIF target attributes
  - Generating JSONata expressions for each mapping
  - Creating TransformationGroups and Transformations via MDR API
  - Handling ValueSetValueMapping for enum translations

  The infrastructure (MDR API, Translator, adapters) is already built — the gap
  is intelligent, automated mapping creation.

