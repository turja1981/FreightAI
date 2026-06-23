# Prompt Engineering Strategy

## Core Principle: Schema-First Prompting

Every agent in the FreightAI pipeline is given a **system prompt that specifies the exact JSON output schema**. This eliminates parsing ambiguity and makes agent outputs deterministic enough to wire into Pydantic models.

### Why per-agent system prompts instead of a single orchestrator prompt?

| Approach | Problem |
|---|---|
| Single monolith prompt | Context grows with each agent; increases hallucination and cost |
| Per-agent system prompts | Each agent sees only what it needs; smaller context = higher accuracy |

---

## Agent Prompt Designs

### InspectorAgent (claude-sonnet-4-6 — Multimodal)

**Challenge:** Claude must reason across 5 video frames AND an audio transcript simultaneously.

**Strategy:**
1. Send images as `{"type": "image", "source": {"type": "base64", ...}}` content blocks
2. Append transcript as final `{"type": "text", ...}` block
3. System prompt defines `severity` as an enum (`low|medium|high|critical`) to prevent free-form values
4. System prompt explains severity thresholds explicitly so Claude doesn't guess

**Key prompt excerpt:**
```
Return ONLY valid JSON, no markdown fences, no explanation.
```
This single line prevents the most common failure mode: Claude wrapping JSON in ` ```json ``` `.

---

### PolicyAgent (claude-haiku-4-5 — Text Only)

**Challenge:** SLA documents are dense legal text. Haiku must extract structured fields from prose.

**Strategy:**
1. RAG retrieves top-5 most relevant SLA chunks via Qdrant (semantic similarity on damage type + severity)
2. Prompt explicitly names each output field so Haiku knows what to look for
3. Fallback instruction: "If not found in excerpts, use reasonable defaults"

**Why Haiku here?** RAG does the hard retrieval work; the LLM only needs to extract fields from already-relevant text. Haiku is 10x cheaper and 3x faster than Sonnet for this task.

---

### InventoryAgent (claude-haiku-4-5 — Text Only)

**Challenge:** ERP data is structured JSON but must be cross-referenced with damage types from InspectorAgent.

**Strategy:**
1. Pass both the ERP JSON and the `DamageAssessment` together
2. Prompt instructs: "Set manufacturing_halt_risk to true only if critical components are at high/critical severity AND buffer stock is insufficient" — this prevents over-triggering alerts

---

### ClaimAgent (claude-sonnet-4-6 — Text Only)

**Challenge:** This is the synthesis step. The model must make a business judgment (escalate? reject?) based on all upstream data.

**Strategy:**
1. Use Sonnet (not Haiku) for quality of business reasoning
2. Prompt provides explicit `status` and `alert_level` mapping rules — no ambiguity
3. `total_claim_value = min(estimated_loss_value, max_claim_value)` — the constraint is stated in the prompt to ensure correct financial capping

---

### GovernanceAgent — No LLM

**Decision:** Use deterministic regex, not an LLM, for PII detection.

**Rationale:**
- LLMs are non-deterministic and could miss or hallucinate PII
- Regex patterns for SSN, credit cards, emails, passports are exact
- Cheaper, faster, auditable
- Compliance requires reproducibility — a regex always behaves the same way

---

## Failure Mode Handling

| Failure | Prevention |
|---|---|
| Claude returns markdown-fenced JSON | System prompt ends with `Return ONLY valid JSON, no markdown fences` |
| Missing required field in JSON | Pydantic validation catches it; agent returns error entry |
| Claude returns explanation + JSON | `json.loads()` will fail → caught by `except Exception` → error appended to state |
| Haiku hallucinates a policy clause | RAG context is prepended — Claude should quote from it, not invent |

---

## Token Efficiency

| Agent | Model | Avg Input Tokens | Avg Output Tokens |
|---|---|---|---|
| InspectorAgent | claude-sonnet-4-6 | ~6,000 (images heavy) | ~300 |
| PolicyAgent | claude-haiku-4-5 | ~2,000 | ~400 |
| InventoryAgent | claude-haiku-4-5 | ~1,500 | ~350 |
| ClaimAgent | claude-sonnet-4-6 | ~2,500 | ~500 |
| GovernanceAgent | None | 0 | 0 |

Total per claim: ~$0.08-0.15 at current API pricing.
