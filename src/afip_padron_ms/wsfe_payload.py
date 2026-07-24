"""Helpers para armar payloads WSFE."""

from __future__ import annotations

from typing import Any

from afip_padron_ms.schemas import ComprobanteCreateRequest


def build_fecae_req(body: ComprobanteCreateRequest) -> dict[str, Any]:
    cbte_desde = body.cbte_desde
    cbte_hasta = body.cbte_hasta
    if cbte_desde is None or cbte_hasta is None:
        raise ValueError("cbteDesde/cbteHasta son obligatorios (o se completan antes)")

    det: dict[str, Any] = {
        "Concepto": body.concepto,
        "DocTipo": body.doc_tipo,
        "DocNro": body.doc_nro,
        "CbteDesde": cbte_desde,
        "CbteHasta": cbte_hasta,
        "CbteFch": body.cbte_fch,
        "ImpTotal": body.imp_total,
        "ImpTotConc": body.imp_tot_conc,
        "ImpNeto": body.imp_neto,
        "ImpOpEx": body.imp_op_ex,
        "ImpIVA": body.imp_iva,
        "ImpTrib": body.imp_trib,
        "MonId": body.mon_id,
        "MonCotiz": body.mon_cotiz,
    }

    if body.condicion_iva_receptor_id is not None:
        det["CondicionIVAReceptorId"] = body.condicion_iva_receptor_id

    if body.fch_serv_desde:
        det["FchServDesde"] = body.fch_serv_desde
    if body.fch_serv_hasta:
        det["FchServHasta"] = body.fch_serv_hasta
    if body.fch_vto_pago:
        det["FchVtoPago"] = body.fch_vto_pago

    if body.iva:
        det["Iva"] = {
            "AlicIva": [
                {"Id": a.id, "BaseImp": a.base_imp, "Importe": a.importe} for a in body.iva
            ]
        }

    if body.tributos:
        det["Tributos"] = {
            "Tributo": [
                {
                    "Id": t.id,
                    "Desc": t.desc or "",
                    "BaseImp": t.base_imp,
                    "Alic": t.alic,
                    "Importe": t.importe,
                }
                for t in body.tributos
            ]
        }

    if body.cbtes_asoc:
        det["CbtesAsoc"] = {
            "CbteAsoc": [
                {
                    "Tipo": c.tipo,
                    "PtoVta": c.pto_vta,
                    "Nro": c.nro,
                    **({"Cuit": c.cuit} if c.cuit else {}),
                    **({"CbteFch": c.cbte_fch} if c.cbte_fch else {}),
                }
                for c in body.cbtes_asoc
            ]
        }

    if body.opcionales:
        det["Opcionales"] = {
            "Opcional": [
                {
                    "Id": str(o.get("id") or o.get("Id")),
                    "Valor": str(o.get("valor") or o.get("Valor")),
                }
                for o in body.opcionales
            ]
        }

    return {
        "FeCabReq": {
            "CantReg": 1,
            "PtoVta": body.pto_vta,
            "CbteTipo": body.cbte_tipo,
        },
        "FeDetReq": {"FECAEDetRequest": [det]},
    }
