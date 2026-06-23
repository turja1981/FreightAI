from pathlib import Path
from pydantic_settings import BaseSettings


class ERPSettings(BaseSettings):
    erp_jwt_secret: str = "erp-change-me-in-production"
    erp_jwt_algorithm: str = "HS256"
    erp_port: int = 8001
    data_dir: str = str(Path(__file__).parent / "data")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


erp_settings = ERPSettings()
