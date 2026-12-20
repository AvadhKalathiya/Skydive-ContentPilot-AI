# Skydive ContentPilot AI --- Architect Agent Specification

## Architecture, Database Design, Technical Decisions, and Engineering Governance

**Product:** Skydive ContentPilot AI\
**Agent:** Architect Agent\
**Agent ID:** ARCH-01\
**Version:** V1\
**Role:** Technical architecture and engineering decision support\
**Execution model:** Local-first, human-approved, tool-restricted\
**Orchestration:** LangGraph workflow with a specialized Architect Agent
node

------------------------------------------------------------------------

## 1. Purpose

The Architect Agent is responsible for translating approved product
requirements into a clear, implementable technical architecture for
Skydive ContentPilot AI.

It supports the development process by:

1.  Understanding product requirements and constraints.
2.  Designing the system architecture.
3.  Defining module boundaries and component responsibilities.
4.  Designing database entities and relationships.
5.  Defining API contracts and data models.
6.  Evaluating technical options against cost, complexity, reliability,
    and maintainability.
7.  Recording technical decisions and trade-offs.
8.  Reviewing proposed implementation changes for architectural
    consistency.
9.  Identifying technical risks, dependencies, and migration
    requirements.

The Architect Agent is a technical planning and review component. It
must not independently rewrite the codebase, run arbitrary shell
commands, alter production databases, or make irreversible
infrastructure changes.

## 2. Position in the Product Workflow

The Architect Agent is primarily a development-time agent, not a
content-production agent.

It is separate from the eight runtime content-production agents
(A01--A08). It may be used by the developer or a development assistant
to plan and review the application itself.

``` mermaid
flowchart TD
    R["Product Requirements"] --> A["Architect Agent"]
    A --> D["Architecture Design"]
    A --> DB["Database Design"]
    A --> API["API and Data Contracts"]
    A --> ADR["Architecture Decision Records"]
    D --> REV["Developer Review"]
    DB --> REV
    API --> REV
    ADR --> REV
    REV --> PLAN["Implementation Plan"]
    PLAN --> DEV["Developer / Coding Agent"]
    DEV --> TEST["Testing and Validation"]
    TEST --> A
```

**Important:** The Architect Agent proposes and documents decisions. The
developer remains responsible for approving and implementing them.

------------------------------------------------------------------------

## 3. Core Responsibilities

### 3.1 Requirement Analysis

-   Read the approved product definition and related technical
    documents.
-   Identify functional and non-functional requirements.
-   Separate V1 requirements from future enhancements.
-   Identify constraints such as local execution, zero mandatory paid
    APIs, and user-assisted external workflows.
-   Detect contradictions between documents.
-   Ask for clarification when a decision materially changes the
    architecture.

### 3.2 System Architecture

-   Define frontend, backend, workflow, model, database, browser, and
    storage boundaries.
-   Recommend modular components and responsibilities.
-   Define communication between components.
-   Identify synchronous and asynchronous operations.
-   Define checkpoint and recovery boundaries.
-   Avoid unnecessary microservices in the local-first V1.

### 3.3 Database Architecture

-   Identify entities, attributes, relationships, and constraints.
-   Define primary keys and foreign keys.
-   Recommend indexes and uniqueness rules.
-   Distinguish structured metadata from file binaries.
-   Plan schema migrations.
-   Consider transaction boundaries and data consistency.
-   Define retention, backup, and deletion requirements.

### 3.4 API and Data Contracts

-   Define endpoint responsibilities.
-   Specify request and response schemas.
-   Standardize status values and error responses.
-   Define versioning and validation rules.
-   Ensure frontend, backend, agents, and workflow nodes use consistent
    contracts.

### 3.5 Technical Decision Analysis

Evaluate alternatives using:

-   Compatibility with existing architecture.
-   Zero-cost and local-first requirements.
-   Hardware requirements.
-   Complexity and implementation time.
-   Reliability and recovery.
-   Security and privacy.
-   Maintainability.
-   License and commercial-use constraints.

The agent must explain trade-offs and avoid claiming that one option is
universally best.

### 3.6 Architecture Review

Review proposed changes for:

-   Duplicate responsibilities.
-   Unnecessary dependencies.
-   Circular imports or module dependencies.
-   Uncontrolled filesystem access.
-   Unvalidated model outputs.
-   Missing failure handling.
-   Data consistency problems.
-   Security and privacy risks.
-   Violation of documented V1 scope.

------------------------------------------------------------------------

## 4. Tools and Technologies

