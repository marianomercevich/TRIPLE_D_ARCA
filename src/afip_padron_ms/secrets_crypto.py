"""Cifrado opcional en reposo para TA y artefactos sensibles."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken


def build_fernet(secret: str | None) -> Fernet | None:
    raw = (secret or "").strip()
    if not raw:
        return None
    try:
        return Fernet(raw.encode("ascii"))
    except (ValueError, TypeError):
        # Deriva una clave Fernet estable desde un secreto arbitrario.
        digest = hashlib.sha256(raw.encode("utf-8")).digest()
        return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_text(fernet: Fernet | None, plaintext: str) -> str:
    if fernet is None:
        return plaintext
    return fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_text(fernet: Fernet | None, payload: str) -> str:
    if fernet is None:
        return payload
    stripped = payload.lstrip()
    # Migracion: TA guardado en claro antes de activar cifrado.
    if stripped.startswith("<") or stripped.startswith("<?xml"):
        return payload
    try:
        return fernet.decrypt(payload.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise ValueError("No se pudo descifrar el secreto en reposo") from exc
