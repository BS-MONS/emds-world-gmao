import shutil
import uuid
from pathlib import Path
from typing import Dict

from fastapi import HTTPException, UploadFile


def save_upload(
    file: UploadFile,
    dest_dir: Path,
    allowed_types: Dict[str, str],
    max_size_bytes: int,
    filename_prefix: str = "",
) -> str:
    """Validate an upload's content type, persist it under dest_dir, and return its filename.

    Matches on content type first, falling back to the upload's filename suffix
    (some mobile browsers/cameras omit or misreport the content type).

    Raises HTTPException(400) for an unsupported content type or an oversized file
    (the partially-written file is removed before raising in the latter case).
    """
    extension = allowed_types.get(file.content_type or "")
    if not extension:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix in allowed_types.values():
            extension = suffix
    if not extension:
        raise HTTPException(status_code=400, detail="Format de fichier non accepté")

    filename = f"{filename_prefix}{uuid.uuid4().hex}{extension}"
    destination = dest_dir / filename
    with destination.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    if destination.stat().st_size > max_size_bytes:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"Fichier trop volumineux (maximum {max_size_bytes // (1024 * 1024)} Mo)",
        )

    return filename
