"""GET /api/audit — retrieve KPI and audit data."""
from fastapi import APIRouter, Depends

from backend.api.auth import TokenPayload, require_role
from backend.api.routes.claims import claims_store

router = APIRouter()


@router.get("/audit/kpi")
async def get_kpi(
    _user: TokenPayload = Depends(require_role("admin", "claims_auditor")),
) -> dict:
    claims = list(claims_store.values())
    if not claims:
        return {
            "total_claims": 0,
            "avg_claim_value": 0,
            "by_severity": {},
            "by_alert_level": {},
            "total_claim_value": 0,
        }

    by_severity: dict[str, int] = {}
    by_alert: dict[str, int] = {}
    total_value = 0.0

    for c in claims:
        sev = c.damage_assessment.severity
        by_severity[sev] = by_severity.get(sev, 0) + 1
        al = c.alert_level
        by_alert[al] = by_alert.get(al, 0) + 1
        total_value += c.total_claim_value

    return {
        "total_claims": len(claims),
        "avg_claim_value": round(total_value / len(claims), 2),
        "total_claim_value": round(total_value, 2),
        "by_severity": by_severity,
        "by_alert_level": by_alert,
    }


@router.get("/audit/token-usage")
async def get_token_usage(
    _user: TokenPayload = Depends(require_role("admin", "claims_auditor")),
) -> dict:
    claims = list(claims_store.values())
    return {
        "claims_processed": len(claims),
        "note": "Detailed per-claim token logs available in structlog output",
    }
