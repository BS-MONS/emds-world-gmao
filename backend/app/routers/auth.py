from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..core import auth
from ..core.rate_limit import limiter
from ..core.security import (
    new_session_id,
    verify_second_factor,
    two_factor_enabled,
    generate_totp_secret,
    totp_provisioning_uri,
    verify_totp_code,
)
from ..core.email_otp import create_and_send_login_otp, verify_login_otp, mask_phone
from ..schemas import schemas
from ..crud import crud
from ..models import models

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_token(user: models.User) -> dict:
    role_name = user.role.name if user.role else "Technicien"
    access_token = auth.create_access_token(data={"sub": user.username, "sid": new_session_id()})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": role_name,
        "username": user.username,
        "full_name": user.full_name,
        "two_factor_enabled": two_factor_enabled(),
        "requires_email_otp": False,
    }


@router.post("/login", response_model=schemas.Token)
@limiter.limit("10/minute")
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = crud.get_user_by_username(db, username=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nom d'utilisateur ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ce compte a ete desactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_second_factor(user, form_data.scopes[0] if form_data.scopes else None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Code 2FA requis ou invalide",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if getattr(user, "email_otp_enabled", False):
        if not user.phone:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Le code de connexion SMS est active pour ce compte, mais aucun numero de telephone n'est enregistre. Contactez un administrateur.",
            )
        create_and_send_login_otp(db, user)
        role_name = user.role.name if user.role else "Technicien"
        return {
            "role": role_name,
            "username": user.username,
            "full_name": user.full_name,
            "two_factor_enabled": two_factor_enabled(),
            "requires_email_otp": True,
            "email_hint": mask_phone(user.phone),
        }

    return _issue_token(user)


@router.post("/login/verify-email-otp", response_model=schemas.Token)
@limiter.limit("10/minute")
def verify_email_otp(request: Request, payload: schemas.EmailOTPVerifyRequest, db: Session = Depends(get_db)):
    user = crud.get_user_by_username(db, username=payload.username)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Identifiants invalides")
    if not verify_login_otp(db, user, payload.code):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Code invalide ou expire")
    crud.create_audit_log(db, user.id, "Connexion via code e-mail", "User", user.id)
    return _issue_token(user)


@router.post("/login/resend-email-otp")
@limiter.limit("5/minute")
def resend_email_otp(request: Request, payload: schemas.EmailOTPResendRequest, db: Session = Depends(get_db)):
    user = crud.get_user_by_username(db, username=payload.username)
    if not user or not getattr(user, "email_otp_enabled", False):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Non applicable pour ce compte")
    result = create_and_send_login_otp(db, user)
    return result

@router.get("/me", response_model=schemas.User)
def get_me(current_user: schemas.User = Depends(auth.get_current_user)):
    return current_user

@router.post("/register", response_model=schemas.User)
def register(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.admin_only),
):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nom d'utilisateur déjà pris"
        )
    if crud.get_user_by_email(db, email=user.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette adresse e-mail est deja utilisee par un autre compte"
        )
    return crud.create_user(db, user)


@router.post("/2fa/setup", response_model=schemas.TwoFactorSetupResponse)
def setup_two_factor(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Generate a new TOTP secret for the current user. Not active until /2fa/confirm succeeds."""
    secret = generate_totp_secret()
    current_user.totp_secret = secret
    current_user.totp_enabled = False
    db.commit()
    return {
        "secret": secret,
        "otpauth_url": totp_provisioning_uri(secret, current_user.username),
    }


@router.post("/2fa/confirm")
def confirm_two_factor(
    payload: schemas.TwoFactorCodeRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if not current_user.totp_secret or not verify_totp_code(current_user.totp_secret, payload.code):
        raise HTTPException(status_code=400, detail="Code de vérification invalide")
    current_user.totp_enabled = True
    db.commit()
    crud.create_audit_log(db, current_user.id, "Activation de l'authentification à deux facteurs", "User", current_user.id)
    return {"success": True, "totp_enabled": True}


@router.post("/2fa/disable")
def disable_two_factor(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    current_user.totp_secret = None
    current_user.totp_enabled = False
    db.commit()
    crud.create_audit_log(db, current_user.id, "Désactivation de l'authentification à deux facteurs", "User", current_user.id)
    return {"success": True, "totp_enabled": False}
