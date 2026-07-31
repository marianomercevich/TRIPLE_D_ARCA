"""Principales (API keys) y ACL por CUIT/servicio."""

from __future__ import annotations

import json
from dataclasses import dataclass

from afip_padron_ms.config import Settings


@dataclass(frozen=True)
class ApiPrincipal:
    """Consumidor autenticado del gateway."""

    name: str
    api_key: str
    cuits: frozenset[str] | None
    services: frozenset[str] | None

    def allows_cuit(self, cuit: str) -> bool:
        if self.cuits is None:
            return True
        return cuit in self.cuits

    def allows_service(self, service: str) -> bool:
        if self.services is None:
            return True
        if "*" in self.services:
            return True
        return service.lower() in self.services


def _parse_csv_set(raw: str) -> frozenset[str] | None:
    items = {part.strip() for part in raw.split(",") if part.strip()}
    if not items or items == {"*"}:
        return None
    return frozenset(items)


def _principal_from_dict(raw: dict) -> ApiPrincipal:
    name = str(raw.get("name") or "client").strip() or "client"
    api_key = str(raw.get("api_key") or "").strip()
    if not api_key:
        raise ValueError(f"Cliente '{name}' sin api_key")

    cuits_raw = raw.get("cuits")
    if cuits_raw is None or cuits_raw == ["*"]:
        cuits: frozenset[str] | None = None
    else:
        cuits = frozenset(str(c).strip() for c in cuits_raw if str(c).strip())

    services_raw = raw.get("services")
    if services_raw is None or services_raw == ["*"] or "*" in (services_raw or []):
        services: frozenset[str] | None = None
    else:
        services = frozenset(str(s).strip().lower() for s in services_raw if str(s).strip())

    return ApiPrincipal(name=name, api_key=api_key, cuits=cuits, services=services)


def load_principals(settings: Settings) -> list[ApiPrincipal]:
    """Carga la clave admin + clientes adicionales desde JSON opcional."""
    principals: list[ApiPrincipal] = [
        ApiPrincipal(
            name="admin",
            api_key=settings.api_key,
            cuits=_parse_csv_set(settings.allowed_cuits),
            services=_parse_csv_set(settings.allowed_services),
        )
    ]

    raw_json = (settings.api_clients_json or "").strip()
    if not raw_json:
        return principals

    data = json.loads(raw_json)
    if not isinstance(data, list):
        raise ValueError("API_CLIENTS_JSON debe ser un array JSON")

    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Cada cliente en API_CLIENTS_JSON debe ser un objeto")
        principals.append(_principal_from_dict(item))

    return principals


def find_principal(settings: Settings, api_key: str) -> ApiPrincipal | None:
    for principal in load_principals(settings):
        if principal.api_key == api_key:
            return principal
    return None