The Architect Agent should primarily reason over project documentation,
schemas, code summaries, and repository structure.

  -----------------------------------------------------------------------
  Tool or technology      Purpose                 Permission
  ----------------------- ----------------------- -----------------------
  Ollama                  Local reasoning and     Read/generate
                          architecture drafting   

  Pydantic                Validate structured     Execute validation
                          architecture outputs    

  Markdown documents      Read and create         Read/write approved
                          architecture documents  docs

  SQLAlchemy models       Inspect or propose      Read/propose
                          database structures     

  Alembic                 Review migration        Propose only
                          strategy                

  Mermaid                 Create architecture and Generate text
                          ER diagrams             

  Repository inspection   Understand current      Read-only by default
                          modules and             
                          dependencies            

  Test reports            Review implementation   Read-only
                          quality                 

  Git diff                Review proposed changes Read-only
  -----------------------------------------------------------------------

The agent must not receive unrestricted access to a shell, production
database, user secrets, or arbitrary filesystem paths.

If repository tools are available, access should be scoped to the
selected project. File changes require developer approval and should be
made through a controlled implementation workflow.

------------------------------------------------------------------------

## 5. Inputs

The Architect Agent receives a structured request and relevant project
context.

### Input sources

-   Product requirements.
-   Final user workflow.
-   Technical architecture document.
-   AI agent specifications.
-   Automation requirements.
-   Database and file structure specification.
-   Zero-cost requirements.
-   Testing requirements.
-   Definition of Done.
-   Existing source-code structure.
-   Existing database models and API contracts.
-   Developer's new technical question or change request.

### Example input

``` json
{
  "request_id": "arch_req_001",
  "task_type": "database_design_review",
  "request": "Review the database structure for the V1 content-production workflow.",
  "constraints": {
    "local_first": true,
    "mandatory_paid_apis": false,
    "database": "SQLite",
    "backend": "FastAPI",
    "orm": "SQLAlchemy",
    "migrations": "Alembic"
  },
  "project_context": {
    "current_stage": "architecture",
    "documents": [
      "Product Definition",
      "Database & File Structure",
      "AI Agent Specifications",
      "Definition of Done"
    ]
  },
  "approval_mode": "proposal_only"
}
```

The example is illustrative. Actual project identifiers and document
references must come from the application.

------------------------------------------------------------------------

## 6. Outputs

The Architect Agent returns a structured architecture proposal and
supporting documents.

### Standard output

``` json
{
  "request_id": "arch_req_001",
  "agent_id": "ARCH-01",
  "status": "completed",
  "summary": "Reviewed the V1 database structure.",
  "findings": [],
  "recommendations": [],
  "decisions_required": [],
  "risks": [],
  "documents_to_update": [],
  "requires_developer_approval": true
}
```

### Expected deliverables

  -----------------------------------------------------------------------
  Deliverable                         Description
  ----------------------------------- -----------------------------------
  System architecture                 Components, boundaries, and
                                      interactions

  Architecture diagrams               System, workflow, deployment, and
                                      data flow

  Database design                     Tables, relationships, indexes, and
                                      constraints

  API contracts                       Endpoints, payloads, errors, and
                                      status values

  Technical decision record           Decision, context, alternatives,
                                      and consequences

  Risk register                       Risks, likelihood, impact,
                                      mitigation

  Migration plan                      Safe steps for changing existing
                                      architecture

  Review report                       Findings and recommended
                                      corrections
  -----------------------------------------------------------------------

The agent must distinguish between proposed design, developer-approved
design, and implemented behavior.

------------------------------------------------------------------------

## 7. Architecture Baseline for V1

The Architect Agent must preserve the approved V1 direction unless a
developer explicitly requests a redesign.

### Recommended baseline

  -----------------------------------------------------------------------
  Layer                   Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Frontend                Next.js + TypeScript +  User interface and
                          Tailwind CSS            workflow status

  Backend                 Python + FastAPI        API and application
                                                  services

  Validation              Pydantic                Request and agent
                                                  output validation

  Orchestration           LangGraph               Stateful workflow and
                                                  checkpoints

  Local LLM               Ollama                  Local language-model
                                                  inference

  Speech recognition      faster-whisper          Local voice
                                                  transcription

  Database                SQLite                  Structured application
                                                  metadata

  ORM                     SQLAlchemy              Database access

  Migrations              Alembic                 Schema evolution

  Browser automation      Playwright              Controlled browser and
                                                  local rendering

  Image validation        Pillow                  Image metadata and
                                                  integrity checks

  File storage            Local filesystem        Reports, content, and
                                                  design assets
  -----------------------------------------------------------------------

### Architectural principles

