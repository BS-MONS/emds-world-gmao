import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ..models.models import EmailOTP, User
from .sms import send_sms

OTP_TTL_MINUTES = 10
MAX_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 30


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def mask_phone(phone: str) -> str:
    if not phone:
        return phone
    digits_only = phone[-2:]
    return f"{'*' * max(len(phone) - 2, 1)}{digits_only}"


def create_and_send_login_otp(db: Session, user: User) -> dict:
    """Generate a fresh 6-digit code, store its hash, and send it to the user over SMS."""
    if not user.phone:
        return {"sent": False, "detail": "Aucun numero de telephone n'est enregistre pour ce compte."}

    last = (
        db.query(EmailOTP)
        .filter(EmailOTP.user_id == user.id)
        .order_by(EmailOTP.created_at.desc())
        .first()
    )
    if last and (datetime.utcnow() - last.created_at) < timedelta(seconds=RESEND_COOLDOWN_SECONDS):
        return {"sent": False, "detail": "Veuillez patienter avant de redemander un code."}

    code = f"{secrets.randbelow(1_000_000):06d}"
    otp = EmailOTP(
        user_id=user.id,
        code_hash=_hash_code(code),
        expires_at=datetime.utcnow() + timedelta(minutes=OTP_TTL_MINUTES),
    )
    db.add(otp)
    db.commit()

    result = send_sms(
        user.phone,
        f"Bonjour {user.full_name},\n\n"
        f"Votre code de confirmation GMAO Connect est : {code}\n"
        f"Ce code expire dans {OTP_TTL_MINUTES} minutes.\n\n"
        f"Si vous n'etes pas a l'origine de cette demande, ignorez ce message.",
    )
    return {"sent": True, **result}


def verify_login_otp(db: Session, user: User, code: str) -> bool:
    if not code:
        return False
    otp = (
        db.query(EmailOTP)
        .filter(EmailOTP.user_id == user.id, EmailOTP.consumed == False)  # noqa: E712
        .order_by(EmailOTP.created_at.desc())
        .first()
    )
    if not otp or otp.expires_at < datetime.utcnow() or otp.attempts >= MAX_ATTEMPTS:
        return False
    if otp.code_hash != _hash_code(code):
        otp.attempts += 1
        db.commit()
        return False
    otp.consumed = True
    db.commit()
    return True
