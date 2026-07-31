"""Interpretacion de respuestas WSFE."""

from __future__ import annotations

from typing import Any

NC_ND_TIPOS = frozenset({2, 3, 7, 8, 12, 13, 202, 203, 207, 208, 212, 213})


def extract_det_response(data: dict[str, Any]) -> dict[str, Any] | None:
    det = data.get("FeDetResp") or {}
    items = det.get("FECAEDetResponse")
    if isinstance(items, list) and items:
        first = items[0]
        return first if isinstance(first, dict) else None
    if isinstance(items, dict):
        return items
    return None


def interpret_cae_response(data: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """
    Devuelve (resultado, observaciones/errores).
    resultado: A (aprobado), R (rechazado), P (parcial/observado), U (desconocido).
    """
    cab = data.get("FeCabResp") or {}
    resultado = str(cab.get("Resultado") or "").upper() or "U"
    errors: list[dict[str, Any]] = []

    for key in ("Errors", "Observaciones"):
        block = data.get(key) or cab.get(key)
        if isinstance(block, dict):
            err = block.get("Err") or block.get("Obs")
            if isinstance(err, list):
                errors.extend(e for e in err if isinstance(e, dict))
            elif isinstance(err, dict):
                errors.append(err)

    det = extract_det_response(data)
    if det:
        det_res = str(det.get("Resultado") or "").upper()
        if det_res:
            resultado = det_res
        obs = det.get("Observaciones") or {}
        if isinstance(obs, dict):
            items = obs.get("Obs")
            if isinstance(items, list):
                errors.extend(e for e in items if isinstance(e, dict))
            elif isinstance(items, dict):
                errors.append(items)

    if resultado not in {"A", "R", "P"}:
        resultado = "U"
    return resultado, errors


def is_nc_nd(cbte_tipo: int) -> bool:
    return cbte_tipo in NC_ND_TIPOS