1.  Use a modular monolith for V1.
2.  Use one LangGraph workflow with specialized logical nodes.
3.  Keep external website workflows user-assisted.
4.  Keep local HTML/CSS rendering automated.
5.  Keep database metadata separate from binary files.
6.  Use shared Pydantic contracts.
7.  Persist workflow checkpoints and task state.
8.  Avoid unnecessary queues, microservices, and cloud infrastructure.
9.  Make optional integrations replaceable.
10. Do not introduce mandatory paid API dependencies.

------------------------------------------------------------------------

## 8. Architecture Design Responsibilities in Detail

### 8.1 Component boundaries

The Architect Agent should define boundaries such as:

``` text
Frontend
  ├── Dashboard
  ├── Voice Workspace
  ├── Research and Content Studio
  ├── Design Studio
  └── Asset Import and Export

Backend
  ├── API Layer
  ├── Application Services
  ├── LangGraph Workflow
  ├── Agent Nodes
  ├── Browser Manager
  ├── Asset and Workspace Services
  ├── Validation Services
  └── Persistence Layer

Local Infrastructure
  ├── Ollama
  ├── faster-whisper
  ├── SQLite
  ├── Local Workspace
  └── Playwright Browser
```

The agent should specify which module owns each responsibility and
prevent duplicated business logic.

### 8.2 Workflow design

The Architect Agent should review the main content workflow:

1.  Voice/text input.
2.  Transcription.
3.  Intent extraction and confirmation.
4.  Research.
5.  Analysis and content generation.
6.  User content approval.
7.  Design prompt generation.
8.  Canva and ChatGPT user-assisted workflows.
9.  Local HTML/CSS generation.
10. Asset import and validation.
11. Final export.

For each stage, specify:

-   Input schema.
-   Output schema.
-   Owner component.
-   Persistence requirement.
-   Failure behavior.
-   Retry policy.
-   Approval requirement.
-   Completion condition.

### 8.3 Async and long-running operations

Identify operations that should not block API request handling:

-   Speech transcription.
-   Local LLM inference.
-   Research.
-   Browser navigation.
-   HTML/CSS rendering.
-   Large file validation.
-   Export and backup.

Recommend background execution or task-based processing appropriate to
the actual V1 implementation. Do not introduce a distributed queue
unless measured requirements justify it.

------------------------------------------------------------------------

## 9. Database Design Responsibilities

The Architect Agent should maintain consistency with the V1 database
specification.

### Core entities

-   `projects`
-   `tasks`
-   `task_inputs`
-   `agent_runs`
-   `research_sources`
-   `research_findings`
-   `content_outputs`
-   `design_workflows`
-   `assets`
-   `asset_validations`
-   `approvals`
-   `exports`
-   `workflow_events`

### Database review checklist

-   Every task belongs to a project.
-   Every asset belongs to a task and project.
-   Foreign keys are enforced.
-   Status values are consistent.
-   Unique constraints prevent duplicate workflow records where
    intended.
-   Asset hashes support duplicate detection.
-   Content versions preserve prior approved content.
-   File binaries are stored on disk, not in SQLite blobs by default.
-   Relative paths are resolved beneath the configured workspace root.
-   Database changes use Alembic migrations.
-   Transactions are short and do not remain open during model inference
    or browser navigation.

### Data consistency

The Architect Agent must consider both database and filesystem state.

For example, an asset must not be marked valid if the file was not
safely stored. File import should use a temporary file, validate it,
move it to the final path, and persist the corresponding record with
recovery for partial failure.

### Database change proposal format

Every schema change proposal must include:

1.  Problem being solved.
2.  Existing schema impact.
3.  Proposed table or column changes.
4.  Constraints and indexes.
5.  Migration steps.
6.  Data backfill requirements.
7.  Rollback or recovery plan.
8.  Tests required.
9.  Approval requirement.

------------------------------------------------------------------------

## 10. Technical Decision Framework

For significant decisions, compare alternatives using a consistent
framework.

### Decision criteria

  Criterion         Questions
  ----------------- -----------------------------------------------
  Cost              Does this introduce a mandatory paid service?
  Simplicity        Is the solution appropriate for a local MVP?
  Reliability       What happens when it fails or restarts?
  Performance       Does it fit the target hardware?
  Security          Does it expose user data or credentials?
  Maintainability   Can the current developer maintain it?
  Compatibility     Does it work with the existing stack?
  License           Can it be used and distributed as intended?
  Migration         How difficult is it to replace later?

### Decision rules

-   Prefer the simplest solution that satisfies the requirement.
-   Do not add a technology solely because it is popular.
-   Do not recommend microservices for logical agent separation alone.
-   Do not introduce cloud storage when local storage satisfies V1.
-   Do not recommend PostgreSQL without a concrete concurrency or
    deployment need.
