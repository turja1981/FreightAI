# FreightAI — Claude Code Navigation Guide

## What This Project Does

Zero-touch agentic freight claim system: warehouse worker uploads a 15-second damaged-freight video → 5 LangGraph agents run in sequence → structured insurance claim output in <60 seconds, automatically submitted to the ERP system.

**4 services run simultaneously:**
- `backend/` — FreightAI FastAPI app on **port 8000**
- `erp_service/` — ERP microservice on **port 8001**
- `frontend/` — FreightAI dashboard on **port 3000**
- `erp_frontend/` — ERP operations dashboard on **port 3001**

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  FreightAI Dashboard  :3000   ←  /api/* rewrites to :8000          │
│  ERP Dashboard        :3001   ←  /api/* rewrites to :8001          │
└──────────┬───────────────────────────────────┬──────────────────────┘
           │                                   │
┌──────────▼──────────┐             ┌──────────▼──────────────────────┐
│  FastAPI :8000      │             │  ERP Microservice :8001         │
│  JWT/RBAC (3 roles) │             │  JWT/RBAC (4 ERP roles)         │
│  POST /api/upload   │             │  GET  /api/inventory            │
│  POST /api/process  │             │  GET  /api/purchase-orders      │
│  GET  /api/claims   │             │  POST /api/claims               │
│  GET  /api/audit    │             │  PATCH /api/claims/{id}/status  │
└──────────┬──────────┘             └──────────┬──────────────────────┘
           │  LangGraph StateGraph             │ MCP stdio + service-account JWT
           │                                  │
  ┌────────▼────────────────────────────────────────────────────────┐
  │  [1] InspectorAgent   claude-sonnet-4-6  VISION                 │  video frames + audio
  │  [2] PolicyAgent      claude-haiku-4-5   MCP→SLA tools          │  lookup_vendor_sla + check_eligibility
  │  [3] InventoryAgent   claude-haiku-4-5   MCP→inventory/PO tools │  list_purchase_orders + get_inventory
  │  [4] ClaimAgent       claude-sonnet-4-6  TEXT synthesis          │  ClaimOutput JSON
  │  [5] GovernanceAgent  NO LLM — MCP submit + PII scrub           │  submit_freight_claim via MCP
  └─────────────────────────────────────────────────────────────────┘
           │                   │ stdio subprocess
           │           ┌───────▼─────────────────────┐
           │           │  ERP MCP Server              │  erp_service/mcp_server.py
           │           │  10 tools: Claims, SLA,      │  transport: stdio (default)
           │           │  Inventory, POs              │  or --sse on port 8002
           │           └─────────────────────────────┘
     Qdrant :6333  (Docker)    (RAG fallback for PolicyAgent)
```

---

## Quick Start (all 4 services)

```bash
# 1. Start Qdrant
docker-compose up -d

# 2. Python venv + dependencies
python -m venv venv
source venv/bin/activate          # Linux/Mac
# venv\Scripts\activate           # Windows

pip install -r backend/requirements.txt
pip install -r erp_service/requirements.txt

# 3. Configure environment
cp .env.example .env
# REQUIRED: ANTHROPIC_API_KEY, JWT_SECRET
# Optional: switch LLM_PROVIDER to openai|gemini|genailab

# 4. Ingest SLA PDFs into Qdrant (run once)
python -m backend.data.generate_sla_pdfs
python -m backend.rag.ingest

# Terminal A — FreightAI backend
uvicorn backend.main:app --reload --port 8000

# Terminal B — ERP microservice
uvicorn erp_service.main:app --reload --port 8001

# Terminal C — FreightAI frontend (port 3000)
cd frontend && npm install && npm run dev

# Terminal D — ERP frontend (port 3001)
cd erp_frontend && npm install && npm run dev
```

**Demo credentials (FreightAI app):** `worker` / `secret`
**Demo credentials (ERP portal):** `admin` | `manager` | `viewer` — all password `secret`

---

## Environment Variables

### FreightAI Backend (backend/.env or root .env)

| Variable | Required | Default | Description |
|---|---|---|---|
| `LLM_PROVIDER` | no | `anthropic` | `anthropic` \| `openai` \| `gemini` \| `genailab` |
| `MODEL_HEAVY` | no | provider default | Override vision/reasoning model |
| `MODEL_LIGHT` | no | provider default | Override fast text-only model |
| `ANTHROPIC_API_KEY` | if provider=anthropic | — | Anthropic API key |
| `OPENAI_API_KEY` | if provider=openai | — | OpenAI API key |
| `OPENAI_API_BASE` | no | api.openai.com | Custom OpenAI base URL |
| `GOOGLE_API_KEY` | if provider=gemini | — | Google AI API key |
| `GENAILAB_API_KEY` | if provider=genailab | — | TCS GenAI Lab API key |
| `GENAILAB_API_BASE` | no | `https://genailab.tcs.in/` | TCS GenAI Lab base URL |
| `JWT_SECRET` | YES | — | JWT signing secret |
| `QDRANT_HOST` | no | `localhost` | Qdrant host |
| `QDRANT_PORT` | no | `6333` | Qdrant port |
| `UPLOAD_DIR` | no | `/tmp/freightai` | File upload path |

### ERP Service Settings

| Variable | Required | Default | Description |
|---|---|---|---|
| `ERP_SERVICE_URL` | no | `http://localhost:8001` | ERP microservice URL |
| `ERP_SERVICE_USER` | no | `freightai-service` | Service account username |
| `ERP_SERVICE_PASSWORD` | no | `secret` | Service account password |
| `ERP_JWT_SECRET` | no | `erp-change-me-in-production` | ERP JWT secret (separate from main) |

---

## Key Files (What to Edit)

### FreightAI Backend

| File | Role | Description |
|---|---|---|
| `backend/agents/state.py` | AI Engineer | `FreightState` TypedDict + 5 Pydantic output models |
| `backend/agents/graph.py` | AI Engineer | LangGraph `StateGraph` — node wiring + conditional edge |
| `backend/agents/inspector_agent.py` | AI Engineer | Claude Vision prompt; frame extraction via `vision_tool` |
| `backend/agents/policy_agent.py` | AI Engineer | MCP tool loop (lookup_vendor_sla + check_claim_eligibility) → `PolicyMatch`; Qdrant RAG fallback |
| `backend/agents/inventory_agent.py` | AI Engineer | MCP tool loop (list_purchase_orders + get_inventory_by_sku) → `InventoryImpact`; ERP JSON fallback |
| `backend/mcp/erp_mcp.py` | AI Engineer | Async MCP client bridge: `run_mcp_tool_loop()` (LLM+tools) + `call_mcp_tool()` (direct) |
| `backend/agents/claim_agent.py` | AI Engineer | Sonnet synthesis → `ClaimOutput` |
| `backend/agents/governance_agent.py` | AI Engineer | PII scrub + structlog audit + ERP submission |
| `backend/core/llm.py` | AI Engineer | LiteLLM wrapper: `complete()`, `complete_multimodal()`, provider routing |
| `backend/tools/vision_tool.py` | Backend | OpenCV frame extractor → base64 JPEG list |
| `backend/tools/erp_tool.py` | Backend | ERP HTTP client (service-account JWT, local JSON fallback) |
| `backend/tools/pii_tool.py` | Backend | Regex PII detection + scrubbing |
| `backend/rag/ingest.py` | Data | PDF → chunk → embed → Qdrant |
| `backend/rag/retriever.py` | Data | Qdrant semantic search → top-k SLA chunks |
| `backend/api/routes/process.py` | Backend | `POST /api/process` → invokes `freight_graph` |
| `backend/config.py` | Backend | All env settings (pydantic-settings) |

### ERP Microservice

| File | Role | Description |
|---|---|---|
| `erp_service/auth.py` | ERP Backend | JWT auth + RBAC (4 roles + ROLE_PERMISSIONS dict) |
| `erp_service/config.py` | ERP Backend | `ERPSettings` (pydantic-settings, separate JWT secret) |
| `erp_service/main.py` | ERP Backend | FastAPI app, CORS, router registration |
| `erp_service/routes/auth_routes.py` | ERP Backend | `POST /api/auth/token` → JWT |
| `erp_service/routes/inventory.py` | ERP Backend | GET inventory, search by name |
| `erp_service/routes/purchase_orders.py` | ERP Backend | GET/PATCH POs |
| `erp_service/routes/claims.py` | ERP Backend | POST/GET/PATCH ERP claims |
| `erp_service/mcp_server.py` | ERP Backend | FastMCP server — 10 tools (Claims/SLA/Inventory/POs); stdio default, `--sse` for port 8002 |
| `erp_service/data/inventory.json` | Data | 7 SKUs across Electronics, Appliances, Furniture, Chemicals |
| `erp_service/data/purchase_orders.json` | Data | 3 POs from vendor_acme, vendor_beta, vendor_gamma |
| `erp_service/data/sla_policies.json` | Data | SLA clauses for vendor_acme/beta/gamma (claim limits, evidence, exclusions) |

### FreightAI Frontend (port 3000)

| File | Role | Description |
|---|---|---|
| `frontend/app/page.tsx` | Frontend | KPI dashboard — recharts bar + pie, agent pipeline overview |
| `frontend/app/upload/page.tsx` | Frontend | Drag-drop upload + live AgentPipeline tracker + claim result |
| `frontend/app/claims/page.tsx` | Frontend | Claims list using `ClaimCard` |
| `frontend/app/audit/page.tsx` | Frontend | Governance audit table |
| `frontend/components/AgentPipeline.tsx` | Frontend | 5-step progress tracker (pending/running/complete/error) |
| `frontend/components/ClaimCard.tsx` | Frontend | Claim display card with severity/alert/status badges |
| `frontend/components/UploadZone.tsx` | Frontend | `react-dropzone` wrapper with file type icons |
| `frontend/lib/api.ts` | Frontend | Typed fetch wrappers for all backend routes |
| `frontend/lib/types.ts` | Frontend | TypeScript mirrors of Pydantic models |
| `frontend/next.config.ts` | Frontend | Rewrites `/api/*` → `http://localhost:8000/api/*` |

### ERP Frontend (port 3001)

| File | Role | Description |
|---|---|---|
| `erp_frontend/app/login/page.tsx` | ERP Frontend | Login form with demo account buttons |
| `erp_frontend/app/dashboard/page.tsx` | ERP Frontend | KPI cards + claims-by-status pie/bar charts + RBAC info |
| `erp_frontend/app/inventory/page.tsx` | ERP Frontend | Searchable/filterable inventory table, FRAGILE/HAZMAT flags |
| `erp_frontend/app/purchase-orders/page.tsx` | ERP Frontend | PO cards with line items + status update buttons |
| `erp_frontend/app/claims/page.tsx` | ERP Frontend | ERP claims review: approve/reject/mark-paid with reviewer notes |
| `erp_frontend/lib/api.ts` | ERP Frontend | Typed fetch wrappers to ERP service; session management |
| `erp_frontend/lib/types.ts` | ERP Frontend | TypeScript types for ERP data models |
| `erp_frontend/next.config.ts` | ERP Frontend | Rewrites `/api/*` → `http://localhost:8001/api/*` |

---

## Prompt Constants (Prompt Engineering)

| Constant | File | Agent | Model | Notes |
|---|---|---|---|---|
| `INSPECTOR_SYSTEM_PROMPT` | `backend/agents/inspector_agent.py` | InspectorAgent | Sonnet (Vision) | multimodal frames |
| `MCP_POLICY_PROMPT` | `backend/agents/policy_agent.py` | PolicyAgent (MCP) | Haiku | instructs tool use |
| `POLICY_SYSTEM_PROMPT` | `backend/agents/policy_agent.py` | PolicyAgent (RAG fallback) | Haiku | Qdrant context |
| `MCP_INVENTORY_PROMPT` | `backend/agents/inventory_agent.py` | InventoryAgent (MCP) | Haiku | instructs tool use |
| `INVENTORY_SYSTEM_PROMPT` | `backend/agents/inventory_agent.py` | InventoryAgent (ERP fallback) | Haiku | ERP JSON context |
| `CLAIM_SYSTEM_PROMPT` | `backend/agents/claim_agent.py` | ClaimAgent | Sonnet | synthesis |

All prompts end with `Return ONLY valid JSON, no markdown fences` to enforce structured output. GovernanceAgent has no LLM prompt — deterministic rules only.

---

## LiteLLM Provider Routing (`backend/core/llm.py`)

```python
# Switching providers — only .env change needed, zero code change
LLM_PROVIDER=genailab
MODEL_HEAVY=azure_ai/genailab-maas-Llama-3.2-90B-Vision-Instruct
MODEL_LIGHT=azure/genailab-maas-gpt-4.1-mini
```

Key functions in `backend/core/llm.py`:

| Function | Used by | Purpose |
|---|---|---|
| `complete(model_alias, system, user_msg)` | Policy, Inventory, Claim agents | Text-only LLM call → `(content, in_tokens, out_tokens)` |
| `complete_multimodal(model_alias, system, frames_b64, text)` | InspectorAgent | Vision call with base64 frames + text → `(content, in_tokens, out_tokens)` |
| `active_models()` | Logging | Returns `{heavy: "...", light: "..."}` for the active provider |

---

## ERP MCP Server (`erp_service/mcp_server.py`)

The ERP MCP server exposes 10 tools via the Model Context Protocol:

| Domain | Tools |
|---|---|
| Claims | `submit_freight_claim`, `get_claim_by_id`, `list_erp_claims`, `update_claim_status` |
| SLA | `lookup_vendor_sla`, `search_sla_policies`, `check_claim_eligibility` |
| Inventory | `get_inventory_by_sku`, `search_inventory_by_name`, `list_inventory` |
| POs | `get_purchase_order`, `list_purchase_orders` |

**Transport:** Default = stdio (spawned as subprocess by agents). Run with `--sse` for HTTP SSE on port 8002.

```bash
# Test MCP server tools manually (SSE mode)
python -m erp_service.mcp_server --sse
# → MCP server on http://localhost:8002
```

**MCP client bridge** (`backend/mcp/erp_mcp.py`):

| Function | Used by | Description |
|---|---|---|
| `run_mcp_tool_loop(messages, model_alias, system_prompt)` | PolicyAgent, InventoryAgent | Full LLM→tool→LLM loop; LLM decides which ERP tools to call |
| `call_mcp_tool(tool_name, arguments)` | GovernanceAgent | Single direct tool call; no LLM involved |

Both are sync wrappers that run async MCP client code in a `ThreadPoolExecutor`. Safe to call from LangGraph sync nodes within FastAPI async context.

**Fallback chain:**
```
PolicyAgent:    MCP tool loop  →  Qdrant RAG + direct complete()
InventoryAgent: MCP tool loop  →  direct ERP JSON + direct complete()
GovernanceAgent: MCP submit    →  HTTP submit_claim_to_erp()
```

---

## ERP Service-Account Flow

```
GovernanceAgent (compliance passed)
   │
   ▼  call_mcp_tool("submit_freight_claim", payload)   ← MCP primary
   │
   MCP server spawns as stdio subprocess, calls:
   ▼  POST /api/auth/token  {username: "freightai-service", password: ...}
ERP :8001  →  JWT (role: erp_service)
   │
   ▼  POST /api/claims  {claim_id, po_number, vendor_id, ..., claim_narrative}
ERP claims store  →  erp_status: "received"
   │
   ▼  ERP Dashboard (port 3001)
Admin/Manager reviews → Approve / Reject / Mark Paid
```

If MCP fails, falls back to `submit_claim_to_erp()` (direct HTTP). If both fail, pipeline logs a warning and continues — claims are stored locally in the main app. Token is cached thread-safely in `backend/tools/erp_tool.py`, auto-refreshes on 401.

---

## How to Add a New Agent

1. Add output Pydantic model to `backend/agents/state.py` and add field to `FreightState`
2. Create `backend/agents/your_agent.py`:
   ```python
   from backend.core.llm import complete
   from backend.agents.state import FreightState
   def your_agent(state: FreightState) -> dict:
       content, in_tok, out_tok = complete("light", SYSTEM_PROMPT, user_msg)
       return {"your_output_field": parsed_result}
   ```
3. Wire in `backend/agents/graph.py`: add node + edge
4. Add `backend/tests/test_your_agent.py` with `@patch("backend.core.llm.litellm.completion")`

---

## Common Issues

| Issue | Fix |
|---|---|
| Qdrant `Connection refused` | `docker-compose up -d`, wait 5s |
| Claude returns non-JSON | All prompts end with `Return ONLY valid JSON, no markdown fences` |
| Empty video frames | `cv2.VideoCapture` needs absolute path; check `UPLOAD_DIR` |
| `ModuleNotFoundError: backend` | Run from repo root: `python -m backend.rag.ingest` |
| FreightAI JWT 401 | Use `POST /api/auth/token` with `worker`/`secret`; pass `Authorization: Bearer <token>` |
| ERP JWT 401 | Use `POST /api/auth/token` on **port 8001** with `admin`/`secret` |
| ERP claims not appearing | Check that GovernanceAgent ran (compliance_passed=True) and ERP service is on port 8001 |
| LiteLLM `cffi` error | `pip install cffi --force-reinstall` |
| ERP frontend 404 on `/api/*` | Confirm `erp_service` is running on port 8001 (`uvicorn erp_service.main:app --port 8001`) |
| MCP `ModuleNotFoundError` | Run agents from repo root; `erp_service` package must be importable |
| MCP subprocess hangs | Check `erp_service/mcp_server.py` has no syntax errors: `python -m erp_service.mcp_server --sse` |
| Agent uses RAG/ERP fallback | MCP path failed silently; check logs for `MCP:` prefix in audit error field |

---

## Test Commands

```bash
# All unit tests (mocked LLM — no API key needed)
pytest backend/tests/ -v

# Integration test only (real API key required)
pytest backend/tests/test_graph_integration.py -v

# TypeScript check — FreightAI frontend
cd frontend && npx tsc --noEmit

# TypeScript check — ERP frontend
cd erp_frontend && npx tsc --noEmit

# Re-ingest SLA PDFs (after editing PDFs)
python -m backend.rag.ingest --recreate
```

---

## Model IDs Reference

```python
# backend/core/llm.py defaults
SONNET = "claude-sonnet-4-6"          # vision + complex reasoning (InspectorAgent, ClaimAgent)
HAIKU  = "claude-haiku-4-5-20251001"  # fast text-only (PolicyAgent, InventoryAgent)
```

---

## ERP RBAC Reference

```python
# erp_service/auth.py
ROLE_PERMISSIONS = {
    "erp_admin":   {"read_inventory", "read_po", "write_po", "read_claims", "write_claims", "delete_claims"},
    "erp_manager": {"read_inventory", "read_po", "write_po", "read_claims", "write_claims"},
    "erp_viewer":  {"read_inventory", "read_po", "read_claims"},
    "erp_service": {"read_inventory", "read_po", "read_claims", "write_claims"},  # FreightAI agent
}
```

Demo users (all password `secret`): `admin`, `manager`, `viewer`, `freightai-service`
