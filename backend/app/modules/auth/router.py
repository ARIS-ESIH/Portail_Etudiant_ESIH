from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.email import send_password_reset_email, send_verification_email
from app.core.rate_limit import rate_limiter
from app.core.security import (
    build_totp_uri,
    create_access_token,
    generate_opaque_token,
    generate_totp_secret,
    hash_opaque_token,
    hash_password,
    password_needs_rehash,
    validate_password_strength,
    verify_password,
    verify_totp_code,
)
from app.db.session import get_db
from app.modules.audit.service import extract_client_ip, record_audit
from app.modules.auth.dependencies import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    get_current_user,
    verify_csrf,
)
from app.modules.auth.models import ActionToken, ActionTokenPurpose, RefreshToken
from app.modules.auth.schemas import (
    AuthUserSummary,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
    TotpSetupResponse,
    TotpVerifyRequest,
    VerifyEmailRequest,
)
from app.modules.users.models import Profile, Promotion, Role, RoleName, User, UserStatus

router = APIRouter(prefix="/auth", tags=["Authentification"])

VERIFICATION_TOKEN_TTL_HOURS = 24
RESET_TOKEN_TTL_MINUTES = 30
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 300
RESET_MAX_ATTEMPTS = 5
RESET_WINDOW_SECONDS = 600
REGISTER_MAX_ATTEMPTS = 10
REGISTER_WINDOW_SECONDS = 3600


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    csrf_token = secrets.token_urlsafe(24)

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path=f"{settings.api_v1_prefix}/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(REFRESH_COOKIE_NAME, path=f"{settings.api_v1_prefix}/auth")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")


def _check_institutional_email(email: str) -> None:
    settings = get_settings()
    domain = email.rsplit("@", 1)[-1].lower()
    if domain not in settings.allowed_domain_list:
        allowed = ", ".join(settings.allowed_domain_list)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Seules les adresses institutionnelles ({allowed}) sont autorisées.",
        )


