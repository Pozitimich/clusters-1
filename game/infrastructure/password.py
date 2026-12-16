# infrastructure/password.py
from __future__ import annotations

import hashlib
import hmac
import os


def hash_password(password: str, salt: bytes | None = None) -> str:
    """
    Хеширует пароль с солью. Формат строки: "sha256$<salt_hex>$<hash_hex>".
    Для преальфы достаточно; при желании легко заменить на bcrypt/passlib.
    """
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.sha256(salt + password.encode("utf-8")).hexdigest()
    return f"sha256${salt.hex()}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "sha256":
        return False
    salt = bytes.fromhex(salt_hex)
    expected = hashlib.sha256(salt + password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(expected, digest_hex)