"""Autenticacion por API key para consumidores del gateway."""

from __future__ import annotations

import json
import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from afip_padron_ms.config import Settings, get_settings
from afip_padron_ms.principals import ApiPrincipal, load_principals

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
_bearer = HTTPBearer(auto_error=False)


def require_api_key(
    api_key_header: Annotated[str | None, Security(_api_key_header)],
    bearer: Annotated[HTTPAuthorizationCredentials | None, Security(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ApiPrincipal:
    """Exige X-API-Key o Authorization: Bearer <key> y resuelve el principal."""
    provided = api_key_header
    if not provided and bearer is not None:
        provided = bearer.credentials

    if not settings.api_key:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Configuracion incompleta",
                "message": "API_KEY no esta configurada en el servidor",
            },
        )

    if not provided:
        raise HTTPException(
            status_code=401,
            detail={
                "error": "No autorizado",
                "message": "API key invalida o ausente. Envia X-API-Key o Bearer token.",
            },
        )

    try:
        principals = load_principals(settings)
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Configuracion incompleta",
                "message": f"API_CLIENTS_JSON invalido: {exc}",
            },
        ) from exc

    matched: ApiPrincipal | None = None
    for principal in principals:
        if len(provided) == len(principal.api_key) and secrets.compare_digest(
            provided, principal.api_key
        ):
            matched = principal
            break

    if matched is None:
        raise HTTPException(
            status_code=401,
            detail={
                "error": "No autorizado",
                "message": "API key invalida o ausente. Envia X-API-Key o Bearer token.",
            },
        )

    return matched
