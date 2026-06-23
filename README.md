# FreightAI — Agentic Multimodal QA & Automated Freight Reconciliation System

> Hackathon project: Zero-touch freight damage claim processing via multimodal AI agents

## Problem

Damaged freight processing in warehouses is manual, error-prone, and slow. Workers photograph damage, cross-check vendor SLAs, query ERP systems, and type claims — a process that takes hours and causes costly mistakes.

## Solution

FreightAI automates the entire workflow in under 60 seconds. Upload a 15-second warehouse video and the system produces a fully structured, governance-checked insurance claim with vendor SLA evidence and ERP inventory impact — then submits it to the ERP system automatically.

---

## System Architecture (4 Services)

```
┌─────────────────────────────────────────────────────────────────┐
│  FreightAI Agentic App          port 3000  (Next.js frontend)   │
│  - KPI dashboard (recharts)                                     │
│  - Upload + live AgentPipeline tracker                          │
│  - Claims list with severity/alert badges                       │
│  - AI governance audit table                                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ /api/* → :8000
┌──────────────────────────▼──────────────────────────────────────┐
│  FreightAI Backend                port 8000  (FastAPI)           │
│  - JWT/RBAC auth (admin, warehouse_worker, claims_auditor)      │
│  - POST /api/upload  POST /api/process  GET /api/claims         │
│  - GET /api/audit/kpi                                           │
│                                                                 │
│  LangGraph Agent Pipeline                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ [1] InspectorAgent   claude-sonnet-4-6  VISION+AUDIO    │   │
│  │ [2] PolicyAgent      claude-haiku-4-5   Qdrant RAG      │   │
│  │ [3] InventoryAgent   claude-haiku-4-5   ERP HTTP/JSON   │   │
│  │ [4] ClaimAgent       claude-sonnet-4-6  Synthesis       │   │
│  │ [5] GovernanceAgent  NO LLM — PII scrub + ERP submit    │   │
│  └─────────────────────────────────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────────┘
                           │ service-account JWT  →  :8001
┌──────────────────────────▼──────────────────────────────────────┐
│  FreightAI ERP Microservice       port 8001  (FastAPI)          │
│  - Separate JWT/RBAC (erp_admin, erp_manager, erp_viewer,      │
│    erp_service roles)                                           │
│  - GET/POST /api/inventory  /api/purchase-orders  /api/claims  │
│  - Claims submitted automatically by GovernanceAgent           │
└──────────────────────────┬──────────────────────────────────────┘
                           │ /api/* → :8001
┌──────────────────────────▼──────────────────────────────────────┐
│  ERP Operations Dashboard         port 3001  (Next.js frontend) │
│  - Login (admin / manager / viewer roles)                      │
│  - KPI dashboard + claims-by-status charts                     │
│  - Inventory table with search, FRAGILE/HAZMAT flags           │
│  - Purchase Orders with status update actions                   │
│  - Claims Review: Approve / Reject / Mark Paid + notes         │
└─────────────────────────────────────────────────────────────────┘

Qdrant vector store: port 6333  (Docker)
```

---

## Tech Stack

| Layer | Technology | Notes |
|---|---|---|
| FreightAI UI | Next.js 14 App Router, Tailwind, recharts, react-dropzone | Port 3000 |
| ERP UI | Next.js 14 App Router, Tailwind, recharts | Port 3001, separate app |
| FreightAI Backend | Python FastAPI + uvicorn | Port 8000 |
| ERP Microservice | Python FastAPI + uvicorn | Port 8001, separate service |
| Agent Orchestration | LangGraph `StateGraph` | 5 nodes, conditional edge |
| LLM (multi-provider) | LiteLLM unified wrapper | Anthropic / OpenAI / Gemini / TCS GenAI Lab |
| LLM Heavy | `claude-sonnet-4-6` default | Vision + complex reasoning |
| LLM Light | `claude-haiku-4-5-20251001` default | Fast text-only tasks |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | dim=384, local |
| Vector Store | Qdrant | SLA policy RAG |
| Auth (FreightAI) | JWT Bearer via `python-jose`, 3 roles | admin / warehouse_worker / claims_auditor |
| Auth (ERP) | JWT Bearer (separate secret), 4 roles | erp_admin / erp_manager / erp_viewer / erp_service |
| AI Governance | Regex PII scrub, structlog JSON audit | GovernanceAgent — no LLM |
| Infra | Docker Compose (Qdrant only) | `docker-compose up -d` |

