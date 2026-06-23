# FreightAI — Claude Code Navigation Guide

## What This Project Does

Zero-touch agentic freight claim system: warehouse worker uploads a 15-second damaged-freight video → 5 LangGraph agents run in sequence → structured insurance claim output in <60 seconds.

## Architecture

```
Video/Audio Upload
       │
       ▼
  FastAPI Backend (port 8000)
       │
       ▼
  LangGraph StateGraph
       │
  ┌────▼──────────────────────────────────────────┐
  │  [1] InspectorAgent  claude-sonnet-4-6 VISION │  video frames (base64) + audio transcript
  │  [2] PolicyAgent     claude-haiku-4-5 TEXT    │  Qdrant RAG → top-5 SLA chunks
  │  [3] InventoryAgent  claude-haiku-4-5 TEXT    │  ERP JSON (inventory + POs)
  │  [4] ClaimAgent      claude-sonnet-4-6 TEXT   │  synthesizes all 3 → ClaimOutput
  │  [5] GovernanceAgent NO LLM — regex + logs    │  PII scrub + structlog audit
  └───────────────────────────────────────────────┘
       │
       ▼
  Next.js Frontend (port 3000)
  - KPI Dashboard (recharts)
  - Upload → AgentPipeline tracker
  - ClaimCard list
  - Audit log table
```

## Quick Start

```bash
# 1. Start Qdrant (Docker required)
docker-compose up -d

# 2. Python env
python -m venv venv
source venv/bin/activate          # Linux/Mac
# venv\Scripts\activate           # Windows

pip install -r backend/requirements.txt

# 3. Environment
cp .env.example .env
# Edit .env: set ANTHROPIC_API_KEY

# 4. Ingest SLA PDFs into Qdrant (run once)
python -m backend.rag.ingest

# 5. Start backend
uvicorn backend.main:app --reload --port 8000

# 6. Start frontend (new terminal)
cd frontend && npm install && npm run dev
```

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | YES | — | Anthropic API key |
| `QDRANT_HOST` | no | localhost | Qdrant host |
| `QDRANT_PORT` | no | 6333 | Qdrant port |
| `JWT_SECRET` | YES | — | JWT signing secret (any random string) |
| `JWT_ALGORITHM` | no | HS256 | JWT algorithm |
| `UPLOAD_DIR` | no | /tmp/freightai | File upload directory |

## Key Files (What to Edit)

| File | Role | Description |
|---|---|---|
| `backend/agents/state.py` | AI Engineer | `FreightState` TypedDict + all Pydantic output models |
| `backend/agents/graph.py` | AI Engineer | LangGraph StateGraph wiring |
| `backend/agents/inspector_agent.py` | AI Engineer | Claude vision prompt + frame extraction |
| `backend/agents/policy_agent.py` | AI Engineer | RAG retrieval + Haiku prompt |
| `backend/agents/inventory_agent.py` | AI Engineer | ERP query + Haiku prompt |
| `backend/agents/claim_agent.py` | AI Engineer | Sonnet synthesis prompt |
| `backend/agents/governance_agent.py` | AI Engineer | PII scrub + audit log |
| `backend/tools/vision_tool.py` | Backend | OpenCV frame extractor |
| `backend/tools/pii_tool.py` | Backend | Regex PII scrubber |
| `backend/rag/ingest.py` | Data | PDF → chunk → embed → Qdrant |
| `backend/rag/retriever.py` | Data | Qdrant semantic search |
| `backend/api/routes/process.py` | Backend | POST /api/process → invokes graph |
| `backend/config.py` | Backend | pydantic-settings env config |
| `frontend/components/AgentPipeline.tsx` | Frontend | 5-step live pipeline tracker |
| `frontend/components/ClaimCard.tsx` | Frontend | Claim display card |
| `frontend/app/page.tsx` | Frontend | KPI dashboard |

## Prompt Constants (Prompt Engineering)

| Constant | File | Agent |
|---|---|---|
| `INSPECTOR_SYSTEM_PROMPT` | `backend/agents/inspector_agent.py` | InspectorAgent |
| `POLICY_SYSTEM_PROMPT` | `backend/agents/policy_agent.py` | PolicyAgent |
| `INVENTORY_SYSTEM_PROMPT` | `backend/agents/inventory_agent.py` | InventoryAgent |
| `CLAIM_SYSTEM_PROMPT` | `backend/agents/claim_agent.py` | ClaimAgent |

All prompts enforce JSON schema output. GovernanceAgent has no LLM prompt.

## How to Add a New Agent

1. Add output model to `backend/agents/state.py` and add field to `FreightState`
2. Create `backend/agents/your_agent.py` with `def your_agent(state: FreightState) -> dict`
3. Wire in `backend/agents/graph.py`: `graph.add_node("your_agent", your_agent)` + edge
4. Add `backend/tests/test_your_agent.py` with mocked Anthropic client

## Common Issues

| Issue | Fix |
|---|---|
| `Connection refused` on Qdrant | Run `docker-compose up -d`, wait 5s |
| Claude returns non-JSON | Prompt ends with `Return ONLY valid JSON, no markdown fences` |
| Empty video frames | Check file path; `cv2.VideoCapture` needs absolute path |
| `ModuleNotFoundError: backend` | Run from repo root: `python -m backend.rag.ingest` |
| JWT 401 on all routes | Pass `Authorization: Bearer <token>` header; use `/api/auth/token` to get one |

## Test Commands

```bash
# Run all tests (mocked LLM — no API key needed)
pytest backend/tests/ -v

# Run only integration tests (real API key needed)
pytest backend/tests/test_graph_integration.py -v

# TypeScript check
cd frontend && npx tsc --noEmit

# Re-ingest SLA PDFs (after changing PDFs)
python -m backend.rag.ingest --recreate
```

## Model IDs Reference

```python
SONNET = "claude-sonnet-4-6"          # vision + complex reasoning
HAIKU  = "claude-haiku-4-5-20251001"  # fast text-only tasks
```
