from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── LLM Provider ──────────────────────────────────────────────────────────
    # Options: anthropic | openai | gemini | genailab
    llm_provider: str = "anthropic"

    # Override default model pair for the active provider (optional)
    # If unset, per-provider defaults in backend/core/llm.py are used.
    model_heavy: Optional[str] = None   # vision + complex reasoning (InspectorAgent, ClaimAgent)
    model_light: Optional[str] = None   # fast text-only (PolicyAgent, InventoryAgent)

    # ── Anthropic ─────────────────────────────────────────────────────────────
    anthropic_api_key: str = "sk-placeholder"

    # ── OpenAI ────────────────────────────────────────────────────────────────
    openai_api_key: str = "sk-placeholder"
    openai_api_base: Optional[str] = None  # leave None for default api.openai.com

    # ── Google Gemini ─────────────────────────────────────────────────────────
    google_api_key: str = "placeholder"

    # ── TCS GenAI Lab MaaS ────────────────────────────────────────────────────
    # Base URL: https://genailab.tcs.in/
    # Models:   azure/genailab-maas-gpt-4o, azure/genailab-maas-gpt-4.1-mini,
    #           azure_ai/genailab-maas-Llama-3.2-90B-Vision-Instruct,
    #           gemini/gemini-2.5-pro, gemini/gemini-2.5-flash, etc.
    genailab_api_key: str = "sk-placeholder"
    genailab_api_base: str = "https://genailab.tcs.in/"

    # ── ERP Microservice ──────────────────────────────────────────────────────
    # Separate ERP service running on port 8001
    erp_service_url: str = "http://localhost:8001"
    erp_service_user: str = "freightai-service"    # service-account username
    erp_service_password: str = "secret"            # service-account password

    # ── Infrastructure ────────────────────────────────────────────────────────
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection: str = "freight_sla_policies"

    # ── Auth ──────────────────────────────────────────────────────────────────
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"

    # ── Storage ───────────────────────────────────────────────────────────────
    upload_dir: str = "/tmp/freightai"
    data_dir: str = str(Path(__file__).parent / "data")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
