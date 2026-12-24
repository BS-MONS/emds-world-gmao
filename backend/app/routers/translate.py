from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Dict, List

from ..core.database import get_db
from ..core.auth import get_current_user
from ..core.translate import translate_batch
from ..models import models

router = APIRouter(prefix="/translate", tags=["translate"])


class TranslateBatchRequest(BaseModel):
    texts: List[str] = Field(default_factory=list, max_length=200)
    target_lang: str


class TranslateBatchResponse(BaseModel):
    translations: Dict[str, str]


@router.post("/batch", response_model=TranslateBatchResponse)
def translate_batch_endpoint(
    payload: TranslateBatchRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    translations = translate_batch(payload.texts, payload.target_lang, db)
    return {"translations": translations}
