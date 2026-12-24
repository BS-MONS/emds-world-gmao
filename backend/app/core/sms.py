from pathlib import Path
from datetime import datetime


SMS_LOG = Path(__file__).resolve().parent.parent.parent / "sms.outbox.log"


def send_sms(to_number: str, body: str) -> dict:
    """Write an SMS notification to the local outbox."""
    if not to_number:
        return {"sent": False, "detail": "missing recipient phone number"}

    SMS_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SMS_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"\n--- {datetime.utcnow().isoformat()}Z ---\nTO: {to_number}\n{body}\n")
    return {"sent": False, "queued": True, "detail": f"Written to local {SMS_LOG.name}"}
