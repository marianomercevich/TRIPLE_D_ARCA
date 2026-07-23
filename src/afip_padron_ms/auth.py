"""Autenticacion simple por API key para consumidores del gateway."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from afip_padron_ms.config import Settings, get_settings

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
_bearer = HTTPBearer(auto_error=False)


def require_api_key(
    api_key_header: Annotated[str | None, Security(_api_key_header)],
    bearer: Annotated[HTTPAuthorizationCredentials | None, Security(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> str:
    """Exige X-API-Key o Authorization: Bearer <key>."""
    provided = api_key_header
    if not provided and bearer is not None:
        provided = bearer.credentials

    expected = settings.api_key
    if not expected:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Configuracion incompleta",
                "message": "API_KEY no esta configurada en el servidor",
            },
        )

    if not provided or provided != expected:
        raise HTTPException(
            status_code=401,
            detail={
                "error": "No autorizado",
                "message": "API key invalida o ausente. Envia X-API-Key o Bearer token.",
            },
        )

    return provided
