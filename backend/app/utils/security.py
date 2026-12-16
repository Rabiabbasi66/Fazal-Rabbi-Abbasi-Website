from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

import jwt
from jwt import PyJWTError
from passlib.context import CryptContext
from app.config import settings

pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto"
)

_INSECURE_SECRETS = {
    "",
    "your-secret-key-change-this",
    "change-this",
    "secret",
    "changeme",
}


def _jwt_secret() -> str:
    secret = settings.SECRET_KEY or ""
    if secret.strip().lower() in _INSECURE_SECRETS or len(secret) < 32:
        raise RuntimeError("SECRET_KEY must be configured with at least 32 random characters")
    return secret


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "iat": now, "type": "access"})
    return jwt.encode(to_encode, _jwt_secret(), algorithm=settings.ALGORITHM)


def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create JWT refresh token"""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "iat": now, "type": "refresh"})
    return jwt.encode(to_encode, _jwt_secret(), algorithm=settings.ALGORITHM)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode JWT token"""
    try:
        return jwt.decode(token, _jwt_secret(), algorithms=[settings.ALGORITHM])
    except (PyJWTError, RuntimeError):
        return None
