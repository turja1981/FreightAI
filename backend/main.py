"""FreightAI FastAPI application."""
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import audit, auth_routes, claims, process, upload

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)

app = FastAPI(
    title="FreightAI — Agentic Freight Reconciliation API",
    description="Zero-touch freight claim processing via multimodal AI agents",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router, prefix="/api", tags=["auth"])
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(process.router, prefix="/api", tags=["process"])
app.include_router(claims.router, prefix="/api", tags=["claims"])
app.include_router(audit.router, prefix="/api", tags=["audit"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "FreightAI"}
