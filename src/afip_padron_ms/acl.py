"""Helpers de autorizacion por CUIT y servicio."""

from __future__ import annotations

from fastapi import HTTPException

from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit


def authorize_cuit(principal: ApiPrincipal, cuit: str, label: str = "CUIT") -> str:
    """Valida formato y ACL. Devuelve CUIT normalizado de 11 digitos."""
    normalized = normalize_cuit(cuit)
    if not is_valid_cuit(normalized):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "CUIT invalido",
                "message": f"El {label} debe ser un CUIT valido de 11 digitos",
            },
        )

    if not principal.allows_cuit(normalized):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "CUIT no autorizado",
                "message": (
                    f"El principal '{principal.name}' no puede operar el {label} {normalized}"
                ),
            },
        )
    return normalized


def authorize_service(principal: ApiPrincipal, service: str) -> str:
    key = service.strip().lower()
    if not principal.allows_service(key):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "Servicio no autorizado",
                "message": (
                    f"El principal '{principal.name}' no tiene permiso para el servicio '{key}'"
                ),
            },
        )
    return key