---

## Multi-Provider LLM Support

Switch LLM provider with a single `.env` change — no code modifications required:

```env
# .env
LLM_PROVIDER=anthropic   # anthropic | openai | gemini | genailab
```

| Provider | Heavy Model (default) | Light Model (default) |
|---|---|---|
| `anthropic` | `claude-sonnet-4-6` | `claude-haiku-4-5-20251001` |
| `openai` | `gpt-4o` | `gpt-4o-mini` |
| `gemini` | `gemini/gemini-2.5-pro` | `gemini/gemini-2.5-flash` |
| `genailab` | `azure/genailab-maas-gpt-4o` | `azure/genailab-maas-gpt-4.1-mini` |

Override specific models while keeping the provider:
```env
MODEL_HEAVY=azure_ai/genailab-maas-Llama-3.2-90B-Vision-Instruct
MODEL_LIGHT=gemini/gemini-2.5-flash
```

---

## Quick Start

### Prerequisites
- Docker Desktop (for Qdrant)
- Python 3.12
- Node.js with npm

### Step 1 — Infrastructure

```bash
docker-compose up -d
# Qdrant UI: http://localhost:6333/dashboard
```

### Step 2 — FreightAI Backend

```bash
python -m venv venv
source venv/bin/activate          # Linux/Mac
# venv\Scripts\activate           # Windows

pip install -r backend/requirements.txt

cp .env.example .env
# Edit .env — set ANTHROPIC_API_KEY and JWT_SECRET at minimum

python -m backend.data.generate_sla_pdfs   # generate vendor SLA PDFs
python -m backend.rag.ingest               # embed PDFs into Qdrant

uvicorn backend.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

### Step 3 — ERP Microservice

```bash
# In a new terminal (same venv)
pip install -r erp_service/requirements.txt

uvicorn erp_service.main:app --reload --port 8001
# ERP API docs: http://localhost:8001/docs
```

### Step 4 — FreightAI Dashboard (port 3000)

```bash
cd frontend
npm install
npm run dev
# Open: http://localhost:3000
# Demo login: username=worker  password=secret
```

### Step 5 — ERP Operations Dashboard (port 3001)

```bash
cd erp_frontend
npm install
npm run dev
# Open: http://localhost:3001
# Demo logins — password for all: secret
#   admin   → full access (approve/reject claims, update POs)
#   manager → read + write claims/POs
#   viewer  → read-only
```

---

## ERP Service RBAC

The ERP microservice has its own JWT and role system, independent of the FreightAI app:

| Role | Permissions |
|---|---|
| `erp_admin` | Read + write + delete claims, read + write POs, read inventory |
| `erp_manager` | Read + write claims/POs, read inventory |
| `erp_viewer` | Read-only all endpoints |
| `erp_service` | Service account used by FreightAI agent — read inventory/POs, submit claims |

FreightAI's `GovernanceAgent` logs in as `freightai-service` (password in `.env` as `ERP_SERVICE_PASSWORD`) and automatically submits finalized, governance-checked claims to the ERP. If the ERP service is unreachable, claims continue to be stored locally — the pipeline never blocks.

---

## 5-Agent Pipeline Detail

| Agent | Model | Input | Output |
|---|---|---|---|
| InspectorAgent | Sonnet (Vision) | Video frames (base64 JPEG) + audio transcript | `DamageAssessment` — severity, damage_types, confidence, affected_items |
| PolicyAgent | Haiku (Text) | Top-5 Qdrant SLA chunks + DamageAssessment | `PolicyMatch` — eligible_for_claim, max_claim_value, sla_clause |
| InventoryAgent | Haiku (Text) | ERP inventory + PO JSON + DamageAssessment | `InventoryImpact` — total_value, affected_skus, halt_risk |
| ClaimAgent | Sonnet (Text) | All 3 prior outputs | `ClaimOutput` — claim_id, alert_level, recommended_action, narrative |
| GovernanceAgent | None | ClaimOutput | PII scrub + structlog audit + ERP submission |

---

## AI Governance

| Control | Implementation |
|---|---|
| Authentication | JWT Bearer on all routes — `Depends(verify_token)` |
| Authorization | Role in JWT payload; ERP has separate 4-role system |
| PII Detection | Regex: SSN, credit card, email, passport, phone |
| PII Scrubbing | Applied to claim JSON before storage |
| Audit Log | structlog JSON per claim: timestamp, tokens, PII found, vendor, severity |
| ERP Submission | GovernanceAgent submits claim to ERP after compliance check |
| Secrets | All API keys in `.env` — never committed |

---

## Running Tests

```bash
# All unit tests (mocked LLM — no API key needed)
pytest backend/tests/ -v

