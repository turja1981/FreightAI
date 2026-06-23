from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = "sk-placeholder"
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection: str = "freight_sla_policies"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    upload_dir: str = "/tmp/freightai"
    data_dir: str = str(Path(__file__).parent / "data")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
