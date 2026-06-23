# FreightAI — System Architecture

## Overview

FreightAI is a zero-touch agentic freight reconciliation system. A warehouse worker uploads a short video of damaged freight and the system autonomously generates a structured insurance claim by orchestrating 5 specialized AI agents.

## Architecture Diagram

```mermaid
flowchart TD
    A[🏭 Warehouse Worker\nUploads media] --> B[FastAPI\nPOST /api/upload]
    B --> C[POST /api/process]

    C --> D{LangGraph\nStateGraph\nFreightState}

    D --> E["🔍 InspectorAgent\nModel: Claude claude-sonnet-4-6 VISION\nInputs: Video frames base64 + Audio transcript\nOutput: DamageAssessment"]
    E --> F{"Error?\nno damage_assessment"}
    F -->|yes| Z[END — error response]
    F -->|no| G

    G["📋 PolicyAgent\nModel: Claude Haiku 4.5 TEXT\nInputs: Qdrant RAG top-5 SLA chunks\nOutput: PolicyMatch"]
    G --> H["📦 InventoryAgent\nModel: Claude Haiku 4.5 TEXT\nInputs: inventory.json + purchase_orders.json\nOutput: InventoryImpact"]
    H --> I["📝 ClaimAgent\nModel: Claude claude-sonnet-4-6 TEXT\nInputs: All 3 prior outputs aggregated\nOutput: ClaimOutput + claim_id"]
    I --> J["🛡️ GovernanceAgent\nNO LLM — deterministic\nPII regex scrub + structlog audit\nOutput: compliance_passed"]
    J --> K[FastAPI returns ClaimOutput JSON]

    K --> L["⚛️ Next.js Frontend\nport 3000"]
    L --> M[📊 KPI Dashboard\nrecharts]
    L --> N[🎬 Upload + AgentPipeline tracker]
    L --> O[📄 ClaimCard list]
    L --> P[🔍 Audit log table]

    subgraph VectorStore["🗄️ Qdrant Vector Store"]
        Q[(SLA Policy Chunks\nall-MiniLM-L6-v2\ndim=384)]
    end

    subgraph MockERP["🗃️ Mock ERP System"]
        R[(inventory.json\npurchase_orders.json)]
    end

    subgraph Auth["🔐 Auth Layer"]
        S[JWT Bearer token\nRBAC: admin / worker / auditor]
    end

    G <--> Q
    H <--> R
    B --- S
    C --- S
    K --- S
```

## Agent Responsibilities

| Agent | Model | Modality | Input | Output |
|---|---|---|---|---|
| InspectorAgent | claude-sonnet-4-6 | **Vision + Text** | Video frames (base64 JPEG) + Audio transcript | `DamageAssessment` |
| PolicyAgent | claude-haiku-4-5 | Text only | Qdrant RAG chunks + `DamageAssessment` | `PolicyMatch` |
| InventoryAgent | claude-haiku-4-5 | Text only | ERP JSON + `DamageAssessment` | `InventoryImpact` |
| ClaimAgent | claude-sonnet-4-6 | Text only | All 3 prior outputs | `ClaimOutput` |
| GovernanceAgent | **None** | — | `ClaimOutput` | PII scrub + audit log |

## Data Flow

```
Video (15s) + Audio
      │
      ▼ OpenCV frame extraction (5 frames)
Base64 JPEGs ──┐
               │  → Claude Vision API (Sonnet)
Audio transcript┘
                        │
                        ▼
                 DamageAssessment JSON
                        │
            ┌───────────▼─────────────┐
            │  Query: "water damage   │
            │  high severity"         │
            │         │               │
            │    Qdrant search        │
            │    (MiniLM embeddings)  │
            │         │               │
            │  Top-5 SLA text chunks  │
            └───────────┬─────────────┘
                        │
                        ▼ Claude Haiku → PolicyMatch
                        │
            ┌───────────▼─────────────┐
            │  ERP JSON Query         │
            │  - purchase_orders.json │
            │  - inventory.json       │
            └───────────┬─────────────┘
                        │
                        ▼ Claude Haiku → InventoryImpact
                        │
                        ▼ Claude Sonnet → ClaimOutput (claim_id + narrative)
                        │
                        ▼ GovernanceAgent (regex PII scrub + structlog)
                        │
                        ▼ FastAPI → Next.js Dashboard
```

## Security Model

```
┌─────────────────────────────────────────┐
│  All API endpoints require JWT Bearer   │
│                                         │
│  Roles:                                 │
│  admin          → all routes            │
│  warehouse_worker → upload, process     │
│  claims_auditor  → claims, audit        │
│                                         │
│  GovernanceAgent:                       │
│  - Regex PII scrub before storage       │
│  - structlog JSON audit trail           │
│  - Compliance flag on every claim       │
│                                         │
│  Secrets: .env only, never committed    │
└─────────────────────────────────────────┘
```