# Integration test (real API key required)
pytest backend/tests/test_graph_integration.py -v

# TypeScript type check — FreightAI UI
cd frontend && npx tsc --noEmit

# TypeScript type check — ERP UI
cd erp_frontend && npx tsc --noEmit
```

---

## Project Structure

```
FreightAI/
├── backend/                    ← FreightAI FastAPI app (port 8000)
│   ├── agents/                 ← LangGraph nodes (5 agents)
│   ├── api/routes/             ← FastAPI route handlers
│   ├── core/llm.py             ← LiteLLM multi-provider wrapper
│   ├── rag/                    ← Qdrant ingest + retriever
│   ├── tools/                  ← vision, audio, ERP HTTP client, PII
│   ├── data/                   ← inventory.json, purchase_orders.json, SLA PDFs
│   └── tests/                  ← pytest unit + integration tests
│
├── erp_service/                ← Separate ERP microservice (port 8001)
│   ├── routes/                 ← auth, inventory, purchase_orders, claims
│   ├── auth.py                 ← JWT/RBAC (4 roles)
│   ├── config.py               ← pydantic-settings (ERP_JWT_SECRET, etc.)
│   └── data/                   ← inventory.json, purchase_orders.json
│
├── frontend/                   ← FreightAI dashboard (port 3000)
│   ├── app/                    ← Next.js App Router pages
│   ├── components/             ← AgentPipeline, ClaimCard, UploadZone
│   └── lib/                    ← api.ts, types.ts
│
├── erp_frontend/               ← ERP Operations dashboard (port 3001)
│   ├── app/                    ← login, dashboard, inventory, purchase-orders, claims
│   └── lib/                    ← api.ts, types.ts
│
├── docs/
│   ├── architecture.md         ← Mermaid flowchart
│   └── prompt_engineering.md   ← Prompt strategy
│
├── docker-compose.yml          ← Qdrant only
├── .env.example                ← All env var templates
└── CLAUDE.md                   ← Developer navigation guide
```

---

## 14 Evaluation Criteria Coverage

| # | Criterion | Implementation |
|---|---|---|
| 1 | Problem Decomposition | 5 single-responsibility LangGraph nodes; each does exactly one thing |
| 2 | Team Role & Skill Mapping | CLAUDE.md maps every file to AI/Backend/Frontend/Data/ERP roles |
| 3 | Solutioning Concept | 15s video → 60s automated claim submitted to ERP; UI makes all steps visible |
| 4 | Code Explainability | Named prompt constants, Pydantic self-documenting models, structlog JSON audit |
| 5 | Functional Testing | 13 pytest unit tests (mocked LLM) + integration test; `tsc --noEmit` for both UIs |
| 6 | Prompt Engineering | Per-agent system prompts enforce JSON schema; `docs/prompt_engineering.md` |
| 7 | Story Telling | Broken package → 5-step pipeline → claim with vendor accountability + ERP record |
| 8 | Team Participation | CLAUDE.md enables any member to spin up all 4 services in < 15 min |
| 9 | Enterprise AI (KPI) | Two dashboards: FreightAI (severity/alert charts) + ERP (claims-by-status charts) |
| 10 | Optimal AI Usage | Sonnet for vision+synthesis, Haiku for text, no LLM for governance. LiteLLM switches provider with one env var |
| 11 | Architecture Diagram | Mermaid flowchart in `docs/architecture.md`; ASCII diagram in CLAUDE.md |
| 12 | Code Structure | `/agents`, `/tools`, `/rag`, `/api/routes`, `/erp_service`, `/erp_frontend` — clean separation |
| 13 | Security & Compliance | Dual JWT systems (FreightAI + ERP), 7-role RBAC, PII regex scrub, structlog audit |
| 14 | Solution Completeness | Real multimodal Claude calls, real Qdrant RAG, separate ERP service with RBAC, two dashboards |
