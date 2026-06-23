# FreightAI — Agentic Multimodal QA & Automated Freight Reconciliation System

> Hackathon project: Zero-touch freight damage claim processing via multimodal AI agents

## Problem

Damaged freight processing in warehouses is manual, error-prone, and slow. Workers must photograph damage, cross-check vendor SLAs, query ERP systems, and manually file claims — a process that takes hours and is prone to mistakes.

## Solution

FreightAI automates the entire workflow in under 60 seconds using a 5-agent LangGraph pipeline:

```
Warehouse video (15s)
       ↓
[InspectorAgent]   Claude claude-sonnet-4-6 VISION  →  DamageAssessment
[PolicyAgent]      Claude Haiku 4.5 + Qdrant RAG   →  PolicyMatch (SLA)
[InventoryAgent]   Claude Haiku 4.5 + ERP JSON     →  InventoryImpact
[ClaimAgent]       Claude claude-sonnet-4-6 TEXT    →  ClaimOutput + claim_id
[GovernanceAgent]  Regex + structlog (no LLM)       →  PII scrub + audit
       ↓
Structured insurance claim with vendor accountability
```

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, shadcn/ui, Tailwind CSS, recharts |
| Backend | Python FastAPI + uvicorn |
| Agent Orchestration | LangGraph StateGraph |
| LLM | Claude claude-sonnet-4-6 (vision), Claude Haiku 4.5 (text) |
| Vector Store | Qdrant + sentence-transformers |
| AI Governance | JWT/RBAC, PII regex, structlog audit |

## Quick Start

```bash
# 1. Start Qdrant
docker-compose up -d

# 2. Python backend
pip install -r backend/requirements.txt
cp .env.example .env    # add your ANTHROPIC_API_KEY
python -m backend.data.generate_sla_pdfs
python -m backend.rag.ingest
uvicorn backend.main:app --reload --port 8000

# 3. Next.js frontend
cd frontend && npm install && npm run dev
```

Open http://localhost:3000

**Demo credentials:** username `worker`, password `secret`

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full Mermaid diagram.

## Prompt Engineering

See [docs/prompt_engineering.md](docs/prompt_engineering.md) for agent prompt strategy.

## Evaluation Criteria Coverage

| Criterion | Implementation |
|---|---|
| Problem Decomposition | 5 single-responsibility LangGraph nodes |
| Solutioning Concept | Multimodal AI + RAG + ERP in one pipeline |
| Code Explainability | Named prompt constants, Pydantic models, structlog |
| Functional Testing | `pytest backend/tests/ -v` |
| Prompt Engineering | Per-agent system prompts with JSON schema enforcement |
| Enterprise AI KPI | Dashboard with recharts (severity, alert level, value) |
| Optimal AI Usage | Sonnet for vision/synthesis, Haiku for text, no LLM for governance |
| Architecture Diagram | Mermaid flowchart in docs/ |
| Code Structure | `/agents`, `/tools`, `/rag`, `/api/routes` clean separation |
| Security & Compliance | JWT RBAC, PII scrub, structlog audit trail |
| Solution Completeness | Real multimodal calls, real RAG, real ERP, full UI |