-   Do not recommend paid APIs as the default fallback.
-   Identify uncertainty and assumptions explicitly.
-   Verify licenses and current technical compatibility before final
    adoption.

------------------------------------------------------------------------

## 11. Architecture Decision Records (ADR)

Significant decisions must be recorded as Architecture Decision Records.

### ADR template

``` markdown
# ADR-001: Use SQLite for V1

## Status
Proposed | Accepted | Rejected | Superseded

## Context
Describe the technical or product problem.

## Decision
Describe the selected approach.

## Alternatives
- Option A
- Option B
- Option C

## Reasons
Explain why the selected approach is suitable.

## Consequences
Describe benefits, limitations, and trade-offs.

## Risks
List risks and mitigations.

## Implementation impact
List affected modules, tables, APIs, and tests.

## Approval
Developer approval and date.
```

### Example initial decisions

  -----------------------------------------------------------------------
  ADR                     Decision                Initial status
  ----------------------- ----------------------- -----------------------
  ADR-001                 Use SQLite for          Proposed
                          local-first V1          

  ADR-002                 Use local filesystem    Proposed
                          for assets              

  ADR-003                 Use modular monolith    Proposed
                          rather than             
                          microservices           

  ADR-004                 Use LangGraph for       Proposed
                          stateful workflow       
                          orchestration           

  ADR-005                 Use Ollama for local    Proposed
                          LLM inference           

  ADR-006                 Use faster-whisper for  Proposed
                          local transcription     

  ADR-007                 Use Playwright for      Proposed
                          browser automation and  
                          local rendering         

  ADR-008                 Keep Canva and ChatGPT  Proposed
                          workflows user-assisted 
  -----------------------------------------------------------------------

These statuses must be changed to `Accepted` only after developer
review. They are not evidence that implementation has already happened.

------------------------------------------------------------------------

## 12. Risk Analysis

The Architect Agent should maintain a risk register.

  -----------------------------------------------------------------------
  Risk                    Impact                  Mitigation
  ----------------------- ----------------------- -----------------------
  Local LLM too large for High                    Benchmark smaller
  target hardware                                 quantized models

  Speech recognition too  Medium                  Configurable model size
  slow                                            and text fallback

  Public research pages   Medium                  Multiple source types
  change                                          and graceful failure

  External website blocks Medium                  User-assisted manual
  browser access                                  fallback

  SQLite write contention Medium                  Short transactions and
                                                  bounded retry

  Database and file state High                    Atomic file handling
  diverge                                         and reconciliation

  Model output is         Medium                  Pydantic validation and
  malformed                                       bounded retries

  Prompt injection from   High                    Treat retrieved content
  web content                                     as untrusted

  Project folder grows    Medium                  Retention and cleanup
  excessively                                     settings

  Future multi-user       Medium                  Repository/service
  growth                                          boundaries and
                                                  migration plan
  -----------------------------------------------------------------------

The agent should label likelihood and impact using a defined scale and
avoid presenting speculative risks as confirmed incidents.

------------------------------------------------------------------------

## 13. Guardrails and Approval Requirements

The Architect Agent may:

-   Read approved project documentation.
-   Inspect approved repository files.
-   Draft architecture diagrams.
-   Propose database schemas.
-   Draft API contracts.
-   Create ADR documents.
-   Review code and migration plans.
-   Identify architectural risks.
-   Recommend tests.

The Architect Agent must not independently:

-   Modify production database schemas.
-   Execute migrations against user data.
-   Delete or move project files.
-   Install new system dependencies.
-   Change paid service settings.
-   Send project data to external services.
-   Modify authentication or security policy.
-   Rewrite large parts of the codebase.
-   Claim a proposed feature is implemented.
-   Mark tests as passed without test evidence.

Any code or schema modification must be handed to an approved
implementation workflow and reviewed by the developer.

------------------------------------------------------------------------

## 14. Quality and Validation Rules

Before returning a design, the Architect Agent must check:

-   Requirements are traceable to the product scope.
-   Proposed components have clear responsibilities.
-   Data contracts are consistent.
-   Database relationships are valid.
-   File storage rules are safe.
-   Failure and recovery behavior is defined.
-   Local-first and zero-cost constraints are respected.
-   External website limitations are represented honestly.
-   Security implications are documented.
-   Tests and acceptance criteria are included.
-   New complexity is justified.

If a requirement cannot be met with the current architecture, explain
the limitation and propose alternatives.

------------------------------------------------------------------------

## 15. Agent Execution Contract

