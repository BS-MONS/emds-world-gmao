from pathlib import Path
from datetime import datetime


MAIL_LOG = Path(__file__).resolve().parent.parent.parent / "mail.outbox.log"


def smtp_configured() -> bool:
    return False


def send_email(to_address: str, subject: str, body: str) -> dict:
    """Write an email notification to the local outbox."""
    if not to_address:
        return {"sent": False, "detail": "missing recipient"}

    MAIL_LOG.parent.mkdir(parents=True, exist_ok=True)
    with MAIL_LOG.open("a", encoding="utf-8") as handle:
        handle.write(
            f"\n--- {datetime.utcnow().isoformat()}Z ---\n"
            f"TO: {to_address}\nSUBJECT: {subject}\n{body}\n"
        )
    return {"sent": False, "queued": True, "detail": f"Written to local {MAIL_LOG.name}"}
