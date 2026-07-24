"""Helper QR de facturacion electronica ARCA."""

from __future__ import annotations

import base64
import json
from typing import Any
from urllib.parse import quote


def build_afip_qr_payload(
    *,
    ver: int = 1,
    fecha: str,
    cuit: int,
    pto_vta: int,
    tipo_cmp: int,
    nro_cmp: int,
    importe: float,
    moneda: str = "PES",
    ctz: float = 1,
    tipo_doc_rec: int | None = None,
    nro_doc_rec: int | None = None,
    tipo_cod_aut: str = "E",
    cod_aut: str,
) -> dict[str, Any]:
    """Arma el JSON del QR AFIP (RG 4892 / siguientes). fecha=YYYY-MM-DD."""
    payload: dict[str, Any] = {
        "ver": ver,
        "fecha": fecha,
        "cuit": cuit,
        "ptoVta": pto_vta,
        "tipoCmp": tipo_cmp,
        "nroCmp": nro_cmp,
        "importe": importe,
        "moneda": moneda,
        "ctz": ctz,
        "tipoCodAut": tipo_cod_aut,
        "codAut": int(cod_aut) if str(cod_aut).isdigit() else cod_aut,
    }
    if tipo_doc_rec is not None:
        payload["tipoDocRec"] = tipo_doc_rec
    if nro_doc_rec is not None:
        payload["nroDocRec"] = nro_doc_rec
    return payload


def build_afip_qr_url(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    b64 = base64.b64encode(raw).decode("ascii")
    return f"https://www.afip.gob.ar/fe/qr/?p={quote(b64, safe='')}"