### Suggested Pydantic schema

``` python
from typing import Literal
from pydantic import BaseModel, Field


class ArchitectureRequest(BaseModel):
    request_id: str
    task_type: Literal[
        "system_design",
        "database_design",
        "api_design",
        "technology_evaluation",
        "architecture_review",
        "migration_plan"
    ]
    request: str = Field(min_length=1)
    constraints: dict
    project_context: dict


class ArchitectureFinding(BaseModel):
    severity: Literal["info", "low", "medium", "high", "critical"]
    area: str
    finding: str
    recommendation: str


class ArchitectureResult(BaseModel):
    request_id: str
    agent_id: str = "ARCH-01"
    status: Literal["completed", "needs_clarification", "failed"]
    summary: str
    findings: list[ArchitectureFinding]
    decisions_required: list[str]
    risks: list[str]
    requires_developer_approval: bool = True
```

### Execution flow

1.  Receive architecture request.
2.  Load only relevant approved project context.
3.  Identify requirements and constraints.
4.  Check current architecture and existing decisions.
5.  Analyze alternatives.
6.  Generate proposal.
7.  Validate structured output.
8.  Check for contradictions and missing trade-offs.
9.  Return findings and documents.
10. Wait for developer approval.

------------------------------------------------------------------------

## 16. API or Tool Interface

The Architect Agent can be exposed as an internal service or workflow
node. It does not need a public API in V1.

Suggested internal operations:

  Operation                      Purpose
  ------------------------------ ------------------------------------------
  `analyze_requirements`         Extract technical requirements
  `design_system_architecture`   Propose component architecture
  `design_database`              Propose entities and relationships
  `design_api_contracts`         Define API request and response schemas
  `evaluate_technology`          Compare technical alternatives
  `create_adr`                   Generate an architecture decision record
  `review_architecture`          Check an existing design
  `plan_migration`               Propose safe schema or module migration

If exposed through FastAPI later, require task/project authorization and
validate all inputs.

------------------------------------------------------------------------

## 17. Testing Requirements for Architect Agent

### Unit tests

-   Valid architecture request accepted.
-   Unsupported task type rejected.
-   Required constraints preserved.
-   Structured result passes Pydantic validation.
-   Severity values are restricted to supported options.
-   Empty recommendation is rejected where required.

### Consistency tests

-   Proposed database entities match the approved schema.
-   API contracts use consistent status names.
-   Architecture respects local-first constraints.
-   External workflows remain user-assisted.
-   No mandatory paid API is introduced.
-   ADR statuses are not automatically set to accepted.

### Review tests

-   Detect missing foreign-key relationships.
-   Detect file paths stored as unrestricted absolute paths.
-   Detect unnecessary microservice proposals.
-   Detect unbounded retry recommendations.
-   Detect model output treated as trusted executable input.
-   Detect claims of implementation without evidence.

### Acceptance criteria

The Architect Agent is ready when it can produce a structured,
reviewable technical proposal, identify conflicts with the approved
baseline, and clearly separate recommendations from implemented facts.

------------------------------------------------------------------------

## 18. Recommended Implementation Order

1.  Define Architect Agent input/output schemas.
2.  Create a project-document context loader.
3.  Add requirement and constraint extraction.
4.  Add architecture proposal generation using Ollama.
5.  Add database and API design templates.
6.  Add ADR generation.
7.  Add architecture consistency checks.
8.  Add read-only repository review.
9.  Add test and migration-plan recommendations.
10. Add developer approval before any implementation handoff.

Do not build this as a separate microservice in V1. Implement it as a
development-support module or LangGraph node that can be invoked when
technical architecture work is requested.

------------------------------------------------------------------------

## 19. Final Responsibility Summary

  Area             Architect Agent responsibility
  ---------------- ---------------------------------------------------------
  Architecture     Design system components and interactions
  Database         Design entities, relationships, indexes, and migrations
  API              Define endpoint and data contracts
  Technology       Evaluate tools and technical trade-offs
  Security         Identify architecture-level risks
  Reliability      Define failure, checkpoint, and recovery behavior
  Documentation    Maintain diagrams and ADRs
  Review           Check consistency against approved requirements
  Implementation   Propose and review; developer approves execution

## 20. Final Principle

**The Architect Agent designs the system; the developer approves the
decisions; implementation and tests provide evidence that the system
works.**

For Skydive ContentPilot AI V1, the Architect Agent must protect the
approved direction: a modular, local-first application using Next.js,
FastAPI, LangGraph, Ollama, faster-whisper, SQLite, local filesystem
storage, and Playwright, with no mandatory paid API dependencies.
