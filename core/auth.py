"""
وحدة المصادقة والأمان (Authentication & Security Module)
تعتمد على تشفير كلمات المرور بخوارزمية SHA-256 مع الملح (Salt)
"""

import hashlib
import secrets
from typing import Optional, Tuple


DEFAULT_USERNAME = "ghanzoul"
DEFAULT_PASSWORD = "dzre1972"


def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """تشفير كلمة المرور مع ملح عشوائي وإرجاع (salt, hash)."""
    if salt is None:
        salt = secrets.token_hex(16)
    salted = f"{salt}:{password}".encode("utf-8")
    digest = hashlib.sha256(salted).hexdigest()
    return salt, digest


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """التحقق من صحة كلمة المرور بمقارنة آمنة زمنياً."""
    _, actual_hash = hash_password(password, salt)
    return secrets.compare_digest(actual_hash, expected_hash)
