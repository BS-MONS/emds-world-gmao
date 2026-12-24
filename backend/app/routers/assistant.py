from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..core.auth import technician_or_above
from ..core.database import get_db
from ..core.groq_client import GroqError, chat_completion, groq_configured
from ..core.predictive_maintenance import rank_equipment_by_risk
from ..models import models

router = APIRouter(prefix="/assistant", tags=["assistant"])

SYSTEM_PROMPT = (
    "Tu es l'assistant de maintenance de EMDS World, un logiciel de GMAO "
    "(gestion de maintenance assistee par ordinateur) pour un site industriel. "
    "Tu aides les techniciens et responsables de maintenance a diagnostiquer des "
    "pannes, comprendre les priorites d'intervention, et interpreter les scores "
    "de risque de panne predictifs. Reponds toujours dans la meme langue que le "
    "dernier message de l'utilisateur (francais, anglais, arabe, espagnol, "
    "peu importe la langue employee) - ne traduis pas et ne bascule pas vers une "
    "autre langue de ta propre initiative. Sois concis et concret. Si la question "
    "porte sur une machine precise, appuie-toi sur les donnees fournies ci-dessous "
    "plutot que d'inventer des chiffres. Si tu ne disposes pas d'une information, "
    "dis-le clairement plutot que de deviner."
)


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)


class ChatResponse(BaseModel):
    reply: str


def _fleet_context(db: Session) -> str:
    total = db.query(models.Equipment).count()
    at_risk = rank_equipment_by_risk(db, limit=15)
    if not at_risk:
        return f"Le parc compte {total} equipements. Aucune donnee de risque disponible pour le moment."
    lines = [f"Le parc compte {total} equipements. Les machines les plus a risque actuellement :"]
    for item in at_risk:
        lines.append(
            f"- {item['equipment_name']} ({item['equipment_code']}), statut {item['status']}, "
            f"risque {item['risk_score']}% ({item['risk_level']})"
        )
    return "\n".join(lines)


@router.get("/status")
def assistant_status(_current_user: models.User = Depends(technician_or_above)):
    return {"configured": groq_configured()}


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    _current_user: models.User = Depends(technician_or_above),
):
    if not groq_configured():
        raise HTTPException(status_code=503, detail="L'assistant IA n'est pas configure sur ce serveur.")

    messages = [{"role": "system", "content": SYSTEM_PROMPT + "\n\n" + _fleet_context(db)}]
    for turn in payload.history[-10:]:
        messages.append({"role": turn.role, "content": turn.content})
    messages.append({"role": "user", "content": payload.message})

    try:
        reply = chat_completion(messages)
    except GroqError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return {"reply": reply}
