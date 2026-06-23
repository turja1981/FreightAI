"""FreightAI ERP Microservice — runs on port 8001."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from erp_service.routes import auth_routes, claims, inventory, purchase_orders

app = FastAPI(
    title="FreightAI ERP Service",
    description=(
        "Standalone ERP microservice for inventory, purchase orders, and claims. "
        "Called by the FreightAI agentic pipeline via service-account JWT. "
        "Human roles: erp_admin | erp_manager | erp_viewer. "
        "Service role: erp_service (FreightAI agent)."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router, prefix="/api", tags=["auth"])
app.include_router(inventory.router, prefix="/api", tags=["inventory"])
app.include_router(purchase_orders.router, prefix="/api", tags=["purchase-orders"])
app.include_router(claims.router, prefix="/api", tags=["claims"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "FreightAI ERP", "port": 8001}
