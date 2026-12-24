import os
from datetime import datetime
from uuid import uuid4

import pyotp
from sqlalchemy.orm import Session


def two_factor_enabled() -> bool:
    return os.getenv("GMAO_2FA_ENABLED", "false").lower() in {"1", "true", "yes"}


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def totp_provisioning_uri(secret: str, username: str, issuer: str = "EMDS World") -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=issuer)


def verify_totp_code(secret: str | None, code: str | None) -> bool:
    if not secret or not code:
        return False
    return pyotp.TOTP(secret).verify(code, valid_window=1)


def verify_second_factor(user, code: str | None) -> bool:
    """Require a TOTP code only for users who have enrolled their own authenticator.

    Per-user secrets replace the previous single shared GMAO_2FA_CODE demo value.
    """
    if not two_factor_enabled():
        return True
    if not getattr(user, "totp_enabled", False):
        return True
    return verify_totp_code(user.totp_secret, code)


def new_session_id() -> str:
    return uuid4().hex


def revoke_session(db: Session, session_id: str) -> None:
    from ..models.models import RevokedSession

    if not db.query(RevokedSession).filter(RevokedSession.session_id == session_id).first():
        db.add(RevokedSession(session_id=session_id))
        db.commit()


def is_session_revoked(db: Session, session_id: str | None) -> bool:
    from ..models.models import RevokedSession

    if not session_id:
        return False
    return db.query(RevokedSession).filter(RevokedSession.session_id == session_id).first() is not None


def security_status(db: Session) -> dict:
    from ..models.models import RevokedSession

    return {
        "two_factor_enabled": two_factor_enabled(),
        "session_revocation_enabled": True,
        "revoked_sessions": db.query(RevokedSession).count(),
        "checked_at": datetime.utcnow().isoformat() + "Z",
    }
