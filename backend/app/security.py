from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timedelta

import jwt

from .config import settings

_ITERATIONS = 60_000


def hash_password(pwd: str) -> str:
    """PBKDF2-HMAC-SHA256，格式 salt$hex，无需第三方依赖。"""
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", pwd.encode(), bytes.fromhex(salt), _ITERATIONS)
    return f"{salt}${dk.hex()}"


def verify_password(pwd: str, stored: str) -> bool:
    try:
        salt, hexhash = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", pwd.encode(), bytes.fromhex(salt), _ITERATIONS)
        return hmac.compare_digest(dk.hex(), hexhash)
    except (ValueError, AttributeError):
        return False


def create_token(sub: str) -> str:
    payload = {"sub": sub, "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MIN)}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALG)


def decode_token(token: str) -> str | None:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG]).get("sub")
    except jwt.PyJWTError:
        return None
