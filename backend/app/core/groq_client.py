"""Thin client for Groq's OpenAI-compatible chat completions API, used to
power the mobile app's "Assistant IA" maintenance chatbot.

The API key is read from the GROQ_API_KEY environment variable (backend/.env)
and never leaves the server — the mobile/web clients only ever see the
generated reply, not the key itself.
"""

import os

import httpx

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


class GroqError(Exception):
    pass


def groq_configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def chat_completion(messages: list[dict], temperature: float = 0.4, max_tokens: int = 900) -> str:
    """messages: list of {"role": "system"|"user"|"assistant", "content": str}."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise GroqError("GROQ_API_KEY n'est pas configurée sur le serveur.")

    try:
        response = httpx.post(
            GROQ_API_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": GROQ_MODEL,
                "messages": messages,
                "temperature": temperature,
                # gpt-oss models emit their chain-of-thought as a separate
                # "reasoning" field before the final "content" — without this,
                # a low max_tokens budget gets consumed entirely by reasoning
                # and "content" comes back empty.
                "reasoning_effort": "low",
                "max_tokens": max_tokens,
            },
            timeout=30.0,
        )
    except httpx.RequestError as exc:
        raise GroqError(f"Impossible de contacter le service IA : {exc}") from exc

    if response.status_code != 200:
        detail = response.text[:500]
        raise GroqError(f"Le service IA a renvoyé une erreur ({response.status_code}) : {detail}")

    data = response.json()
    try:
        content = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as exc:
        raise GroqError("Réponse du service IA invalide.") from exc
    if not content:
        raise GroqError("Le modèle n'a pas produit de réponse (réessayez avec une question plus courte).")
    return content