async def _revoke_all_user_refresh_tokens(db: AsyncSession, user_id: uuid.UUID) -> None:
    now = datetime.now(UTC)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> RegisterResponse:
    """Inscription avec adresse institutionnelle vérifiée par lien à usage unique (F1)."""
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    reg_ok, reg_retry = rate_limiter.check(
        f"register:ip:{extract_client_ip(request) or 'unknown'}", REGISTER_MAX_ATTEMPTS, REGISTER_WINDOW_SECONDS
    )
    if not reg_ok:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop d'inscriptions depuis cette connexion. Réessayez plus tard.",
            headers={"Retry-After": str(reg_retry)},
        )
    _check_institutional_email(normalized_email)

    try:
        validate_password_strength(payload.password, normalized_email)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un compte existe déjà pour cette adresse institutionnelle.",
        )

    promotion = (
        await db.execute(select(Promotion).where(Promotion.id == payload.promotion_id))
    ).scalar_one_or_none()
    if promotion is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Classe inconnue : choisissez votre niveau dans la liste.",
        )

    role_result = await db.execute(select(Role).where(Role.name == RoleName.STUDENT.value))
    student_role = role_result.scalar_one_or_none()
    if student_role is None:
        student_role = Role(name=RoleName.STUDENT.value, description="Étudiant ESIH")
        db.add(student_role)
        await db.flush()

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        status=UserStatus.PENDING_VERIFICATION.value,
        roles=[student_role],
    )
    user.profile = Profile(
        display_name=payload.display_name.strip(),
        program_id=promotion.program_id,
        promotion_id=promotion.id,
    )
    db.add(user)
    await db.flush()

    raw_token, token_hash = generate_opaque_token()
    verification = ActionToken(
        user_id=user.id,
        purpose=ActionTokenPurpose.EMAIL_VERIFICATION.value,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(hours=VERIFICATION_TOKEN_TTL_HOURS),
    )
    db.add(verification)

    await record_audit(
        db,
        action="auth.register",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        request=request,
    )
    await db.commit()
    send_verification_email(normalized_email, raw_token)

    return RegisterResponse(
        message="Inscription enregistrée. Vérifiez votre courriel institutionnel pour activer votre compte.",
        user_id=user.id,
        dev_verification_token=raw_token if settings.environment == "local" else None,
    )


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Consomme un jeton de vérification à usage unique et active le compte."""
    now = datetime.now(UTC)
    token_hash = hash_opaque_token(payload.token)
    result = await db.execute(
        select(ActionToken).where(
            ActionToken.token_hash == token_hash,
            ActionToken.purpose == ActionTokenPurpose.EMAIL_VERIFICATION.value,
        )
    )
    action_token = result.scalar_one_or_none()

    if (
        action_token is None
        or action_token.consumed_at is not None
        or _ensure_aware(action_token.expires_at) < now
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lien de vérification invalide ou expiré.",
        )

    user_result = await db.execute(select(User).where(User.id == action_token.user_id))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Compte introuvable.")

    action_token.consumed_at = now
    if user.status == UserStatus.PENDING_VERIFICATION.value:
        user.status = UserStatus.ACTIVE.value

    await record_audit(
        db,
        action="auth.verify_email",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        request=request,
    )
    await db.commit()
    return MessageResponse(message="Adresse vérifiée. Vous pouvez maintenant vous connecter.")


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> LoginResponse:
    """Connexion sécurisée avec anti brute-force, Argon2id, 2FA admin et cookies HttpOnly."""
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    client_ip = extract_client_ip(request) or "unknown"

    ip_ok, ip_retry = rate_limiter.check(
        f"login:ip:{client_ip}", LOGIN_MAX_ATTEMPTS * 3, LOGIN_WINDOW_SECONDS
    )
    acct_ok, acct_retry = rate_limiter.check(
        f"login:email:{normalized_email}", LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW_SECONDS
    )
    if not ip_ok or not acct_ok:
        retry_after = max(ip_retry, acct_retry)
        await record_audit(
            db,
            action="auth.login_rate_limited",
            target_type="auth",
            details={"email_domain": normalized_email.rsplit("@", 1)[-1]},
            request=request,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop de tentatives. Réessayez dans {retry_after} secondes.",
            headers={"Retry-After": str(retry_after)},
        )

    result = await db.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        await record_audit(
            db,
            action="auth.login_failed",
            target_type="user",
            actor_id=user.id if user else None,
            target_id=user.id if user else None,
            request=request,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants invalides.",
        )

    if user.status == UserStatus.PENDING_VERIFICATION.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Veuillez confirmer votre adresse institutionnelle avant de vous connecter.",
        )

    if user.status != UserStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte est désactivé. Contactez l'administration.",
        )

    # Double authentification obligatoire pour les administrateurs (Section 4.1)
    if user.has_role(RoleName.ADMIN) and not user.totp_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La double authentification (2FA) doit être activée pour les comptes administrateurs.",
        )

    if user.totp_enabled:
        if not payload.totp_code or not user.totp_secret or not verify_totp_code(user.totp_secret, payload.totp_code):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Code de double authentification (2FA) requis ou invalide.",
            )

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)

    now = datetime.now(UTC)
    user.last_login_at = now

    access_token = create_access_token(str(user.id), user.role_names)
    raw_refresh, refresh_hash = generate_opaque_token(48)
    refresh_record = RefreshToken(
        user_id=user.id,
        family_id=uuid.uuid4(),
        token_hash=refresh_hash,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(refresh_record)

    await record_audit(
        db,
        action="auth.login_success",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        request=request,
    )
    await db.commit()

    _set_auth_cookies(response, access_token, raw_refresh)
    return LoginResponse(
        message="Connexion réussie.",
        user=AuthUserSummary(
            id=user.id,
            email=user.email,
            display_name=user.profile.display_name if user.profile else user.email,
            roles=user.role_names,
            totp_enabled=user.totp_enabled,
        ),
    )


@router.post("/refresh", response_model=MessageResponse)
async def refresh_session(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Rotation du jeton de renouvellement avec révocation de famille si réutilisation détectée."""
    settings = get_settings()
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Jeton de renouvellement absent.",
        )

    now = datetime.now(UTC)
    token_hash = hash_opaque_token(raw_refresh)
    result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    token_record = result.scalar_one_or_none()

    if token_record is None:
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalide.",
        )

    # Si un jeton déjà révoqué est représenté, révoquer toute la famille (vol potentiel)
    if token_record.revoked_at is not None:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token_record.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await record_audit(
            db,
            action="auth.refresh_reuse_detected",
            target_type="user",
            actor_id=token_record.user_id,
            target_id=token_record.user_id,
            details={"family_id": str(token_record.family_id)},
            request=request,
        )
        await db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session révoquée par sécurité. Veuillez vous reconnecter.",
        )

    if _ensure_aware(token_record.expires_at) < now:
        token_record.revoked_at = now
        await db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expirée. Veuillez vous reconnecter.",
        )

    user_result = await db.execute(select(User).where(User.id == token_record.user_id))
    user = user_result.scalar_one_or_none()
    if user is None or user.status != UserStatus.ACTIVE.value:
        token_record.revoked_at = now
        await db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Compte inactif.",
        )

    new_raw_refresh, new_refresh_hash = generate_opaque_token(48)
    new_record = RefreshToken(
        user_id=user.id,
        family_id=token_record.family_id,
        token_hash=new_refresh_hash,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(new_record)
    await db.flush()

    token_record.revoked_at = now
    token_record.replaced_by_id = new_record.id
    await db.commit()

    new_access_token = create_access_token(str(user.id), user.role_names)
    _set_auth_cookies(response, new_access_token, new_raw_refresh)
    return MessageResponse(message="Session renouvelée.")


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Révocation du jeton de renouvellement et suppression des cookies."""
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_refresh:
        token_hash = hash_opaque_token(raw_refresh)
        result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        token_record = result.scalar_one_or_none()
        if token_record is not None and token_record.revoked_at is None:
            token_record.revoked_at = datetime.now(UTC)
            await record_audit(
                db,
                action="auth.logout",
                target_type="user",
                actor_id=token_record.user_id,
                target_id=token_record.user_id,
                request=request,
            )
            await db.commit()

    _clear_auth_cookies(response)
    return MessageResponse(message="Déconnexion effectuée.")


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ForgotPasswordResponse:
    """Réinitialisation par lien unique — réponse identique que le compte existe ou non."""
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    client_ip = extract_client_ip(request) or "unknown"

    ip_ok, ip_retry = rate_limiter.check(
        f"reset:ip:{client_ip}", RESET_MAX_ATTEMPTS * 2, RESET_WINDOW_SECONDS
    )
    acct_ok, acct_retry = rate_limiter.check(
        f"reset:email:{normalized_email}", RESET_MAX_ATTEMPTS, RESET_WINDOW_SECONDS
    )
    if not ip_ok or not acct_ok:
        retry_after = max(ip_retry, acct_retry)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop de demandes. Réessayez dans {retry_after} secondes.",
            headers={"Retry-After": str(retry_after)},
        )

    generic_message = (
        "Si un compte actif correspond à cette adresse, un lien de réinitialisation a été envoyé."
    )

    result = await db.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()
    dev_token: str | None = None

    if user is not None and user.status == UserStatus.ACTIVE.value:
        raw_token, token_hash = generate_opaque_token()
        db.add(
            ActionToken(
                user_id=user.id,
                purpose=ActionTokenPurpose.PASSWORD_RESET.value,
                token_hash=token_hash,
                expires_at=datetime.now(UTC) + timedelta(minutes=RESET_TOKEN_TTL_MINUTES),
            )
        )
        await record_audit(
            db,
            action="auth.password_reset_requested",
            target_type="user",
            actor_id=user.id,
            target_id=user.id,
            request=request,
        )
        await db.commit()
        send_password_reset_email(normalized_email, raw_token)
        if settings.environment == "local":
            dev_token = raw_token

    return ForgotPasswordResponse(message=generic_message, dev_reset_token=dev_token)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Consomme le jeton unique, met à jour le mot de passe et révoque toutes les sessions."""
    now = datetime.now(UTC)
    token_hash = hash_opaque_token(payload.token)
    result = await db.execute(
        select(ActionToken).where(
            ActionToken.token_hash == token_hash,
            ActionToken.purpose == ActionTokenPurpose.PASSWORD_RESET.value,
        )
    )
    action_token = result.scalar_one_or_none()

    if (
        action_token is None
        or action_token.consumed_at is not None
        or _ensure_aware(action_token.expires_at) < now
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lien de réinitialisation invalide ou expiré.",
        )

    user_result = await db.execute(select(User).where(User.id == action_token.user_id))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Compte introuvable.")

    try:
        validate_password_strength(payload.new_password, user.email)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    user.password_hash = hash_password(payload.new_password)
    action_token.consumed_at = now
    await _revoke_all_user_refresh_tokens(db, user.id)
    await record_audit(
        db,
        action="auth.password_reset_completed",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        request=request,
    )
    await db.commit()

    _clear_auth_cookies(response)
    return MessageResponse(message="Mot de passe mis à jour. Toutes vos sessions ont été révoquées.")


@router.post(
    "/2fa/setup",
    response_model=TotpSetupResponse,
    dependencies=[Depends(verify_csrf)],
)
async def setup_2fa(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TotpSetupResponse:
    """Génère un secret TOTP pour configurer la double authentification."""
    secret = generate_totp_secret()
    current_user.totp_secret = secret
    current_user.totp_enabled = False
    await db.commit()
    return TotpSetupResponse(
        secret=secret,
        provisioning_uri=build_totp_uri(secret, current_user.email),
    )


@router.post(
    "/2fa/enable",
    response_model=MessageResponse,
    dependencies=[Depends(verify_csrf)],
)
async def enable_2fa(
    payload: TotpVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Valide le premier code TOTP et active la 2FA sur le compte."""
    if not current_user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Veuillez d'abord initialiser la double authentification (/2fa/setup).",
        )
    if not verify_totp_code(current_user.totp_secret, payload.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Code TOTP invalide.",
        )

    current_user.totp_enabled = True
    await record_audit(
        db,
        action="auth.2fa_enabled",
        target_type="user",
        actor_id=current_user.id,
        target_id=current_user.id,
        request=request,
    )
    await db.commit()
    return MessageResponse(message="Double authentification activée avec succès.")
