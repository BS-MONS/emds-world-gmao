from sqlalchemy.orm import Session


def translate_batch(texts: list[str], target_lang: str, db: Session) -> dict[str, str]:
    """Return source strings unchanged; no external translation service is used."""
    unique_texts = [t for t in dict.fromkeys(texts) if t and t.strip()]
    return {text: text for text in unique_texts}
