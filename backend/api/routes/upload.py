"""POST /api/upload — accept multipart files and save to disk."""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel

from backend.api.auth import TokenPayload, require_role
from backend.config import settings

router = APIRouter()


class UploadResponse(BaseModel):
    job_id: str
    saved_paths: list[str]


@router.post("/upload", response_model=UploadResponse)
async def upload_files(
    files: list[UploadFile] = File(...),
    _user: TokenPayload = Depends(require_role("admin", "warehouse_worker")),
) -> UploadResponse:
    job_id = str(uuid.uuid4())
    upload_root = Path(settings.upload_dir) / job_id
    upload_root.mkdir(parents=True, exist_ok=True)

    saved: list[str] = []
    for file in files:
        dest = upload_root / (file.filename or f"file_{len(saved)}")
        content = await file.read()
        dest.write_bytes(content)
        saved.append(str(dest))

    return UploadResponse(job_id=job_id, saved_paths=saved)
