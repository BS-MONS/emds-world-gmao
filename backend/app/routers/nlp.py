from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..core.auth import technician_or_above
from ..core.nlp import analyze_maintenance_text
from ..models.models import User

router = APIRouter(prefix="/nlp", tags=["nlp"])


class NLPRequest(BaseModel):
    text: str = Field(min_length=2, max_length=10_000)


class Entities(BaseModel):
    equipment: list[str]
    faults: list[str]
    asset_ids: list[str]


class NLPResult(BaseModel):
    language: Literal["fr", "en"]
    category: str
    suggested_priority: str
    urgency_score: float
    sentiment: Literal["negative", "neutral", "positive"]
    sentiment_score: float
    entities: Entities
    keywords: list[str]
    matched_signals: list[str]


@router.post("/analyze", response_model=NLPResult)
def analyze_text(
    request: NLPRequest,
    _current_user: User = Depends(technician_or_above),
):
    return analyze_maintenance_text(request.text)
