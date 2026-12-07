from datetime import datetime, timedelta, timezone
from secrets import compare_digest
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def _configuration_ready() -> bool:
    secret = settings.app_secret_key or ""
    return bool(
        len(secret.encode("utf-8")) >= 32
        and secret.strip()
        and settings.admin_username
        and settings.admin_username.strip()
        and settings.admin_password_hash
        and settings.admin_password_hash.strip()
        and 5 <= settings.access_token_minutes <= 60
    )


def authentication_configured() -> bool:
    return _configuration_ready()


def authenticate(username: str, password: str) -> bool:
    if not _configuration_ready():
        return False
    assert settings.admin_username and settings.admin_password_hash
    if not compare_digest(username, settings.admin_username):
        return False
    try:
        return password_hash.verify(password, settings.admin_password_hash)
    except (ValueError, TypeError):
        return False


def issue_access_token(username: str) -> str:
    if not _configuration_ready():
        raise HTTPException(status_code=503, detail="Authentication is not configured securely")
    assert settings.admin_username
    if not compare_digest(username, settings.admin_username):
        raise HTTPException(status_code=403, detail="Token subject must match the configured administrator")
    now = datetime.now(timezone.utc)
    claims = {
        "sub": username,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
        "iss": settings.app_name,
        "aud": "creative-directory-admin",
    }
    return jwt.encode(claims, settings.app_secret_key, algorithm=ALGORITHM)


def require_admin(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Valid administrator credentials are required",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or not _configuration_ready():
        raise unauthorized
    try:
        claims = jwt.decode(
            credentials.credentials,
            settings.app_secret_key,
            algorithms=[ALGORITHM],
            audience="creative-directory-admin",
            issuer=settings.app_name,
            options={"require": ["sub", "exp", "iat", "iss", "aud"]},
        )
    except jwt.InvalidTokenError:
        raise unauthorized from None
    if not compare_digest(str(claims.get("sub", "")), settings.admin_username):
        raise unauthorized
    return settings.admin_username


AdminUser = Annotated[str, Depends(require_admin)]
