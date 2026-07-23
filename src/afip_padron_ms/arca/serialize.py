"""Helpers para serializar respuestas zeep a dicts JSON-friendly."""

from __future__ import annotations

from typing import Any

from zeep.helpers import serialize_object


def to_plain_dict(value: Any) -> Any:
    """Convierte objetos zeep / OrderedDict a tipos nativos de Python."""
    if value is None:
        return None
    return serialize_object(value, target_cls=dict)


def unwrap_persona_return(payload: Any) -> dict[str, Any] | None:
    """Extrae el cuerpo util de personaReturn / getPersonaResponse."""
    data = to_plain_dict(payload)
    if not data:
        return None

    if isinstance(data, dict):
        if "personaReturn" in data:
            data = data["personaReturn"]
        if not isinstance(data, dict):
            return None
        # Algunas respuestas envuelven en 'persona'
        if "errorConstancia" in data or "errorPadron" in data:
            return data
        return data

    return None
