"""Lightweight, deterministic NLP for maintenance work-order descriptions.

The pipeline intentionally has no model download or network dependency, so it
also works in EMDS World's offline and packaged desktop modes.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in text if not unicodedata.combining(char))


LEXICONS = {
    "electrical": {"electrique", "electrical", "voltage", "tension", "fusible", "fuse", "relais", "relay", "court-circuit"},
    "mechanical": {"mecanique", "mechanical", "roulement", "bearing", "arbre", "shaft", "engrenage", "gear", "courroie", "belt"},
    "hydraulic": {"hydraulique", "hydraulic", "huile", "oil", "pression", "pressure", "fuite", "leak", "pompe", "pump"},
    "automation": {"automate", "plc", "capteur", "sensor", "robot", "code erreur", "error code", "calibration"},
    "thermal": {"temperature", "surchauffe", "overheat", "chaud", "hot", "vapeur", "steam"},
}

FAULT_TERMS = {
    "vibration", "bruit", "noise", "fuite", "leak", "surchauffe", "overheat",
    "panne", "failure", "defaut", "fault", "bloque", "blocked", "casse",
    "broken", "usure", "wear", "alarme", "alarm", "erreur", "error",
}

EQUIPMENT_TERMS = {
    "moteur", "motor", "pompe", "pump", "compresseur", "compressor",
    "convoyeur", "conveyor", "robot", "ventilateur", "fan", "chaudiere",
    "boiler", "capteur", "sensor", "roulement", "bearing", "relais", "relay",
}

CRITICAL_TERMS = {
    "critique", "critical", "urgence", "urgent", "danger", "incendie", "fire",
    "production bloquee", "production stopped", "arret total", "total shutdown",
    "fumee", "smoke", "electrocution",
}
HIGH_TERMS = {
    "panne", "failure", "arrete", "stopped", "bloque", "blocked",
    "surchauffe", "overheat", "fuite", "leak", "alarme", "alarm",
}
POSITIVE_TERMS = {"resolu", "resolved", "repare", "repaired", "normal", "stable", "operationnel", "operational"}
NEGATIVE_TERMS = FAULT_TERMS | CRITICAL_TERMS | HIGH_TERMS

TOKEN_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9][a-zA-ZÀ-ÿ0-9_-]*")
ASSET_RE = re.compile(r"\b[A-Z]{1,8}[-_]\d{1,8}[A-Z0-9_-]*\b")


def _matches(normalized: str, terms: set[str]) -> list[str]:
    return sorted(term for term in terms if re.search(rf"\b{re.escape(term)}\b", normalized))


def analyze_maintenance_text(text: str) -> dict:
    """Analyze English or French maintenance text and return explainable hints."""
    cleaned = " ".join(text.split())
    normalized = _normalize(cleaned)
    tokens = [_normalize(token) for token in TOKEN_RE.findall(cleaned)]

    category_scores = {
        category: sum(1 for term in terms if re.search(rf"\b{re.escape(term)}\b", normalized))
        for category, terms in LEXICONS.items()
    }
    best_category, best_score = max(category_scores.items(), key=lambda item: item[1])
    category = best_category if best_score else "general"

    critical = _matches(normalized, CRITICAL_TERMS)
    high = _matches(normalized, HIGH_TERMS)
    if critical:
        priority = "Critique"
        urgency_score = min(1.0, 0.75 + 0.05 * len(critical) + 0.03 * len(high))
    elif len(high) >= 2:
        priority = "Haute"
        urgency_score = min(0.74, 0.45 + 0.08 * len(high))
    elif high:
        priority = "Moyenne"
        urgency_score = 0.4
    else:
        priority = "Basse"
        urgency_score = 0.1

    positive_count = len(_matches(normalized, POSITIVE_TERMS))
    negative_count = len(_matches(normalized, NEGATIVE_TERMS))
    sentiment_score = (positive_count - negative_count) / max(1, positive_count + negative_count)
    sentiment = "negative" if sentiment_score < -0.2 else "positive" if sentiment_score > 0.2 else "neutral"

    faults = _matches(normalized, FAULT_TERMS)
    equipment = _matches(normalized, EQUIPMENT_TERMS)
    asset_ids = sorted(set(ASSET_RE.findall(cleaned)))
    keywords = [
        token for token, _ in Counter(
            token for token in tokens if len(token) > 3 and token not in {"avec", "pour", "dans", "that", "with", "from", "this"}
        ).most_common(8)
    ]

    return {
        "language": "fr" if any(word in normalized.split() for word in ("le", "la", "les", "une", "avec", "panne")) else "en",
        "category": category,
        "suggested_priority": priority,
        "urgency_score": round(urgency_score, 2),
        "sentiment": sentiment,
        "sentiment_score": round(sentiment_score, 2),
        "entities": {"equipment": equipment, "faults": faults, "asset_ids": asset_ids},
        "keywords": keywords,
        "matched_signals": sorted(set(critical + high)),
    }
